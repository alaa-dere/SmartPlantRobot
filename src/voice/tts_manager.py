import json
import time
import hashlib
import subprocess
import threading
import tempfile
import sys
import wave

from pathlib import Path
from src.voice.audio_output import AudioOutputManager


ROOT = Path(__file__).resolve().parents[2]


class TextToSpeechManager:

    def __init__(self):

        self.config_path = (
            ROOT / "data/config/audio_config.json"
        )

        self.cache_dir = ROOT / "data/voice_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.output = AudioOutputManager()
        self.lock = threading.Lock()
        self.piper_voice = None
        self.piper_model = None

        self.is_speaking = False

    def get_config(self):

        return json.loads(
            self.config_path.read_text()
        )

    def cache_key(self, text, config):

        value = "|".join([
            text,
            config["online_voice"],
            config["rate"],
            config["pitch"],
            config["volume"]
        ])

        return hashlib.sha256(
            value.encode("utf-8")
        ).hexdigest()

    def generate_online(self, text, output, config):

        mp3 = output.with_suffix(".mp3")

        subprocess.run(
            [
                sys.executable,
                "-m", "edge_tts",
                "--voice", config["online_voice"],
                "--rate=" + config["rate"],
                "--pitch=" + config["pitch"],
                "--volume=" + config["volume"],
                "--text", text,
                "--write-media", str(mp3)
            ],
            check=True,
            timeout=config["online_timeout"]
        )

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-loglevel", "error",
                "-i", str(mp3),
                str(output)
            ],
            check=True,
            timeout=20
        )

    def generate_offline(self, text, output, config):

        from piper_tts import PiperVoice

        model = ROOT / config["offline_model"]

        if not model.exists():
            raise FileNotFoundError(model)

        if (
            self.piper_voice is None
            or self.piper_model != model
        ):

            self.piper_voice = PiperVoice.load(
                str(model)
            )

            self.piper_model = model

        with wave.open(str(output), "wb") as wav_file:

            self.piper_voice.synthesize_wav(
                text,
                wav_file
            )

    def speak(self, text):

        if not isinstance(text, str) or not text.strip():

            return {
                "success": False,
                "error": "Empty text"
            }

        with self.lock:

            start = time.perf_counter()
            self.is_speaking = True

            try:

                config = self.get_config()
                mode = config["tts_mode"].upper()

                if mode not in ("AUTO", "ONLINE", "OFFLINE"):
                    raise ValueError("Invalid TTS mode")

                cache_file = self.cache_dir / (
                    self.cache_key(text, config) + ".wav"
                )

                with tempfile.TemporaryDirectory() as tmp:

                    output = Path(tmp) / "speech.wav"

                    if (
                        config["cache_enabled"]
                        and mode != "OFFLINE"
                        and cache_file.exists()
                    ):

                        output = cache_file
                        engine = "ANA_CACHE"

                    else:

                        generated = False

                        if mode in ("AUTO", "ONLINE"):

                            try:

                                self.generate_online(
                                    text, output, config
                                )

                                engine = "ANA_NEURAL"
                                generated = True

                                if config["cache_enabled"]:

                                    cache_file.write_bytes(
                                        output.read_bytes()
                                    )

                            except Exception as error:

                                print("[ONLINE TTS ERROR]", error)

                                if mode == "ONLINE":
                                    raise

                        if not generated:

                            self.generate_offline(
                                text, output, config
                            )

                            engine = "PIPER_AMY"

                    synthesis_time = (
                        time.perf_counter() - start
                    )

                    print("[TTS ENGINE]", engine)

                    device = self.output.play(output)

                    return {
                        "success": True,
                        "engine": engine,
                        "device": device,
                        "synthesis_seconds": round(
                            synthesis_time, 3
                        ),
                        "total_seconds": round(
                            time.perf_counter() - start, 3
                        )
                    }

            except Exception as error:

                return {
                    "success": False,
                    "error": str(error)
                }

            finally:

                self.is_speaking = False
