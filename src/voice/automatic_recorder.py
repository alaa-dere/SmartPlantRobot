import math
import wave
import time
import select
import subprocess

from array import array
from pathlib import Path
from collections import deque

from src.voice.speech_detector import SmartSpeechDetector


class AutomaticRecorder:

    def __init__(
        self,
        device="plughw:CARD=Device,DEV=0"
    ):

        self.device = device
        self.sample_rate = 16000

        self.chunk_ms = 30

        self.chunk_samples = int(
            self.sample_rate * self.chunk_ms / 1000
        )

        self.chunk_bytes = self.chunk_samples * 2

        self.prebuffer_ms = 600
        self.silence_ms = 1000

        self.minimum_speech_ms = 300
        self.maximum_record_seconds = 12
        self.wait_timeout = 30

        self.detector = SmartSpeechDetector(
            chunk_ms=self.chunk_ms
        )

    def rms(self, data):

        samples = array("h", data)

        if not samples:
            return 0

        return math.sqrt(
            sum(x * x for x in samples)
            / len(samples)
        )

    def read_chunk(self, process):

        data = bytearray()
        deadline = time.monotonic() + 2

        while len(data) < self.chunk_bytes:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise RuntimeError(
                    "Microphone read timeout"
                )

            ready, _, _ = select.select(
                [process.stdout],
                [],
                [],
                remaining
            )

            if not ready:
                continue

            chunk = process.stdout.read(
                self.chunk_bytes - len(data)
            )

            if not chunk:
                raise RuntimeError(
                    "Microphone disconnected"
                )

            data.extend(chunk)

        return bytes(data)

    def record(self, output_path):

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path.unlink(missing_ok=True)

        self.detector.reset()

        prebuffer = deque(
            maxlen=self.prebuffer_ms // self.chunk_ms
        )

        recorded = []

        process = subprocess.Popen(
            [
                "arecord",
                "-q",
                "-D", self.device,
                "-f", "S16_LE",
                "-r", str(self.sample_rate),
                "-c", "1",
                "-t", "raw"
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0
        )

        try:

            print(
                "[AUTO VOICE] Calibrating noise. "
                "Please remain quiet.",
                flush=True
            )

            noise_levels = []

            for _ in range(30):

                chunk = self.read_chunk(process)

                noise_levels.append(
                    self.rms(chunk)
                )

            self.detector.calibrate(noise_levels)

            print(
                "[AUTO VOICE] Calibration:",
                self.detector.status(),
                flush=True
            )

            print(
                "[AUTO VOICE] READY - Speak now",
                flush=True
            )

            started = False
            voiced_chunks = 0
            wait_start = time.monotonic()
            speech_start = None
            end_reason = None

            while True:

                chunk = self.read_chunk(process)

                level = self.rms(chunk)

                event = self.detector.process(level)

                if not started:

                    prebuffer.append(chunk)

                    if event == "SPEECH_START":

                        started = True
                        speech_start = time.monotonic()

                        recorded.extend(prebuffer)

                        voiced_chunks = (
                            self.detector.consecutive_voice
                        )

                        print(
                            "[AUTO VOICE] Speech detected",
                            flush=True
                        )

                    elif (
                        time.monotonic() - wait_start
                        >= self.wait_timeout
                    ):

                        print(
                            "[AUTO VOICE] No speech"
                        )

                        return None

                    continue

                recorded.append(chunk)

                if event == "VOICE":
                    voiced_chunks += 1

                if (
                    self.detector.silence_duration_ms()
                    >= self.silence_ms
                ):

                    end_reason = "END_OF_SPEECH"

                    print(
                        "[AUTO VOICE] End of speech"
                    )

                    break

                if (
                    time.monotonic() - speech_start
                    >= self.maximum_record_seconds
                ):

                    end_reason = "MAXIMUM_DURATION"

                    print(
                        "[AUTO VOICE] Maximum duration"
                    )

                    break

            speech_ms = voiced_chunks * self.chunk_ms

            if speech_ms < self.minimum_speech_ms:

                print(
                    "[AUTO VOICE] Speech too short"
                )

                return None

            # Keep 300 ms of trailing silence.
            trailing_chunks = max(
                0,
                self.detector.silent_chunks
                - 300 // self.chunk_ms
            )

            if trailing_chunks:

                recorded = recorded[:-trailing_chunks]

            if not recorded:
                return None

            with wave.open(
                str(output_path), "wb"
            ) as audio:

                audio.setnchannels(1)
                audio.setsampwidth(2)

                audio.setframerate(
                    self.sample_rate
                )

                audio.writeframes(
                    b"".join(recorded)
                )

            duration = (
                len(recorded)
                * self.chunk_ms / 1000
            )

            print(
                "[AUTO VOICE] Recorded:",
                round(duration, 2),
                "seconds"
            )

            print(
                "[AUTO VOICE] Voice duration:",
                speech_ms / 1000,
                "seconds"
            )

            print(
                "[AUTO VOICE] End reason:",
                end_reason
            )

            print(
                "[AUTO VOICE] Detector:",
                self.detector.status()
            )

            return output_path

        finally:

            if process.poll() is None:

                process.terminate()

                try:

                    process.wait(timeout=2)

                except subprocess.TimeoutExpired:

                    process.kill()
                    process.wait()

            if process.stdout:

                process.stdout.close()
