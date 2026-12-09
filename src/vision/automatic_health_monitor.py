import time
import threading
from datetime import datetime

from image_quality_checker import ImageQualityChecker
from plant_health_scanner import PlantHealthScanner


class AutomaticHealthMonitor:
    def __init__(self, scanner=None, interval_seconds=30):
        self.scanner = scanner if scanner is not None else PlantHealthScanner()
        self.quality_checker = ImageQualityChecker()
        self.interval_seconds = interval_seconds
        self.enabled = True
        self.last_attempt = time.monotonic()
        self.lock = threading.Lock()
        self.state = {
            "enabled": True, "status": "WAITING",
            "interval_seconds": self.interval_seconds,
            "last_attempt": None, "last_success": None,
            "successful_scans": 0, "skipped_scans": 0, "failed_scans": 0,
            "last_quality": None, "last_record_id": None, "last_reason": None
        }

    def set_enabled(self, enabled):
        with self.lock:
            self.enabled = bool(enabled)
            self.state["enabled"] = self.enabled
            self.state["status"] = "WAITING" if self.enabled else "DISABLED"
            self.last_attempt = time.monotonic()

    def update(self, frame, camera_connected=True, face_count=0,
               frames=None, skip_reason=None):
        with self.lock:
            if not self.enabled:
                return None
            now = time.monotonic()
            if now - self.last_attempt < self.interval_seconds:
                return None
            self.last_attempt = now
            self.state["last_attempt"] = datetime.now().isoformat()
            self.state["last_quality"] = None
            if not camera_connected:
                return self.skip("CAMERA_DISCONNECTED")
            if skip_reason:
                return self.skip(skip_reason)
            if frame is None:
                return self.skip("NO_FRAME")
            self.state["status"] = "CHECKING_IMAGE"
            try:
                quality = self.quality_checker.check(frame, face_count=face_count)
                self.state["last_quality"] = quality
                if not quality["valid"]:
                    return self.skip(quality["reason"])
                self.state["status"] = "SCANNING"
                print("[AUTO HEALTH] Analyzing plant...", flush=True)
                if frames is None:
                    # Preserve compatibility with the original isolated test.
                    result = self.scanner.scan(frame.copy())
                else:
                    if len(frames) != 5:
                        return self.skip("NOT_ENOUGH_FRESH_FRAMES")
                    result = self.scanner.scan_multiple(frames)
                if result.get("status") != "SUCCESS" or result.get("record_id") is None:
                    self.state["status"] = "FAILED"
                    self.state["failed_scans"] += 1
                    self.state["last_reason"] = result.get("message", "SCAN_OR_SAVE_FAILED")
                    return result
                self.state["status"] = "SUCCESS"
                self.state["successful_scans"] += 1
                self.state["last_success"] = datetime.now().isoformat()
                self.state["last_record_id"] = result["record_id"]
                self.state["last_reason"] = None
                colors = result["report"]["color_analysis"]
                print("[AUTO HEALTH] Scan completed", flush=True)
                print("[AUTO HEALTH] Frames:", result["report"].get("frames_analyzed", 1), flush=True)
                print("[AUTO HEALTH] Green:", colors["green"], "%", flush=True)
                print("[AUTO HEALTH] Yellow:", colors["yellow"], "%", flush=True)
                return result
            except Exception as error:
                self.state["status"] = "FAILED"
                self.state["failed_scans"] += 1
                self.state["last_reason"] = str(error)
                return {"status": "FAILED", "message": str(error)}

    def skip(self, reason):
        self.state["status"] = "SKIPPED"
        self.state["skipped_scans"] += 1
        self.state["last_reason"] = reason
        print("[AUTO HEALTH] Skipped:", reason, flush=True)
        return {"status": "SKIPPED", "reason": reason}

    def get_status(self):
        with self.lock:
            state = self.state.copy()
            elapsed = time.monotonic() - self.last_attempt
            state["next_scan_seconds"] = (
                max(0, round(self.interval_seconds - elapsed, 1))
                if self.enabled else None
            )
            return state
