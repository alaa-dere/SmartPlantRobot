import json
from pathlib import Path

from src.ai.critical_knowledge import CriticalKnowledgeEngine
from src.ai.knowledge_reasoning import KnowledgeReasoningEngine
from src.ai.conversation_context import ConversationContext
from src.ai.knowledge_retriever import KnowledgeRetriever
from src.ai.response_validator import ResponseValidator
from src.ai.repetition_detector import RepetitionDetector


entries = json.loads(
    Path(
        "data/knowledge/plant_knowledge.json"
    ).read_text()
)

critical = CriticalKnowledgeEngine()
reasoning = KnowledgeReasoningEngine()
context = ConversationContext()
retriever = KnowledgeRetriever()
validator = ResponseValidator()


tests = [

    (
        "Knowledge base size",
        len(entries) == 32
    ),

    (
        "Cat toxicity detection",
        critical.detect(
            "Is Pothos poisonous to cats?"
        ) == "KB020"
    ),

    (
        "Dog toxicity detection",
        critical.detect(
            "Is Pothos safe for dogs?"
        ) == "KB020"
    ),

    (
        "Toxicity answer is grounded",
        "is toxic" in critical.answer(
            "Is Pothos poisonous to cats?",
            entries
        )["answer"]
    ),

    (
        "Pet ingestion guidance",
        "veterinarian" in critical.answer(
            "My cat ate Pothos.",
            entries
        )["answer"]
    ),

    (
        "General questions unaffected",
        critical.answer(
            "What is a microcontroller?",
            entries
        ) is None
    ),

    (
        "Natural yellowing reasoning",
        reasoning.answer(
            "How can I distinguish natural and "
            "unnatural yellowing in Pothos?",
            entries
        ) is not None
    ),

    (
        "Wet soil reasoning",
        reasoning.answer(
            "If your leaves turn yellow "
            "and your soil is wet",
            entries
        ) is not None
    ),

    (
        "Dry soil reasoning",
        reasoning.answer(
            "If your leaves turn yellow "
            "and your soil is dry",
            entries
        ) is not None
    ),

    (
        "Additional example context",
        context.is_followup(
            "Give me another example."
        )
    ),

    (
        "Direct sunlight retrieval",
        retriever.retrieve(
            "Can direct sunlight damage Pothos?",
            top_k=1
        )[0]["id"] in ("KB012", "KB024")
    ),

    (
        "Reject false toxicity claim",
        not validator.validate(
            "Pothos is not poisonous to cats.",
            {},
            question="Is Pothos poisonous to cats?"
        )["valid"]
    ),

    (
        "Detect repetition",
        RepetitionDetector.is_repeated(
            "Sure! Why did the plant go to the doctor?",
            "Why did the plant go to the doctor?"
        )
    ),

    (
        "Keep different creative answers",
        not RepetitionDetector.is_repeated(
            "Why did the tomato turn red?",
            "Why did the plant go to the doctor?"
        )
    )
]


passed = 0

for name, result in tests:

    print(name, ":", "PASS" if result else "FAIL")

    passed += bool(result)

print(f"\nRESULT: {passed}/{len(tests)} PASS")

assert passed == len(tests)
