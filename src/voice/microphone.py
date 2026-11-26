import subprocess
from pathlib import Path


class Microphone:

    def __init__(
        self,
        device="hw:3,0",
        record_seconds=5
    ):
        self.device = device
        self.record_seconds = record_seconds

    def record(self, output_path):

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        print("[VOICE] Listening...", flush=True)

        subprocess.run([
            "arecord",
            "-q",
            "-D", self.device,
            "-f", "S16_LE",
            "-r", "48000",
            "-c", "1",
            "-d", str(self.record_seconds),
            str(output_path)
        ], check=True, timeout=self.record_seconds + 10)

        return output_path

    def preprocess(self, input_path, output_path):

        subprocess.run([
            "ffmpeg",
            "-y",
            "-loglevel", "error",
            "-i", str(input_path),
            "-af", "highpass=f=120",
            "-ar", "16000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            str(output_path)
        ], check=True, timeout=20)

        return Path(output_path)
