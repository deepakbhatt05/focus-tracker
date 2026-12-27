"""Webcam face signals from MediaPipe, sampled on a worker thread."""

import math
import threading
import time
from dataclasses import dataclass

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

SAMPLE_INTERVAL = 0.2  # about 5 frames a second is enough, and easy on the battery
STALE_AFTER = 3.0


@dataclass
class Reading:
    time: float
    face: bool
    yaw: float = 0.0    # degrees
    pitch: float = 0.0  # degrees
    eyes_closed_score: float = 0.0


def head_angles(matrix):
    """Yaw and pitch in degrees from MediaPipe's 4x4 face transform."""
    # The third column of the rotation is the direction the face points.
    x, y, z = (float(matrix[row][2]) for row in range(3))
    yaw = math.degrees(math.atan2(x, z))
    pitch = math.degrees(math.atan2(y, math.hypot(x, z)))
    return yaw, pitch


class Analyzer:
    def __init__(self, model_path):
        self.landmarker = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model_path)),
                running_mode=vision.RunningMode.VIDEO,
                output_face_blendshapes=True,
                output_facial_transformation_matrixes=True,
            ))

    def analyze(self, frame, now):
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        result = self.landmarker.detect_for_video(image, int(time.monotonic() * 1000))
        if not result.face_landmarks:
            return Reading(now, face=False)
        yaw, pitch = head_angles(result.facial_transformation_matrixes[0])
        scores = {c.category_name: c.score for c in result.face_blendshapes[0]}
        closed = min(scores.get("eyeBlinkLeft", 0), scores.get("eyeBlinkRight", 0))
        return Reading(now, True, yaw, pitch, closed)

    def close(self):
        self.landmarker.close()


class Camera:
    """start() and stop() hold and release the webcam; latest() is thread safe."""

    def __init__(self, model_path):
        self.model_path = model_path
        self._thread = None
        self._stop = threading.Event()
        self._reading = None
        self.error = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self.error = None
        if not self.model_path.exists():
            self.error = "Face model missing: run python -m focus.setup_model"
            return
        # Open on the main thread: macOS only asks for camera permission there.
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            cap.release()
            self.error = "Camera unavailable: check camera permission"
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(cap, self._stop), daemon=True)
        self._thread.start()

    def _run(self, cap, stop):
        analyzer = None
        try:
            analyzer = Analyzer(self.model_path)
            while not stop.is_set():
                ok, frame = cap.read()
                if ok:
                    self._reading = analyzer.analyze(frame, time.time())
                stop.wait(SAMPLE_INTERVAL)
        except Exception as error:  # shown in the menu; app tracking carries on
            self.error = f"Camera failed: {error}"
        finally:
            cap.release()
            if analyzer:
                analyzer.close()

    def latest(self):
        """The newest reading, or None if the camera has nothing recent."""
        reading = self._reading
        if reading is None or time.time() - reading.time > STALE_AFTER:
            return None
        return reading

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        self._thread = None
        self._reading = None
