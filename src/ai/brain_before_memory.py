import time

from src.ai.plant_state import PlantStateEngine
from src.ai.decision_engine import DecisionEngine
from src.ai.context_builder import ContextBuilder
from src.ai.llm_engine import LLMEngine
from src.ai.intent_detector import IntentDetector
from src.ai.grounded_response import GroundedResponseEngine
from src.ai.response_composer import ResponseComposer


class LeafyBrain:

    def __init__(self):

        self.plant_engine = PlantStateEngine()
        self.decision_engine = DecisionEngine()
        self.context_builder = ContextBuilder()
        self.composer = ResponseComposer()

        self.llm = LLMEngine(model="leafy:v3")

        self.intent_detector = IntentDetector()
        self.grounded = GroundedResponseEngine()

    # ==========================================
    # PLANT INTELLIGENCE
    # ==========================================

    def think(self, conditions):

        plant_state = self.plant_engine.analyze(
            conditions
        )

        decision = self.decision_engine.evaluate(
            plant_state
        )

        return self.context_builder.build(
            plant_state=plant_state,
            decision=decision,
            source="SIMULATED"
        )

    # ==========================================
    # MULTI-INTENT CONVERSATION
    # ==========================================

    def chat(self, question, conditions):

        start = time.perf_counter()

        context = self.think(conditions)

        intents = self.intent_detector.detect_multiple(
            question
        )

        answers = []
        routes = []
        errors = []

        for item in intents:

            sub_question = item["question"]
            intent = item["intent"]

            print("\n[QUESTION]", sub_question)
            print("[DETECTED INTENT]", intent)

            direct_answer = self.grounded.answer(
                intent,
                context
            )

            # FAST PATH
            if direct_answer is not None:

                print("[AI ROUTE] FAST PATH")

                answers.append(direct_answer)
                routes.append("FAST_PATH")

            # LLM PATH
            else:

                print("[AI ROUTE] LLM PATH")

                result = self.llm.ask(
                    sub_question,
                    context,
                    mode=intent
                )

                answers.append(result["answer"])
                routes.append("LLM_PATH")

                if not result["success"]:

                    errors.append(
                        result.get(
                            "error",
                            "Unknown error"
                        )
                    )

        # Combine all answers
        final_answer = self.composer.compose(answers)

        # Determine final route
        if all(r == "FAST_PATH" for r in routes):

            final_route = "FAST_PATH"

        elif all(r == "LLM_PATH" for r in routes):

            final_route = "LLM_PATH"

        else:

            final_route = "HYBRID_PATH"

        # Build final response
        response = {
            "success": not errors,
            "answer": final_answer,
            "route": final_route,
            "response_seconds": round(
                time.perf_counter() - start,
                6
            )
        }

        if errors:

            response["error"] = "; ".join(errors)

        return {
            "question": question,
            "intent": intents[0]["intent"],
            "intents": intents,
            "context": context,
            "response": response
        }