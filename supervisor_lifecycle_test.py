import sys
import subprocess

from src.system.ollama_supervisor import OllamaSupervisor

supervisor = OllamaSupervisor()

passed = 0

try:

    supervisor.process = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import time; time.sleep(60)"
        ],
        start_new_session=True
    )

    process = supervisor.process

    assert process.poll() is None

    passed += 1

    print("Process Startup: PASS")

    supervisor.stop_server("SIMULATED_THERMAL_EVENT")

    assert process.poll() is not None
    assert supervisor.process is None

    passed += 1

    print("Emergency Process Stop: PASS")

    supervisor.process = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import time; time.sleep(60)"
        ],
        start_new_session=True
    )

    process = supervisor.process

    assert process.poll() is None

    passed += 1

    print("Process Recovery: PASS")

    supervisor.stop_server("TEST_COMPLETE")

    assert process.poll() is not None
    assert supervisor.process is None

    passed += 1

    print("Clean Shutdown: PASS")

finally:

    supervisor.stop_server("TEST_CLEANUP")


print(f"\nTOTAL: {passed}/4")

assert passed == 4

print("SUPERVISOR LIFECYCLE: PASS")
