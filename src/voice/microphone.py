import subprocess
from pathlib import Path


class Microphone:

    def __init__(
        self,
        device="plughw:CARD=Device,DEV=0",
        record_seconds=5
    ):

        self.device = device
        self.record_seconds = record_seconds

        self.sample_rate = 16000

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
            "-r", str(self.sample_rate),
            "-c", "1",
            "-d", str(self.record_seconds),
            "-t", "wav",
            str(output_path)
        ], check=True, timeout=self.record_seconds + 10)

        print("[VOICE] Recording completed")

        return output_path

    def preprocess(
        self,
        input_path,
        output_path,
        mode="denoised"
    ):

        input_path = Path(input_path)
        output_path = Path(output_path)

        if not input_path.exists():
            raise FileNotFoundError(input_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        filters = {

            "original": "anull",

            "normalized": (
                "volume=12dB,"
                "alimiter=limit=0.9:level=0"
            ),

            "denoised": (
                "highpass=f=80,"
                "lowpass=f=7500,"
                "afftdn=nr=12:nf=-42,"
                "volume=12dB,"
                "alimiter=limit=0.9:level=0"
            )
        }

        if mode not in filters:
            raise ValueError(
                f"Unknown audio mode: {mode}"
            )

        print(
            f"[VOICE] Preprocessing: {mode}",
            flush=True
        )

        subprocess.run([
            "ffmpeg",
            "-y",
            "-loglevel", "error",
            "-i", str(input_path),
            "-af", filters[mode],
            "-ar", "16000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            str(output_path)
        ], check=True, timeout=20)

        return output_path
