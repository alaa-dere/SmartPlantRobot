import re


class CriticalKnowledgeEngine:

    def detect(self, question):

        text = question.lower().strip()

        if re.search(
            r"\b(joke|story|poem|pretend)\b",
            text
        ):
            return None

        plant = re.search(
            r"\b(pothos|epipremnum|"
            r"you|your leaves|this plant)\b",
            text
        )

        toxicity = re.search(
            r"\b(toxic|toxicity|poisonous|"
            r"poison|poisoning|safe|dangerous|"
            r"eat|ate|chew|chewed|harmful)\b",
            text
        )

        if plant and toxicity:
            return "KB020"

        return None

    def answer(self, question, entries):

        identifier = self.detect(question)

        if identifier is None:
            return None

        for entry in entries:

            if entry["id"] != identifier:
                continue

            if not entry.get("critical"):
                continue

            text = question.lower()

            exposure = re.search(
                r"\b(ate|chewed|swallowed)\b",
                text
            )

            pet = re.search(
                r"\b(cat|dog|pet)\b",
                text
            )

            answer = entry["content"]

            human = re.search(
                r"\b(human|humans|people|"
                r"person|adult|adults|"
                r"child|children|me)\b",
                text
            )

            if human and not pet:

                answer = (
                    "Pothos contains insoluble "
                    "calcium oxalate crystals. "
                    "Chewing or swallowing the plant "
                    "can irritate the mouth and throat. "
                    "Keep it away from young children."
                )

                if exposure:

                    answer += (
                        " Contact a poison control center "
                        "or medical professional for advice."
                    )

            if exposure and pet:

                answer += (
                    " If a pet has eaten this plant, "
                    "contact a veterinarian promptly."
                )

            return {
                "answer": answer,
                "source": {
                    "topic": entry["topic"],
                    "source": entry["source"],
                    "url": entry["url"]
                }
            }

        return None
