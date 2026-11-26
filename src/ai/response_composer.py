import re


class ResponseComposer:

    @staticmethod
    def normalize(text):

        text = text.lower().strip()
        text = text.replace("’", "'")
        text = re.sub(r"\s+", " ", text)

        return text.strip(" .,!?")

    def compose(self, answers):

        unique_answers = []
        seen = set()

        for answer in answers:

            if not answer:
                continue

            answer = answer.strip()

            normalized = self.normalize(answer)

            if normalized in seen:
                continue

            sentences = re.split(
                r"(?<=[.!?])\s+",
                answer
            )

            for sentence in sentences:

                sentence = sentence.strip()

                if not sentence:
                    continue

                key = self.normalize(sentence)

                if key in seen:
                    continue

                redundant = any(
                    key in self.normalize(previous)
                    for previous in unique_answers
                    if len(key) >= 15
                )

                if redundant:
                    continue

                unique_answers.append(sentence)
                seen.add(key)

            seen.add(normalized)

        return " ".join(unique_answers)
