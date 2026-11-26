
import json
import subprocess
import wave
from pathlib import Path

from vosk import Model, KaldiRecognizer, SetLogLevel

from leafy_chat_v2 import (
    read_sensors,
    validate_sensors,
    interpret_state,
    memory_response,
    plant_response,
    ask_ai,
    MAX_HISTORY,
)

BASE_DIR = Path.home() / "SmartPlantRobot"

MODEL_PATH = (
    BASE_DIR / "models" / "vosk-model-en-us-0.22-lgraph"
)

AUDIO_PATH = BASE_DIR / "voice_input.wav"

MIC_DEVICE = "plughw:3,0"
RECORD_SECONDS = 7

SetLogLevel(-1)

print("Loading Vosk speech recognition model...")
vosk_model = Model(str(MODEL_PATH))

history = []
PLANT_PHRASES = [
    "hello leafy",
    "how is your soil today",
    "how are you feeling today",
    "do you need water",
    "how is your light",
    "what is your temperature",
    "tell me a joke",
    "[unk]"
]


def listen():
    input("\nPress Enter to speak...")

    print(f"Listening for {RECORD_SECONDS} seconds...")

    subprocess.run([
        "arecord",
        "-q",
        "-D", MIC_DEVICE,
        "-f", "S16_LE",
        "-r", "16000",
        "-c", "1",
        "-d", str(RECORD_SECONDS),
        str(AUDIO_PATH)
    ], check=True)


    def recognize_audio(grammar=None):
        parts = []

        with wave.open(str(AUDIO_PATH), "rb") as audio:
            if grammar is None:
                recognizer = KaldiRecognizer(
                    vosk_model, audio.getframerate()
                )
            else:
                recognizer = KaldiRecognizer(
                    vosk_model,
                    audio.getframerate(),
                    json.dumps(grammar)
                )

            while True:
                data = audio.readframes(4000)

                if not data:
                    break

                if recognizer.AcceptWaveform(data):
                    result = json.loads(recognizer.Result())
                    if result.get("text"):
                        parts.append(result["text"])

            final = json.loads(recognizer.FinalResult())
            if final.get("text"):
                parts.append(final["text"])

        return " ".join(parts).strip()

    general_text = recognize_audio()
    grammar_text = recognize_audio(PLANT_PHRASES)

    print("General Vosk:", general_text)
    print("Plant Grammar:", grammar_text)

    # General recognition remains the default.
    # Do not silently replace it with a grammar guess.
    if not general_text:
        return ""

    if (
        grammar_text
        and "[unk]" not in grammar_text
        and grammar_text != general_text
    ):
        print("\nTwo possible interpretations:")
        print("1. General:", general_text)
        print("2. Plant:", grammar_text)

        choice = input(
            "Choose 1 or 2 (Enter = 1): "
        ).strip()

        if choice == "2":
            return grammar_text

    return general_text



def get_leafy_response(question):
    # Use conversation memory first.
    answer = memory_response(question, history)

    if answer is not None:
        return answer, "Conversation Memory"

    # Read actual ESP32 sensor data.
    print("Reading ESP32 sensors...")

    try:
        frames = read_sensors()

        readings, error = validate_sensors(frames)

        state = interpret_state(readings, error)

    except Exception as exc:
        print("Sensor reading error:", exc)

        # Avoid inventing plant measurements.
        return (
            "I cannot check my sensors right now. "
            "Please check my sensor connection.",
            "Sensor Error"
        )

    print("Plant state:", json.dumps(state))

    # Check whether the question is about plant state.
    answer = plant_response(question, state)

    if answer is not None:
        return answer, "Plant State Interpreter"

    # Otherwise use the existing local AI.
    print("Leafy is thinking...")

    answer = ask_ai(
        question,
        state,
        history
    )

    return answer, "Local AI"


def main():
    print("\n================================")
    print("       LEAFY VOICE AI")
    print("  Microphone + Sensors + Qwen")
    print("================================")

    print("Press Ctrl+C to exit.")
    print("Speaker output: DISABLED")

    while True:
        question = listen()

        if not question:
            print(
                "Leafy: Sorry, I couldn't understand you."
            )
            continue

        print("\nYou said:", question)

        # Speech recognition is not reliable enough
        # to authorize physical actions.
        # This program only answers questions.
        # It never activates the water pump.

        answer, source = get_leafy_response(
            question
        )

        print("\nResponse source:", source)
        print("Leafy:", answer)

        history.append({
            "role": "user",
            "content": question
        })

        history.append({
            "role": "assistant",
            "content": answer
        })

        history[:] = history[-MAX_HISTORY:]


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        print("\nLeafy: Goodbye!")
