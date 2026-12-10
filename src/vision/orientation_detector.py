import cv2
import json
import time
from collections import deque

from pathlib import Path


class OrientationDetector:

    def __init__(self):

        model_path = (
            Path(__file__).parent
            / "models"
            / "haarcascade_frontalface_default.xml"
        )

        self.detector = cv2.CascadeClassifier(
            str(model_path)
        )

        if self.detector.empty():
            raise RuntimeError(
                "Cannot load orientation model"
            )

        self.config_path = (
            Path(__file__).resolve().parents[2]
            / "data/config/camera_orientation.json"
        )

        self.config_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.rotation = 0
        self.mode = "AUTO"
        self.verified = False

        self.load_orientation()

        self.reset()

    def load_orientation(self):

        if not self.config_path.exists():
            return

        try:

            config = json.loads(
                self.config_path.read_text()
            )

            rotation = config.get("rotation", 0)
            mode = config.get("mode", "AUTO")

            if rotation in (0, 180):
                self.rotation = rotation

            if mode in ("AUTO", "MANUAL"):
                self.mode = mode

            self.verified = (
                config.get("verified") is True
            )

        except Exception as error:

            print("[ORIENTATION CONFIG ERROR]", error)

    def save_orientation(self):

        config = {
            "mode": self.mode,
            "rotation": self.rotation,
            "verified": self.verified
        }

        try:

            temp = self.config_path.with_suffix(".tmp")

            temp.write_text(
                json.dumps(config, indent=4)
            )

            temp.replace(self.config_path)

        except Exception as error:

            print("[ORIENTATION SAVE ERROR]", error)

    def reset(self):

        self.load_orientation()

        self.normal_votes = 0
        self.rotated_votes = 0
        self.votes = deque(maxlen=12)

        self.check_count = 0

        self.next_check = 0
        self.calibrating = True

        print(
            "[ORIENTATION] Starting calibration",
            "| Saved rotation:", self.rotation,
            "| Mode:", self.mode,
            "| Verified:", self.verified,
            flush=True
        )

    def count_faces(self, frame):

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        gray = cv2.equalizeHist(gray)

        faces = self.detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40)
        )

        return len(faces)

    def verify_orientation(self, frame):

        rotated = cv2.rotate(
            frame,
            cv2.ROTATE_180
        )

        normal_count = self.count_faces(frame)
        rotated_count = self.count_faces(rotated)

        self.check_count += 1

        if normal_count > rotated_count:
            self.votes.append(0)

        elif rotated_count > normal_count:
            self.votes.append(180)

        else:
            self.votes.append(None)

        self.normal_votes = self.votes.count(0)
        self.rotated_votes = self.votes.count(180)

        required_votes = 3 if self.calibrating else 5

        detected = None

        if (
            self.normal_votes >= required_votes
            and self.normal_votes - self.rotated_votes >= 3
        ):
            detected = 0

        elif (
            self.rotated_votes >= required_votes
            and self.rotated_votes - self.normal_votes >= 3
        ):
            detected = 180

        print(
            "[ORIENTATION VOTES]",
            "Normal:", self.normal_votes,
            "| Rotated:", self.rotated_votes,
            "| Current:", self.rotation,
            flush=True
        )

        if detected is not None:

            changed = detected != self.rotation
            first_confirmation = not self.verified

            self.rotation = detected
            self.verified = True

            if changed or first_confirmation:

                self.save_orientation()

            print(
                "[ORIENTATION] CONFIRMED:",
                self.rotation,
                "degrees",
                flush=True
            )

            self.normal_votes = 0
            self.rotated_votes = 0
            self.votes.clear()

            self.calibrating = False

        elif (
            self.calibrating
            and self.check_count >= 15
        ):

            self.calibrating = False

            self.normal_votes = 0
            self.rotated_votes = 0
            self.votes.clear()

            print(
                "[ORIENTATION] No clear evidence.",
                "Keeping rotation:",
                self.rotation,
                flush=True
            )

    def correct(self, frame):

        if frame is None:
            return frame

        now = time.monotonic()

        if (
            self.mode == "AUTO"
            and now >= self.next_check
        ):

            self.verify_orientation(frame)

            interval = (
                0.3 if self.calibrating else 2.0
            )

            self.next_check = now + interval

        if self.rotation == 180:

            return cv2.rotate(
                frame,
                cv2.ROTATE_180
            )

        return frame
