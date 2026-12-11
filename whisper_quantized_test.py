import json
import re
from pathlib import Path
from src.voice.speech_recognizer import SpeechRecognizer

recognizer = SpeechRecognizer(threads=4)

recognizer.model = (
    Path.home()
    / "whisper.cpp/models/ggml-base.en-q5_1.bin"
)

assert recognizer.model.exists(), "Model not found"

folder = Path("audio_tests/whisper_comparison")

sentences = [
    "Leafy, do you have dark spots?",
    "Leafy, scan your leaves.",
    "Leafy, check your soil moisture.",
    "Leafy, do you have yellow leaves?",
    "Are you thirsty?"
]

def normalize(text):
    return re.findall(r"[a-z0-9]+", text.lower())

results = []

for i, expected in enumerate(sentences, 1):

    audio = folder / f"raw_{i}.wav"

    print(f"\n===== TEST {i} =====")

    result = recognizer.recognize(audio)

    passed = (
        normalize(expected)
        == normalize(result["text"])
    )

    item = {
        "expected": expected,
        "recognized": result["text"],
        "seconds": result["processing_seconds"],
        "passed": passed
    }

    results.append(item)

    print(json.dumps(item, indent=4))

    print("PASS" if passed else "FAIL")

correct = sum(r["passed"] for r in results)

average = sum(
    r["seconds"] for r in results
) / len(results)

print("\n===== FINAL RESULTS =====")
print(f"Correct: {correct}/{len(results)}")
print(f"Accuracy: {correct / len(results) * 100:.1f}%")
print(f"Average time: {average:.3f} seconds")

(folder / "quantized_report.json").write_text(
    json.dumps(results, indent=4)
)
