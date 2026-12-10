import time
import re
import tempfile

from pathlib import Path

from src.voice.microphone import Microphone
from src.voice.speech_recognizer import SpeechRecognizer
from src.voice.tts_manager import TextToSpeechManager
from src.ai.brain import LeafyBrain
from src.system.task_guard import TaskBlockedError
from src.voice.voice_command_router import VoiceCommandRouter


class LeafyVoiceConversation:

    def __init__(self):

        self.microphone = Microphone(
            device="plughw:CARD=Device,DEV=0",
            record_seconds=5
        )

        self.recognizer = SpeechRecognizer(
            threads=2
        )

        self.brain = LeafyBrain()

        self.command_router = VoiceCommandRouter()

        self.tts = TextToSpeechManager()

        self.running = True

        self.turns = 0

    def set_state(self, state):

        print(
            f"\n[LEAFY STATE] {state}",
            flush=True
        )

    def clean_text(self, text):

        text = text.strip()

        text = re.sub(
            r"\[.*?\]|\(.*?\)",
            "",
            text
        ).strip()

        text = re.sub(
            r"^(?:hey\s+|hello\s+|hi\s+)?(?:leafy\b[,\s]*|(?:creepy|licky|liti|leefy|leafi)\b,\s*)",
            "",
            text,
            flags=re.IGNORECASE
        ).strip()

        return text

    def speak(self, text):

        self.set_state("TALKING")

        result = self.tts.speak(text)

        if not result["success"]:

            print(
                "[AUDIO ERROR]",
                result.get("error")
            )

        else:

            print(
                "[VOICE ENGINE]",
                result["engine"]
            )

        return result

    def listen(self):

        if self.tts.is_speaking:
            return None

        with tempfile.TemporaryDirectory() as tmp:

            folder = Path(tmp)

            self.set_state("LISTENING")

            raw_audio = self.microphone.record(
                folder / "raw.wav"
            )

            processed = raw_audio

            print("[VOICE] Using original audio")

            self.set_state("TRANSCRIBING")

            result = self.recognizer.recognize(
                processed
            )

            print(
                "[STT TIME]",
                result["processing_seconds"],
                "seconds"
            )

            if not result["success"]:
                return None

            text = self.clean_text(
                result["text"]
            )

            if not text:
                return None

            return text

    def process_question(self, question):

        self.set_state("THINKING")

        action_start = time.perf_counter()

        action = self.command_router.handle(question)

        if action is not None:

            print("[AI ROUTE] ACTION_PATH")
            print("[ACTION]", action["intent"])

            print("\nLeafy:", action["answer"])

            print(
                "[ACTION TIME]",
                round(
                    time.perf_counter() - action_start,
                    3
                ),
                "seconds"
            )

            return action["answer"]

        result = self.brain.chat(
            question=question,
            conditions={},
            sensor_values=None,
            source="UNAVAILABLE"
        )

        response = result["response"]

        print("\nLeafy:", response["answer"])

        print(
            "[AI ROUTE]",
            response["route"]
        )

        print(
            "[BRAIN TIME]",
            response["response_seconds"]
        )

        return response["answer"]

    def run(self):

        print("\n===== LEAFY VOICE CONVERSATION =====")

        print("Microphone: USB PnP Sound Device")
        print("Speech recognition: Whisper Base Q5_1")
        print("Main voice: Ana Neural")
        print("Offline voice: Piper Amy")
        print("Press Ctrl+C to exit.")

        self.speak(
            "Hi Alaa! I'm ready to talk to you!"
        )

        while self.running:

            try:

                self.set_state("READY")

                command = input(
                    "\nPress ENTER to speak, or type exit: "
                ).strip().lower()

                if command in ("exit", "quit"):
                    break

                start = time.perf_counter()

                question = self.listen()

                if not question:

                    print("[VOICE] No clear speech detected")

                    continue

                print("\nYou:", question)

                normalized = re.sub(
                    r"[^a-z\s]",
                    "",
                    question.lower()
                ).strip()

                if normalized in (
                    "goodbye",
                    "bye",
                    "stop conversation",
                    "exit"
                ):

                    self.speak(
                        "Goodbye! See you later!"
                    )

                    break

                answer = self.process_question(
                    question
                )

                self.speak(answer)

                self.turns += 1

                print(
                    "[TOTAL TURN TIME]",
                    round(
                        time.perf_counter() - start,
                        3
                    ),
                    "seconds"
                )

            except KeyboardInterrupt:

                print("\nStopping Leafy...")

                break

            except TaskBlockedError as error:

                self.set_state("PROTECTION_WAIT")

                print(
                    "[SYSTEM PROTECTION]",
                    str(error),
                    flush=True
                )

                print(
                    "Heavy AI operation deferred.",
                    flush=True
                )

                time.sleep(3)

            except Exception as error:

                self.set_state("ERROR")

                print("[ERROR]", error)

        self.set_state("STOPPED")

        print("Completed turns:", self.turns)


if __name__ == "__main__":

    conversation = LeafyVoiceConversation()

    conversation.run()
