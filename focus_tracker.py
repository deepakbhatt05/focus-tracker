"""Webcam focus tracker: run this file to start a session."""

import json
import sys
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path

import cv2
from PIL import Image, ImageTk

from tracker import FocusState

SESSIONS_DIR = Path(__file__).resolve().parent / "sessions"
FRAME_DELAY_MS = 15
PREVIEW_WIDTH = 480


def load_cascade(name):
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + name)
    if cascade.empty():
        raise RuntimeError(f"Could not load {name}")
    return cascade


class Detector:
    def __init__(self):
        self.faces = load_cascade("haarcascade_frontalface_default.xml")
        self.eyes = load_cascade("haarcascade_eye.xml")

    def detect(self, frame):
        """Return (face box or None, list of eye boxes) in frame coordinates."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.faces.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5,
                                            minSize=(100, 100))
        if len(faces) == 0:
            return None, []

        # The largest face is the person at the desk.
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        # Search only the upper face, so nostrils and mouth aren't taken for eyes.
        upper = gray[y:y + int(h * 0.6), x:x + w]
        eyes = self.eyes.detectMultiScale(upper, scaleFactor=1.1, minNeighbors=5,
                                          minSize=(w // 10, w // 10))
        return (x, y, w, h), [(x + ex, y + ey, ew, eh) for ex, ey, ew, eh in eyes]


class FocusApp:
    def __init__(self, cap):
        self.cap = cap
        self.detector = Detector()
        self.started_at = datetime.now()
        self.state = FocusState(time.monotonic())
        self.samples = []  # one per second

        self.root = tk.Tk()
        self.root.title("Focus Tracker")
        self.preview = tk.Label(self.root)
        self.preview.pack(padx=10, pady=10)
        self.score_var = tk.StringVar(value="Starting camera...")
        tk.Label(self.root, textvariable=self.score_var, font=("Arial", 24)).pack()
        self.detail_var = tk.StringVar()
        tk.Label(self.root, textvariable=self.detail_var, font=("Arial", 14)).pack(pady=(0, 10))
        self.root.protocol("WM_DELETE_WINDOW", self.root.quit)

    def run(self):
        self.tick()
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            pass
        finally:
            self.cap.release()
            self.root.destroy()

    def tick(self):
        # Runs on the Tk thread: Tk widgets must not be touched from other threads.
        ok, frame = self.cap.read()
        if not ok:
            self.detail_var.set("No frame from camera, retrying...")
            # Don't score the outage as time spent either way.
            self.state.last_update = time.monotonic()
            self.root.after(500, self.tick)
            return

        face, eyes = self.detector.detect(frame)
        now = time.monotonic()
        self.state.update(now, face is not None, len(eyes) > 0)
        self.record(now)
        self.show(frame, face, eyes)
        self.root.after(FRAME_DELAY_MS, self.tick)

    def record(self, now):
        elapsed = now - self.state.start
        if self.samples and elapsed - self.samples[-1]["time"] < 1:
            return
        self.samples.append({
            "time": round(elapsed, 2),
            "focus": round(self.state.score, 1),
            "blinks": self.state.blinks,
            "status": self.state.status,
        })

    def show(self, frame, face, eyes):
        for x, y, w, h in ([face] if face else []) + eyes:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        image = Image.fromarray(cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB))
        image.thumbnail((PREVIEW_WIDTH, PREVIEW_WIDTH))
        photo = ImageTk.PhotoImage(image)
        self.preview.configure(image=photo)
        self.preview.image = photo  # keep a reference or Tk drops the image

        self.score_var.set(f"Focus Score: {self.state.score:.0f}%")
        self.detail_var.set(f"{self.state.status.capitalize()} | Blinks: {self.state.blinks} "
                            f"({self.state.blinks_per_minute:.0f}/min)")

    def session_data(self):
        ended_at = datetime.now()
        return {
            "start_time": self.started_at.isoformat(),
            "end_time": ended_at.isoformat(),
            "duration": (ended_at - self.started_at).total_seconds(),
            "avg_focus": self.state.average_score,
            "total_blinks": self.state.blinks,
            "blinks_per_minute": self.state.blinks_per_minute,
            "samples": self.samples,
        }


def save_session(data, directory=SESSIONS_DIR):
    directory.mkdir(exist_ok=True)
    stamp = data["start_time"][:19].replace(":", "-")
    path = directory / f"session_{stamp}.json"
    path.write_text(json.dumps(data, indent=2))
    return path


def plot_session(samples):
    import matplotlib
    matplotlib.use("TkAgg")  # same toolkit as the app window
    import matplotlib.pyplot as plt

    plt.figure(figsize=(10, 5))
    plt.plot([s["time"] for s in samples], [s["focus"] for s in samples])
    plt.ylim(0, 105)
    plt.xlabel("Time (s)")
    plt.ylabel("Focus Score (%)")
    plt.title("Focus Score Over Session")
    plt.show()


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        sys.exit("Could not open the camera. Check that it is connected and that "
                 "your terminal has camera permission.")

    app = FocusApp(cap)
    app.run()

    if not app.samples:
        print("No frames captured; nothing to save.")
        return
    data = app.session_data()
    path = save_session(data)
    print(f"Session saved to {path}\n"
          f"Duration: {data['duration']:.0f}s\n"
          f"Avg focus: {data['avg_focus']:.0f}%\n"
          f"Total blinks: {data['total_blinks']}")
    plot_session(data["samples"])


if __name__ == "__main__":
    main()
