import re


class ResponseBudget:

    @staticmethod
    def get(question, mode):

        text = question.lower()

        if re.search(
            r"\b(compare|difference|versus|"
            r"advantages|disadvantages|"
            r"pros and cons)\b",
            text
        ):
            return 100

        if re.search(
            r"\b(step by step|in detail|"
            r"explain more|elaborate|"
            r"how does it work|"
            r"how does that work)\b",
            text
        ):
            return 80

        if mode == "KNOWLEDGE":
            return 48

        if mode == "SOCIAL":

            if re.search(
                r"\b(story|poem)\b",
                text
            ):
                return 75

            if re.search(
                r"\b(joke|another|different)\b",
                text
            ):
                return 60

            return 40

        return 48
