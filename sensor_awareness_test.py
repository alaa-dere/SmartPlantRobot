from src.ai.brain import LeafyBrain

brain = LeafyBrain()

cases = [
    ("Are you thirsty?", "check my soil"),
    ("What is your soil moisture?", "can't determine"),
    ("Are you hot?", "don't have a current temperature"),
    ("Are you cold?", "don't have a current temperature"),
    ("What is your temperature?", "don't have a current temperature"),
    ("Do you need water?", "check my soil"),
    ("What is your water level?", "check my water tank"),
    ("How much water do you have?", "check my water tank"),
    ("Do you have enough light?", "don't have enough light"),
    ("Do you need more light?", "don't have enough light"),
    ("Are you getting enough sunlight?", "don't have enough light"),
    ("What is your humidity?", "don't have a humidity reading")
]

passed = 0

for question, expected in cases:

    result = brain.chat(
        question=question,
        conditions={},
        sensor_values=None,
        source="UNAVAILABLE"
    )

    response = result["response"]

    success = (
        response["success"]
        and response["route"] == "FAST_PATH"
        and expected.lower() in response["answer"].lower()
    )

    passed += int(success)

    print("\nQuestion:", question)
    print("Answer:", response["answer"])
    print("Route:", response["route"])
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 50)

print(f"\nFINAL RESULT: {passed}/{len(cases)} PASS")

assert passed == len(cases)
