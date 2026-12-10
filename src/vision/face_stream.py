import cv2

cv2.setNumThreads(2)
import time
import threading
import numpy as np
from plant_health_scanner import PlantHealthScanner
from automatic_health_monitor import AutomaticHealthMonitor
from image_quality_checker import ImageQualityChecker
from flask import Flask, Response, jsonify
from face_detector import FaceDetector
from camera_manager import CameraManager
from presence_tracker import PresenceTracker


app = Flask(__name__)
health_scanner = PlantHealthScanner()
AUTO_SCAN_INTERVAL = 30  # Testing only; use 1800 in normal operation.
SCAN_FRAME_COUNT = 5
SCAN_FRAME_SPACING = 0.5
scan_session_lock = threading.Lock()
raw_epoch = 0
auto_monitor = AutomaticHealthMonitor(
    scanner=health_scanner, interval_seconds=AUTO_SCAN_INTERVAL
)
# Enable only after the operator points the camera at Pothos.
auto_monitor.set_enabled(False)

latest_frame = None
latest_raw_frame = None
latest_raw_time = 0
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
    global latest_raw_frame, latest_raw_time, raw_epoch

    detector = FaceDetector()
    manager = CameraManager()
    tracker = PresenceTracker()

    count = 0
    faces = []

    previous_rotation = None
    previous_connection = None
    previous_state = None

    try:

        while not stop_event.is_set():

            success, frame = manager.read()

            rotation_changed = False

            if success:
                current_rotation = manager.orientation.rotation

                rotation_changed = (
                    previous_rotation is not None
                    and current_rotation != previous_rotation
                )

                previous_rotation = current_rotation

                if rotation_changed:
                    faces = []
                    count = 0
                    tracker.reset()
                    previous_state = None

                    print(
                        "[VISION] Orientation changed:",
                        current_rotation,
                        flush=True
                    )

            with condition:
                if success:
                    if rotation_changed:
                        raw_epoch += 1
                        vision_state.update({
                            "person_present": None,
                            "face_count": 0,
                            "face_position": "NONE",
                            "faces": []
                        })
                    latest_raw_frame = frame.copy()
                    latest_raw_time = time.monotonic()
                else:
                    latest_raw_frame = None
                    latest_raw_time = 0
                    raw_epoch += 1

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

        with condition:
            latest_raw_frame = None
            latest_raw_time = 0
            vision_state["camera_connected"] = False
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

    <h2>Pothos Health Scanner</h2>

    <button
        id="scanButton"
        onclick="scanPlant()"
        style="
            background: #315c36;
            color: white;
            padding: 14px 25px;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            cursor: pointer;
            width: 100%;
        "
    >
        Scan Plant Health
    </button>

    <p id="scanStatus">Ready to scan</p>

    <p id="greenResult">Green: --</p>
    <p id="yellowResult">Yellow: --</p>
    <p id="brownResult">Brown: --</p>
    <p id="darkResult">Dark: --</p>
    <p id="spotResult">Possible spots: --</p>
    <p id="assessmentResult">Assessment: --</p>
    <p id="recommendationResult"></p>
    <p id="historyResult"></p>

