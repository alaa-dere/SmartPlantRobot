import re
from collections import deque
from datetime import datetime, timezone


class ConversationMemory:

    def __init__(self, max_turns=4):

        self.history = deque(maxlen=max_turns)

        self.user_facts = {}

    # =====================================
    # EXTRACT USER FACTS
    # =====================================

    def extract_facts(self, text):

        name_match = re.fullmatch(
            r"\s*my name is\s+"
            r"([A-Za-z]+(?:[ -][A-Za-z]+){0,2})"
            r"[.!]?\s*",
            text,
            re.IGNORECASE
        )

        if name_match:

            name = name_match.group(1).title()

            self.user_facts["name"] = name

        color_match = re.fullmatch(
            r"\s*my favou?rite colou?r is\s+"
            r"([A-Za-z]+(?: [A-Za-z]+){0,2})"
            r"[.!]?\s*",
            text,
            re.IGNORECASE
        )

        if color_match:

            color = color_match.group(1).lower()

            self.user_facts["favorite_color"] = color

    # =====================================
    # STORE CONVERSATION
    # =====================================

    def remember(self, question, answer):

        self.history.append({
            "user": question,
            "leafy": answer,

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat()
        })

    # =====================================
    # RETRIEVE MEMORY
    # =====================================

    def get_context(self):

        return {
            "user_facts": self.user_facts.copy(),

            "recent_conversation": [
                {
                    "user": item["user"],
                    "leafy": item["leafy"]
                }
                for item in self.history
            ]
        }

    # =====================================
    # DIRECT MEMORY ANSWERS
    # =====================================

    def recall(self, question):

        text = question.lower().strip()
        text = text.replace("’", "'")

                # Personalized greeting
        if re.fullmatch(
            r"(?:can you |could you |please )?"
            r"greet me (?:using|by|with) my name[?!.]?",
            text
        ):

            name = self.user_facts.get("name")

            if name:
                return f"Hello, {name}! I'm happy to see you!"

            return (
                "I'd love to greet you by name, "
                "but I don't know your name yet."
            )

        if re.search(
            r"what is my name"
            r"|what's my name"
            r"|do you remember my name"
            r"|do you know my name",
            text
        ):

            name = self.user_facts.get("name")

            if name:
                return f"Your name is {name}!"

            return "You haven't told me your name yet."

        if re.search(
            r"what is my favou?rite colou?r"
            r"|what's my favou?rite colou?r"
            r"|do you remember my favou?rite colou?r",
            text
        ):

            color = self.user_facts.get(
                "favorite_color"
            )

            if color:
                return (
                    f"Your favorite color is {color}!"
                )

            return (
                "You haven't told me your "
                "favorite color yet."
            )

        return None

    # =====================================
    # CLEAR MEMORY
    # =====================================

    def clear(self):

        self.history.clear()
        self.user_facts.clear()
