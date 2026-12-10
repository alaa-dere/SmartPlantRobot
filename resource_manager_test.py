from src.system.resource_manager import ResourceManager

safe_power = {
    "undervoltage": False,
    "frequency_capped": False,
    "throttled": False,
    "soft_temp_limit": False
}

manager = ResourceManager()

tests = [
    ("Normal Temperature", 45, 4000,
     safe_power, "NORMAL", True),

    ("Warm Temperature", 62, 4000,
     safe_power, "WARM", True),

    ("High Temperature", 66, 4000,
     safe_power, "COOLING_DOWN", False),

    ("Critical Temperature", 72, 4000,
     safe_power, "CRITICAL", False),

    ("Still Cooling", 63, 4000,
     safe_power, "COOLING_DOWN", False),

    ("Recovery", 59, 4000,
     safe_power, "NORMAL", True),

    ("Low Memory", 45, 200,
     safe_power, "LOW_MEMORY", False),

    ("Undervoltage", 45, 4000,
     {**safe_power, "undervoltage": True},
     "UNDERVOLTAGE", False),

    ("Throttling", 45, 4000,
     {**safe_power, "throttled": True},
     "HARDWARE_LIMIT", False),

    ("Unknown Temperature", None, 4000,
     safe_power, "UNKNOWN_TEMPERATURE", False),

    ("Unknown Power Status", 45, 4000,
     None, "POWER_STATUS_UNKNOWN", False),

    ("Unknown Memory", 45, None,
     safe_power, "UNKNOWN_MEMORY", False)
]

passed = 0

for name, temp, ram, power, expected, allowed in tests:

    actual, actual_allowed = manager.evaluate(
        temp, ram, power
    )

    success = (
        actual == expected
        and actual_allowed == allowed
    )

    passed += int(success)

    print("\nTest:", name)
    print("Simulated temperature:", temp)
    print("Expected:", expected, allowed)
    print("Actual:", actual, actual_allowed)
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 40)

print(f"\nTOTAL: {passed}/{len(tests)}")

assert passed == len(tests)

print("RESOURCE PROTECTION LOGIC: PASS")
