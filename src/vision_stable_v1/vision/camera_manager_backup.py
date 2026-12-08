import cv2
import time
import os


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
        self.reconnect_delay = 2
        self.next_attempt = 0

    def connect(self):

        if self.camera is not None:
            self.release()

        if not os.path.exists(self.camera_path):
            self.connected = False
            return False

        self.camera = cv2.VideoCapture(
            self.camera_path,
            cv2.CAP_V4L2
        )

        if self.camera.isOpened():

            self.connected = True
            self.failed_frames = 0

            print("Camera connected successfully")

            return True

        self.release()

        return False

    def read(self):

        if not self.connected:

            now = time.monotonic()

            if now >= self.next_attempt:

                self.next_attempt = (
                    now + self.reconnect_delay
                )

                print("Attempting camera connection...")

                self.connect()

            if not self.connected:
                return False, None

        if not os.path.exists(self.camera_path):
            print("Camera disconnected")
            self.release()
            return False, None

        success, frame = self.camera.read()

        if success:

            self.failed_frames = 0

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
