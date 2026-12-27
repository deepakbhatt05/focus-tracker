import unittest

from focus.config import Config
from focus.engine import (AWAY, DRIFTING, FOCUSED, NUDGE_BREAK, NUDGE_DRIFT, Engine,
                          Observation)


class Clock:
    def __init__(self, engine):
        self.engine, self.now, self.nudges = engine, 1000.0, []
        self.result = None

    def run(self, seconds, **signals):
        signals = {"app": "Code", "face": True, "input_idle": 100, "key_idle": 100,
                   **signals}
        for _ in range(int(seconds)):
            self.now += 1
            self.result = self.engine.update(Observation(now=self.now, **signals))
            if self.result.nudge:
                self.nudges.append((self.now, self.result.nudge))
        return self.result.state


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.t = Clock(Engine(Config()))

    def test_away_needs_no_face_and_no_input(self):
        self.assertEqual(self.t.run(5, face=False, input_idle=59), FOCUSED)
        self.assertEqual(self.t.run(1, face=False, input_idle=60), AWAY)
        self.assertEqual(self.t.run(1, face=True, input_idle=600), FOCUSED)

    def test_without_camera_away_takes_longer(self):
        self.assertEqual(self.t.run(1, face=None, input_idle=120), FOCUSED)
        self.assertEqual(self.t.run(1, face=None, input_idle=180), AWAY)

    def test_distraction_app_drifts_after_delay(self):
        self.assertEqual(self.t.run(15, distraction=True), FOCUSED)
        self.assertEqual(self.t.run(2, distraction=True), DRIFTING)
        self.assertEqual(self.t.result.reason, "app")
        self.assertEqual(self.t.run(1), FOCUSED)

    def test_looking_away_drifts_after_delay(self):
        self.assertEqual(self.t.run(10, turned=True), FOCUSED)
        self.assertEqual(self.t.run(2, turned=True), DRIFTING)
        self.assertEqual(self.t.result.reason, "looking away")

    def test_eyes_closed_drifts(self):
        self.assertEqual(self.t.run(12, eyes_closed=True), DRIFTING)

    def test_face_lost_after_turning_still_drifts(self):
        self.t.run(2, turned=True)
        self.assertEqual(self.t.run(15, face=False, input_idle=20), DRIFTING)
        self.assertEqual(self.t.run(3, face=False, input_idle=0), FOCUSED)

    def test_long_phone_use_is_nudged_before_it_counts_as_away(self):
        self.t.run(2, turned=True)
        self.assertEqual(self.t.run(200, face=False, input_idle=200), DRIFTING)
        self.assertEqual([k for _, k in self.t.nudges], [NUDGE_DRIFT])
        self.assertEqual(self.t.run(1, face=False, input_idle=300), AWAY)

    def test_face_lost_while_facing_screen_is_not_drifting(self):
        self.t.run(5)
        self.assertEqual(self.t.run(40, face=False, input_idle=20), FOCUSED)

    def test_typing_while_looking_down_is_focus(self):
        self.assertEqual(self.t.run(60, turned=True, key_idle=2), FOCUSED)

    def test_nudge_after_two_minutes_then_cooldown(self):
        self.t.run(100, turned=True)
        self.assertEqual(self.t.nudges, [])
        self.t.run(900, turned=True)
        times = [when for when, kind in self.t.nudges]
        self.assertEqual(len(times), 2)
        self.assertGreaterEqual(times[1] - times[0], 600)

    def test_short_glance_back_does_not_restart_drift(self):
        self.t.run(80, turned=True)
        self.t.run(3)
        self.t.run(60, turned=True)
        self.assertEqual([k for _, k in self.t.nudges], [NUDGE_DRIFT])

    def test_away_never_nudges(self):
        self.t.run(3600, face=False, input_idle=1000)
        self.assertEqual(self.t.nudges, [])

    def test_one_break_suggestion_until_a_real_break(self):
        self.t.run(4000)
        self.assertEqual([k for _, k in self.t.nudges], [NUDGE_BREAK])
        self.t.run(301, face=False, input_idle=1000)
        self.t.run(3002)
        self.assertEqual([k for _, k in self.t.nudges], [NUDGE_BREAK, NUDGE_BREAK])

    def test_sleeping_laptop_resets_timers(self):
        self.t.run(100, turned=True)
        self.t.now += 3600
        self.assertEqual(self.t.run(1, turned=True), FOCUSED)


if __name__ == "__main__":
    unittest.main()
