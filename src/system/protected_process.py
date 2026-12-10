import subprocess
import time

from src.system.task_guard import (
    ai_task_guard,
    TaskBlockedError
)

from src.system.resource_manager import resource_manager


def stop_process(process):

    if process.poll() is not None:
        return

    process.terminate()

    try:
        process.communicate(timeout=3)

    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()


def run_protected(
    command,
    task_name,
    timeout=120
):

    with ai_task_guard.protect(task_name):

        print(f"[PROTECTION] {task_name}: ALLOWED")

        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        start = time.monotonic()

        try:

            while True:

                try:

                    stdout, stderr = process.communicate(
                        timeout=1
                    )

                    return subprocess.CompletedProcess(
                        command,
                        process.returncode,
                        stdout,
                        stderr
                    )

                except subprocess.TimeoutExpired:

                    status = resource_manager.get_status()

                    temperature = status["temperature_c"]
                    power = status["power"]

                    print(
                        f"[PROTECTION] {task_name} | "
                        f"Temperature: {temperature} C",
                        flush=True
                    )

                    reason = None

                    if temperature is None:
                        reason = "UNKNOWN_TEMPERATURE"

                    elif temperature >= 70:
                        reason = "CRITICAL_TEMPERATURE"

                    elif power is None:
                        reason = "UNKNOWN_POWER_STATUS"

                    elif power.get("undervoltage"):
                        reason = "UNDERVOLTAGE"

                    elif (
                        power.get("throttled")
                        or power.get("frequency_capped")
                        or power.get("soft_temp_limit")
                    ):
                        reason = "HARDWARE_LIMIT"

                    if reason:

                        print(
                            "[PROTECTION] STOPPING:",
                            reason
                        )

                        raise TaskBlockedError(reason)

                    if time.monotonic() - start >= timeout:

                        raise subprocess.TimeoutExpired(
                            command,
                            timeout
                        )

        finally:

            stop_process(process)
