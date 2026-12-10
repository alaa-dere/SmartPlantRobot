from src.system.ollama_supervisor import (
    emergency_reason,
    can_restart
)

power = {
    "undervoltage": False,
    "throttled": False,
    "frequency_capped": False,
    "soft_temp_limit": False
}

normal = {
    "temperature_c": 48,
    "heavy_tasks_allowed": True,
    "power": power
}

tests = [
    ("Normal Temperature",
     emergency_reason(normal) is None),

    ("Warm Temperature",
     emergency_reason({
         **normal,
         "temperature_c": 63
     }) is None),

    ("Critical Temperature",
     emergency_reason({
         **normal,
         "temperature_c": 72
     }) == "CRITICAL_TEMPERATURE"),

    ("Undervoltage",
     emergency_reason({
         **normal,
         "power": {
             **power,
             "undervoltage": True
         }
     }) == "UNDERVOLTAGE"),

    ("Unknown Temperature",
     emergency_reason({
         **normal,
         "temperature_c": None
     }) == "UNKNOWN_TEMPERATURE"),

    ("Recovery Allowed",
     can_restart(normal)),

    ("Still Too Warm",
     not can_restart({
         **normal,
         "temperature_c": 63
     })),

    ("Unsafe Resources",
     not can_restart({
         **normal,
         "heavy_tasks_allowed": False
     }))
]

passed = 0

for name, result in tests:

    passed += int(result)

    print(name, "PASS" if result else "FAIL")

print(f"\nTOTAL: {passed}/{len(tests)}")

assert passed == len(tests)

print("SUPERVISOR POLICY: PASS")
