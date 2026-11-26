import json
import time
import urllib.request
import re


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

    def ask(self, question, context, mode="GENERAL"):

        compact = self.compact_context(context)
        if mode == "SOCIAL":
            prompt = (
                    "You are Leafy, a cute robotic "
                    "plant companion.\n"
                    "This is a casual social conversation.\n"
                    "You may tell jokes, create fictional "
                    "stories and express playful feelings.\n"
                    "Be creative, warm and natural.\n"
                    "Do not invent real sensor readings, "
                    "physical actions or memories.\n"
                    "Keep your answer short.\n"
                    "User: " + question + "\n"
                    "Leafy:"
                )

        else:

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
                  "Do not invent measurements "
                  "or symptoms. "
                  "Reply briefly as Leafy."
            )    

        max_tokens = 60

        if mode == "SOCIAL":

            if "story" in question.lower():

                max_tokens = 90

                prompt = (
                    "Tell a complete fictional mini-story "
                    "about plants in 2 short sentences. "
                    "Maximum 25 words.\n\n"

                    "Example:\n"
                    "A cactus wanted a hug, but everyone "
                    "was scared of its spikes. "
                    "So it became a professional "
                    "high-five coach!\n\n"

                    "Now tell a different funny mini-story.\n"
                    "User: " + question + "\n"
                    "Leafy:"
                )   

               # ======================================
        # SELECTIVE MEMORY RETRIEVAL
        # ======================================

        memory = context.get(
            "conversation_memory", {}
        )

        user_facts = memory.get(
            "user_facts", {}
        )

        recent = memory.get(
            "recent_conversation", []
        )

        question_lower = question.lower()

        selected_memory = {}

        # Retrieve personal information
        # only when the question needs it

        if re.search(
            r"\b(my name|about me|remember me)\b",
            question_lower
        ):

            selected_memory["name"] = user_facts.get(
                "name"
            )

        if re.search(
            r"\b(favou?rite colou?r|about me)\b",
            question_lower
        ):

            selected_memory["favorite_color"] = (
                user_facts.get("favorite_color")
            )

        # Retrieve recent context for follow-up
        # questions

        if re.search(
            r"\b(that|it|this|previous|"
            r"earlier|you said|last question)\b",
            question_lower
        ):

            if recent:

                last_turn = recent[-1]

                selected_memory["previous_turn"] = {
                    "user": last_turn["user"][:160],
                    "leafy": last_turn["leafy"][:160]
                }

        if selected_memory:

            prompt += (
                "\nRelevant conversation memory:\n"
                + json.dumps(
                    selected_memory,
                    separators=(",", ":")
                )
                + "\nThese are past conversation details."
                + "\nUse them only when relevant."
                + "\nCurrent plant facts take priority."
                + "\nDo not invent memories."
            )

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "temperature": 0.0,
                "num_ctx": 2048,
                "num_predict": max_tokens,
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
