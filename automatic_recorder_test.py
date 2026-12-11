from pathlib import Path

from src.voice.automatic_recorder import AutomaticRecorder

folder = Path("data/voice_tests/automatic")
folder.mkdir(parents=True, exist_ok=True)

recorder = AutomaticRecorder()

print("Automatic Recording Test")
print("Remain quiet during calibration.")

result = recorder.record(
    folder / "automatic_test.wav"
)

if result:

    print("Recording: SUCCESS")
    print("Saved:", result)

else:

    print("Recording: NO SPEECH")
