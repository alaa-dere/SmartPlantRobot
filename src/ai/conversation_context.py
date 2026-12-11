import re


class ConversationContext:

    @staticmethod
    def is_followup(question):

        text = question.lower().strip(" ?.!")

        # Explicit new creative requests start a new topic.
        if re.fullmatch(
            r"(?:(?:can|could|would) you )?"
            r"(?:please )?"
            r"(?:tell|give|write|create) "
            r"(?:me )?"
            r"(?:a|an|a short|a funny) "
            r"(?:joke|story|poem)",
            text
        ):
            return False

        patterns = [

            r"^(?:(?:can|could|would) you )?"
            r"(?:please )?"
            r"(?:give|show|provide|tell) "
            r"(?:me )?"
            r"(?:an?|another|one more|"
            r"a different|more|some) "
            r"(?:example|examples|one|"
            r"joke|story)\b",

            r"^(?:what|how) should i "
            r"(?:do|proceed|continue)"
            r".*\b(after|next|then)\b",

            r"^what (?:should i do|happens) next$",

            r"^(?:can you )?"
            r"explain (?:it|that|this) again$",

            r"^what does that mean$",

            r"^how can i do that$",

            r"^why does that happen$",


            r"^(why|how|really|what else)$",

            r"\b(explain more|elaborate|"
            r"tell me more|more details)\b",

            r"\b(give me an example|"
            r"give (?:me )?another example)\b",

            r"\b(another one|another joke|"
            r"another story)\b",

            r"\b(what do you mean|"
            r"how does (it|that) work|"
            r"why is (it|that) important|"
            r"why is that|what about that)\b",

            r"^(can|could|does|do|is|"
            r"are|will|would) (it|that|they)\b",

            r"\b(continue|go on|repeat that)\b",

            r"\b(you said|you mentioned|"
            r"your previous answer)\b",

            r"^what if\b",

            r"\binstead\b",

            r"^what would you recommend$",

            r"^explain why it\b",

            r"^(can you |could you )?"
            r"(give|show|tell) me another\b",

            r"^(one more|another example|"
            r"another joke|another story)$",

            r"^(what|how) about (it|that)\b"
        ]

        return any(
            re.search(pattern, text)
            for pattern in patterns
        )

    def select(self, question, context):

        if not self.is_followup(question):
            return []

        memory = context.get(
            "conversation_memory"
        ) or {}

        recent = memory.get(
            "recent_conversation"
        ) or []

        if not recent:
            return []

        active = []

        for item in reversed(recent):

            active.append(item)

            previous_question = item.get(
                "user", ""
            )

            if not self.is_followup(
                previous_question
            ):
                break

        active.reverse()

        if len(active) > 3:

            active = [
                active[0],
                *active[-2:]
            ]

        return [

            {
                "user": item["user"][:240],
                "leafy": item["leafy"][:300]
            }

            for item in active
        ]

    def resolve_mode(
        self,
        question,
        context,
        mode
    ):

        if not self.is_followup(question):
            return mode

        active = self.select(
            question,
            context
        )

        if not active:
            return mode

        original_question = active[0][
            "user"
        ].lower()

        if re.search(
            r"\b(joke|story|poem)\b",
            original_question
        ):
            return "SOCIAL"

        return mode

    def instruction(
        self,
        question,
        context
    ):

        active = self.select(
            question,
            context
        )

        if not active:
            return ""

        text = question.lower()

        instruction = (
            "Continue the active conversation topic. "
            "Resolve pronouns using this conversation. "
            "Do not switch to an unrelated plant topic. "
        )

        if re.search(
            r"\banother\b",
            text
        ):

            instruction += (
                "Create a different answer. "
                "Do not repeat previous content. "
            )

        if "example" in text:

            instruction += (
                "Give a concrete example, "
                "not another definition. "
            )

        if "recommend" in text:

            instruction += (
                "Base the recommendation "
                "on the preceding discussion. "
                "Distinguish hypothetical situations "
                "from actual sensor readings. "
            )

        return instruction.strip()
