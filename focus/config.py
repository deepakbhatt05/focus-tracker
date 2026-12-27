"""Thresholds (config.toml) and app labels (labels.json) under ~/.focus-tracker/."""

import json
import os
import tomllib
from dataclasses import asdict, dataclass, fields
from pathlib import Path

DATA_DIR = Path(os.environ.get("FOCUS_TRACKER_HOME", Path.home() / ".focus-tracker"))
DEFAULT_DISTRACTIONS = ["Steam", "TV"]


@dataclass
class Config:
    away_after: float = 60          # no face and no input
    away_after_no_camera: float = 180
    away_after_turned: float = 300  # face lost while turned: probably on your phone
    distraction_after: float = 15   # distraction app in front
    look_away_after: float = 10     # head turned or eyes closed, not typing
    nudge_after: float = 120        # continuous drifting before a notification
    nudge_cooldown: float = 600
    break_after: float = 3000       # focused seconds before suggesting a break
    break_length: float = 300       # this long away counts as a break
    max_yaw: float = 15             # degrees from your calibrated position
    max_pitch: float = 10
    eyes_closed_score: float = 0.5  # MediaPipe blink blendshape, 0 to 1


def load_config(directory=DATA_DIR):
    path = directory / "config.toml"
    if not path.exists():
        directory.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{key} = {value}\n" for key, value in asdict(Config()).items()))
    values = tomllib.loads(path.read_text())
    known = {f.name for f in fields(Config)}
    unknown = set(values) - known
    if unknown:
        raise ValueError(f"Unknown settings in {path}: {', '.join(sorted(unknown))}")
    return Config(**values)


class Labels:
    """Which apps are work and which are distractions. Unlisted apps are neutral."""

    def __init__(self, directory=DATA_DIR):
        self.path = directory / "labels.json"
        if self.path.exists():
            self.labels = json.loads(self.path.read_text())
        else:
            self.labels = {name: "distraction" for name in DEFAULT_DISTRACTIONS}

    def get(self, app):
        return self.labels.get(app)

    def set(self, app, label):
        self.labels[app] = label
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.labels, indent=2))
