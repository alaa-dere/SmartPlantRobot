from src.ai.question_normalizer import QuestionNormalizer
from src.ai.intent_detector import IntentDetector
from src.ai.visual_response import VisualResponseEngine
from src.ai.knowledge_answer import KnowledgeAnswerEngine
from src.ai.llm_engine import LLMEngine


normalizer = QuestionNormalizer()
detector = IntentDetector()
visual = VisualResponseEngine()
knowledge = KnowledgeAnswerEngine()
llm = LLMEngine()

tests = [

    (
        "Remove unchecked checkbox",
        normalizer.normalize(
            "[ ] Are you getting better?"
        ) == "Are you getting better?"
    ),

    (
        "Remove checked checkbox",
        normalizer.normalize(
            "[x] Who are you?"
        ) == "Who are you?"
    ),

    (
        "Remove list numbering",
        normalizer.normalize(
            "1. Who are you?"
        ) == "Who are you?"
    ),

    (
        "Social greeting",
        detector.detect(
            "How are you today?"
        ) == "SOCIAL"
    ),

    (
        "Social affection",
        detector.detect(
            "Do you like me?"
        ) == "SOCIAL"
    ),

    (
        "Preserve thirst detection",
        detector.detect(
            "Are you thirsty?"
        ) == "WATER_NEED"
    ),

    (
        "Visual trend after normalization",
        visual.detect(
            normalizer.normalize(
                "[ ] Are you getting better?"
            )
        ) == "HEALTH_TREND"
    ),

    (
        "General question compact prompt",
        len(llm.build_prompt(
            "Why is the sky blue?",
            {},
            "GENERAL"
        )) < 200
    ),

    (
        "Direct knowledge answer",
        knowledge.answer(
            "What is photosynthesis?",
            [{
                "score": 7,
                "content": "Plants use light energy."
            }]
        ) == "Plants use light energy."
    ),

    (
        "Reject weak knowledge match",
        knowledge.answer(
            "What is photosynthesis?",
            [{
                "score": 2,
                "content": "Unrelated information."
            }]
        ) is None
    )
]


passed = 0

for name, result in tests:

    print(
        name,
        ":",
        "PASS" if result else "FAIL"
    )

    passed += bool(result)

print(f"\nRESULT: {passed}/{len(tests)} PASS")

assert passed == len(tests)
