import tempfile
import unittest
from pathlib import Path

from focus.camera import Reading
from focus.config import Config, Labels
from focus.session import Session
from focus.store import Store


class FakeActivity:
    LOCKED_APPS = {"loginwindow"}
    app = "Code"
    idle = 100.0

    def front_app(self):
        return self.app

    def input_idle(self):
        return self.idle

    def key_idle(self):
        return self.idle


class FakeCamera:
    error = None
    yaw = 0.0
    on = False
    now = 0.0

    def start(self):
        self.on = True

    def stop(self):
        self.on = False

    def latest(self):
        return Reading(self.now, True, self.yaw, 10.0)


class SessionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = Store(":memory:")
        self.addCleanup(self.store.close)
        self.camera, self.activity, self.now = FakeCamera(), FakeActivity(), 1000.0
        self.session = self.make()
        self.session.start()

    def make(self):
        return Session(Config(), Labels(self.home), self.store, self.camera,
                       self.activity, self.home, clock=lambda: self.now)

    def run_for(self, seconds):
        for _ in range(seconds):
            self.now += 1
            result = self.session.step()
        return result

    def test_calibrates_then_measures_turns_from_there(self):
        self.camera.yaw = 20.0
        self.run_for(5)
        self.assertEqual(self.session.baseline, (20.0, 10.0))
        self.assertEqual(self.run_for(20).state, "focused")
        self.camera.yaw = 60.0
        self.assertEqual(self.run_for(20).state, "drifting")

    def test_calibration_is_remembered(self):
        self.run_for(5)
        self.assertEqual(self.make().baseline, (0.0, 10.0))

    def test_locked_screen_is_away(self):
        self.activity.app = "loginwindow"
        self.assertEqual(self.run_for(1).state, "away")

    def test_pause_releases_camera_and_records_nothing(self):
        self.session.pause()
        self.assertFalse(self.camera.on)
        self.assertIsNone(self.run_for(10))
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM segments").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
