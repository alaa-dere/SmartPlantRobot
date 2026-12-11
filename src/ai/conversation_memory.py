import re
import json
import os
import tempfile

from pathlib import Path
from collections import deque
from datetime import datetime, timezone


class ConversationMemory:

    def __init__(self, max_turns=4):

        self.history = deque(maxlen=max_turns)

        self.user_facts = {}

        self.memory_path = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "memory"
            / "conversation_memory.json"
        )

        self.load()

    def load(self):

        if not self.memory_path.exists():
            return

        try:

            data = json.loads(
                self.memory_path.read_text(
                    encoding="utf-8"
                )
            )

            facts = data.get("user_facts", {})
            history = data.get("history", [])

            if isinstance(facts, dict):
                self.user_facts.update(facts)

            if isinstance(history, list):
                self.history.extend(
                    item for item in history
                    if isinstance(item, dict)
                    and isinstance(item.get("user"), str)
                    and isinstance(item.get("leafy"), str)
                )

            print("[MEMORY] Persistent memory loaded")

        except (OSError, ValueError, TypeError) as error:

            print("[MEMORY LOAD ERROR]", error)

    def save(self):

        temporary = None

        try:

            self.memory_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            data = {
                "user_facts": self.user_facts,
                "history": list(self.history)
            }

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.memory_path.parent,
                delete=False
            ) as file:

                temporary = Path(file.name)

                json.dump(
                    data,
                    file,
                    indent=2,
                    ensure_ascii=False
                )

            os.replace(
                temporary,
                self.memory_path
            )

        except (OSError, TypeError, ValueError) as error:

            print("[MEMORY SAVE ERROR]", error)

        finally:

            if temporary is not None:
                temporary.unlink(missing_ok=True)


    # =====================================
    # EXTRACT USER FACTS
    # =====================================

    def extract_facts(self, text):

        age_match = re.fullmatch(
            r"\s*(?:i am|i'm|my age is)\s+"
            r"(\d{1,3})(?:\s+years old)"
            r"[.!]?\s*",
            text,
            re.IGNORECASE
        )

        if age_match is None:

            age_match = re.fullmatch(
                r"\s*my age is\s+(\d{1,3})[.!]?\s*",
                text,
                re.IGNORECASE
            )

        if age_match:

            age = int(age_match.group(1))

            if 0 <= age <= 120:

                self.user_facts["age"] = age
                self.save()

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
            self.save()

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
            self.save()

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

        self.save()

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

        normalized = question.lower().strip(" ?!.")

        if re.fullmatch(
            r"(?:what do you know about me|"
            r"what do you remember about me|"
            r"tell me what you know about me)",
            normalized
        ):

            facts = []

            name = self.user_facts.get("name")
            color = self.user_facts.get("favorite_color")
            age = self.user_facts.get("age")

            if name:
                facts.append(f"your name is {name}")

            if color:
                facts.append(
                    f"your favorite color is {color}"
                )

            if age is not None:
                facts.append(
                    f"you told me you were {age} years old"
                )

            if not facts:
                return "I don't know much about you yet."

            return "I remember that " + "; ".join(facts) + "."

        if re.fullmatch(
            r"(?:how old am i|"
            r"what is my age|"
            r"what's my age|"
            r"can you tell my exact age|"
            r"do you know my age|"
            r"do you remember my age)",
            normalized
        ):

            age = self.user_facts.get("age")

            if age is not None:
                return (
                    f"You told me you were {age} years old."
                )

            return (
                "I don't know your age yet. "
                "You haven't told me."
            )


        text = question.lower().strip()
        text = text.replace("’", "'")

        if re.fullmatch(
            r"(?:what did i just ask you|"
            r"what was my last question|"
            r"what did i ask before)[?!.]?",
            text
        ):

            if not self.history:
                return "We haven't talked about anything yet."

            return (
                "Your previous question was: "
                + self.history[-1]["user"]
            )

        if re.fullmatch(
            r"(?:what was your last answer|"
            r"what did you just say|"
            r"repeat your last answer)[?!.]?",
            text
        ):

            if not self.history:
                return "I don't have a previous answer yet."

            return self.history[-1]["leafy"]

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
        self.save()
