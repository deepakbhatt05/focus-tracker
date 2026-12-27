Focus Tracker
=============

A small desktop app that estimates focus from your webcam using OpenCV face and eye detection.

## Features
- Live camera preview with detected face and eyes
- Focus score, status (focused / eyes closed / away) and blink rate
- One JSON file per session in `sessions/`, plus a chart when you close the app

## How the score works
You count as attentive while your face is in view and your eyes are not hidden
for more than half a second. The score (0-100) is a moving average of that, so it
falls when you look away or close your eyes and recovers when you return.

It is a rough signal: it cannot tell what you are looking at, and Haar cascades
can miss eyes because of glasses glare, low light or a tilted head.

## Installation
Requires Python 3.9+ with Tkinter. On macOS with Homebrew Python, install Tk
support first: `brew install python-tk@3.12`.

```
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage
```
python focus_tracker.py
```
Grant camera permission when asked. Close the window to save the session and see the chart.
Nothing leaves your computer, and no video is saved.

## Tests
```
python -m unittest
```
