import time

from src.ai.brain import LeafyBrain
from src.voice.tts_manager import TextToSpeechManager
from src.voice.voice_command_router import VoiceCommandRouter
from src.system.task_guard import TaskBlockedError


def main():

    brain = LeafyBrain()
    router = VoiceCommandRouter()
    tts = TextToSpeechManager()

    print("\n===== LEAFY AI TEXT-TO-VOICE =====")

    print("Input: Keyboard")
    print("Output: Leafy's Voice")
    print("Microphone: Disabled")
    print("Whisper: Disabled")
    print("Type exit to stop.\n")

    tts.speak(
        "Hi Alaa! I'm ready to talk to you!"
    )

    while True:

        try:

            question = input("\nYou: ").strip()

            if not question:
                continue

            if question.lower() in {
                "exit",
                "quit",
                "goodbye",
                "bye"
            }:

                tts.speak(
                    "Goodbye! See you later!"
                )

                break

            start = time.perf_counter()

            action = router.handle(question)

            if action is not None:

                answer = action["answer"]

                route = "ACTION_PATH"

                print(
                    "[ACTION]",
                    action["intent"]
                )

            else:

                result = brain.chat(
                    question=question,
                    conditions={},
                    sensor_values=None,
                    source="UNAVAILABLE"
                )

                response = result["response"]

                answer = response["answer"]

                route = response["route"]

            elapsed = time.perf_counter() - start

            print("\nLeafy:", answer)

            print("[AI ROUTE]", route)

            print(
                "[AI TIME]",
                round(elapsed, 3),
                "seconds"
            )

            tts_start = time.perf_counter()

            audio = tts.speak(answer)

            print(
                "[VOICE ENGINE]",
                audio.get("engine")
            )

            print(
                "[TTS TIME]",
                round(
                    time.perf_counter() - tts_start,
                    3
                ),
                "seconds"
            )

            print(
                "[TOTAL TIME]",
                round(
                    time.perf_counter() - start,
                    3
                ),
                "seconds"
            )

        except TaskBlockedError as error:

            print("[PROTECTION]", error)

        except KeyboardInterrupt:

            print("\nStopping Leafy...")
            break

        except Exception as error:

            print("[ERROR]", error)


if __name__ == "__main__":
    main()
