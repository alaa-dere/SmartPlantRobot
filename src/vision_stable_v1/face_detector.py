import cv2
from pathlib import Path


class FaceDetector:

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
                "Cannot load face detection model"
            )

        print("Face Detector initialized")


    def detect(self, frame):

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

        return faces


    def draw(self, frame, faces):

        height, width = frame.shape[:2]

        for x, y, w, h in faces:

            center_x = x + w // 2

            if center_x < width / 3:
                position = "LEFT"

            elif center_x > width * 2 / 3:
                position = "RIGHT"

            else:
                position = "CENTER"

            cv2.rectangle(
                frame,
                (x, y),
                (x + w, y + h),
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Face - {position}",
                (x, max(20, y - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )

        cv2.putText(
            frame,
            f"Faces detected: {len(faces)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        return frame
