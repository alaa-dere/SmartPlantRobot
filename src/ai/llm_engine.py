import json
import time
import re
import os
import urllib.request

from src.ai.response_budget import ResponseBudget

from src.ai.answer_quality import AnswerQuality

from src.ai.conversation_context import ConversationContext

from src.system.task_guard import (
    ai_task_guard,
    TaskBlockedError
)


class LLMEngine:

    SYSTEM = (
        "You are Leafy, a friendly robotic Pothos plant. "
        "Speak English in first person. "
        "Leafy is your name, not the user's. "
        "Be warm, playful and accurate. "
        "Answer directly in 1 or 2 short sentences. "
        "Never invent sensor readings, memories, "
        "visual observations or completed actions. "
        "Missing data is unknown. "
        "Do not diagnose disease. "
        "Return only the spoken reply."
    )

    def __init__(self, model="leafy:v3"):

        self.model = model
        self.conversation_context = ConversationContext()

        self.api_url = (
            "http://127.0.0.1:11434/api/generate"
        )

        self.num_threads = int(
            os.environ.get("LEAFY_AI_THREADS", "2")
        )

    # =====================================
    # REMOVE EMPTY CONTEXT VALUES
    # =====================================

    def clean_context(self, value):

        if isinstance(value, dict):

            result = {}

            for key, item in value.items():

                cleaned = self.clean_context(item)

                if cleaned not in (None, {}, []):
                    result[key] = cleaned

            return result

        if isinstance(value, list):

            return [
                self.clean_context(item)
                for item in value
            ]

        return value

    # =====================================
    # COMPACT PLANT CONTEXT
    # =====================================

    def compact_context(self, context):

        decision = context.get("decision") or {}

        compact = {

            "source":
                context.get("data_source"),

            "state":
                context.get("current_condition"),

            "environment":
                context.get("environment"),

            "measurements":
                context.get("sensor_values"),

            "needs":
                context.get("needs"),

            "problems":
                context.get("problems"),

            "watering":
                context.get("watering_assessment"),

            "primary_action":
                decision.get("primary_action"),

            "blocked_actions":
                decision.get("blocked_actions"),

            "completed_actions":
                context.get("completed_actions"),

            "vision":
                context.get("vision_observation"),

            "species":
                (context.get("plant_profile") or {})
                .get("species")
        }

        return self.clean_context(compact)

    # =====================================
    # CONVERSATION MEMORY
    # =====================================

    def select_memory(self, question, context):

        memory = context.get(
            "conversation_memory"
        ) or {}

        facts = memory.get("user_facts") or {}
        recent = memory.get(
            "recent_conversation"
        ) or []

        selected = {}

        text = question.lower()

        if facts.get("name"):
            selected["user_name"] = facts["name"]

        if re.search(
            r"\b(color|colour|about me)\b",
            text
        ):

            if facts.get("favorite_color"):

                selected["favorite_color"] = (
                    facts["favorite_color"]
                )

        if re.search(
            r"\b(that|this|it|earlier|previous|"
            r"again|remember|you said|last)\b",
            text
        ):

            if recent:

                selected["recent"] = [

                    {
                        "user": item["user"][:160],
                        "leafy": item["leafy"][:160]
                    }

                    for item in recent[-2:]
                ]

        followup = self.conversation_context.select(
            question,
            context
        )

        if followup:
            selected["recent"] = followup

        elif "recent" in selected:
            selected.pop("recent")

        return selected

    # =====================================
    # QUESTION CONTEXT
    # =====================================

    def is_plant_question(self, question):

        text = question.lower()

        return bool(re.search(
            r"\b(soil|water|watering|thirsty|"
            r"temperature|humidity|sunlight|"
            r"leaves|leaf|tank|sensor|camera|"
            r"plant|health|light|pothos|"
            r"your condition)\b",
            text
        ))

    # =====================================
    # PROMPT GENERATION
    # =====================================

    def build_prompt(
        self,
        question,
        context,
        mode
    ):

        if mode == "KNOWLEDGE":

            facts = "\n".join(

                item["content"]

                for item in context.get(
                    "retrieved_knowledge", []
                )
            )

            return (
                "Use only these reference facts:\n"
                + facts
                + "\nQuestion: "
                + question
                + "\nAnswer briefly without adding facts."
            )

        memory = self.select_memory(
            question,
            context
        )

        parts = []

        if mode == "SOCIAL":

            parts.append(
                "Talk naturally as Leafy. "
                "Playful robot emotions are allowed. "
                "Fiction is allowed when requested."
            )

            if "story" in question.lower():

                parts.append(
                    "Tell a complete mini-story "
                    "in 2 short sentences."
                )

        else:

            if self.is_plant_question(question):

                compact = self.compact_context(
                    context
                )

                parts.append(
                    "Verified plant context: "
                    + json.dumps(
                        compact,
                        separators=(",", ":")
                    )
                )

            else:

                parts.append(
                    "Answer the general question accurately. "
                    "If unsure, say so."
                )

        if memory:

            parts.append(
                "Known user information: "
                + json.dumps(
                    memory,
                    separators=(",", ":")
                )
            )

        instruction = (
            self.conversation_context.instruction(
                question,
                context
            )
        )

        if instruction:
            parts.append(instruction)

        parts.append("Question: " + question)

        return "\n".join(parts)

    # =====================================
    # GENERATION
    # =====================================

    def ask(
        self,
        question,
        context,
        mode="GENERAL"
    ):

        mode = self.conversation_context.resolve_mode(
            question,
            context,
            mode
        )

        prompt = self.build_prompt(
            question,
            context,
            mode
        )

        temperature = 0.1
        max_tokens = 48

        if mode == "KNOWLEDGE":

            temperature = 0.0
            max_tokens = 48

        elif mode == "SOCIAL":

            temperature = 0.3
            max_tokens = 45

            if re.search(
                r"\b(story|joke|poem|another)\b",
                question.lower()
            ):

                temperature = 0.65
                max_tokens = 75

        max_tokens = ResponseBudget.get(
            question,
            mode
        )

        if max_tokens >= 80:

            prompt += (
                "\nAnswer all parts of the question. "
                "For comparisons, cover both subjects. "
                "Be concise and finish your answer."
            )

        print("[RESPONSE BUDGET]", max_tokens)

        payload = {

            "model": self.model,

            "system": self.SYSTEM,

            "prompt": prompt,

            "stream": False,

            "keep_alive": "30m",

            "options": {

                "temperature": temperature,

                "num_ctx": 2048,

                "num_thread": self.num_threads,

                "num_predict": max_tokens,

                "seed": -1 if temperature >= 0.6 else 42
            }
        }

        request = urllib.request.Request(

            self.api_url,

            data=json.dumps(payload).encode(
                "utf-8"
            ),

            headers={
                "Content-Type": "application/json"
            },

            method="POST"
        )

        start = time.perf_counter()

        print("[LLM MODE]", mode)
        print("[LLM THREADS]", self.num_threads)

        print(
            "[SYSTEM CHARS]",
            len(self.SYSTEM)
        )

        print(
            "[PROMPT CHARS]",
            len(prompt)
        )

        try:

            with ai_task_guard.protect("OLLAMA"):

                print("[PROTECTION] OLLAMA: ALLOWED")

                with urllib.request.urlopen(
                    request,
                    timeout=180
                ) as response:

                    result = json.load(response)

            answer = result.get(
                "response", ""
            ).strip()

            answer = AnswerQuality.clean(
                answer,
                result.get("done_reason")
            )

            if not answer:

                raise ValueError(
                    "Empty or incomplete model response"
                )

            metrics = {

                "load_seconds": round(
                    result.get(
                        "load_duration", 0
                    ) / 1e9, 2
                ),

                "prompt_seconds": round(
                    result.get(
                        "prompt_eval_duration", 0
                    ) / 1e9, 2
                ),

                "generation_seconds": round(
                    result.get(
                        "eval_duration", 0
                    ) / 1e9, 2
                ),

                "prompt_tokens": result.get(
                    "prompt_eval_count", 0
                ),

                "generated_tokens": result.get(
                    "eval_count", 0
                ),

                "done_reason": result.get(
                    "done_reason"
                )
            }

            print("\n[AI PERFORMANCE]")

            print(
                json.dumps(
                    metrics,
                    indent=2
                )
            )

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

        except TaskBlockedError as error:

            print(
                "[PROTECTION] OLLAMA BLOCKED:",
                error
            )

            return {

                "success": False,

                "answer": (
                    "I need a little break to "
                    "protect my computer."
                ),

                "error": str(error)
            }

        except Exception as error:

            print(
                "[LLM ERROR]",
                repr(error)
            )

            return {

                "success": False,

                "answer": (
                    "Sorry, I can't answer right now."
                ),

                "error": str(error)
            }
