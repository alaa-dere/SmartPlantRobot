import sys
from unittest.mock import patch

from src.system.protected_process import run_protected
from src.system.task_guard import TaskBlockedError

normal = {
    "temperature_c": 45,
    "status": "NORMAL",
    "heavy_tasks_allowed": True,
    "power": {
        "undervoltage": False,
        "throttled": False
    }
}

critical = {
    **normal,
    "temperature_c": 72,
    "status": "CRITICAL",
    "heavy_tasks_allowed": False
}

passed = 0

with patch(
    "src.system.protected_process.resource_manager.get_status",
    return_value=normal
):

    result = run_protected(
        [sys.executable, "-c", "print('Hello Leafy')"],
        "FAKE_NORMAL"
    )

    success = (
        result.returncode == 0
        and "Hello Leafy" in result.stdout
    )

    assert success
    passed += 1

    print("Normal Process: PASS")


with patch(
    "src.system.protected_process.resource_manager.get_status",
    side_effect=[normal, critical]
):

    try:

        run_protected(
            [
                sys.executable,
                "-c",
                "import time; time.sleep(30)"
            ],
            "FAKE_THERMAL"
        )

    except TaskBlockedError as error:

        assert str(error) == "CRITICAL_TEMPERATURE"

        passed += 1

        print("Runtime Thermal Stop: PASS")

    else:
        raise AssertionError("Process was not blocked")


with patch(
    "src.system.protected_process.resource_manager.get_status",
    return_value=normal
):

    result = run_protected(
        [sys.executable, "-c", "print('Recovered')"],
        "FAKE_RECOVERY"
    )

    assert result.returncode == 0

    passed += 1

    print("Recovery After Emergency Stop: PASS")


print(f"\nTOTAL: {passed}/3")
assert passed == 3

print("PROTECTED PROCESS: PASS")
