import re


class AnswerQuality:

    @staticmethod
    def clean(answer, done_reason=None):

        text = answer.strip()

        text = re.sub(
            r"\bLeafy:\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r"^\s*Assistant:\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(
            r"\s+",
            " ",
            text
        ).strip()

        if done_reason == "length":

            sentences = re.findall(
                r"[^.!?]+[.!?]+",
                text
            )

            if sentences:

                text = " ".join(
                    sentence.strip()
                    for sentence in sentences
                )

            else:

                return None

        return text.strip() or None
