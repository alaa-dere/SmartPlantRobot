import cv2
import time
import os
from orientation_detector import OrientationDetector


class CameraManager:

    def __init__(self):

        self.camera_path = (
            "/dev/v4l/by-id/"
            "usb-05e3_USB2.0_UVC_PC_Camera-video-index0"
        )

        self.camera = None
        self.connected = False

        self.failed_frames = 0
        self.max_failures = 3

        self.reconnect_delay = 3
        self.next_attempt = 0

        self.warmup_frames = 25
        self.initialization_delay = 3

        self.orientation = OrientationDetector()

    def connect(self):

        reconnecting = getattr(
            self, "_connected_before", False
        )

        if reconnecting:

            print(
                "[CAMERA] Full reconnection initialization",
                flush=True
            )

            if not self._connect_once():
                return False

            self.release()
            time.sleep(2)

        success = self._connect_once()

        if success:
            self._connected_before = True

        return success

    def _connect_once(self):

        self.release()

        if not os.path.exists(self.camera_path):
            return False

        print("Waiting for camera stabilization...")

        time.sleep(self.initialization_delay)

        if not os.path.exists(self.camera_path):
            return False

        self.camera = cv2.VideoCapture(
            self.camera_path,
            cv2.CAP_V4L2
        )

        if not self.camera.isOpened():

            print("ERROR: Cannot open camera")

            self.release()

            return False

        print("Initializing camera frames...")

        for i in range(self.warmup_frames):

            if not os.path.exists(self.camera_path):
                self.release()
                return False

            success, frame = self.camera.read()

            if not success:

                print("Camera initialization failed")

                self.release()

                return False

        self.orientation.reset()
        self.connected = True
        self.failed_frames = 0
        

        print("Camera connected successfully")
        print("Camera initialization complete")

        return True

    def read(self):

        if not self.connected:

            now = time.monotonic()

            if now >= self.next_attempt:

                print("Attempting camera connection...")

                if not self.connect():

                    self.next_attempt = (
                        time.monotonic()
                        + self.reconnect_delay
                    )

                    return False, None

            else:
                return False, None

        if not os.path.exists(self.camera_path):

            print("Camera disconnected")

            self.release()

            self.next_attempt = (
                time.monotonic()
                + self.reconnect_delay
            )

            return False, None

        success, frame = self.camera.read()

        if success:

            self.failed_frames = 0

            frame = self.orientation.correct(frame)

            return True, frame

        self.failed_frames += 1

        if self.failed_frames >= self.max_failures:

            print("Camera connection lost")

            self.release()

            self.next_attempt = (
                time.monotonic()
                + self.reconnect_delay
            )

        return False, None

    def release(self):

        if self.camera is not None:

            self.camera.release()

            self.camera = None

        self.connected = False
