import json
import re
from pathlib import Path

from src.voice.microphone import Microphone
from src.voice.speech_recognizer import SpeechRecognizer


def normalize_text(text):

    text = text.lower()

    text = re.sub(
        r"[^a-z0-9\s]",
        "",
        text
    )

    return text.split()


def word_error_rate(reference, prediction):

    ref = normalize_text(reference)
    hyp = normalize_text(prediction)

    dp = [
        [0] * (len(hyp) + 1)
        for _ in range(len(ref) + 1)
    ]

    for i in range(len(ref) + 1):
        dp[i][0] = i

    for j in range(len(hyp) + 1):
        dp[0][j] = j

    for i in range(1, len(ref) + 1):

        for j in range(1, len(hyp) + 1):

            cost = int(ref[i - 1] != hyp[j - 1])

            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )

    return round(
        dp[-1][-1] / max(len(ref), 1) * 100,
        2
    )


reference = (
    "Hello Leafy, do you have any yellow leaves?"
)

microphone = Microphone(record_seconds=8)

recognizer = SpeechRecognizer(threads=4)

folder = Path("audio_tests/recognition")

folder.mkdir(
    parents=True,
    exist_ok=True
)

print("\n===== LEAFY VOICE TEST =====\n")

print("Please say:")
print(reference)

input("\nPress ENTER to start recording...")

raw_audio = microphone.record(
    folder / "raw.wav"
)

results = []

for mode in [
    "original",
    "normalized",
    "denoised"
]:

    print("\n============================")
    print("MODE:", mode)
    print("============================")

    processed = microphone.preprocess(
        raw_audio,
        folder / f"{mode}.wav",
        mode=mode
    )

    result = recognizer.recognize(
        processed
    )

    result["mode"] = mode

    result["word_error_rate"] = word_error_rate(
        reference,
        result["text"]
    )

    results.append(result)

    print(
        json.dumps(
            result,
            indent=4
        )
    )

best = min(
    results,
    key=lambda item: (
        item["word_error_rate"],
        item["processing_seconds"]
    )
)

print("\n===== BEST RESULT =====\n")

print(
    json.dumps(
        best,
        indent=4
    )
)

report = {
    "reference": reference,
    "results": results,
    "best_result": best
}

report_path = folder / "recognition_report.json"

report_path.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("\nReport saved:", report_path)

print("\nVOICE TEST COMPLETED")
