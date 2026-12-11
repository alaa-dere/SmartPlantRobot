import json
from pathlib import Path

from src.voice.microphone import Microphone
from src.voice.speech_recognizer import SpeechRecognizer

mic = Microphone(record_seconds=5)
recognizer = SpeechRecognizer(threads=4)

folder = Path("audio_tests/whisper_comparison")
folder.mkdir(parents=True, exist_ok=True)

sentences = [
    "Leafy, do you have dark spots?",
    "Leafy, scan your leaves.",
    "Leafy, check your soil moisture.",
    "Leafy, do you have yellow leaves?",
    "Are you thirsty?"
]

results = []

for i, sentence in enumerate(sentences, 1):

    print("\n==============================")
    print("TEST:", i)
    print("Please say:", sentence)

    input("Press ENTER to record...")

    raw = mic.record(
        folder / f"raw_{i}.wav"
    )

    denoised = mic.preprocess(
        raw,
        folder / f"denoised_{i}.wav",
        mode="denoised"
    )

    for model in ["tiny.en", "base.en"]:

        recognizer.model = (
            Path.home()
            / "whisper.cpp/models"
            / f"ggml-{model}.bin"
        )

        for mode, audio in [
            ("original", raw),
            ("denoised", denoised)
        ]:

            result = recognizer.recognize(audio)

            item = {
                "expected": sentence,
                "model": model,
                "audio_mode": mode,
                "recognized": result["text"],
                "seconds": result["processing_seconds"]
            }

            results.append(item)

            print(json.dumps(item, indent=4))

report = folder / "comparison.json"

report.write_text(
    json.dumps(results, indent=4)
)

print("\n===== COMPARISON SUMMARY =====")

for item in results:

    print(
        item["model"],
        "|", item["audio_mode"],
        "|", item["seconds"], "s",
        "|", item["recognized"]
    )

print("\nReport saved:", report)