</div>

        <div class="status">

            <h2>Vision Status</h2>

            <p id="camera">Camera: --</p>

            <p id="presence">Person: --</p>

            <p id="count">Faces: --</p>

            <p id="position">Position: --</p>

            <p id="event">Last Event: --</p>

        </div>

        <div class="status">
            <h2>Automatic Pothos Monitoring</h2>
            <p>Point the camera at Pothos before enabling. Pause when pointing elsewhere.</p>
            <button id="autoToggle" onclick="toggleAutomatic()">Enable automatic monitoring</button>
            <p id="autoStatus">Status: --</p>
            <p id="autoInterval">Interval: --</p>
            <p id="autoNext">Next scan: --</p>
            <p id="autoCounts">Scans: --</p>
            <p id="autoReason"></p>
            <p id="autoQuality"></p>
            <p id="autoLast">Last automatic scan: --</p>
            <p id="autoColors">Latest saved report: --</p>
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

            async function scanPlant() {

    const button =
        document.getElementById("scanButton");

    const status =
        document.getElementById("scanStatus");

    button.disabled = true;

    status.textContent = "Analyzing plant...";

    try {

        const response = await fetch(
            "/scan_plant",
            {method: "POST"}
        );

        const data = await response.json();

        if (data.status !== "SUCCESS") {

            status.textContent =
                data.message || "Scan failed";

            return;
        }

        const report = data.report;
        const colors = report.color_analysis;

        document.getElementById(
            "greenResult"
        ).textContent =
            "Green: " + colors.green + "%";

        document.getElementById(
            "yellowResult"
        ).textContent =
            "Yellow: " + colors.yellow + "%";

        document.getElementById(
            "brownResult"
        ).textContent =
            "Brown: " + colors.brown + "%";

        document.getElementById(
            "darkResult"
        ).textContent =
            "Dark: " + colors.dark + "%";

        document.getElementById(
            "spotResult"
        ).textContent =
            "Possible spots: " +
            report.spot_analysis.possible_spots;

        document.getElementById(
            "assessmentResult"
        ).textContent =
            "Assessment: " +
            report.assessment.replaceAll("_", " ");

        document.getElementById(
            "recommendationResult"
        ).textContent =
            report.recommendations.join(" ");

        document.getElementById(
            "historyResult"
        ).textContent =
            data.record_id !== null
            ? "Report saved. ID: " + data.record_id
            : "Report not newly saved";

        status.textContent =
            "Scan completed successfully (" + report.frames_analyzed + " frames)";

    } catch (error) {

        status.textContent =
            "ERROR: " + error.message;

    } finally {

        button.disabled = false;

    }
}


            let autoEnabled = false;
            let autoBusy = false;
            let autoPolling = false;
            let lastAutoId = null;

            async function updateAutomatic() {
                if (autoPolling) return;
                autoPolling = true;
                try {
                    const response = await fetch('/auto_health/status', {cache:'no-store'});
                    if (!response.ok) throw new Error('Status unavailable');
                    const a = await response.json();
                    autoEnabled = a.enabled;
                    document.getElementById('autoToggle').textContent = autoEnabled
                        ? 'Pause automatic monitoring' : 'Enable automatic monitoring';
                    document.getElementById('autoStatus').textContent = 'Status: ' + a.status;
                    document.getElementById('autoInterval').textContent = 'Interval: ' + a.interval_seconds + ' sec';
                    document.getElementById('autoNext').textContent = 'Next scan: ' + (a.next_scan_seconds === null ? '--' : a.next_scan_seconds + ' sec');
                    document.getElementById('autoCounts').textContent = 'Successful: ' + a.successful_scans + ' | Skipped: ' + a.skipped_scans + ' | Failed: ' + a.failed_scans;
                    document.getElementById('autoReason').textContent = a.last_reason || '';
                    const q = a.last_quality;
                    document.getElementById('autoQuality').textContent = q && q.brightness !== undefined
                        ? 'Brightness: ' + q.brightness + ' | Sharpness: ' + q.sharpness + ' | Candidate coverage: ' + q.plant_coverage + '%' : '';
                    document.getElementById('autoLast').textContent = 'Last automatic scan: ' + (a.last_success || '--');
                    if (a.last_record_id !== null && a.last_record_id !== lastAutoId) {
                        const r = await fetch('/health_report', {cache:'no-store'});
                        if (!r.ok) throw new Error('Report unavailable');
                        const report = await r.json();
                        if (report.status === 'SUCCESS') {
                            const c = report.color_analysis;
                            document.getElementById('autoColors').textContent = 'Latest saved report (' + report.timestamp + '): Green ' + c.green + '% | Yellow ' + c.yellow + '% | Brown ' + c.brown + '% | Possible spots ' + report.spot_analysis.possible_spots + ' | Frames ' + (report.frames_analyzed || 1);
                            lastAutoId = a.last_record_id;
                        }
                    }
                } catch (error) {
                    document.getElementById('autoStatus').textContent = 'ERROR: ' + error.message;
                } finally {
                    autoPolling = false;
                }
            }

            async function toggleAutomatic() {
                if (autoBusy) return;
                if (!autoEnabled && !window.confirm('Is the camera pointed at Pothos?')) return;
                autoBusy = true;
                const button = document.getElementById('autoToggle');
                button.disabled = true;
                try {
                    const r = await fetch('/auto_health/' + (autoEnabled ? 'disable' : 'enable'), {method:'POST'});
                    if (!r.ok) throw new Error('Could not change monitoring state');
                    const a = await r.json();
                    autoEnabled = a.enabled;
                    await updateAutomatic();
                } catch (error) {
                    document.getElementById('autoStatus').textContent = 'ERROR: ' + error.message;
                } finally {
                    autoBusy = false;
                    button.disabled = false;
                }
            }
            updateAutomatic();
            setInterval(updateAutomatic, 1000);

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


import sys
from pathlib import Path as SystemPath

sys.path.insert(
    0,
    str(SystemPath(__file__).resolve().parents[2])
)

from src.system.task_guard import (
    ai_task_guard,
    TaskBlockedError
)

from src.system.resource_manager import resource_manager


