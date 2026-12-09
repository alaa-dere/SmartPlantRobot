import json

from src.ai.visual_context import VisualContext


visual = VisualContext()

context = visual.get_context()

print("\n===== LEAFY VISUAL AI CONTEXT =====\n")

print(
    json.dumps(
        context,
        indent=4
    )
)

print("\nVISUAL CONTEXT TEST COMPLETED")
