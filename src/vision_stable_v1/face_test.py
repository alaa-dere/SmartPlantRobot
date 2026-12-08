import cv2
from face_detector import FaceDetector

detector = FaceDetector()

camera = cv2.VideoCapture(0, cv2.CAP_V4L2)

if not camera.isOpened():
    raise RuntimeError("Cannot open camera")

try:
    frame = None

    for _ in range(20):
        success, current_frame = camera.read()

        if success:
            frame = current_frame

    if frame is not None:

        faces = detector.detect(frame)

        print("Faces detected:", len(faces))

        frame = detector.draw(frame, faces)

        if cv2.imwrite("leafy_face_test.jpg", frame):
            print("Saved: leafy_face_test.jpg")
        else:
            print("ERROR: Cannot save image")

    else:
        print("ERROR: Cannot capture frame")

finally:
    camera.release()
