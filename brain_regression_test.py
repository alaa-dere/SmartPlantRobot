from src.ai.brain import LeafyBrain

brain = LeafyBrain()

cases = [
    ("Identity",
     "Who are you?",
     None, "leafy"),

    ("Save Name",
     "My name is Alaa.",
     "MEMORY_PATH", "alaa"),

    ("Recall Name",
     "What is my name?",
     "MEMORY_PATH", "alaa"),

    ("Save Favorite Color",
     "My favorite color is blue.",
     "MEMORY_PATH", "blue"),

    ("Recall Favorite Color",
     "What is my favorite color?",
     "MEMORY_PATH", "blue"),

    ("Plant Knowledge",
     "What is photosynthesis?",
     "RAG_PATH", None),

    ("Plant Care Knowledge",
     "How often should I water a Pothos plant?",
     "RAG_PATH", None),

    ("Missing Temperature",
     "What is your temperature?",
     "FAST_PATH", "reading"),

    ("Visual Color",
     "What color are your leaves?",
     "VISUAL_PATH", "green"),

    ("Visual Trend",
     "Is your health improving?",
     "VISUAL_PATH", None),

    ("Visual Alerts",
     "Do you have any health warnings?",
     "VISUAL_PATH", None),

    ("General Conversation",
     "Tell me a short joke.",
     "LLM_PATH", None),

    ("Memory After Visual Questions",
     "What is my name?",
     "MEMORY_PATH", "alaa")
]

passed = 0

print("\n===== LEAFY BRAIN REGRESSION TEST =====")

for name, question, expected_route, expected_text in cases:

    try:
        result = brain.chat(
            question=question,
            conditions={},
            sensor_values=None,
            source="UNAVAILABLE"
        )

        response = result["response"]

        answer = response["answer"]
        route = response["route"]

        success = (
            response["success"]
            and bool(answer)
            and (
                expected_route is None
                or route == expected_route
            )
            and (
                expected_text is None
                or expected_text.lower() in answer.lower()
            )
        )

        passed += int(success)

        print("\nTest:", name)
        print("Question:", question)
        print("Answer:", answer)
        print("Expected Route:", expected_route)
        print("Actual Route:", route)
        print("Sources:", response.get("sources", []))
        print("Time:", response["response_seconds"], "s")
        print("Result:", "PASS" if success else "FAIL")

    except Exception as error:

        print("\nTest:", name)
        print("Error:", error)
        print("Result: FAIL")

    print("-" * 60)

print(f"\nFINAL RESULT: {passed}/{len(cases)} PASS")
