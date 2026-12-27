"""State rules and nudge timing. No camera or macOS imports."""

from dataclasses import dataclass

FOCUSED = "focused"
DRIFTING = "drifting"
AWAY = "away"

# Signals that vanish for less than this don't restart their timer.
SIGNAL_GRACE = 1.5
# A glance back at work doesn't end a drifting spell. This has to cover the
# glance plus the delay before drifting is detected again.
DRIFT_GRACE = 20.0
# A longer gap between updates means the laptop slept: start over.
MAX_GAP = 30.0

# Input this recent means you're back at the laptop, even if the camera can't see you.
BACK_AT_LAPTOP = 2.0

NUDGE_DRIFT = "drift"
NUDGE_BREAK = "break"


@dataclass
class Observation:
    now: float
    app: str
    distraction: bool = False
    face: bool | None = None  # None: the camera can't tell
    turned: bool = False
    eyes_closed: bool = False
    input_idle: float = 0.0   # seconds since any keyboard or mouse input
    key_idle: float = 0.0     # seconds since the last key press


@dataclass
class Result:
    state: str
    reason: str = ""  # why drifting: "app" or "looking away"
    nudge: str | None = None


class _Held:
    """How long a condition has been true, ignoring short dropouts."""

    def __init__(self, grace=SIGNAL_GRACE):
        self.grace = grace
        self.reset()

    def reset(self):
        self.since = self.last = None

    def update(self, now, active):
        if active:
            if self.since is None:
                self.since = now
            self.last = now
        elif self.since is not None and now - self.last > self.grace:
            self.reset()
        return 0.0 if self.since is None else now - self.since


class Engine:
    def __init__(self, config):
        self.config = config
        self._distraction = _Held()
        self._looking = _Held()
        self._drift = _Held(DRIFT_GRACE)
        self.reset()

    def reset(self):
        """Forget timers, e.g. after a pause or sleep. The nudge cooldown survives."""
        self._last = None
        self._distraction.reset()
        self._looking.reset()
        self._drift.reset()
        self._turned_when_last_seen = False
        self._focused_time = 0.0
        self._away_since = None
        self._break_suggested = False
        if not hasattr(self, "_last_nudge"):
            self._last_nudge = None

    def update(self, obs):
        if self._last is not None and obs.now - self._last > MAX_GAP:
            self.reset()
        dt = 0.0 if self._last is None else obs.now - self._last
        self._last = obs.now

        state, reason = self._classify(obs)
        return Result(state, reason, self._nudge(obs.now, dt, state))

    def _classify(self, obs):
        c = self.config
        distracted = self._distraction.update(obs.now, obs.distraction)
        # Looking far down at a phone often loses the face altogether, so keep
        # counting it if the head was already turned when the face disappeared.
        if obs.face is True:
            self._turned_when_last_seen = obs.turned or obs.eyes_closed
        elif obs.face is None or obs.input_idle < BACK_AT_LAPTOP:
            self._turned_when_last_seen = False
        looking = self._looking.update(obs.now, self._turned_when_last_seen)

        if obs.face is None:
            away_after = c.away_after_no_camera
        elif self._turned_when_last_seen:
            away_after = c.away_after_turned
        else:
            away_after = c.away_after
        if obs.face is not True and obs.input_idle >= away_after:
            return AWAY, ""
        if obs.distraction and distracted >= c.distraction_after:
            return DRIFTING, "app"
        if looking >= c.look_away_after and obs.key_idle >= c.look_away_after:
            return DRIFTING, "looking away"
        return FOCUSED, ""

    def _nudge(self, now, dt, state):
        c = self.config
        if state == AWAY:
            if self._away_since is None:
                self._away_since = now
            if now - self._away_since >= c.break_length:
                self._focused_time = 0.0
                self._break_suggested = False
            self._drift.reset()
            return None
        self._away_since = None

        drifting = self._drift.update(now, state == DRIFTING)
        if state == DRIFTING:
            cooled = self._last_nudge is None or now - self._last_nudge >= c.nudge_cooldown
            if drifting >= c.nudge_after and cooled:
                self._last_nudge = now
                return NUDGE_DRIFT
            return None

        self._focused_time += dt
        if self._focused_time >= c.break_after and not self._break_suggested:
            self._break_suggested = True
            return NUDGE_BREAK
        return None
