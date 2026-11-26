from pathlib import Path

from src.voice.microphone import Microphone
from src.voice.speech_recognizer import SpeechRecognizer


BASE = Path.home() / "SmartPlantRobot"

AUDIO_DIR = BASE / "data" / "audio"

RAW_AUDIO = AUDIO_DIR / "raw_input.wav"
CLEAN_AUDIO = AUDIO_DIR / "clean_input.wav"


def main():

    microphone = Microphone()
    recognizer = SpeechRecognizer()

    print("\n================================")
    print("      LEAFY VOICE PIPELINE")
    print("================================")
    print("Mode: Speech Recognition Test")
    print("Ctrl+C to exit")

    while True:

        input("\nPress Enter to speak...")

        try:

            microphone.record(RAW_AUDIO)

            microphone.preprocess(
                RAW_AUDIO,
                CLEAN_AUDIO
            )

            result = recognizer.recognize(
                CLEAN_AUDIO
            )

            print("\n[VOICE RESULT]")

            print(
                "Recognized:",
                result["text"]
            )

            print(
                "Processing time:",
                result["processing_seconds"],
                "seconds"
            )

            if not result["success"]:
                print("Speech not recognized")
                continue

            choice = input(
                "Is the text correct? (y/n): "
            ).strip().lower()

            if choice == "y":
                print("[VOICE] Text accepted")
            else:
                print("[VOICE] Please repeat")

        except Exception as error:
            print("[VOICE ERROR]", error)


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\nVoice test stopped.")
