import io
import json

from unittest.mock import patch

from src.ai.llm_engine import LLMEngine
from src.system.task_guard import ai_task_guard

engine = LLMEngine()

normal = {
    "temperature_c": 45,
    "status": "NORMAL",
    "heavy_tasks_allowed": True
}

hot = {
    "temperature_c": 67,
    "status": "COOLING_DOWN",
    "heavy_tasks_allowed": False
}

critical = {
    "temperature_c": 72,
    "status": "CRITICAL",
    "heavy_tasks_allowed": False
}

passed = 0

with patch.object(
    ai_task_guard.manager,
    "get_status",
    return_value=normal
):

    with patch(
        "urllib.request.urlopen"
    ) as mock_http:

        mock_http.return_value = io.BytesIO(
            json.dumps({
                "response": "Hello, I am Leafy!"
            }).encode()
        )

        result = engine.ask(
            "Who are you?",
            {}
        )

        assert result["success"] is True

        assert mock_http.call_count == 1

        request = mock_http.call_args.args[0]

        payload = json.loads(request.data)

        assert payload["options"]["num_thread"] == 2

        passed += 1

        print("Normal Operation: PASS")


for name, state in [
    ("High Temperature", hot),
    ("Critical Temperature", critical)
]:

    with patch.object(
        ai_task_guard.manager,
        "get_status",
        return_value=state
    ):

        with patch(
            "urllib.request.urlopen"
        ) as mock_http:

            result = engine.ask(
                "Who are you?",
                {}
            )

            assert result["success"] is False

            assert result["error"] == state["status"]

            assert mock_http.call_count == 0

            passed += 1

            print(name + " Blocking: PASS")


with patch.object(
    ai_task_guard.manager,
    "get_status",
    return_value=normal
):

    with ai_task_guard.protect("FAKE_WHISPER"):

        with patch(
            "urllib.request.urlopen"
        ) as mock_http:

            result = engine.ask(
                "Who are you?",
                {}
            )

            assert result["success"] is False

            assert result["error"] == "AI_BUSY"

            assert mock_http.call_count == 0

            passed += 1

            print("Concurrent AI Blocking: PASS")


with patch.object(
    ai_task_guard.manager,
    "get_status",
    return_value=normal
):

    with patch(
        "urllib.request.urlopen"
    ) as mock_http:

        mock_http.return_value = io.BytesIO(
            json.dumps({
                "response": "Ready again!"
            }).encode()
        )

        result = engine.ask(
            "Are you ready?",
            {}
        )

        assert result["success"] is True

        passed += 1

        print("Recovery After Cooling: PASS")


print(f"\nTOTAL: {passed}/5")

assert passed == 5

print("OLLAMA PROTECTION: PASS")
