import cv2
import time
import threading
import numpy as np

from flask import Flask, Response, jsonify
from face_detector import FaceDetector
from camera_manager import CameraManager
from presence_tracker import PresenceTracker


app = Flask(__name__)

latest_frame = None
frame_id = 0

condition = threading.Condition()
stop_event = threading.Event()

DETECTION_INTERVAL = 5

vision_state = {
    "camera_connected": False,
    "person_present": None,
    "face_count": 0,
    "face_position": "NONE",
    "faces": [],
    "last_event": None,
    "event_id": 0
}


def publish_frame(frame):

    global latest_frame, frame_id

    success, buffer = cv2.imencode(
        ".jpg",
        frame,
        [cv2.IMWRITE_JPEG_QUALITY, 80]
    )

    if not success:
        return

    with condition:

        latest_frame = buffer.tobytes()
        frame_id += 1

        condition.notify_all()


def show_disconnected_frame():

    frame = np.zeros(
        (480, 640, 3),
        dtype=np.uint8
    )

    cv2.putText(
        frame,
        "Camera disconnected",
        (100, 220),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        (0, 165, 255),
        2
    )

    cv2.putText(
        frame,
        "Reconnecting automatically...",
        (75, 270),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 255),
        2
    )

    publish_frame(frame)


def camera_worker():

    global vision_state

    detector = FaceDetector()
    manager = CameraManager()
    tracker = PresenceTracker()

    count = 0
    faces = []

    previous_connection = None
    previous_state = None

    try:

        while not stop_event.is_set():

            success, frame = manager.read()

            if not success:

                if not manager.connected:

                    if previous_connection is not False:

                        print("Camera offline")

                        tracker.reset()
                        faces = []
                        count = 0
                        previous_state = None

                        with condition:

                            vision_state.update({
                                "camera_connected": False,
                                "person_present": None,
                                "face_count": 0,
                                "face_position": "NONE",
                                "faces": [],
                                "last_event": "CAMERA_DISCONNECTED"
                            })

                            vision_state["event_id"] += 1

                        show_disconnected_frame()

                    previous_connection = False

                time.sleep(0.1)
                continue

            if previous_connection is not True:

                print("Camera is online")

                previous_connection = True

                faces = []
                count = 0

                tracker.reset()

                with condition:

                    vision_state.update({
                        "camera_connected": True,
                        "person_present": None,
                        "last_event": "CAMERA_CONNECTED"
                    })

                    vision_state["event_id"] += 1

            count += 1

            height, width = frame.shape[:2]

            if count == 1 or count % DETECTION_INTERVAL == 0:

                faces = detector.detect(frame)

                detected_faces = []

                for x, y, w, h in faces:

                    x, y, w, h = map(
                        int, (x, y, w, h)
                    )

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
                    key=lambda f: (
                        f["width"] * f["height"]
                    ),
                    default=None
                )

                present, event = tracker.update(
                    len(faces)
                )

                position = (
                    primary_face["position"]
                    if primary_face
                    else "NONE"
                )

                with condition:

                    vision_state.update({
                        "camera_connected": True,
                        "person_present": present,
                        "face_count": len(faces),
                        "face_position": position,
                        "faces": detected_faces
                    })

                    if event:

                        vision_state["last_event"] = event

                        vision_state["event_id"] += 1

                if event:

                    print("VISION EVENT:", event)

                current_state = (
                    present,
                    len(faces),
                    position
                )

                if current_state != previous_state:

                    print(
                        "Vision State:",
                        current_state
                    )

                    previous_state = current_state

            frame = detector.draw(frame, faces)

            with condition:

                present = vision_state["person_present"]

            status = (
                "PERSON PRESENT"
                if present
                else "NO FACE DETECTED"
            )

            color = (
                (0, 255, 0)
                if present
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

            publish_frame(frame)

    finally:

        manager.release()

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
                padding: 20px;
                margin: 20px auto;
                max-width: 600px;
                text-align: left;
            }

            h2 {
                text-align: center;
            }

        </style>

    </head>

    <body>

        <h1>Leafy AI Vision</h1>

        <p>Intelligent Plant Robot</p>

        <img src="/video_feed">

        <div class="status">

            <h2>Vision Status</h2>

            <p id="camera">Camera: --</p>

            <p id="presence">Person: --</p>

            <p id="count">Faces: --</p>

            <p id="position">Position: --</p>

            <p id="event">Last Event: --</p>

        </div>

        <script>

            async function updateStatus() {

                try {

                    const response = await fetch(
                        "/vision_status",
                        {cache: "no-store"}
                    );

                    const data = await response.json();

                    document.getElementById(
                        "camera"
                    ).textContent =
                        "Camera: " +
                        (data.camera_connected
                        ? "Connected"
                        : "Reconnecting...");

                    document.getElementById(
                        "presence"
                    ).textContent =
                        "Person: " +
                        (data.person_present === null
                        ? "Unknown"
                        : data.person_present
                        ? "Present"
                        : "Not Detected");

                    document.getElementById(
                        "count"
                    ).textContent =
                        "Faces: " + data.face_count;

                    document.getElementById(
                        "position"
                    ).textContent =
                        "Position: " + data.face_position;

                    document.getElementById(
                        "event"
                    ).textContent =
                        "Last Event: " +
                        (data.last_event || "NONE");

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

    print("Starting Leafy AI Vision...")

    try:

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
