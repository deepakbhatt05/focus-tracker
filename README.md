Focus Tracker
=============

A simple desktop app that measures focus by detecting faces and blinks using OpenCV.

## Features
- Real-time face and eye detection
- Blink counting for focus scoring
- GUI display of focus score
- Session analytics with charts

## Requirements
- Python 3.12
- OpenCV
- NumPy
- Pillow
- Matplotlib
- Tkinter (built-in)

## Installation
1. Install Python 3.12 from https://www.python.org/downloads/
2. Clone or download the project
3. Create virtual environment: `python -m venv .venv`
4. Activate: `.venv\Scripts\activate` (Windows)
5. Install packages: `pip install -r requirements.txt`

## Usage
Run `python focus_tracker.py` to start the app.

## Notes
- Grant webcam permissions
- Close the window to save session data and view chart