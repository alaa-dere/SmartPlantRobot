from src.ai.plant_state import PlantStateEngine
from src.ai.decision_engine import DecisionEngine
from src.ai.context_builder import ContextBuilder
from src.ai.llm_engine import LLMEngine


class LeafyBrain:

    def __init__(self):

        self.plant_engine = PlantStateEngine()

        self.decision_engine = DecisionEngine()

        self.context_builder = ContextBuilder()

        self.llm = LLMEngine(
            model="leafy:v3"
        )

    def think(self, conditions):

        plant_state = self.plant_engine.analyze(
            conditions
        )

        decision = self.decision_engine.evaluate(
            plant_state
        )

        context = self.context_builder.build(
            plant_state=plant_state,
            decision=decision,
            source="SIMULATED"
        )

        return context

    def chat(self, question, conditions):

        context = self.think(conditions)

        result = self.llm.ask(
            question,
            context
        )

        return {
            "question": question,
            "context": context,
            "response": result
        }
