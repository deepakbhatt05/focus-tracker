import cv2
import numpy as np
import tkinter as tk
from tkinter import Label, StringVar
from PIL import Image, ImageTk
import threading
import time
import matplotlib.pyplot as plt
from datetime import datetime
import json

# Load Haar cascades for face and eye detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')

# Eye landmarks for left and right eyes
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]

# Function to calculate Eye Aspect Ratio (EAR)
def eye_aspect_ratio(eye_landmarks):
    # Vertical distances
    A = np.linalg.norm(eye_landmarks[1] - eye_landmarks[5])
    B = np.linalg.norm(eye_landmarks[2] - eye_landmarks[4])
    # Horizontal distance
    C = np.linalg.norm(eye_landmarks[0] - eye_landmarks[3])
    ear = (A + B) / (2.0 * C)
    return ear

# Function to estimate gaze direction (horizontal)
def estimate_gaze(iris_center, left_corner, right_corner):
    eye_width = right_corner[0] - left_corner[0]
    iris_relative = (iris_center[0] - left_corner[0]) / eye_width
    if iris_relative < 0.35:
        return "left"
    elif iris_relative > 0.65:
        return "right"
    else:
        return "center"

# Function to detect eyes in face ROI
def detect_eyes(gray, face):
    x, y, w, h = face
    roi_gray = gray[y:y+h, x:x+w]
    eyes = eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    return len(eyes)

class FocusTracker:
    def __init__(self):
        self.blink_count = 0
        self.blink_threshold = 2  # Eyes not detected for 2 frames = blink
        self.counter = 0
        self.focus_score = 100
        self.last_blink_time = time.time()
        self.gaze_direction = "center"  # Simplified
        self.session_start = time.time()
        self.focus_history = []
        self.blink_history = []
        self.gaze_history = []
        self.time_history = []
        self.cap = cv2.VideoCapture(0)
        self.running = True

        # GUI setup
        self.root = tk.Tk()
        self.root.title("Focus Tracker")
        self.score_var = StringVar()
        self.score_var.set("Focus Score: 100%")
        self.label = Label(self.root, textvariable=self.score_var, font=("Arial", 24))
        self.label.pack(pady=20)

        # Start tracking in a separate thread
        self.thread = threading.Thread(target=self.track_focus)
        self.thread.start()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def track_focus(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100))

            eye_count = 0
            if len(faces) > 0:
                face = faces[0]  # Use first face
                eye_count = detect_eyes(gray, face)

            # Blink detection: if eyes not detected, increment counter
            if eye_count == 0:
                self.counter += 1
            else:
                if self.counter >= self.blink_threshold:
                    self.blink_count += 1
                    self.last_blink_time = time.time()
                self.counter = 0

            # Update focus score
            current_time = time.time()
            blink_recent = current_time - self.last_blink_time <= 10
            face_present = len(faces) > 0

            print(f"Faces: {len(faces)}, Eyes: {eye_count}, Counter: {self.counter}, Blink recent: {blink_recent}, Score: {self.focus_score}")

            if blink_recent and face_present:
                self.focus_score = min(100, self.focus_score + 0.5)
            elif not blink_recent or not face_present:
                self.focus_score = max(0, self.focus_score - 1)

            self.focus_history.append(self.focus_score)
            self.blink_history.append(self.blink_count)
            self.gaze_history.append(self.gaze_direction)
            self.time_history.append(current_time - self.session_start)

            self.score_var.set(f"Focus Score: {int(self.focus_score)}% | Blinks: {self.blink_count} | Eyes: {eye_count}")

            time.sleep(0.1)

    def on_closing(self):
        self.running = False
        self.cap.release()
        self.root.destroy()

        # Save session data
        session_data = {
            "start_time": datetime.fromtimestamp(self.session_start).isoformat(),
            "end_time": datetime.now().isoformat(),
            "duration": time.time() - self.session_start,
            "avg_focus": sum(self.focus_history) / len(self.focus_history) if self.focus_history else 0,
            "total_blinks": self.blink_count,
            "focus_history": self.focus_history,
            "blink_history": self.blink_history,
            "gaze_history": self.gaze_history,
            "time_history": self.time_history
        }

        with open("focus_session.json", "w") as f:
            json.dump(session_data, f, indent=4)

        # Show summary
        print(f"Session Summary:\nDuration: {session_data['duration']:.2f}s\nAvg Focus: {session_data['avg_focus']:.2f}%\nTotal Blinks: {session_data['total_blinks']}")

        # Plot focus over time
        if self.focus_history:
            plt.figure(figsize=(10, 5))
            plt.plot(self.time_history, self.focus_history, label="Focus Score")
            plt.xlabel("Time (s)")
            plt.ylabel("Focus Score (%)")
            plt.title("Focus Score Over Session")
            plt.legend()
            plt.show()

if __name__ == "__main__":
    FocusTracker()