from src.ai.visual_response import VisualResponseEngine

engine = VisualResponseEngine()

cases = [
    ("Fresh", 25, False),
    ("Recent", 120, False),
    ("Stale", 1500, True),
    ("Outdated", 6000, True),
    ("Unknown", None, True),
    ("Invalid Age", -10, True)
]

passed = 0

for name, age, expected in cases:

    vision = {
        "available": True,
        "scan_age_minutes": age,
        "visible_foliage": {
            "yellow_percentage": 0.55
        }
    }

    answer = engine.answer(
        "YELLOW_LEAVES",
        vision
    )

    warning = any(
        phrase in answer.lower()
        for phrase in [
            "new scan",
            "age of my saved scan is unknown"
        ]
    )

    success = (
        warning == expected
        and "0.55%" in answer
    )

    passed += int(success)

    print("\nTest:", name)
    print("Answer:", answer)
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 50)

print(f"\nFINAL RESULT: {passed}/{len(cases)} PASS")

assert passed == len(cases)
