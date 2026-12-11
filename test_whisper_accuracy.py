import subprocess
import time
import re
import tempfile

from pathlib import Path

base = Path.home() / "whisper.cpp"
cli = base / "build/bin/whisper-cli"

folder = Path("data/voice_tests/s_test")

quantized = base / "models/ggml-base.en-q5_1.bin"
full = base / "models/ggml-base.en.bin"

old_prompt = (
    "Leafy is a robotic Pothos plant. "
    "Plant health, yellow leaves, brown leaves, "
    "dark spots, soil moisture, temperature, "
    "humidity, water tank, light sensors, "
    "camera scan, health warnings, monitoring."
)

new_prompt = (
    "Leafy, Pothos. Scan your leaves. "
    "Start monitoring. Stop monitoring. "
    "Do you have dark spots? "
    "Check your soil moisture. "
    "Is your camera working? "
    "Yellow leaves, brown leaves, sunlight, "
    "water, sensors and plant health."
)

configs = [
    ("A_CURRENT", quantized, old_prompt),
    ("B_NO_PROMPT", quantized, ""),
    ("C_NEW_PROMPT", quantized, new_prompt),
    ("D_FULL_BASE", full, new_prompt)
]

phrases = [
    "Scan your leaves",
    "Stop monitoring",
    "Start monitoring",
    "Do you have dark spots",
    "Check your soil moisture",
    "Is your camera working"
]

def normalize(text):
    return re.sub(
        r"[^a-z0-9]", "", text.lower()
    )

for name, model, prompt in configs:

    print("\n" + "=" * 50)
    print("CONFIG:", name)

    if not model.exists():
        print("MODEL NOT FOUND:", model)
        continue

    passed = 0
    times = []

    for index, expected in enumerate(phrases, 1):

        audio = folder / f"test_{index}_raw.wav"

        with tempfile.TemporaryDirectory() as tmp:

            output = Path(tmp) / "result"

            command = [
                str(cli),
                "-m", str(model),
                "-f", str(audio),
                "-l", "en",
                "-t", "4",
                "-nt",
                "-otxt",
                "-of", str(output)
            ]

            if prompt:
                command.extend(["--prompt", prompt])

            start = time.perf_counter()

            result = subprocess.run(
                command,
                capture_output=True,
                text=True
            )

            elapsed = time.perf_counter() - start

            output_file = Path(str(output) + ".txt")

            if result.returncode != 0 or not output_file.exists():
                print("Recognition failed")
                continue

            text = output_file.read_text().strip()

            success = (
                normalize(text) == normalize(expected)
            )

            passed += int(success)
            times.append(elapsed)

            print("\nExpected:", expected)
            print("Recognized:", text)
            print("Result:", "PASS" if success else "FAIL")
            print("Time:", round(elapsed, 3))

    print("\nFINAL:", name)
    print("Accuracy:", f"{passed}/{len(phrases)}")

    if times:
        print(
            "Average time:",
            round(sum(times) / len(times), 3)
        )
