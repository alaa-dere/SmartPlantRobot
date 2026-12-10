import os
import time
import signal
import subprocess
import logging

from pathlib import Path

from src.system.resource_manager import resource_manager


ROOT = Path(__file__).resolve().parents[2]

log_folder = ROOT / "data/logs"
log_folder.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=log_folder / "ollama_supervisor.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def emergency_reason(status):

    temperature = status.get("temperature_c")
    power = status.get("power")

    if temperature is None:
        return "UNKNOWN_TEMPERATURE"

    if temperature >= 70:
        return "CRITICAL_TEMPERATURE"

    if power is None:
        return "UNKNOWN_POWER"

    if power.get("undervoltage"):
        return "UNDERVOLTAGE"

    if (
        power.get("throttled")
        or power.get("frequency_capped")
        or power.get("soft_temp_limit")
    ):
        return "HARDWARE_LIMIT"

    return None


def can_restart(status):

    temperature = status.get("temperature_c")

    return (
        temperature is not None
        and temperature <= 60
        and status.get("heavy_tasks_allowed") is True
        and emergency_reason(status) is None
    )


class OllamaSupervisor:

    def __init__(self):

        self.process = None
        self.cooling = False

    def start_server(self):

        env = os.environ.copy()

        env["OLLAMA_MODELS"] = str(
            Path.home() / ".ollama/models"
        )

        env["OLLAMA_HOST"] = "127.0.0.1:11434"
        env["OLLAMA_NUM_PARALLEL"] = "1"
        env["OLLAMA_MAX_LOADED_MODELS"] = "1"

        self.process = subprocess.Popen(
            ["ollama", "serve"],
            env=env,
            start_new_session=True
        )

        print("[SUPERVISOR] Ollama started")
        logging.info("Ollama started")

    def stop_server(self, reason):

        if self.process is None:
            return

        print("[SUPERVISOR] Stopping Ollama:", reason)
        logging.warning("Stopping Ollama: %s", reason)

        process = self.process

        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass

        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

        process.wait()

        self.process = None

    def run(self):

        print("===== LEAFY OLLAMA SUPERVISOR =====")

        try:

            while True:

                status = resource_manager.get_status()

                reason = emergency_reason(status)

                if reason:

                    self.cooling = True
                    self.stop_server(reason)

                elif self.process is not None:

                    if self.process.poll() is not None:

                        self.stop_server("SERVER_EXITED")
                        self.cooling = True

                elif can_restart(status):

                    self.start_server()
                    self.cooling = False

                print(
                    "[SUPERVISOR]",
                    status["temperature_c"],
                    "C |",
                    status["status"],
                    "|",
                    "RUNNING" if self.process else "WAITING",
                    flush=True
                )

                time.sleep(2)

        except KeyboardInterrupt:

            print("\nSupervisor stopped")

        finally:

            self.stop_server("SUPERVISOR_SHUTDOWN")


if __name__ == "__main__":

    OllamaSupervisor().run()
