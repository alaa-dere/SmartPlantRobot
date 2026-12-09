from src.ai.brain import LeafyBrain

brain = LeafyBrain()

brain.chat(
    question="My name is Alaa.",
    conditions={},
    sensor_values=None,
    source="UNAVAILABLE"
)

cases = [
    (
        "Visual + Sensor",
        "Do you have yellow leaves? What is your temperature?",
        ["last camera scan", "temperature"]
    ),
    (
        "Memory + Visual",
        "What is my name? Do you have dark spots?",
        ["alaa", "spots"]
    ),
    (
        "Trend + Sensor",
        "Is your health improving? Are you thirsty?",
        ["trend", "soil"]
    ),
    (
        "Alerts + Memory",
        "Do you have any health warnings? What is my name?",
        ["warnings", "alaa"]
    ),
    (
        "Multiple Visual Questions",
        "Do you have yellow leaves? When was your last scan?",
        ["yellow", "scan"]
    )
]

passed = 0

for name, question, expected in cases:

    result = brain.chat(
        question=question,
        conditions={},
        sensor_values=None,
        source="UNAVAILABLE"
    )

    response = result["response"]
    answer = response["answer"]
    route = response["route"]

    expected_route = (
        "VISUAL_PATH"
        if name == "Multiple Visual Questions"
        else "HYBRID_PATH"
    )

    success = (
        response["success"]
        and route == expected_route
        and all(
            word.lower() in answer.lower()
            for word in expected
        )
        and len(result["intents"]) >= 2
    )

    passed += int(success)

    print("\nTest:", name)
    print("Question:", question)
    print("Answer:", answer)
    print("Route:", route)
    print("Intents:", result["intents"])
    print("Time:", response["response_seconds"])
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 60)

print(f"\nFINAL RESULT: {passed}/{len(cases)} PASS")
