import subprocess
import time

from pathlib import Path
from src.voice.microphone import Microphone
from src.voice.speech_recognizer import SpeechRecognizer

folder = Path("data/voice_tests/s_test")
folder.mkdir(parents=True, exist_ok=True)

microphone = Microphone(
    device="plughw:CARD=Device,DEV=0",
    record_seconds=7
)

recognizer = SpeechRecognizer(threads=4)

phrases = [
    "Scan your leaves",
    "Stop monitoring",
    "Start monitoring",
    "Do you have dark spots",
    "Check your soil moisture",
    "Is your camera working"
]

filters = {
    "ORIGINAL": "anull",

    "AMPLIFIED":
        "volume=6dB,alimiter=limit=0.9:level=0",

    "ENHANCED_S":
        "highpass=f=80,"
        "equalizer=f=4500:t=q:w=0.8:g=6,"
        "volume=3dB,"
        "alimiter=limit=0.9:level=0"
}

scores = {name: 0 for name in filters}

def normalize(text):
    return "".join(
        c for c in text.lower()
        if c.isalnum()
    )

for index, phrase in enumerate(phrases, 1):

    print("\n" + "=" * 50)
    print("SAY:", phrase)

    input("Press ENTER when ready: ")

    raw = folder / f"test_{index}_raw.wav"

    microphone.record(raw)

    for name, audio_filter in filters.items():

        output = folder / f"test_{index}_{name}.wav"

        subprocess.run([
            "ffmpeg",
            "-y",
            "-loglevel", "error",
            "-i", str(raw),
            "-af", audio_filter,
            "-ar", "16000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            str(output)
        ], check=True)

        start = time.perf_counter()

        result = recognizer.recognize(output)

        text = result.get("text", "")

        passed = (
            normalize(text) == normalize(phrase)
        )

        scores[name] += int(passed)

        print("\nMODE:", name)
        print("Expected:", phrase)
        print("Recognized:", text)
        print("Result:", "PASS" if passed else "FAIL")
        print(
            "Time:",
            round(time.perf_counter() - start, 3)
        )

print("\n===== FINAL RESULTS =====")

for name, score in scores.items():
    print(f"{name}: {score}/{len(phrases)}")
