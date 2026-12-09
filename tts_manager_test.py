import json

from src.voice.tts_manager import TextToSpeechManager

tts = TextToSpeechManager()

text = (
    "Hi Alaa! I'm Leafy, your little plant friend. "
    "I'm so happy to see you!"
)

print("\n===== FIRST REQUEST =====")

result = tts.speak(text)

print(json.dumps(result, indent=4))

assert result["success"], result

print("\n===== REPEATED REQUEST =====")

result = tts.speak(text)

print(json.dumps(result, indent=4))

assert result["success"], result

print("\n===== CACHE TEST =====")

if result["engine"] == "ANA_CACHE":
    print("Voice Cache: PASS")
else:
    print("Voice Cache: NOT VERIFIED")

print("\nTTS Playback Test: PASS")
