"""SQLite history: segments of time in one state and app, plus nudges."""

import sqlite3
from datetime import datetime, timedelta

from .engine import DRIFTING, FOCUSED

# Segments closer together than this are treated as continuous.
JOIN_GAP = 5.0


class Store:
    def __init__(self, path):
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS segments (
                start REAL, end REAL, state TEXT, app TEXT, reason TEXT);
            CREATE INDEX IF NOT EXISTS segments_end ON segments (end);
            CREATE TABLE IF NOT EXISTS nudges (ts REAL, kind TEXT);
        """)

    def add(self, start, end, state, app, reason=""):
        last = self.db.execute(
            "SELECT rowid, end, state, app, reason FROM segments "
            "ORDER BY rowid DESC LIMIT 1").fetchone()
        if last and last[2:] == (state, app, reason) and 0 <= start - last[1] <= JOIN_GAP:
            self.db.execute("UPDATE segments SET end = ? WHERE rowid = ?", (end, last[0]))
        else:
            self.db.execute("INSERT INTO segments VALUES (?, ?, ?, ?, ?)",
                            (start, end, state, app, reason))
        self.db.commit()

    def add_nudge(self, ts, kind):
        self.db.execute("INSERT INTO nudges VALUES (?, ?)", (ts, kind))
        self.db.commit()

    def day(self, date):
        """Summary of one local calendar day."""
        midnight = datetime.combine(date, datetime.min.time())
        lo, hi = midnight.timestamp(), (midnight + timedelta(days=1)).timestamp()
        rows = self.db.execute(
            "SELECT start, end, state, app, reason FROM segments "
            "WHERE end > ? AND start < ? ORDER BY start", (lo, hi)).fetchall()
        segments = [(max(s, lo), min(e, hi), state, app, reason)
                    for s, e, state, app, reason in rows]

        totals, distractions = {}, {}
        longest = streak = 0.0
        streak_end = None
        for start, end, state, app, reason in segments:
            totals[state] = totals.get(state, 0.0) + end - start
            if state == DRIFTING:
                what = app if reason == "app" else "Looking away"
                distractions[what] = distractions.get(what, 0.0) + end - start
            if state == FOCUSED:
                joined = streak_end is not None and start - streak_end <= JOIN_GAP
                streak = (streak if joined else 0.0) + end - start
                streak_end = end
                longest = max(longest, streak)
            else:
                streak_end = None
        nudges = self.db.execute(
            "SELECT COUNT(*) FROM nudges WHERE ts >= ? AND ts < ? AND kind = 'drift'",
            (lo, hi)).fetchone()[0]
        return {
            "segments": segments,
            "totals": totals,
            "longest_streak": longest,
            "distractions": sorted(distractions.items(), key=lambda kv: -kv[1]),
            "nudges": nudges,
        }

    def close(self):
        self.db.close()
