from src.ai.conversation_context import ConversationContext
from src.ai.answer_quality import AnswerQuality
from src.ai.intent_detector import IntentDetector
from src.ai.grounded_response import GroundedResponseEngine


context_engine = ConversationContext()

memory = {

    "conversation_memory": {

        "recent_conversation": [

            {
                "user": "What is photosynthesis?",
                "leafy": "Plants use light energy."
            },

            {
                "user": "What is a microcontroller?",
                "leafy": "A small computer on a chip."
            }
        ]
    }
}


active = context_engine.select(
    "How does it work?",
    memory
)

creative_memory = {

    "conversation_memory": {

        "recent_conversation": [

            {
                "user": "Tell me a joke.",
                "leafy": "A funny plant joke."
            }
        ]
    }
}


tests = [

    (
        "Detect technical followup",
        context_engine.is_followup(
            "How does it work?"
        )
    ),

    (
        "Detect recommendation followup",
        context_engine.is_followup(
            "What would you recommend?"
        )
    ),

    (
        "Detect hypothetical followup",
        context_engine.is_followup(
            "What if your soil is dry instead?"
        )
    ),

    (
        "Ignore unrelated old topic",
        len(active) == 1
    ),

    (
        "Preserve current technical topic",
        "microcontroller" in active[0]["user"]
    ),

    (
        "Resolve creative followup",
        context_engine.resolve_mode(
            "Tell me another one.",
            creative_memory,
            "GENERAL"
        ) == "SOCIAL"
    ),

    (
        "Request different creative content",
        "Do not repeat" in context_engine.instruction(
            "Tell me another one.",
            creative_memory
        )
    ),

    (
        "Clean speaker prefix",
        AnswerQuality.clean(
            "Leafy: Hello!"
        ) == "Hello!"
    ),

    (
        "Remove incomplete ending",
        AnswerQuality.clean(
            "Plants need light. The energy",
            "length"
        ) == "Plants need light."
    ),

    (
        "Reject fully incomplete response",
        AnswerQuality.clean(
            "The plant needs",
            "length"
        ) is None
    ),

    (
        "Detect exact soil measurement",
        IntentDetector().detect(
            "What is your exact soil moisture percentage?"
        ) == "SOIL_MOISTURE_VALUE"
    ),

    (
        "Do not invent soil percentage",
        "don't have" in GroundedResponseEngine().answer(
            "SOIL_MOISTURE_VALUE",
            {}
        )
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
