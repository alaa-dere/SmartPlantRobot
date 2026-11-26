
import json
import wave
from pathlib import Path

from vosk import Model, KaldiRecognizer, SetLogLevel

BASE_DIR = Path.home() / "SmartPlantRobot"

MODEL_PATH = BASE_DIR / "models" / "vosk-model-en-us-0.22-lgraph"
AUDIO_PATH = BASE_DIR / "filtered_voice.wav"

SetLogLevel(-1)

print("Loading Vosk English model...")

model = Model(str(MODEL_PATH))

with wave.open(str(AUDIO_PATH), "rb") as audio:

    print("Sample rate:", audio.getframerate())
    print("Channels:", audio.getnchannels())

    if audio.getnchannels() != 1:
        raise ValueError("Audio must be mono")

    if audio.getsampwidth() != 2:
        raise ValueError("Audio must be 16-bit PCM")

    recognizer = KaldiRecognizer(
        model,
        audio.getframerate()
    )

    recognized_parts = []

    while True:

        data = audio.readframes(4000)

        if not data:
            break

        if recognizer.AcceptWaveform(data):

            result = json.loads(
                recognizer.Result()
            )

            if result.get("text"):
                recognized_parts.append(
                    result["text"]
                )

    final_result = json.loads(
        recognizer.FinalResult()
    )

    if final_result.get("text"):
        recognized_parts.append(
            final_result["text"]
        )

print("\nRecognized text:")
print(" ".join(recognized_parts) or "[No speech recognized]")
