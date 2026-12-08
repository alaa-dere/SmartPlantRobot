import cv2
import time

camera = cv2.VideoCapture(0, cv2.CAP_V4L2)

if not camera.isOpened():
    print("ERROR: Cannot open camera")
    exit(1)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
camera.set(cv2.CAP_PROP_FPS, 25)

time.sleep(2)

for _ in range(10):
    ret, frame = camera.read()

if ret:
    if cv2.imwrite("leafy_camera_test.jpg", frame):
        print("SUCCESS: Image captured")
        print("Resolution:", frame.shape[1], "x", frame.shape[0])
        print("Saved as: leafy_camera_test.jpg")
    else:
        print("ERROR: Could not save image")
else:
    print("ERROR: Cannot capture image")

camera.release()