def collect_scan_frames(detector, automatic=False):
    """Collect five distinct fresh snapshots, with no second camera open."""
    checker = ImageQualityChecker()
    frames = []
    last_stamp = None
    epoch = None
    deadline = time.monotonic() + 8
    while len(frames) < SCAN_FRAME_COUNT:
        if stop_event.is_set():
            return None, "SERVER_STOPPING"
        if automatic and not auto_monitor.get_status()["enabled"]:
            return None, "MONITOR_DISABLED"
        with condition:
            connected = vision_state["camera_connected"]
            stamp = latest_raw_time
            current_epoch = raw_epoch
            if not connected:
                return None, "CAMERA_DISCONNECTED"
            if epoch is not None and current_epoch != epoch:
                return None, "CAMERA_INTERRUPTED"
            fresh = (latest_raw_frame is not None and
                     time.monotonic() - stamp <= 2)
            spaced = last_stamp is None or stamp - last_stamp >= SCAN_FRAME_SPACING
            frame = latest_raw_frame.copy() if fresh and spaced else None
        if frame is not None:
            if epoch is None:
                epoch = current_epoch
            faces = len(detector.detect(frame))
            quality = checker.check(frame, face_count=faces)
            if not quality["valid"]:
                return None, quality["reason"]
            frames.append(frame)
            last_stamp = stamp
        if time.monotonic() >= deadline:
            return None, "NOT_ENOUGH_FRESH_FRAMES"
        if len(frames) < SCAN_FRAME_COUNT:
            stop_event.wait(0.05)
    with condition:
        if not vision_state["camera_connected"] or raw_epoch != epoch:
            return None, "CAMERA_INTERRUPTED"
    return frames, None


@app.route("/scan_plant", methods=["POST"])
def scan_plant():
    if not scan_session_lock.acquire(blocking=False):
        return jsonify({"status": "FAILED", "message": "Another scan is running"}), 409
    try:
        with ai_task_guard.protect("VISION_MANUAL"):

            frames, reason = collect_scan_frames(FaceDetector())

            if reason:
                code = 503 if reason in ("CAMERA_DISCONNECTED", "CAMERA_INTERRUPTED", "NOT_ENOUGH_FRESH_FRAMES", "SERVER_STOPPING") else 422
                return jsonify({"status": "FAILED", "message": reason}), code

            protection = resource_manager.get_status()

            if not protection["heavy_tasks_allowed"]:
                raise TaskBlockedError(protection["status"])

            result = health_scanner.scan_multiple(frames)
            return jsonify(result)

    except TaskBlockedError as error:

        return jsonify({
            "status": "FAILED",
            "message": str(error),
            "protection_active": True
        }), 503
    except Exception as error:
        app.logger.exception("Manual scan failed")
        return jsonify({"status": "FAILED", "message": str(error)}), 500
    finally:
        scan_session_lock.release()


@app.route("/health_report")
def get_health_report():

    report = health_scanner.get_latest()

    if report is None:
        return jsonify({
            "status": "NO_REPORT"
        })

    return jsonify(report)


@app.route("/health_history")
def get_health_history():

    records = health_scanner.get_history()

    return jsonify({
        "status": "SUCCESS",
        "count": len(records),
        "records": records
    })




def automatic_worker():
    detector = FaceDetector()
    while not stop_event.is_set():
        try:
            status = auto_monitor.get_status()
            if status["enabled"] and status["next_scan_seconds"] <= 0:
                if scan_session_lock.acquire(blocking=False):
                    try:
                        with ai_task_guard.protect("VISION_AUTO"):

                            frames, reason = collect_scan_frames(
                                detector,
                                automatic=True
                            )

                            protection = resource_manager.get_status()

                            if not protection["heavy_tasks_allowed"]:
                                raise TaskBlockedError(
                                    protection["status"]
                                )

                            if not stop_event.is_set() and reason != "MONITOR_DISABLED":
                                auto_monitor.update(
                                    frames[0] if frames else None,
                                    camera_connected=reason != "CAMERA_DISCONNECTED",
                                    frames=frames,
                                    skip_reason=reason
                                )

                    except TaskBlockedError as error:

                        print(
                            "[AUTO HEALTH] Deferred:",
                            error,
                            flush=True
                        )

                        stop_event.wait(5)
                    finally:
                        scan_session_lock.release()
        except Exception as error:
            print("[AUTO HEALTH] Worker error:", error, flush=True)
            if stop_event.wait(2):
                break
        stop_event.wait(0.25)


@app.route("/system/status")
def system_hardware_status():

    return jsonify(
        resource_manager.get_status()
    )


@app.route("/auto_health/status")
def automatic_status():
    return jsonify(auto_monitor.get_status())


@app.route("/auto_health/enable", methods=["POST"])
def automatic_enable():
    auto_monitor.set_enabled(True)
    return jsonify(auto_monitor.get_status())


@app.route("/auto_health/disable", methods=["POST"])
def automatic_disable():
    auto_monitor.set_enabled(False)
    return jsonify(auto_monitor.get_status())


if __name__ == "__main__":
    worker = threading.Thread(
        target=camera_worker,
        daemon=True
    )

    worker.start()
    monitor_worker = threading.Thread(target=automatic_worker, daemon=True)
    monitor_worker.start()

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
        monitor_worker.join(timeout=12)
