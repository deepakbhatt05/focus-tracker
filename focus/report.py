"""Daily review as a self-contained local HTML page."""

from datetime import datetime
from html import escape

from .engine import AWAY, DRIFTING, FOCUSED

COLOURS = {FOCUSED: "#2e9e5b", DRIFTING: "#e8912d", AWAY: "#b8bec6"}


def duration(seconds):
    minutes = int(seconds // 60)
    if minutes >= 60:
        return f"{minutes // 60}h {minutes % 60}m"
    return f"{minutes}m" if minutes else f"{int(seconds)}s"


def clock(ts):
    return datetime.fromtimestamp(ts).strftime("%H:%M")


def render(date, day):
    segments = day["segments"]
    if not segments:
        body = "<p>Nothing recorded yet.</p>"
    else:
        first, last = segments[0][0], segments[-1][1]
        span = max(last - first, 1)
        bars = "".join(
            f'<i style="left:{(s - first) / span * 100:.3f}%;'
            f'width:{(e - s) / span * 100:.3f}%;background:{COLOURS[state]}" '
            f'title="{clock(s)} to {clock(e)}: {state}, {escape(app)}"></i>'
            for s, e, state, app, _ in segments)
        cards = "".join(
            f"<div><b>{value}</b><span>{label}</span></div>" for label, value in [
                ("Focused", duration(day["totals"].get(FOCUSED, 0))),
                ("Drifting", duration(day["totals"].get(DRIFTING, 0))),
                ("Away", duration(day["totals"].get(AWAY, 0))),
                ("Longest focus streak", duration(day["longest_streak"])),
                ("Nudges", day["nudges"]),
            ])
        rows = "".join(f"<tr><td>{escape(name)}</td><td>{duration(secs)}</td></tr>"
                       for name, secs in day["distractions"][:8])
        table = f"<table>{rows}</table>" if rows else "<p>None recorded.</p>"
        legend = " ".join(f'<em style="color:{c}">&#9632;</em> {s}' for s, c in COLOURS.items())
        body = (f'<section>{cards}</section><h2>Timeline</h2><div class="bar">{bars}</div>'
                f'<p class="ends"><span>{clock(first)}</span><span>{clock(last)}</span></p>'
                f"<p>{legend}</p><h2>Where you drifted</h2>{table}")
    return f"""<!DOCTYPE html>
<html lang="en"><meta charset="utf-8"><title>Focus review {date}</title>
<style>
body {{ font: 15px -apple-system, sans-serif; max-width: 760px; margin: 40px auto; padding: 0 20px; }}
section {{ display: flex; flex-wrap: wrap; gap: 12px; }}
section div {{ border: 1px solid #ddd; border-radius: 8px; padding: 12px 16px; }}
section b {{ display: block; font-size: 22px; }}
.bar {{ position: relative; height: 36px; background: #f1f2f4; }}
.bar i {{ position: absolute; top: 0; bottom: 0; }}
.ends {{ display: flex; justify-content: space-between; color: #666; }}
em {{ font-style: normal; }}
td {{ padding: 4px 24px 4px 0; }}
</style>
<h1>Focus review: {date:%A %d %B}</h1>
{body}
</html>
"""
