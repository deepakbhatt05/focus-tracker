"""The menu bar app."""

import os
import subprocess
from datetime import date, datetime

import rumps
from AppKit import NSApplication, NSApplicationActivationPolicyAccessory

from . import activity, report
from .camera import Camera
from .config import DATA_DIR, Labels, load_config
from .engine import AWAY, DRIFTING, FOCUSED, NUDGE_BREAK, NUDGE_DRIFT
from .session import Session
from .store import Store

MODEL_PATH = DATA_DIR / "face_landmarker.task"
TITLES = {FOCUSED: "🟢 Focused", DRIFTING: "🟠 Drifting", AWAY: "⚪️ Away"}
PAUSED = "⏸ Paused"
MESSAGES = {
    NUDGE_DRIFT: "You've been drifting for a couple of minutes. Back to it?",
    NUDGE_BREAK: "You've focused for a good stretch. Time for a short break?",
}


def notify(message):
    # The message is passed as an argument, never spliced into the script.
    subprocess.Popen([
        "osascript", "-e", "on run argv",
        "-e", 'display notification (item 1 of argv) with title "Focus Tracker"',
        "-e", "end run", message])


class FocusApp(rumps.App):
    def __init__(self, session, store):
        super().__init__("Focus Tracker", title=PAUSED, quit_button=None)
        self.session, self.store = session, store
        self.toggle = rumps.MenuItem("Start", callback=self.on_toggle)
        self.today = rumps.MenuItem("Focused today: 0s")
        self.status = rumps.MenuItem("Camera: off")
        self.work = rumps.MenuItem("This app is work", callback=self.on_work)
        self.distraction = rumps.MenuItem("This app is a distraction",
                                          callback=self.on_distraction)
        self.menu = [
            self.toggle, self.today, self.status, None,
            self.work, self.distraction, None,
            rumps.MenuItem("Calibrate (look at your screen)", callback=self.on_calibrate),
            rumps.MenuItem("Today's review", callback=self.on_review),
            rumps.MenuItem("Quit", callback=self.on_quit),
        ]
        self.ticks = 0
        self.timer = rumps.Timer(self.tick, 1)

    def start(self):
        self.session.start()
        self.toggle.title = "Pause"
        self.timer.start()

    def on_toggle(self, _):
        if self.session.running:
            self.session.pause()
            self.toggle.title = "Start"
            self.title = PAUSED
            self.status.title = "Camera: off"
        else:
            self.start()

    def tick(self, _):
        result = self.session.step()
        if result is None:
            return
        self.title = TITLES[result.state]
        if os.environ.get("FOCUS_DEBUG"):
            self._debug(result)
        camera = self.session.camera
        if camera.error:
            self.status.title = camera.error
        elif self.session.calibrating:
            self.status.title = "Camera: calibrating, look at your screen"
        else:
            self.status.title = "Camera: on"
        self._show_app(self.session.app)
        if self.ticks % 10 == 0:
            seconds = self.store.day(date.today())["totals"].get(FOCUSED, 0)
            self.today.title = f"Focused today: {report.duration(seconds)}"
        self.ticks += 1
        if result.nudge:
            notify(MESSAGES[result.nudge])

    def _debug(self, result):
        obs, reading = self.session.last_signals
        head = "no reading"
        if reading and reading.face:
            yaw, pitch = self.session.baseline or (0, 0)
            head = (f"yaw{reading.yaw - yaw:+.0f} pitch{reading.pitch - pitch:+.0f} "
                    f"eyes{reading.eyes_closed_score:.2f}")
        elif reading:
            head = "no face"
        print(f"{datetime.now():%H:%M:%S} {result.state:8} {obs.app} {head} "
              f"key_idle={obs.key_idle:.0f} idle={obs.input_idle:.0f} "
              f"{result.nudge or ''}", flush=True)

    def _show_app(self, app):
        label = self.session.labels.get(app)
        self.work.title = f"{app} is work"
        self.distraction.title = f"{app} is a distraction"
        self.work.state = label == "work"
        self.distraction.state = label == "distraction"

    def on_work(self, _):
        self._label("work")

    def on_distraction(self, _):
        self._label("distraction")

    def _label(self, label):
        if self.session.app:
            self.session.labels.set(self.session.app, label)
            self._show_app(self.session.app)

    def on_calibrate(self, _):
        self.session.calibrate()

    def on_review(self, _):
        today = date.today()
        path = DATA_DIR / "review.html"
        path.write_text(report.render(today, self.store.day(today)), encoding="utf-8")
        subprocess.Popen(["open", str(path)])

    def on_quit(self, _):
        self.session.pause()
        self.store.close()
        rumps.quit_application()


def main():
    config = load_config()
    store = Store(DATA_DIR / "history.db")
    session = Session(config, Labels(), store, Camera(MODEL_PATH), activity, DATA_DIR)
    app = FocusApp(session, store)
    # Menu bar only, no Dock icon.
    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory)
    app.start()
    app.run()
