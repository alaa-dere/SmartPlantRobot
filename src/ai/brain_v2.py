import time

from src.ai.plant_state import PlantStateEngine
from src.ai.decision_engine import DecisionEngine
from src.ai.context_builder import ContextBuilder
from src.ai.llm_engine import LLMEngine
from src.ai.intent_detector import IntentDetector
from src.ai.grounded_response import GroundedResponseEngine


class LeafyBrain:

    def __init__(self):

        self.plant_engine = PlantStateEngine()
        self.decision_engine = DecisionEngine()
        self.context_builder = ContextBuilder()

        self.llm = LLMEngine(model="leafy:v3")

        self.intent_detector = IntentDetector()
        self.grounded = GroundedResponseEngine()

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

    def chat(self, question, conditions):

        start = time.perf_counter()

        context = self.think(conditions)

        intent = self.intent_detector.detect(
            question
        )

        print("\n[DETECTED INTENT]", intent)

        direct_answer = self.grounded.answer(
            intent,
            context
        )

        if direct_answer is not None:

            print("[AI ROUTE] FAST PATH")

            result = {
                "success": True,
                "answer": direct_answer,
                "model": "RULE_BASED",
                "route": "FAST_PATH",
                "response_seconds": round(
                    time.perf_counter() - start, 6
                )
            }

        else:

            print("[AI ROUTE] LLM PATH")

            result = self.llm.ask(
                question,
                context,
                mode=intent
            )

            result["route"] = "LLM_PATH"

        return {
            "question": question,
            "intent": intent,
            "context": context,
            "response": result
        }
