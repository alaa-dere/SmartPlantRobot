import os
import fcntl
import subprocess
import threading

from pathlib import Path


class ResourceManager:

    def __init__(self):

        self.warning_temp = 60.0
        self.pause_temp = 65.0
        self.critical_temp = 70.0
        self.resume_temp = 60.0

        self.minimum_ram_mb = 512
        self.thermal_paused = False
        self.lock = threading.Lock()

    def get_temperature(self):

        try:
            path = Path(
                "/sys/class/thermal/thermal_zone0/temp"
            )

            return float(path.read_text().strip()) / 1000

        except (OSError, ValueError):
            return None

    def get_memory(self):

        try:
            values = {}

            for line in Path("/proc/meminfo").read_text().splitlines():

                parts = line.split()

                if len(parts) >= 2:
                    values[parts[0].rstrip(":")] = int(parts[1])

            total = values["MemTotal"] / 1024
            available = values["MemAvailable"] / 1024

            return {
                "total_mb": round(total, 2),
                "available_mb": round(available, 2),
                "usage_percent": round(
                    (1 - available / total) * 100, 2
                )
            }

        except (OSError, ValueError, KeyError):

            return {
                "total_mb": None,
                "available_mb": None,
                "usage_percent": None
            }

    def get_cpu_load(self):

        load1, load5, load15 = os.getloadavg()

        return {
            "load_1min": round(load1, 2),
            "load_5min": round(load5, 2),
            "load_15min": round(load15, 2),
            "cpu_cores": os.cpu_count()
        }

    def get_throttled(self):

        try:
            result = subprocess.run(
                ["vcgencmd", "get_throttled"],
                capture_output=True,
                text=True,
                check=True,
                timeout=2
            )

            value = int(
                result.stdout.strip().split("=")[1],
                16
            )

            return {
                "raw": hex(value),
                "undervoltage": bool(value & 1),
                "frequency_capped": bool(value & 2),
                "throttled": bool(value & 4),
                "soft_temp_limit": bool(value & 8),
                "past_undervoltage": bool(value & (1 << 16)),
                "past_throttling": bool(value & (1 << 18))
            }

        except (
            OSError,
            ValueError,
            IndexError,
            subprocess.SubprocessError
        ):
            return None

    def evaluate(self, temperature, available_ram, power):

        with self.lock:

            if temperature is None:
                return "UNKNOWN_TEMPERATURE", False

            if temperature >= self.pause_temp:
                self.thermal_paused = True

            elif temperature <= self.resume_temp:
                self.thermal_paused = False

            if temperature >= self.critical_temp:
                return "CRITICAL", False

            if power is None:
                return "POWER_STATUS_UNKNOWN", False

            if power.get("undervoltage"):
                return "UNDERVOLTAGE", False

            if (
                power.get("throttled")
                or power.get("frequency_capped")
                or power.get("soft_temp_limit")
            ):
                return "HARDWARE_LIMIT", False

            if available_ram is None:
                return "UNKNOWN_MEMORY", False

            if available_ram < self.minimum_ram_mb:
                return "LOW_MEMORY", False

            if self.thermal_paused:
                return "COOLING_DOWN", False

            if temperature >= self.warning_temp:
                return "WARM", True

            return "NORMAL", True

    def get_status(self):

        runtime = (
            Path(__file__).resolve().parents[2]
            / "data/runtime"
        )

        runtime.mkdir(parents=True, exist_ok=True)

        state_path = runtime / "thermal_state.lock"

        with state_path.open("a+") as state_file:

            fcntl.flock(
                state_file.fileno(),
                fcntl.LOCK_EX
            )

            try:

                state_file.seek(0)

                saved = state_file.read().strip()

                self.thermal_paused = saved not in ("", "0")

                result = self._collect_status()

                state_file.seek(0)
                state_file.truncate()

                state_file.write(
                    "1" if self.thermal_paused else "0"
                )

                state_file.flush()

                return result

            finally:

                fcntl.flock(
                    state_file.fileno(),
                    fcntl.LOCK_UN
                )

    def _collect_status(self):

        temperature = self.get_temperature()
        memory = self.get_memory()
        power = self.get_throttled()

        status, allowed = self.evaluate(
            temperature,
            memory["available_mb"],
            power
        )

        return {
            "temperature_c": temperature,
            "status": status,
            "heavy_tasks_allowed": allowed,
            "memory": memory,
            "cpu": self.get_cpu_load(),
            "power": power
        }


resource_manager = ResourceManager()
