import re


class KnowledgeAnswerEngine:

    def answer(self, question, knowledge):

        if not knowledge:
            return None

        text = question.lower().strip()

        # Exclude comparisons, hypotheticals and
        # more complex reasoning questions.

        if re.search(
            r"\b(compare|difference|if|"
            r"versus|calculate|how much|why)\b",
            text
        ):
            return None

        simple = re.search(
            r"^(what is|what are|define|"
            r"explain|how often should)\b",
            text
        )

        if not simple:
            return None

        best = knowledge[0]

        if best.get("score", 0) < 6:
            return None

        content = best.get("content", "").strip()

        if not content:
            return None

        return content
