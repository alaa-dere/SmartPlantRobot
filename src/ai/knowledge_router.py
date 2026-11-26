import re

from src.ai.knowledge_retriever import KnowledgeRetriever


class KnowledgeRouter:

    def __init__(self):

        self.retriever = KnowledgeRetriever()

    def route(self, question):

        text = question.lower().strip()
        text = text.replace("’", "'")

        # Do not treat personal plant questions
        # as general scientific questions

        if re.search(
            r"\b(you|your|yourself|my|me|mine)\b",
            text
        ):
            return None

        # Avoid social and hypothetical requests

        if re.search(
            r"\b(joke|story|poem|imagine|"
            r"pretend|suppose)\b",
            text
        ):
            return None

        # Scientific question patterns

        scientific = re.search(
            r"\b(what|why|how|explain|"
            r"describe|define|does|do|can|"
            r"should|is|are)\b",
            text
        )

        if not scientific:
            return None

        results = self.retriever.retrieve(
            question,
            top_k=2
        )

        if not results:
            return None

        return {
            "intent": "KNOWLEDGE",
            "knowledge": results
        }
