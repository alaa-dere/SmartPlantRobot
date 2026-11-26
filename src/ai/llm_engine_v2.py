import json
import time
import urllib.request


class LLMEngine:

    def __init__(self, model="leafy:v3"):

        self.model = model
        self.api_url = (
            "http://127.0.0.1:11434/api/generate"
        )

    def compact_context(self, context):

        decision = context.get("decision", {})

        return {
            "source": context.get("data_source"),
            "state": context.get("current_condition"),
            "environment": context.get("environment"),
            "measurements": context.get("sensor_values"),
            "needs": context.get("needs"),
            "problems": context.get("problems"),
            "watering": context.get("watering_assessment"),
            "primary_action": decision.get("primary_action"),
            "blocked_actions": decision.get("blocked_actions"),
            "completed_actions": context.get("completed_actions"),
            "vision": context.get("vision_observation"),
            "species": context.get(
                "plant_profile", {}
            ).get("species")
        }

    def ask(self, question, context):

        compact = self.compact_context(context)

        prompt = (
            "Plant facts:\n"
            + json.dumps(
                compact,
                separators=(",", ":")
            )
            + "\nQuestion: "
            + question
            + "\nUse only relevant facts. "
              "Missing values are unknown. "
              "Do not invent measurements or symptoms. "
              "Reply briefly as Leafy."
        )

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "temperature": 0.0,
                "num_ctx": 2048,
                "num_predict": 60,
                "seed": 42
            }
        }

        request = urllib.request.Request(
            self.api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        start = time.perf_counter()

        try:

            with urllib.request.urlopen(
                request,
                timeout=180
            ) as response:

                result = json.load(response)

            answer = result.get(
                "response", ""
            ).strip()

            if not answer:
                raise ValueError("Empty response")

            metrics = {
                "load_seconds": round(
                    result.get("load_duration", 0) / 1e9,
                    2
                ),
                "prompt_seconds": round(
                    result.get("prompt_eval_duration", 0) / 1e9,
                    2
                ),
                "generation_seconds": round(
                    result.get("eval_duration", 0) / 1e9,
                    2
                ),
                "prompt_tokens": result.get(
                    "prompt_eval_count", 0
                ),
                "generated_tokens": result.get(
                    "eval_count", 0
                )
            }

            print("\n[AI PERFORMANCE]")
            print(json.dumps(metrics, indent=2))

            return {
                "success": True,
                "answer": answer,
                "response_seconds": round(
                    time.perf_counter() - start,
                    2
                ),
                "model": self.model,
                "metrics": metrics
            }

        except Exception as error:

            return {
                "success": False,
                "answer": "Sorry, I can't answer right now.",
                "error": str(error)
            }
