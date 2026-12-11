import re

from difflib import SequenceMatcher


class RepetitionDetector:

    @staticmethod
    def normalize(text):

        text = text.lower()

        text = re.sub(
            r"^(sure|of course|okay)[!,. ]*",
            "",
            text
        )

        text = re.sub(
            r"[^a-z0-9\s]",
            " ",
            text
        )

        return " ".join(text.split())

    @classmethod
    def is_repeated(cls, answer, previous):

        current = cls.normalize(answer)
        old = cls.normalize(previous)

        if not current or not old:
            return False

        if current == old:
            return True

        if len(old) >= 25 and old in current:
            return True

        similarity = SequenceMatcher(
            None,
            current,
            old
        ).ratio()

        return similarity >= 0.85
