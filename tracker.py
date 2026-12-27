"""Focus tracking logic, independent of the camera and GUI."""

import math

# Eyes hidden for longer than this is a closure, not a blink (seconds).
MAX_BLINK = 0.5
# A blink must hide the eyes for at least this many frames, to ignore flicker.
MIN_BLINK_FRAMES = 2
# The face detector drops the odd frame; shorter gaps don't count as away.
AWAY_GRACE = 1.0
# How quickly the score reacts to a change in attention (seconds).
SCORE_TIME_CONSTANT = 15.0


class FocusState:
    """Turns per-frame face/eye detections into blinks and a focus score.

    You are "attentive" while your face is in view and your eyes have not been
    hidden for longer than a blink. The score is a moving average of that,
    from 0 to 100, and does not depend on the camera's frame rate.
    """

    def __init__(self, start):
        self.start = start
        self.last_update = start
        self.score = 100.0
        self.blinks = 0
        self.status = "focused"
        self._closed_since = None
        self._closed_frames = 0
        self._away_since = None
        self._score_area = 0.0
        self._elapsed = 0.0

    def update(self, now, face_present, eyes_visible):
        dt = max(0.0, now - self.last_update)
        self.last_update = now

        if not face_present:
            # Losing the face is not a blink, so forget any closure in progress.
            self._closed_since = None
            self._closed_frames = 0
            if self._away_since is None:
                self._away_since = now
            if now - self._away_since >= AWAY_GRACE:
                self.status = "away"
        else:
            self._away_since = None
            if eyes_visible:
                if (self._closed_since is not None
                        and self._closed_frames >= MIN_BLINK_FRAMES
                        and now - self._closed_since <= MAX_BLINK):
                    self.blinks += 1
                self._closed_since = None
                self._closed_frames = 0
                self.status = "focused"
            else:
                if self._closed_since is None:
                    self._closed_since = now
                self._closed_frames += 1
                if now - self._closed_since > MAX_BLINK:
                    self.status = "eyes closed"
                elif self.status == "away":
                    self.status = "focused"

        target = 100.0 if self.status == "focused" else 0.0
        self.score += (target - self.score) * (1 - math.exp(-dt / SCORE_TIME_CONSTANT))
        self._score_area += self.score * dt
        self._elapsed += dt

    @property
    def average_score(self):
        return self._score_area / self._elapsed if self._elapsed else self.score

    @property
    def blinks_per_minute(self):
        return self.blinks * 60 / self._elapsed if self._elapsed else 0.0
