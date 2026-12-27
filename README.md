Focus Tracker
=============

A macOS menu bar app that helps you notice your focus while you work.

It shows **Focused**, **Drifting** or **Away** in the menu bar, nudges you after
about two minutes of drifting, suggests a break after 50 focused minutes, and
gives you a daily review.

It can tell when you're on your phone: the camera sees your head turn or tip
away from the screen, and keeps counting even if that hides your face.

![Daily review, shown with sample data](docs/daily-review.png)
*Daily review (sample data)*

## Install
Requires macOS and Python 3.11+.

```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m focus.setup_model      # downloads Google's face model (about 4 MB)
```

## Run
```
python -m focus
```
The first time, allow camera access for your terminal (then choose Pause and Start),
and notifications from Script Editor, which is what delivers the nudges.

To see what the camera and activity signals read each second, run
`FOCUS_DEBUG=1 python -m focus`.

From the menu you can pause, mark the front app as work or a distraction,
recalibrate (do this if you move your laptop or screen) and open today's review.

## How focus is judged
The first rule that matches wins.

| What it sees | State |
|---|---|
| Screen locked, or no face and no keyboard or mouse for 60s (5 minutes if your head was turned when last seen) | Away |
| A distraction app in front for more than 15s | Drifting |
| Head turned or tipped away (even if that hides your face), or eyes closed, for 10s without typing | Drifting |
| Anything else | Focused |

Without the camera it goes by apps and input only, and waits 3 minutes before "Away".

## Limits
- A browser counts as one app, so it cannot tell documentation from videos.
- Writing on paper or reading a second screen can look like drifting.

## Privacy
Everything stays on your laptop. Video frames are never saved. MediaPipe is pinned to
0.10.33 because newer builds report usage metrics to Google; check that before upgrading. Only the time since
your last input is read, never what you type. History (times, states, app names) is
in `~/.focus-tracker/`; delete that folder to erase it. Pause turns the camera off.

## Settings
Thresholds are in `~/.focus-tracker/config.toml`, created on first run.

## Tests
```
python -m unittest
```

## License
[MIT](LICENSE)
