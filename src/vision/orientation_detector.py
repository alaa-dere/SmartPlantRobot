import cv2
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
            raise RuntimeError("Cannot load orientation model")

        self.reset()

    def reset(self):

        self.rotation = None
        self.normal_votes = 0
        self.rotated_votes = 0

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

    def correct(self, frame):

        if self.rotation is None:

            rotated = cv2.rotate(
                frame,
                cv2.ROTATE_180
            )

            normal_count = self.count_faces(frame)
            rotated_count = self.count_faces(rotated)

            if normal_count > rotated_count:
                self.normal_votes += 1

            elif rotated_count > normal_count:
                self.rotated_votes += 1

            if self.normal_votes >= 3:

                self.rotation = 0

                print("Orientation: NORMAL")

            elif self.rotated_votes >= 3:

                self.rotation = 180

                print("Orientation: CORRECTED 180")

            elif rotated_count > normal_count:

                return rotated

        if self.rotation == 180:

            return cv2.rotate(
                frame,
                cv2.ROTATE_180
            )

        return frame
