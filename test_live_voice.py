
import subprocess
import json
from pathlib import Path
from vosk import Model, KaldiRecognizer, SetLogLevel

BASE = Path.home() / "SmartPlantRobot"
MODEL_PATH = BASE / "models" / "vosk-model-en-us-0.22-lgraph"
AUDIO_PATH = BASE / "live_voice.wav"

SetLogLevel(-1)

print("Loading Vosk model...")
model = Model(str(MODEL_PATH))

while True:
    input("\nPress Enter to start recording...")

    print("Speak now! (5 seconds)")

    subprocess.run([
        "arecord",
        "-q",
        "-D", "plughw:3,0",
        "-f", "S16_LE",
        "-r", "16000",
        "-c", "1",
        "-d", "5",
        str(AUDIO_PATH)
    ], check=True)

    recognizer = KaldiRecognizer(model, 16000)

    with open(AUDIO_PATH, "rb") as f:
        import wave

        with wave.open(f, "rb") as wav:
            while True:
                data = wav.readframes(4000)

                if not data:
                    break

                recognizer.AcceptWaveform(data)

    result = json.loads(recognizer.FinalResult())
    text = result.get("text", "")

    print("You said:", text or "[Nothing recognized]")
