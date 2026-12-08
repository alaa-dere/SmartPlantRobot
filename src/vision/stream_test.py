import cv2
import time

camera = cv2.VideoCapture(0, cv2.CAP_V4L2)

if not camera.isOpened():
    print("ERROR: Cannot open camera")
    exit(1)

print("Camera opened successfully")

start = time.time()
successful = 0
failed = 0

try:
    for i in range(100):
        ret, frame = camera.read()

        if ret:
            successful += 1
            print(f"Frame {i + 1}: OK {frame.shape}")
        else:
            failed += 1
            print(f"Frame {i + 1}: FAILED")

finally:
    camera.release()

elapsed = time.time() - start

print("\n===== RESULTS =====")
print("Successful frames:", successful)
print("Failed frames:", failed)
print("Elapsed time:", round(elapsed, 2))
print("FPS:", round(successful / elapsed, 2))
