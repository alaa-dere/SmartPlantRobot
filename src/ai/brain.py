import time
import re

from src.ai.repetition_detector import RepetitionDetector
from src.ai.conversation_context import ConversationContext

from src.ai.question_normalizer import QuestionNormalizer

from src.ai.plant_state import PlantStateEngine
from src.ai.decision_engine import DecisionEngine
from src.ai.context_builder import ContextBuilder
from src.ai.llm_engine import LLMEngine
from src.ai.identity_engine import IdentityEngine
from src.ai.intent_detector import IntentDetector
from src.ai.grounded_response import GroundedResponseEngine
from src.ai.response_composer import ResponseComposer
from src.ai.response_validator import ResponseValidator
from src.ai.conversation_memory import ConversationMemory
from src.ai.knowledge_router import KnowledgeRouter
from src.ai.knowledge_answer import KnowledgeAnswerEngine
from src.ai.critical_knowledge import CriticalKnowledgeEngine
from src.ai.knowledge_reasoning import KnowledgeReasoningEngine
from src.ai.visual_context import VisualContext
from src.ai.visual_response import VisualResponseEngine


class LeafyBrain:

    def __init__(self):

        self.plant_engine = PlantStateEngine()
        self.decision_engine = DecisionEngine()
        self.context_builder = ContextBuilder()

        self.llm = LLMEngine(model="leafy:v3")
        self.identity = IdentityEngine()
        self.conversation_context = ConversationContext()

        self.intent_detector = IntentDetector()
        self.grounded = GroundedResponseEngine()

        self.composer = ResponseComposer()
        self.validator = ResponseValidator()

        self.memory = ConversationMemory(max_turns=12)

        self.knowledge_router = KnowledgeRouter()
        self.knowledge_answer = KnowledgeAnswerEngine()
        self.critical_knowledge = CriticalKnowledgeEngine()
        self.knowledge_reasoning = KnowledgeReasoningEngine()

        self.visual_context = VisualContext()
        self.visual_response = VisualResponseEngine()

    # ==========================================
    # PLANT INTELLIGENCE
    # ==========================================

    def think(
        self,
        conditions,
        sensor_values=None,
        source="SIMULATED"
    ):

        plant_state = self.plant_engine.analyze(
            conditions
        )

        decision = self.decision_engine.evaluate(
            plant_state
        )

        return self.context_builder.build(
            plant_state=plant_state,
            decision=decision,
            sensor_values=sensor_values,
            source=source
        )

    # ==========================================
    # CONVERSATION
    # ==========================================

    def chat(
        self,
        question,
        conditions,
        sensor_values=None,
        source="SIMULATED"
    ):

        question = QuestionNormalizer.normalize(question)

        start = time.perf_counter()

        context = self.think(
            conditions=conditions,
            sensor_values=sensor_values,
            source=source
        )

        intents = self.intent_detector.detect_multiple(
            question
        )

        unique_intents = []
        seen_questions = set()

        for item in intents:

            key = (
                item["question"]
                .lower()
                .strip(" ?!.")
            )

            key = " ".join(key.split())

            if key in seen_questions:

                print(
                    "[DUPLICATE QUESTION SKIPPED]",
                    item["question"]
                )

                continue

            seen_questions.add(key)
            unique_intents.append(item)

        intents = unique_intents

        answers = []
        routes = []
        errors = []
        sources = []

        for item in intents:

            sub_question = item["question"]
            intent = item["intent"]

            print("\n[QUESTION]", sub_question)
            print("[DETECTED INTENT]", intent)

            # ==================================
            # EXTRACT USER FACTS
            # ==================================

            identity_answer = self.identity.answer(
                sub_question
            )

            if identity_answer is not None:

                print("[AI ROUTE] IDENTITY PATH")

                answers.append(identity_answer)
                routes.append("IDENTITY_PATH")
                continue

            previous_facts = self.memory.user_facts.copy()

            self.memory.extract_facts(sub_question)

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

                if current_facts.get("age") != previous_facts.get("age"):

                    age = current_facts["age"]

                    answers.append(
                        f"I'll remember that you told me you are {age} years old."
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
            # VISUAL PATH
            # ==================================

            critical = self.critical_knowledge.answer(
                sub_question,
                self.knowledge_router.retriever.entries
            )

            if critical is not None:

                print("[AI ROUTE] CRITICAL KNOWLEDGE PATH")

                answers.append(critical["answer"])
                routes.append("CRITICAL_KNOWLEDGE_PATH")

                if critical["source"] not in sources:
                    sources.append(critical["source"])

                continue

            reasoning = self.knowledge_reasoning.answer(
                sub_question,
                self.knowledge_router.retriever.entries
            )

            if reasoning is not None:

                print("[AI ROUTE] KNOWLEDGE REASONING PATH")

                answers.append(reasoning["answer"])
                routes.append("KNOWLEDGE_REASONING_PATH")

                for source in reasoning["sources"]:

                    if source not in sources:
                        sources.append(source)

                continue

            visual_intent = self.visual_response.detect(
                sub_question
            )

            if visual_intent is not None:

                print("[AI ROUTE] VISUAL PATH")
                print("[VISUAL INTENT]", visual_intent)

                try:
                    vision = self.visual_context.get_context()

                    visual_answer = self.visual_response.answer(
                        visual_intent,
                        vision
                    )

                except Exception as error:

                    print("[VISUAL ERROR]", error)

                    visual_answer = (
                        "I cannot access my saved visual "
                        "health data right now."
                    )

                if visual_answer is not None:

                    answers.append(visual_answer)
                    routes.append("VISUAL_PATH")
                    continue

            # ==================================
            # KNOWLEDGE / RAG PATH
            # ==================================

            knowledge_result = (
                self.knowledge_router.route(
                    sub_question
                )
            )

            if knowledge_result is not None:

                print("[AI ROUTE] RAG PATH")

                knowledge = knowledge_result["knowledge"]

                direct_knowledge = self.knowledge_answer.answer(
                    sub_question,
                    knowledge
                )

                if direct_knowledge is not None:

                    print("[RAG] DIRECT SOURCE ANSWER")

                    answers.append(direct_knowledge)
                    routes.append("RAG_DIRECT_PATH")

                    entry = knowledge[0]

                    source = {
                        "topic": entry["topic"],
                        "source": entry["source"],
                        "url": entry["url"]
                    }

                    if source not in sources:
                        sources.append(source)

                    continue

                for entry in knowledge:

                    print(
                        "[RETRIEVED]",
                        entry["topic"],
                        "| Score:",
                        entry["score"]
                    )

                llm_context = {
                    **context,
                    "retrieved_knowledge": knowledge
                }

                result = self.llm.ask(
                    sub_question,
                    llm_context,
                    mode="KNOWLEDGE"
                )

                validation = self.validator.validate(
                    answer=result["answer"],
                    context=context,
                    intent="KNOWLEDGE",
                    question=sub_question
                )

                if result["success"] and validation["valid"]:

                    print("[VALIDATION] ACCEPTED")

                    answers.append(
                        validation["answer"]
                    )

                else:

                    print("[RAG] USING SOURCE FACTS")
                    print(
                        "[RAG VIOLATIONS]",
                        validation["violations"]
                    )

                    if not result["success"]:
                        print(
                            "[LLM ERROR]",
                            result.get("error")
                        )

                    answers.append(
                        " ".join(
                            entry["content"]
                            for entry in knowledge
                        )
                    )

                for entry in knowledge:

                    source = {
                        "topic": entry["topic"],
                        "source": entry["source"],
                        "url": entry["url"]
                    }

                    if source not in sources:
                        sources.append(source)

                routes.append("RAG_PATH")
                continue

            # ==================================
            # FAST PATH
            # ==================================

            contextual_followup = (
                intent == "PRIMARY_ACTION"
                and self.conversation_context.is_followup(
                    sub_question
                )
                and bool(
                    self.conversation_context.select(
                        sub_question,
                        {
                            "conversation_memory":
                                self.memory.get_context()
                        }
                    )
                )
            )

            if contextual_followup:

                print("[CONTEXT] Contextual recommendation")

                direct_answer = None

            else:

                direct_answer = self.grounded.answer(
                    intent,
                    context
                )

            if direct_answer is not None:

                print("[AI ROUTE] FAST PATH")

                answers.append(direct_answer)
                routes.append("FAST_PATH")
                continue

            # ==================================
            # LLM PATH
            # ==================================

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

            wants_new_content = bool(
                re.search(
                    r"\b(another|different|one more)\b",
                    sub_question.lower()
                )
            )

            recent = self.memory.get_context().get(
                "recent_conversation", []
            )

            previous_answers = [
                turn["leafy"]
                for turn in recent[-3:]
            ]

            repeated = (
                result["success"]
                and wants_new_content
                and any(
                    RepetitionDetector.is_repeated(
                        result["answer"],
                        previous
                    )
                    for previous in previous_answers
                )
            )

            if repeated:

                print("[REPETITION] RETRY ONCE")

                retry = self.llm.ask(
                    sub_question
                    + ". Use a completely different example "
                      "or idea from your previous response.",
                    llm_context,
                    mode=intent
                )

                if retry["success"] and not any(
                    RepetitionDetector.is_repeated(
                        retry["answer"],
                        previous
                    )
                    for previous in previous_answers
                ):

                    result = retry

                else:

                    result = {
                        "success": False,
                        "answer": (
                            "I couldn't think of a different "
                            "one right now."
                        ),
                        "error": "REPEATED_RESPONSE"
                    }

            validation = self.validator.validate(
                answer=result["answer"],
                context=context,
                intent=intent,
                question=sub_question
            )

            if not result["success"]:

                print(
                    "[LLM ERROR]",
                    result.get("error", "Unknown error")
                )

                print("[GENERATION] FAILED")

            elif validation["valid"]:

                print("[VALIDATION] ACCEPTED")

            else:

                print("[VALIDATION] REJECTED")

                print(
                    "[VIOLATIONS]",
                    validation["violations"]
                )

            answers.append(validation["answer"])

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
            "sources": sources,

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