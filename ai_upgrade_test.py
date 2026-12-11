import tempfile

from pathlib import Path

from src.ai.identity_engine import IdentityEngine
from src.ai.conversation_memory import ConversationMemory
from src.ai.visual_response import VisualResponseEngine
from src.ai.system_prompt import LEAFY_SYSTEM_PROMPT


identity = IdentityEngine()
visual = VisualResponseEngine()

tests = [

    (
        "Robot identity",
        "Leafy" in identity.answer("Who are you?")
    ),

    (
        "Robot name",
        "Leafy" in identity.answer("What is your name?")
    ),

    (
        "Plant species",
        "Pothos" in identity.answer(
            "What kind of plant are you?"
        )
    ),

    (
        "Creative question remains available to LLM",
        identity.answer("Tell me a joke") is None
    ),

    (
        "Do not confuse user identity",
        identity.answer("What is my name?") is None
    ),

    (
        "Improving health",
        visual.detect(
            "Are you getting better?"
        ) == "HEALTH_TREND"
    ),

    (
        "Declining health",
        visual.detect(
            "Are you getting worse?"
        ) == "HEALTH_TREND"
    ),

    (
        "Leaf color",
        visual.detect(
            "Are your leaves green?"
        ) == "LEAF_COLOR"
    ),

    (
        "Health warnings",
        visual.detect(
            "Do you have any warnings?"
        ) == "HEALTH_ALERTS"
    ),

    (
        "Fiction is not visual data",
        visual.detect(
            "Imagine your leaves are yellow"
        ) is None
    ),

    (
        "System prompt contains species",
        "Pothos" in LEAFY_SYSTEM_PROMPT
    )
]


with tempfile.TemporaryDirectory() as folder:

    path = Path(folder) / "memory.json"

    memory = ConversationMemory()
    memory.memory_path = path
    memory.history.clear()
    memory.user_facts.clear()

    memory.extract_facts("My name is Alaa")
    memory.extract_facts("My favorite color is blue")

    memory.remember(
        "What is photosynthesis?",
        "Plants use light energy."
    )

    tests.append((
        "Recall user name",
        memory.recall("What is my name?")
        == "Your name is Alaa!"
    ))

    tests.append((
        "Recall previous question",
        "photosynthesis" in memory.recall(
            "What did I just ask you?"
        )
    ))

    restored = ConversationMemory()
    restored.memory_path = path
    restored.history.clear()
    restored.user_facts.clear()
    restored.load()

    tests.append((
        "Persistent name",
        restored.user_facts.get("name") == "Alaa"
    ))

    tests.append((
        "Persistent color",
        restored.user_facts.get("favorite_color") == "blue"
    ))

    tests.append((
        "Persistent conversation",
        len(restored.history) == 1
    ))

    restored.extract_facts(
        "My favorite color is green"
    )

    tests.append((
        "Update personal facts",
        restored.user_facts.get("favorite_color")
        == "green"
    ))


print("\n===== LEAFY AI UPGRADE TESTS =====\n")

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
