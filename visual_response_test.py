import time

from src.ai.visual_context import VisualContext
from src.ai.visual_response import VisualResponseEngine


visual_context = VisualContext()

engine = VisualResponseEngine()

vision = visual_context.get_context()

questions = [

    "Hello Leafy, do you have any yellow leaves?",

    "How do your leaves look?",

    "What color are your leaves?",

    "Do you have brown leaves?",

    "Do you have any dark spots?",

    "Are you diseased?",

    "Have your leaves changed recently?",

    "When was your last scan?",

    "Do you need water?",

    "What is photosynthesis?",

    "Tell me a joke",

    "What is your temperature?"

]

print("\n===== VISUAL RESPONSE TEST =====")

for question in questions:

    start = time.perf_counter()

    intent = engine.detect(question)

    answer = engine.answer(intent, vision)

    elapsed = time.perf_counter() - start

    print("\n" + "=" * 45)

    print("Question:", question)

    print("Intent:", intent)

    print(
        "Answer:",
        answer if answer else "Use existing AI path"
    )

    print(
        "Response time:",
        round(elapsed, 6),
        "seconds"
    )

print("\nVISUAL RESPONSE TEST COMPLETED")
