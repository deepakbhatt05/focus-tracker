"""One-time download of Google's face landmark model."""

import hashlib
import sys
import urllib.request

from .config import DATA_DIR

URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
       "face_landmarker/float16/1/face_landmarker.task")
SHA256 = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"


def main():
    path = DATA_DIR / "face_landmarker.task"
    with urllib.request.urlopen(URL, timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        sys.exit(f"Unexpected model checksum {digest}; nothing saved.")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(f"Model saved to {path}")


if __name__ == "__main__":
    main()
