import json
import ast

from pathlib import Path
from src.ai.conversation_context import ConversationContext
from src.ai.response_budget import ResponseBudget
from src.ai.critical_knowledge import CriticalKnowledgeEngine


context = ConversationContext()

entries = json.loads(
    Path("data/knowledge/plant_knowledge.json")
    .read_text()
)

critical = CriticalKnowledgeEngine()

brain_code = Path(
    "src/ai/brain.py"
).read_text()

tree = ast.parse(brain_code)

regex_found = any(
    isinstance(node, ast.Constant)
    and node.value == r"\b(another|different|one more)\b"
    for node in ast.walk(tree)
)

tests = [

    (
        "Give an example",
        context.is_followup(
            "Give an example."
        )
    ),

    (
        "Give me one more example",
        context.is_followup(
            "Give me one more example."
        )
    ),

    (
        "Flexible example request",
        context.is_followup(
            "Could you provide another example?"
        )
    ),

    (
        "Contextual recommendation",
        context.is_followup(
            "What should I do after checking?"
        )
    ),

    (
        "Preserve independent questions",
        not context.is_followup(
            "What is a computer?"
        )
    ),

    (
        "Comparison response budget",
        ResponseBudget.get(
            "What is the difference between RAM and ROM?",
            "GENERAL"
        ) == 100
    ),

    (
        "Simple response budget",
        ResponseBudget.get(
            "What is the capital of Jordan?",
            "GENERAL"
        ) == 48
    ),

    (
        "Story response budget",
        ResponseBudget.get(
            "Tell me a story.",
            "SOCIAL"
        ) == 75
    ),

    (
        "Human toxicity information",
        "mouth and throat" in critical.answer(
            "Is Pothos safe for humans?",
            entries
        )["answer"]
    ),

    (
        "Pet toxicity preserved",
        "toxic to cats and dogs" in critical.answer(
            "Is Pothos poisonous to cats?",
            entries
        )["answer"]
    ),

    (
        "Correct repetition regex in Brain",
        regex_found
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
