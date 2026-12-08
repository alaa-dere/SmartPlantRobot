import cv2
import time
import threading
from flask import Flask, Response

app = Flask(__name__)

latest_frame = None
frame_id = 0

condition = threading.Condition()
ready = threading.Event()
stop_event = threading.Event()


def camera_worker():
    global latest_frame, frame_id

    camera = cv2.VideoCapture(0, cv2.CAP_V4L2)

    if not camera.isOpened():
        print("ERROR: Cannot open camera")
        return

    print("Camera opened successfully", flush=True)

    count = 0

    try:
        while not stop_event.is_set():

            success, frame = camera.read()

            if not success:
                print("ERROR: Camera read failed", flush=True)
                time.sleep(0.1)
                continue

            success, buffer = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 80]
            )

            if not success:
                print("ERROR: JPEG encoding failed")
                continue

            with condition:
                latest_frame = buffer.tobytes()
                frame_id += 1
                condition.notify_all()

            count += 1

            if count == 1:
                print("First frame captured", flush=True)
                ready.set()

            if count % 100 == 0:
                print(f"Captured {count} frames", flush=True)

    finally:
        camera.release()
        print("Camera released")


def generate_frames():
    last_id = -1

    print("Browser connected", flush=True)

    while not stop_event.is_set():

        with condition:
            available = condition.wait_for(
                lambda: (
                    latest_frame is not None
                    and frame_id != last_id
                ) or stop_event.is_set(),
                timeout=2
            )

            if stop_event.is_set():
                return

            if not available:
                continue

            frame = latest_frame
            last_id = frame_id

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n"
            + f"Content-Length: {len(frame)}\r\n\r\n".encode()
            + frame
            + b"\r\n"
        )


@app.route("/")
def index():
    return """
    <html>
    <head>
        <title>Leafy Camera</title>
        <style>
            body {
                background: #eef4eb;
                text-align: center;
                font-family: Arial;
                color: #315c36;
            }

            img {
                width: 640px;
                max-width: 95%;
                border-radius: 15px;
                border: 3px solid #568b58;
            }
        </style>
    </head>
    <body>
        <h1>Leafy Live Camera</h1>
        <p>Smart Plant Robot - Vision System</p>
        <img src="/video_feed">
    </body>
    </html>
    """


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store"}
    )


if __name__ == "__main__":

    worker = threading.Thread(
        target=camera_worker,
        daemon=True
    )

    worker.start()

    print("Waiting for first camera frame...")

    try:
        if not ready.wait(timeout=25):
            print("ERROR: Camera startup timeout")
        else:
            print("Camera is ready. Starting Flask...")

            app.run(
                host="127.0.0.1",
                port=5050,
                debug=False,
                threaded=True,
                use_reloader=False
            )

    finally:
        stop_event.set()

        with condition:
            condition.notify_all()

        worker.join(timeout=12)
