from pathlib import Path
from src.voice.automatic_recorder import AutomaticRecorder


recorder = AutomaticRecorder()

folder = Path("data/voice_tests")

folder.mkdir(
    parents=True,
    exist_ok=True
)

for index in range(1, 6):

    print(f"\n===== RECORDING TEST {index}/5 =====")

    output = folder / f"smart_recording_{index}.wav"

    result = recorder.record(output)

    print("RESULT:", result)

print("\nRecording tests completed.")
