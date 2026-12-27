"""Once a second: gather signals, classify them, record the result."""

import json
import statistics
import time

from .engine import Engine, Observation

CALIBRATION_SAMPLES = 5


class Session:
    def __init__(self, config, labels, store, camera, activity, directory, clock=time.time):
        self.config, self.labels, self.store = config, labels, store
        self.camera, self.activity, self.clock = camera, activity, clock
        self.engine = Engine(config)
        self.calibration_path = directory / "calibration.json"
        self.baseline = None
        if self.calibration_path.exists():
            self.baseline = tuple(json.loads(self.calibration_path.read_text()))
        self._calibrating = []  # head angles collected so far, or None when idle
        if self.baseline:
            self._calibrating = None
        self.running = False
        self.app = ""
        self._last_step = None
        self.last_signals = None  # (Observation, Reading or None), for debugging

    def start(self):
        self.running = True
        self.engine.reset()
        self._last_step = None
        self.camera.start()

    def pause(self):
        self.running = False
        self.camera.stop()

    def calibrate(self):
        """Use the next few readings as 'looking at the screen'."""
        self._calibrating = []

    @property
    def calibrating(self):
        return self._calibrating is not None

    def step(self):
        """Returns the engine's Result, or None if paused."""
        if not self.running:
            return None
        now = self.clock()
        self.app = self.activity.front_app()
        reading = self.camera.latest()
        obs = Observation(
            now=now, app=self.app,
            distraction=self.labels.get(self.app) == "distraction",
            input_idle=self.activity.input_idle(),
            key_idle=self.activity.key_idle())
        if self.app in self.activity.LOCKED_APPS:
            obs.face, obs.input_idle = False, float("inf")
        elif reading:
            obs.face = reading.face
            if reading.face:
                self._collect(reading)
                obs.turned = self._turned(reading)
                obs.eyes_closed = reading.eyes_closed_score > self.config.eyes_closed_score

        self.last_signals = (obs, reading)
        result = self.engine.update(obs)
        # Don't invent time across a sleep or a stall.
        if self._last_step is not None and 0 < now - self._last_step < 5:
            self.store.add(self._last_step, now, result.state, self.app, result.reason)
        self._last_step = now
        if result.nudge:
            self.store.add_nudge(now, result.nudge)
        return result

    def _collect(self, reading):
        if self._calibrating is None:
            return
        self._calibrating.append((reading.yaw, reading.pitch))
        if len(self._calibrating) >= CALIBRATION_SAMPLES:
            self.baseline = tuple(statistics.median(axis) for axis in zip(*self._calibrating))
            self.calibration_path.parent.mkdir(parents=True, exist_ok=True)
            self.calibration_path.write_text(json.dumps(self.baseline))
            self._calibrating = None

    def _turned(self, reading):
        if self.baseline is None or self.calibrating:
            return False
        yaw, pitch = self.baseline
        return (abs(reading.yaw - yaw) > self.config.max_yaw
                or abs(reading.pitch - pitch) > self.config.max_pitch)
