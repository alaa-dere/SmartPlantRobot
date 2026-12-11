
import re


class IntentDetector:

    def detect(self, question):

        text = question.lower().strip()
        text = text.replace("’", "'")

        def has(pattern):
            return bool(re.search(pattern, text))

        # Hypothetical questions
        if has(r"\b(if|imagine|suppose|pretend)\b"):
            return "GENERAL"

        # Completed watering
        if has(
            r"\bdid you\b.*\bwater\b"
            r"|\bhave you\b.*\bwatered\b"
        ):
            return "WATERING_HISTORY"

        # Historical questions
        if has(
            r"\b(yesterday|last week|earlier|"
            r"today|last night)\b"
        ) and has(
            r"\b(received|watered|remember|"
            r"how much|what did|average)\b"
        ):
            return "HISTORY"

        # Reasons for decisions
        if "why" in text:

            if has(r"\b(light|sunlight)\b"):
                return "LIGHT_REASON"

            if has(r"\b(water|watering)\b"):
                return "WATERING_REASON"

        # Primary recommendation
        if has(
            r"\bwhat should i do first\b"
            r"|\bwhat should i do now\b"
            r"|\bwhat should i do next\b"
            r"|\bwhat should i do\b"
            r"|\bfirst thing\b"
            r"|\btop priority\b"
            r"|\bwhat is your priority\b"
            r"|\bwhat is your recommendation\b"
            r"|\bhow can i help you\b"
            r"|\bwhat should we do now\b"
            r"|\bwhat do you recommend\b"
        ):
            # Avoid unrelated general advice
            if not has(
                r"\b(exam|homework|school|job|"
                r"computer|programming|study)\b"
            ):
                return "PRIMARY_ACTION"

        # Scientific and general knowledge questions
        if has(
            r"^(?:what is|what are|explain|define)\s+"
            r"(?:humidity|temperature|soil moisture|"
            r"photosynthesis|transpiration)\b"
        ):
            return "GENERAL"

        if has(
            r"\bhow (?:does|do)\b.*"
            r"\b(affect|influence)\b"
        ):
            return "GENERAL"

        # Extended personal sensor questions

        if has(
            r"\bare you (?:too )?(?:hot|cold|warm)\b"
        ):
            return "TEMPERATURE_VALUE"

        if has(
            r"\byour water level\b"
            r"|\bhow much water do you have\b"
            r"|\bdo you have water in your tank\b"
        ):
            return "TANK_STATUS"

        if has(
            r"\bdo you have enough (?:light|sunlight)\b"
            r"|\bdo you need (?:more )?(?:light|sunlight)\b"
            r"|\bare you getting enough (?:light|sunlight)\b"
        ):
            return "LIGHT_REASON"

        # Numeric humidity
        if has(r"\bhumidity\b") and has(
            r"\b(percentage|percent|exact|"
            r"what|how much|current|reading)\b"
        ):
            return "HUMIDITY_VALUE"

        # Numeric temperature
        if has(r"\btemperature\b") and has(
            r"\b(what|exact|degrees|"
            r"how much|current|reading)\b"
        ):
            return "TEMPERATURE_VALUE"

        # Water tank
        if has(r"\b(tank|reservoir)\b") and has(
            r"\b(empty|full|refill|level)\b"
        ):
            return "TANK_STATUS"

        # Exact soil moisture measurement
        if has(r"\bsoil\b") and has(
            r"\b(moisture|humidity)\b"
        ) and has(
            r"\b(exact|percentage|percent|reading)\b"
        ):

            return "SOIL_MOISTURE_VALUE"

        # Soil condition
        if has(r"\bsoil\b") and has(
            r"\b(moisture|wet|dry|"
            r"how|condition)\b"
        ):
            return "SOIL_STATUS"

        # Water requirement
        if has(
            r"\b(thirsty|need water)\b"
            r"|\bshould i water you\b"
            r"|\bdo you need watering\b"
            r"|\bdo you need some water\b"
        ):
            return "WATER_NEED"

        # Overall condition
        if has(
            r"everything.*wrong"
            r"|how are you feeling"
            r"|what is wrong with you"
            r"|are you healthy"
            r"|what do you need"
            r"|how is your health"
        ):
            return "PLANT_HEALTH"

        # Extended social conversation
        if re.fullmatch(
            r"(?:how are you(?: today| doing)?|"
            r"how is your day|"
            r"do you like me|"
            r"do you love me|"
            r"are you happy|"
            r"are you sad|"
            r"are you excited|"
            r"do you have feelings|"
            r"are you lonely|"
            r"do you miss me|"
            r"thank you|thanks|"
            r"nice to meet you|"
            r"good to see you)[?!.]?",
            text
        ):
            return "SOCIAL"

        # Social and creative conversation
        if has(
            r"\b(joke|funny|story|sing|poem)\b"
            r"|\b(hello|hi|hey|good morning|good night)\b"
            r"|\bwhat makes you special\b"
            r"|\btell me about yourself\b"
            r"|\bwho are you\b"
            r"|\bi love you\b"
            r"|\bare you my friend\b"
            r"|\bcan we be friends\b"
            r"|\bcheer me up\b"
        ):
            return "SOCIAL"

        return "GENERAL"

    # ==========================================
    # MULTIPLE INTENT DETECTION
    # ==========================================

    def detect_multiple(self, question):

        text = question.strip()

        # Keep hypothetical questions separate
        if re.search(
            r"\b(if|imagine|suppose|pretend)\b",
            text,
            re.IGNORECASE
        ):
            return [{
                "question": text,
                "intent": "GENERAL"
            }]

        parts = re.split(
            r"\?+\s*"
            r"|\b(?:and|also|then)\b\s*"
            r"(?=(?:what|why|how|do|did|"
            r"have|can|should|is|are|tell)\b)",
            text,
            flags=re.IGNORECASE
        )

        results = []

        for part in parts:

            part = part.strip(" ,.?")

            part = re.sub(
                r"^(and|also|then)\s+",
                "",
                part,
                flags=re.IGNORECASE
            )

            if not part:
                continue

            intent = self.detect(part)

            results.append({
                "question": part,
                "intent": intent
            })

        if not results:

            results.append({
                "question": question,
                "intent": "GENERAL"
            })

        return results
