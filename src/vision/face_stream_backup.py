import cv2
import time
import threading

from flask import Flask, Response, jsonify
from face_detector import FaceDetector

app = Flask(__name__)

latest_frame = None
frame_id = 0

condition = threading.Condition()
ready = threading.Event()
stop_event = threading.Event()

DETECTION_INTERVAL = 5

vision_state = {
    "person_present": False,
    "face_count": 0,
    "face_position": "NONE",
    "faces": []
}


def camera_worker():

    global latest_frame, frame_id, vision_state

    detector = FaceDetector()

    camera = cv2.VideoCapture(
    "/dev/v4l/by-id/usb-05e3_USB2.0_UVC_PC_Camera-video-index0",
    cv2.CAP_V4L2
)
    if not camera.isOpened():
        print("ERROR: Cannot open camera")
        return

    print("Camera opened successfully")

    count = 0
    faces = []
    previous_state = None

    try:

        while not stop_event.is_set():

            success, frame = camera.read()

            if not success:
                print("ERROR: Camera read failed")
                time.sleep(0.1)
                continue

            count += 1

            height, width = frame.shape[:2]

            # Run face detection every 5 frames
            if count == 1 or count % DETECTION_INTERVAL == 0:

                faces = detector.detect(frame)

                detected_faces = []

                for x, y, w, h in faces:

                    x, y, w, h = map(int, (x, y, w, h))

                    center_x = x + w // 2

                    if center_x < width / 3:
                        position = "LEFT"

                    elif center_x > width * 2 / 3:
                        position = "RIGHT"

                    else:
                        position = "CENTER"

                    detected_faces.append({
                        "x": x,
                        "y": y,
                        "width": w,
                        "height": h,
                        "position": position
                    })

                primary_face = max(
                    detected_faces,
                    key=lambda f: f["width"] * f["height"],
                    default=None
                )

                new_state = {
                    "person_present": len(faces) > 0,
                    "face_count": len(faces),
                    "face_position": (
                        primary_face["position"]
                        if primary_face else "NONE"
                    ),
                    "faces": detected_faces
                }

                with condition:
                    vision_state = new_state

                current_state = (
                    new_state["person_present"],
                    new_state["face_count"],
                    new_state["face_position"]
                )

                if current_state != previous_state:

                    print("Vision State:", current_state)

                    previous_state = current_state

            # Draw detected faces
            frame = detector.draw(frame, faces)

            # Display person presence
            status = (
                "PERSON DETECTED"
                if len(faces) > 0
                else "NO FACE DETECTED"
            )

            color = (
                (0, 255, 0)
                if len(faces) > 0
                else (0, 165, 255)
            )

            cv2.putText(
                frame,
                status,
                (10, height - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

            success, buffer = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 80]
            )

            if not success:
                continue

            with condition:

                latest_frame = buffer.tobytes()
                frame_id += 1
                condition.notify_all()

            if count == 1:
                ready.set()
                print("First frame captured")

    finally:
        camera.release()
        print("Camera released")


def generate_frames():

    last_id = -1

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
        <title>Leafy AI Vision</title>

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

            .status {
                background: white;
                border-radius: 12px;
                padding: 15px;
                margin: 20px auto;
                max-width: 610px;
            }

        </style>
    </head>

    <body>

        <h1>Leafy AI Vision</h1>

        <p>Real-Time Face Detection</p>

        <img src="/video_feed">

        <div class="status">

            <h2>Vision Status</h2>

            <p id="presence">Person: --</p>

            <p id="count">Faces: --</p>

            <p id="position">Position: --</p>

        </div>

        <script>

            async function updateStatus() {

                try {

                    const response = await fetch(
                        "/vision_status"
                    );

                    const data = await response.json();

                    document.getElementById(
                        "presence"
                    ).textContent =
                        "Person: " +
                        (data.person_present
                        ? "Detected"
                        : "Not Detected");

                    document.getElementById(
                        "count"
                    ).textContent =
                        "Faces: " + data.face_count;

                    document.getElementById(
                        "position"
                    ).textContent =
                        "Position: " + data.face_position;

                } catch (error) {

                    console.log(error);

                }
            }

            updateStatus();

            setInterval(updateStatus, 500);

        </script>

    </body>
    </html>
    """


@app.route("/video_feed")
def video_feed():

    return Response(
        generate_frames(),
        mimetype=(
            "multipart/x-mixed-replace; boundary=frame"
        ),
        headers={"Cache-Control": "no-store"}
    )


@app.route("/vision_status")
def get_vision_status():

    with condition:
        state = vision_state.copy()

    return jsonify(state)


if __name__ == "__main__":

    worker = threading.Thread(
        target=camera_worker,
        daemon=True
    )

    worker.start()

    print("Waiting for camera...")

    try:

        if ready.wait(timeout=25):

            print("Leafy Vision is ready")

            app.run(
                host="127.0.0.1",
                port=5050,
                debug=False,
                threaded=True,
                use_reloader=False
            )

        else:
            print("ERROR: Camera startup timeout")

    finally:

        stop_event.set()

        with condition:
            condition.notify_all()

        worker.join(timeout=12)
