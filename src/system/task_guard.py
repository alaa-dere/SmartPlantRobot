import fcntl
import json
import time
import logging

from pathlib import Path
from contextlib import contextmanager

from src.system.resource_manager import resource_manager


ROOT = Path(__file__).resolve().parents[2]

RUNTIME = ROOT / "data/runtime"
RUNTIME.mkdir(parents=True, exist_ok=True)

LOGS = ROOT / "data/logs"
LOGS.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("leafy.protection")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:

    handler = logging.FileHandler(
        LOGS / "resource_protection.log"
    )

    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )
    )

    logger.addHandler(handler)


class TaskBlockedError(RuntimeError):
    pass


class AITaskGuard:

    def __init__(self, manager=None, lock_path=None):

        self.manager = (
            manager if manager is not None
            else resource_manager
        )

        self.lock_path = Path(
            lock_path or RUNTIME / "heavy_ai.lock"
        )

    @contextmanager
    def protect(self, task_name):

        with self.lock_path.open("a+") as lock_file:

            try:

                fcntl.flock(
                    lock_file.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB
                )

            except BlockingIOError:

                logger.warning(
                    "%s | BLOCKED | AI_BUSY",
                    task_name
                )

                raise TaskBlockedError("AI_BUSY")

            start = time.monotonic()

            try:

                status = self.manager.get_status()

                if not status["heavy_tasks_allowed"]:

                    reason = status["status"]

                    logger.warning(
                        "%s | BLOCKED | %s",
                        task_name,
                        reason
                    )

                    raise TaskBlockedError(reason)

                logger.info(
                    "%s | STARTED | Temperature: %s",
                    task_name,
                    status["temperature_c"]
                )

                try:

                    yield status

                except Exception as error:

                    logger.error(
                        "%s | FAILED | %s",
                        task_name,
                        error
                    )

                    raise

                finally:

                    logger.info(
                        "%s | RELEASED | Duration: %.3f",
                        task_name,
                        time.monotonic() - start
                    )

            finally:

                fcntl.flock(
                    lock_file.fileno(),
                    fcntl.LOCK_UN
                )


ai_task_guard = AITaskGuard()
