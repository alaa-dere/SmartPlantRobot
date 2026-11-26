
import json
import queue
import subprocess
import threading
import time
import wave
from pathlib import Path
from difflib import SequenceMatcher

from vosk import Model, KaldiRecognizer, SetLogLevel

from src.display.oled_display import OLEDDisplay
from src.emotions.emotion_controller import EmotionController
from leafy_ai_face import get_plant_emotion

from leafy_chat_v2 import (
    read_sensors,
    validate_sensors,
    interpret_state,
    memory_response,
    plant_response,
    ask_ai,
    MAX_HISTORY,
)


# =====================================
# CONFIGURATION
# =====================================

BASE = Path.home() / "SmartPlantRobot"

MODEL_PATH = BASE / "models" / "vosk-model-en-us-0.22-lgraph"
AUDIO_PATH = BASE / "voice_input.wav"

MIC_DEVICE = "plughw:3,0"

RECORD_SECONDS = 7
TALKING_SECONDS = 3

# Experimental text-similarity threshold
SIMILARITY_THRESHOLD = 0.60

# No hardware output is activated in this version.
SPEAKER_ENABLED = False
PUMP_ENABLED = False


# =====================================
# SPEECH GRAMMAR
# =====================================

# Known phrases help Vosk recognize plant questions.
# [unk] allows some out-of-vocabulary speech.
PLANT_PHRASES = [
    "hello leafy",
    "how is your soil today",
    "how is your soil",
    "how are you feeling today",
    "do you need water",
    "how is your light",
    "what is your temperature",
    "tell me a joke",
    "[unk]",
]

# Only informational plant-related phrases can
# be selected through the specialized grammar.
PLANT_PATTERNS = [
    "how is your soil",
    "do you need water",
    "how are you feeling",
    "how is your light",
    "what is your temperature",
]


# =====================================
# THREAD COMMUNICATION
# =====================================

events = queue.Queue()
stop_event = threading.Event()

SetLogLevel(-1)


# =====================================
# SPEECH RECOGNITION
# =====================================

def recognize(model, grammar=None):
    """Recognize speech from the recorded WAV file."""

    parts = []

    with wave.open(str(AUDIO_PATH), "rb") as audio:

        rate = audio.getframerate()

        if audio.getnchannels() != 1:
            raise ValueError("Audio must be mono")

        if audio.getsampwidth() != 2:
            raise ValueError("Audio must be 16-bit PCM")

        if grammar is None:
            rec = KaldiRecognizer(model, rate)
        else:
            rec = KaldiRecognizer(
                model,
                rate,
                json.dumps(grammar)
            )

        while True:
            data = audio.readframes(4000)

            if not data:
                break

            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get("text", "").strip()

                if text:
                    parts.append(text)

        final = json.loads(rec.FinalResult())
        text = final.get("text", "").strip()

        if text:
            parts.append(text)

    return " ".join(parts).strip()


# =====================================
# AUTOMATIC RECOGNITION SELECTION
# =====================================

def select_recognition(general, grammar):
    """
    Use specialized grammar only for known,
    informational plant questions.

    Otherwise, keep general recognition.
    """

    print("\nGeneral Vosk:", general or "[empty]")
    print("Plant Grammar:", grammar or "[empty]")

    general = general.strip().lower()
    grammar = grammar.strip().lower()

    # Recognizer may generate literal [unk].
    grammar_valid = (
        bool(grammar)
        and "[unk]" not in grammar
        and any(
            pattern in grammar
            for pattern in PLANT_PATTERNS
        )
    )

    if grammar_valid and general:

        similarity = SequenceMatcher(
            None,
            general,
            grammar
        ).ratio()

        print("Similarity:", round(similarity, 2))

        # Similar transcripts + a known plant phrase
        # give a tentative reason to use grammar.
        if similarity >= SIMILARITY_THRESHOLD:

            print("Selected: Plant Grammar")
            return grammar

    # General recognition is the default.
    if general and len(general.split()) >= 3:

        print("Selected: General Vosk")
        return general

    print("Selected: NONE")
    print("Speech unclear. Please repeat.")

    return ""


# =====================================
# MICROPHONE
# =====================================

def listen(model):
    """Record microphone input and recognize it."""

    input("\nPress Enter to speak...")

    if stop_event.is_set():
        return ""

    events.put(("listening", None))

    print(
        f"Listening for {RECORD_SECONDS} seconds..."
    )

    subprocess.run([
        "arecord",
        "-q",
        "-D", MIC_DEVICE,
        "-f", "S16_LE",
        "-r", "16000",
        "-c", "1",
        "-d", str(RECORD_SECONDS),
        str(AUDIO_PATH),
    ], check=True)

    events.put(("thinking", None))

    general_text = recognize(model)

    grammar_text = recognize(
        model,
        PLANT_PHRASES
    )

    return select_recognition(
        general_text,
        grammar_text
    )


# =====================================
# SENSOR + AI RESPONSE
# =====================================

def unavailable_state(reason):
    """Represent missing sensors without guessing values."""

    return {
        "soil": "UNAVAILABLE",
        "soil_raw": None,
        "light": "UNAVAILABLE",
        "ldr_raw": None,
        "temperature": "UNAVAILABLE",
        "humidity": "UNAVAILABLE",
        "warning": reason,
    }


