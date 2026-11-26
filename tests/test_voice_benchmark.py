import json
import subprocess
import wave
import time

from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)

print("Loading Vosk model...")
model = Model("models/vosk-model-small-en-us-0.15")

questions = [
    "Do you need water",
    "What is your temperature",
    "Tell me a joke",
    "What is photosynthesis",
    "My name is Sara"
]

for i, expected in enumerate(questions, 1):

    print("\n" + "=" * 45)
    print("TEST", i)
    print("Say:", expected)

    input("Press Enter when ready...")

    print("Listening...", flush=True)

    subprocess.run([
        "arecord", "-q",
        "-D", "hw:3,0",
        "-f", "S16_LE",
        "-r", "48000",
        "-c", "1",
        "-d", "5",
        "voice_benchmark_raw.wav"
    ], check=True)

    start = time.perf_counter()

    subprocess.run([
        "ffmpeg", "-y",
        "-loglevel", "error",
        "-i", "voice_benchmark_raw.wav",
        "-af", "highpass=f=120",
        "-ar", "16000",
        "-ac", "1",
        "voice_benchmark_clean.wav"
    ], check=True)

    parts = []

    with wave.open("voice_benchmark_clean.wav", "rb") as audio:

        rec = KaldiRecognizer(
            model, audio.getframerate()
        )

        while True:

            data = audio.readframes(4000)

            if not data:
                break

            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                parts.append(result.get("text", ""))

        final = json.loads(rec.FinalResult())
        parts.append(final.get("text", ""))

    text = " ".join(p for p in parts if p)

    print("Expected:", expected)
    print("Recognized:", text)
    print("Time:", round(time.perf_counter() - start, 3), "seconds")

print("\nVOICE BENCHMARK COMPLETED")
