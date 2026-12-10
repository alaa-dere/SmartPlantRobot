import subprocess

from src.system.protected_process import run_protected
import time
from pathlib import Path


class SpeechRecognizer:

    def __init__(self, threads=4):

        self.base = Path.home() / "whisper.cpp"

        self.executable = (
            self.base / "build/bin/whisper-cli"
        )

        self.model = (
            self.base / "models/ggml-base.en-q5_1.bin"
        )

        self.threads = threads

        if not self.executable.exists():
            raise FileNotFoundError(
                "Whisper executable not found"
            )

        if not self.model.exists():
            raise FileNotFoundError(
                "Whisper model not found"
            )

    def recognize(self, audio_path):

        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(audio_path)

        output_base = audio_path.with_suffix("")
        output_text = Path(str(output_base) + ".txt")

        output_text.unlink(missing_ok=True)

        start = time.perf_counter()

        print("[VOICE] Recognizing speech...")

        result = run_protected([
            str(self.executable),
            "-m", str(self.model),
            "-f", str(audio_path),
            "-l", "en",
            "--prompt",
            (
                'Leafy, Pothos. Scan your leaves. Start monitoring. Stop monitoring. Do you have dark spots? Check your soil moisture. Is your camera working? Yellow leaves, brown leaves, sunlight, water, sensors and plant health.'
            ),
            "-t", str(self.threads),
            "-nt",
            "-otxt",
            "-of", str(output_base)
        ], task_name="WHISPER", timeout=120)

        if result.returncode != 0:
            raise RuntimeError(result.stderr)

        if not output_text.exists():
            raise RuntimeError(
                "Whisper output file not found"
            )

        text = output_text.read_text(
            encoding="utf-8"
        ).strip()

        elapsed = time.perf_counter() - start

        return {
            "success": bool(text),
            "text": text,
            "processing_seconds": round(elapsed, 3),
            "model": "whisper-base.en-q5_1"
        }
