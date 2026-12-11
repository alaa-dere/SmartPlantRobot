import json
import re

from pathlib import Path


class KnowledgeRetriever:

    def __init__(self, knowledge_path=None):

        if knowledge_path is None:

            knowledge_path = (
                Path(__file__).resolve().parents[2]
                / "data"
                / "knowledge"
                / "plant_knowledge.json"
            )

        self.knowledge_path = Path(knowledge_path)

        self.entries = self.load_knowledge()

    # =====================================
    # LOAD KNOWLEDGE BASE
    # =====================================

    def load_knowledge(self):

        with open(
            self.knowledge_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    # =====================================
    # NORMALIZE TEXT
    # =====================================

    @staticmethod
    def normalize(text):

        text = text.lower()

        text = re.sub(
            r"[^a-z0-9\s]",
            " ",
            text
        )

        return " ".join(text.split())

    # =====================================
    # CALCULATE RELEVANCE
    # =====================================

    def calculate_score(self, question, entry):

        question = self.normalize(question)

        score = 0

        generic = {
            "plant",
            "plants",
            "water",
            "light",
            "growth",
            "energy",
            "species",
            "temperature",
            "humidity"
        }

        matched = set()

        for keyword in entry["keywords"]:

            keyword = self.normalize(keyword)

            if not keyword or keyword in matched:
                continue

            pattern = r"\b" + re.escape(keyword) + r"\b"

            if not re.search(pattern, question):
                continue

            matched.add(keyword)

            words = len(keyword.split())

            if keyword in generic:
                score += 1

            elif words >= 2:
                score += words * 3

            else:
                score += 3

        topic = self.normalize(entry["topic"])

        if topic and re.search(
            r"\b" + re.escape(topic) + r"\b",
            question
        ):
            score += 5

        if (
            score >= 3
            and entry.get("species") == "Pothos"
            and re.search(
                r"\b(pothos|epipremnum)\b",
                question
            )
        ):
            score += 3

        return score

    # =====================================
    # RETRIEVE RELEVANT KNOWLEDGE
    # =====================================

    def retrieve(self, question, top_k=2):

        results = []

        for entry in self.entries:

            score = self.calculate_score(
                question,
                entry
            )

            if score >= 3:

                result = {
                    "id": entry["id"],
                    "topic": entry["topic"],
                    "content": entry["content"],
                    "source": entry["source"],
                    "url": entry["url"],
                    "score": score
                }

                results.append(result)

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]
