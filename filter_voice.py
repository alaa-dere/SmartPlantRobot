
import wave
import numpy as np
from scipy.signal import iirnotch, filtfilt
from pathlib import Path

BASE = Path.home() / "SmartPlantRobot"

INPUT = BASE / "mic_test.wav"
OUTPUT = BASE / "filtered_voice.wav"

with wave.open(str(INPUT), "rb") as wav:
    rate = wav.getframerate()
    channels = wav.getnchannels()
    width = wav.getsampwidth()

    if channels != 1 or width != 2:
        raise ValueError("Expected 16-bit mono WAV")

    audio = np.frombuffer(
        wav.readframes(wav.getnframes()),
        dtype=np.int16
    ).astype(np.float64)

# Remove narrow whistle around 4540 Hz
frequency = 4540
quality = 15

b, a = iirnotch(frequency, quality, rate)
filtered = filtfilt(b, a, audio)

filtered = np.clip(
    filtered,
    -32768,
    32767
).astype(np.int16)

with wave.open(str(OUTPUT), "wb") as wav:
    wav.setnchannels(1)
    wav.setsampwidth(2)
    wav.setframerate(rate)
    wav.writeframes(filtered.tobytes())

print("Filtered audio saved:", OUTPUT)
0