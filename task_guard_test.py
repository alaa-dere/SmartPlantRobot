import tempfile

from pathlib import Path

from src.system.task_guard import (
    AITaskGuard,
    TaskBlockedError
)


class FakeResourceManager:

    def __init__(self):

        self.status = "NORMAL"
        self.temperature = 45
        self.allowed = True

    def get_status(self):

        return {
            "status": self.status,
            "temperature_c": self.temperature,
            "heavy_tasks_allowed": self.allowed
        }


manager = FakeResourceManager()

passed = 0


def report(name, success):

    global passed

    passed += int(success)

    print(
        name,
        "PASS" if success else "FAIL"
    )


with tempfile.TemporaryDirectory() as tmp:

    lock = Path(tmp) / "test.lock"

    guard = AITaskGuard(manager, lock)
    second_guard = AITaskGuard(manager, lock)

    with guard.protect("FAKE_WHISPER"):

        report("Normal Operation", True)

        try:

            with second_guard.protect("FAKE_OLLAMA"):
                pass

            report("Concurrent Task Blocking", False)

        except TaskBlockedError as error:

            report(
                "Concurrent Task Blocking",
                str(error) == "AI_BUSY"
            )

    with guard.protect("FAKE_OLLAMA"):

        report("Lock Release", True)

    manager.temperature = 66
    manager.status = "COOLING_DOWN"
    manager.allowed = False

    try:

        with guard.protect("FAKE_WHISPER"):
            pass

        report("High Temperature Blocking", False)

    except TaskBlockedError as error:

        report(
            "High Temperature Blocking",
            str(error) == "COOLING_DOWN"
        )

    manager.temperature = 72
    manager.status = "CRITICAL"

    try:

        with guard.protect("FAKE_OLLAMA"):
            pass

        report("Critical Protection", False)

    except TaskBlockedError as error:

        report(
            "Critical Protection",
            str(error) == "CRITICAL"
        )

    manager.temperature = 59
    manager.status = "NORMAL"
    manager.allowed = True

    with guard.protect("FAKE_WHISPER"):

        report("Recovery After Cooling", True)

    try:

        with guard.protect("FAKE_ERROR"):

            raise ValueError("Simulated failure")

    except ValueError:

        with guard.protect("FAKE_RECOVERY"):

            report("Release After Error", True)

    manager.status = "UNDERVOLTAGE"
    manager.allowed = False

    try:

        with guard.protect("FAKE_OLLAMA"):
            pass

        report("Undervoltage Blocking", False)

    except TaskBlockedError as error:

        report(
            "Undervoltage Blocking",
            str(error) == "UNDERVOLTAGE"
        )


print(f"\nTOTAL: {passed}/8")

assert passed == 8

print("AI TASK GUARD: PASS")
