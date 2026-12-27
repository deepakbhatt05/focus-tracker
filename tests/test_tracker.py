import unittest

from tracker import FocusState


def feed(state, seconds, face=True, eyes=True, fps=20):
    for _ in range(round(seconds * fps)):
        state.update(state.last_update + 1 / fps, face, eyes)


class FocusStateTest(unittest.TestCase):
    def setUp(self):
        self.state = FocusState(0.0)
        feed(self.state, 2)

    def test_short_closure_is_a_blink(self):
        feed(self.state, 0.2, eyes=False)
        feed(self.state, 1)
        self.assertEqual(self.state.blinks, 1)

    def test_single_frame_flicker_is_not_a_blink(self):
        feed(self.state, 0.05, eyes=False)
        feed(self.state, 1)
        self.assertEqual(self.state.blinks, 0)

    def test_long_closure_lowers_score_and_is_not_a_blink(self):
        feed(self.state, 10, eyes=False)
        self.assertEqual(self.state.status, "eyes closed")
        self.assertLess(self.state.score, 60)
        feed(self.state, 1)
        self.assertEqual(self.state.blinks, 0)

    def test_walking_away_is_not_a_blink(self):
        feed(self.state, 0.2, eyes=False)
        feed(self.state, 5, face=False, eyes=False)
        self.assertEqual(self.state.status, "away")
        feed(self.state, 1)
        self.assertEqual(self.state.blinks, 0)

    def test_brief_face_dropout_is_ignored(self):
        feed(self.state, 0.5, face=False, eyes=False)
        self.assertEqual(self.state.status, "focused")
        self.assertEqual(self.state.score, 100)

    def test_attentive_without_blinking_stays_at_full_score(self):
        feed(self.state, 60)
        self.assertEqual(self.state.score, 100)

    def test_score_does_not_depend_on_frame_rate(self):
        slow, fast = FocusState(0.0), FocusState(0.0)
        feed(slow, 20, face=False, fps=10)
        feed(fast, 20, face=False, fps=30)
        self.assertAlmostEqual(slow.score, fast.score, delta=2)


if __name__ == "__main__":
    unittest.main()
