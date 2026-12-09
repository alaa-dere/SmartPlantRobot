import time

from src.ai.brain import LeafyBrain
from src.voice.tts_manager import TextToSpeechManager


def main():

    brain = LeafyBrain()
    tts = TextToSpeechManager()

    print("\n===== LEAFY SPEAKING CHAT =====")
    print("Type your question in English.")
    print("Type exit to stop.\n")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ("exit", "quit"):
            break

        if not question:
            continue

        start = time.perf_counter()

        try:

            result = brain.chat(
                question=question,
                conditions={},
                sensor_values=None,
                source="UNAVAILABLE"
            )

            response = result["response"]
            answer = response["answer"]

            print("\nLeafy:", answer)
            print("Route:", response["route"])
            print("Brain time:", response["response_seconds"])

            audio_result = tts.speak(answer)

            print("Audio result:", audio_result)

            print(
                "Total time:",
                round(time.perf_counter() - start, 3),
                "seconds"
            )

        except Exception as error:
            print("[ERROR]", error)


if __name__ == "__main__":
    main()
