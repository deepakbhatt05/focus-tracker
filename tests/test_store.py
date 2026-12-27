import unittest
from datetime import date, datetime

from focus.report import render
from focus.store import Store

DAY = date(2026, 3, 10)
NOON = datetime(2026, 3, 10, 12).timestamp()


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.addCleanup(self.store.close)

    def test_adjacent_samples_merge(self):
        for i in range(10):
            self.store.add(NOON + i, NOON + i + 1, "focused", "Code")
        self.assertEqual(len(self.store.day(DAY)["segments"]), 1)

    def test_summary(self):
        self.store.add(NOON, NOON + 600, "focused", "Code")
        self.store.add(NOON + 600, NOON + 900, "focused", "Terminal")
        self.store.add(NOON + 900, NOON + 960, "drifting", "TV", "app")
        self.store.add(NOON + 960, NOON + 990, "drifting", "Code", "looking away")
        self.store.add(NOON + 990, NOON + 1090, "focused", "Code")
        self.store.add_nudge(NOON + 950, "drift")
        day = self.store.day(DAY)
        self.assertEqual(day["totals"], {"focused": 1000, "drifting": 90})
        self.assertEqual(day["longest_streak"], 900)
        self.assertEqual(day["distractions"], [("TV", 60), ("Looking away", 30)])
        self.assertEqual(day["nudges"], 1)

    def test_segment_is_clipped_at_midnight(self):
        midnight = datetime(2026, 3, 10).timestamp()
        self.store.add(midnight - 60, midnight + 30, "focused", "Code")
        self.assertEqual(self.store.day(DAY)["totals"], {"focused": 30})

    def test_report_escapes_app_names(self):
        self.store.add(NOON, NOON + 60, "drifting", "<script>", "app")
        html = render(DAY, self.store.day(DAY))
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_empty_report(self):
        self.assertIn("Nothing recorded", render(DAY, self.store.day(DAY)))


if __name__ == "__main__":
    unittest.main()