def get_response(question, history):
    """Use memory, actual sensor state, then local AI."""

    # 1. Conversation memory
    answer = memory_response(question, history)

    if answer is not None:
        return answer, None, "Conversation Memory"

    # 2. Read actual sensors
    print("Reading ESP32 sensors...")

    try:
        frames = read_sensors()

        readings, error = validate_sensors(frames)

        state = interpret_state(
            readings,
            error
        )

    except Exception as exc:

        print("Sensor reading error:", exc)

        state = unavailable_state(
            "Sensor reading error"
        )

    print("Plant state:", state)

    # 3. Use deterministic plant-specific responses
    answer = plant_response(question, state)

    if answer is not None:
        return (
            answer,
            state,
            "Plant State Interpreter"
        )

    # Avoid guessing sensor information when
    # an unclear recognition produces a plant question.
    plant_terms = (
        "soil",
        "moisture",
        "water",
        "temperature",
        "humidity",
        "light",
    )

    if (
        state.get("warning")
        and any(term in question.lower() for term in plant_terms)
    ):
        return (
            "I can't reliably check my sensors "
            "right now. Please try again.",
            state,
            "Sensor Validation"
        )

    # 4. General conversation with local Qwen
    print("Leafy is thinking...")

    answer = ask_ai(
        question,
        state,
        history
    )

    return answer, state, "Local AI"


# =====================================
# VOICE WORKER
# =====================================

def voice_worker():
    """Handle recording, recognition, and AI away from UI."""

    history = []

    try:
        print("Loading Vosk model...")

        model = Model(str(MODEL_PATH))

        events.put(("ready", None))

    except Exception as exc:
        events.put(("error", str(exc)))
        return

    while not stop_event.is_set():

        try:
            question = listen(model)

            if stop_event.is_set():
                break

            if not question:
                events.put((
                    "unclear",
                    "Please repeat your question."
                ))
                continue

            print("\nYou:", question)

            answer, state, source = get_response(
                question,
                history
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

            history = history[-MAX_HISTORY:]

            events.put((
                "answer",
                {
                    "text": answer,
                    "state": state,
                    "source": source,
                }
            ))

        except (EOFError, KeyboardInterrupt):
            events.put(("exit", None))
            break

        except Exception as exc:
            print("Voice worker error:", exc)
            events.put(("error", str(exc)))


# =====================================
# DISPLAY
# =====================================

def main():
    display = OLEDDisplay()
    controller = EmotionController()

    current_state = None
    talking_until = 0
    reset_after_error = 0

    worker = threading.Thread(
        target=voice_worker,
        daemon=True
    )
    worker.start()

    print("\n===================================")
    print("      LEAFY VOICE + FACE")
    print("===================================")
    print("Microphone: ENABLED")
    print("General Vosk: ENABLED")
    print("Plant Grammar: ENABLED")
    print("Automatic selection: ENABLED")
    print("Sensors: ENABLED")
    print("Local Qwen: ENABLED")
    print("Speaker: DISABLED")
    print("Pump control: DISABLED")
    print("Press Ctrl+C to exit.")

    display.show_emotion(
        "HAPPY",
        "Hello! I am Leafy!"
    )

    try:
        while display.running:

            try:
                event, data = events.get_nowait()
            except queue.Empty:
                event, data = None, None

            # -------------------------
            # SYSTEM READY
            # -------------------------

            if event == "ready":
                print("Voice system ready!")

            # -------------------------
            # MICROPHONE LISTENING
            # -------------------------

            elif event == "listening":
                talking_until = 0
                reset_after_error = 0

                display.show_emotion(
                    "LISTENING",
                    "I'm listening..."
                )

            # -------------------------
            # THINKING
            # -------------------------

            elif event == "thinking":
                talking_until = 0

                display.show_emotion(
                    "SEARCHING",
                    "Thinking..."
                )

            # -------------------------
            # AI ANSWER
            # -------------------------

            elif event == "answer":

                if data["state"] is not None:
                    current_state = data["state"]

                display.show_emotion(
                    "TALKING",
                    data["text"]
                )

                talking_until = (
                    time.monotonic()
                    + TALKING_SECONDS
                )

            # -------------------------
            # UNCLEAR SPEECH
            # -------------------------

            elif event == "unclear":
                talking_until = 0
                reset_after_error = (
                    time.monotonic() + 2
                )

                print("Leafy:", data)

                display.show_emotion(
                    "LISTENING",
                    data
                )

            # -------------------------
            # SYSTEM ERROR
            # -------------------------

            elif event == "error":
                talking_until = 0
                reset_after_error = (
                    time.monotonic() + 3
                )

                print("Voice error:", data)

                display.show_emotion(
                    "ERROR",
                    "Please try again"
                )

            elif event == "exit":
                break

            # -------------------------
            # RETURN TO PLANT EMOTION
            # -------------------------

            if (
                talking_until > 0
                and time.monotonic() >= talking_until
            ):
                talking_until = 0

                emotion, message = get_plant_emotion(
                    current_state,
                    controller
                )

                display.show_emotion(
                    emotion,
                    message
                )

            if (
                reset_after_error > 0
                and time.monotonic() >= reset_after_error
            ):
                reset_after_error = 0

                emotion, message = get_plant_emotion(
                    current_state,
                    controller
                )

                display.show_emotion(
                    emotion,
                    message
                )

            # Keep Pygame responsive
            if not display.update():
                break

            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\nStopping Leafy...")

    finally:
        stop_event.set()


if __name__ == "__main__":
    main()
