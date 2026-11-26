import time

from src.ai.plant_state import PlantStateEngine
from src.ai.decision_engine import DecisionEngine
from src.ai.context_builder import ContextBuilder
from src.ai.llm_engine import LLMEngine
from src.ai.intent_detector import IntentDetector
from src.ai.grounded_response import GroundedResponseEngine
from src.ai.response_composer import ResponseComposer
from src.ai.response_validator import ResponseValidator
from src.ai.conversation_memory import ConversationMemory


class LeafyBrain:

    def __init__(self):

        self.plant_engine = PlantStateEngine()
        self.decision_engine = DecisionEngine()
        self.context_builder = ContextBuilder()

        self.llm = LLMEngine(model="leafy:v3")

        self.intent_detector = IntentDetector()
        self.grounded = GroundedResponseEngine()

        self.composer = ResponseComposer()
        self.validator = ResponseValidator()

        self.memory = ConversationMemory(max_turns=4)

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
    # CONVERSATION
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

            # ==================================
            # EXTRACT USER FACTS
            # ==================================

            previous_facts = self.memory.user_facts.copy()

            self.memory.extract_facts(
                sub_question
            )

            current_facts = self.memory.user_facts

            if current_facts != previous_facts:

                print("[MEMORY] USER FACT UPDATED")

                if current_facts.get("name") != previous_facts.get("name"):

                    name = current_facts["name"]

                    answers.append(
                        f"Nice to meet you, {name}!"
                    )

                    routes.append("MEMORY_PATH")
                    continue

                if current_facts.get("favorite_color") != previous_facts.get("favorite_color"):

                    color = current_facts["favorite_color"]

                    answers.append(
                        f"I'll remember that your favorite color is {color}!"
                    )

                    routes.append("MEMORY_PATH")
                    continue

            # ==================================
            # MEMORY PATH
            # ==================================

            memory_answer = self.memory.recall(
                sub_question
            )

            if memory_answer is not None:

                print("[AI ROUTE] MEMORY PATH")

                answers.append(memory_answer)
                routes.append("MEMORY_PATH")

                continue

            # ==================================
            # FAST PATH
            # ==================================

            direct_answer = self.grounded.answer(
                intent,
                context
            )

            if direct_answer is not None:

                print("[AI ROUTE] FAST PATH")

                answers.append(direct_answer)
                routes.append("FAST_PATH")

            # ==================================
            # LLM PATH
            # ==================================

            else:

                print("[AI ROUTE] LLM PATH")

                llm_context = {
                    **context,

                    "conversation_memory":
                        self.memory.get_context()
                }

                result = self.llm.ask(
                    sub_question,
                    llm_context,
                    mode=intent
                )

                validation = self.validator.validate(
                    answer=result["answer"],
                    context=context,
                    intent=intent,
                    question=sub_question
                )

                if validation["valid"]:

                    print("[VALIDATION] ACCEPTED")

                else:

                    print("[VALIDATION] REJECTED")
                    print(
                        "[VIOLATIONS]",
                        validation["violations"]
                    )

                answers.append(
                    validation["answer"]
                )

                routes.append("LLM_PATH")

                if not result["success"]:

                    errors.append(
                        result.get(
                            "error",
                            "Unknown error"
                        )
                    )

        # ======================================
        # COMPOSE RESPONSE
        # ======================================

        final_answer = self.composer.compose(
            answers
        )

        if routes and all(r == routes[0] for r in routes):

            final_route = routes[0]

        else:

            final_route = "HYBRID_PATH"

        # ======================================
        # UPDATE MEMORY
        # ======================================

        if not errors:

            self.memory.remember(
                question,
                final_answer
            )

        # ======================================
        # FINAL RESPONSE
        # ======================================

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