import re


class QuestionNormalizer:

    @staticmethod
    def normalize(question):

        text = str(question).strip()

        text = text.replace("’", "'")
        text = text.replace("‘", "'")
        text = text.replace("“", '"')
        text = text.replace("”", '"')

        text = re.sub(
            r"^\s*(?:[-*]\s*)?\[[ xX✓]?\]\s*",
            "",
            text
        )

        text = re.sub(
            r"^\s*\d+[.)]\s+",
            "",
            text
        )

        text = re.sub(
            r"^(?:hey\s+|hi\s+|hello\s+)?"
            r"leafy\s*[,!:]\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r",?\s+leafy([?!.]?)$",
            r"\1",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(r"\s+", " ", text)

        return text.strip()
