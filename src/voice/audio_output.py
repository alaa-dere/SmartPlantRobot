import subprocess
import threading
import json

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class AudioOutputManager:

    def __init__(self):

        self.config_path = (
            ROOT / "data/config/audio_config.json"
        )

        self.lock = threading.Lock()

    def get_config(self):

        return json.loads(
            self.config_path.read_text()
        )

    def get_devices(self):

        result = subprocess.run(
            ["aplay", "-l"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        )

        return result.stdout

    def select_device(self):

        config = self.get_config()
        mode = config["output_mode"].upper()

        devices = self.get_devices()

        usb_available = "F71" in devices
        aux_available = "Headphones" in devices

        if mode == "USB":

            if not usb_available:
                raise RuntimeError("USB headset unavailable")

            return config["usb_device"]

        if mode == "AUX":

            if not aux_available:
                raise RuntimeError("AUX output unavailable")

            return config["aux_device"]

        if mode != "AUTO":
            raise ValueError("Invalid audio output mode")

        if usb_available:
            return config["usb_device"]

        if aux_available:
            return config["aux_device"]

        raise RuntimeError("No supported audio output")

    def play(self, filename):

        with self.lock:

            device = self.select_device()

            print("[AUDIO OUTPUT]", device)

            subprocess.run(
                [
                    "aplay",
                    "-q",
                    "-D", device,
                    str(filename)
                ],
                check=True,
                timeout=120
            )

            return device
