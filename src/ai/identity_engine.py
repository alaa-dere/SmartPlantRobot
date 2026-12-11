import re


class IdentityEngine:

    @staticmethod
    def normalize(question):

        text = question.lower().strip()
        text = text.replace("’", "'")
        text = text.replace("what's", "what is")

        text = re.sub(
            r"[^a-z0-9\s]",
            " ",
            text
        )

        text = " ".join(text.split())

        text = re.sub(
            r"^(?:hey |hi |hello )?leafy\s+",
            "",
            text
        )

        text = re.sub(
            r"\s+leafy$",
            "",
            text
        )

        return text

    def answer(self, question):

        text = self.normalize(question)

        if re.fullmatch(
            r"(?:who are you|"
            r"what are you|"
            r"tell me about yourself|"
            r"introduce yourself)",
            text
        ):
            return (
                "I'm Leafy, your friendly smart "
                "plant robot!"
            )

        if re.fullmatch(
            r"(?:what is your name|"
            r"do you have a name|"
            r"what should i call you)",
            text
        ):
            return "My name is Leafy!"

        if re.fullmatch(
            r"(?:what kind of plant are you|"
            r"what type of plant are you|"
            r"what plant are you|"
            r"what is your plant species|"
            r"what is your species|"
            r"are you a pothos)",
            text
        ):
            return (
                "I'm a Pothos plant living inside "
                "a smart robotic pot!"
            )

        if re.fullmatch(
            r"(?:what can you do|"
            r"what are your capabilities|"
            r"what makes you special|"
            r"how can you help me)",
            text
        ):
            return (
                "I can talk, analyze my leaves, "
                "remember information and explain my "
                "plant's needs. My robot also has "
                "watering and movement systems under development."
            )

        return None
