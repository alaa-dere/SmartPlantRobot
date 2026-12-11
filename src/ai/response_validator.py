import re


class ResponseValidator:

    def validate(
        self,
        answer,
        context,
        intent="GENERAL",
        question=""
    ):

        if not isinstance(answer, str) or not answer.strip():
            return {
                "valid": False,
                "violations": ["EMPTY_RESPONSE"],
                "answer": "Sorry, I couldn't generate a response."
            }

        text = answer.lower().replace("’", "'")
        sensors = context.get("sensor_values", {})
        actions = context.get("completed_actions")
        vision = context.get("vision_observation")
        environment = context.get("environment", {})

        violations = []

        # Explicit fictional requests
        fictional = (
            intent == "SOCIAL"
            and bool(re.search(
                r"\b(story|joke|poem)\b",
                question.lower()
            ))
        )

        # Fiction is not a real sensor report
        if fictional:
            return {
                "valid": True,
                "violations": [],
                "answer": answer
            }

        def has(pattern):
            return bool(re.search(pattern, text))

        # =====================================
        # USER AND ROBOT IDENTITY

        if re.search(
            r"\b(my age|how old am i)\b",
            question.lower()
        ):

            if has(
                r"\bi am \d+ years old\b"
                r"|\bi'm \d+ years old\b"
            ):

                violations.append(
                    "IDENTITY_CONFUSION"
                )

        # Reject unsupported safety claims
        # about the Pothos plant.

        if re.search(
            r"\b(pothos|epipremnum)\b",
            question.lower()
        ):

            if has(
                r"\bnot (toxic|poisonous)\b"
                r"|\bnon.toxic\b"
                r"|\bsafe (for|to) (cats|dogs|pets)\b"
            ):

                violations.append(
                    "UNSAFE_TOXICITY_CLAIM"
                )

        # TEMPERATURE CLAIMS
        # =====================================

        if sensors.get("temperature") is None:

            if has(
                r"\b\d+(?:\.\d+)?\s*"
                r"(?:°\s*[cf]|degrees?"
                r"(?:\s+celsius|\s+fahrenheit)?)\b"
            ):
                violations.append(
                    "UNVERIFIED_TEMPERATURE"
                )

        # =====================================
        # HUMIDITY CLAIMS
        # =====================================

        if sensors.get("humidity") is None:

            if (
                "humidity" in text
                and has(r"\d+(?:\.\d+)?\s*%")
            ):
                violations.append(
                    "UNVERIFIED_HUMIDITY"
                )

        # =====================================
        # WATERING CLAIMS
        # =====================================

        if not actions:

            if has(
                r"\bi (?:have )?watered myself\b"
                r"|\bi've watered myself\b"
                r"|\bi already watered\b"
                r"|\bi finished watering\b"
            ):
                violations.append(
                    "UNVERIFIED_WATERING"
                )

        # =====================================
        # MOVEMENT CLAIMS
        # =====================================

        if not actions:

            if has(
                r"\bi (?:have )?moved to\b"
                r"|\bi've moved to\b"
                r"|\bi reached a sunny\b"
                r"|\bi found a sunny spot\b"
            ):
                violations.append(
                    "UNVERIFIED_MOVEMENT"
                )

        # =====================================
        # VISION AND DISEASE CLAIMS
        # =====================================

        if not vision:

            if has(
                r"\bmy leaves are healthy\b"
                r"|\bmy leaves are yellow\b"
                r"|\bmy leaves have brown spots\b"
                r"|\bi have no diseases\b"
                r"|\bi am disease.free\b"
                r"|\bi have a fungal infection\b"
            ):
                violations.append(
                    "UNVERIFIED_VISUAL_HEALTH"
                )

        # =====================================
        # SOIL CONTRADICTIONS
        # =====================================

        soil = environment.get("soil")

        if soil == "DRY":

            if has(
                r"\bmy soil is moist\b"
                r"|\bmy soil is wet\b"
                r"|\bmy soil is normal\b"
            ):
                violations.append(
                    "SOIL_CONTRADICTION"
                )

        if soil == "WET":

            if has(r"\bmy soil is dry\b"):
                violations.append(
                    "SOIL_CONTRADICTION"
                )

        if soil in (None, "UNKNOWN"):

            if has(
                r"\bmy soil is "
                r"(?:dry|wet|moist|normal)\b"
            ):
                violations.append(
                    "UNVERIFIED_SOIL_STATE"
                )

        # =====================================
        # WATER TANK CONTRADICTIONS
        # =====================================

        if environment.get("water_tank") == "EMPTY":

            if has(
                r"\bmy water tank is full\b"
                r"|\bi have plenty of water\b"
            ):
                violations.append(
                    "TANK_CONTRADICTION"
                )

        if violations:

            return {
                "valid": False,
                "violations": violations,
                "answer": self.safe_response(
                    violations,
                    context
                )
            }

        return {
            "valid": True,
            "violations": [],
            "answer": answer
        }

    def safe_response(self, violations, context):

        if "UNSAFE_TOXICITY_CLAIM" in violations:

            return (
                "Pothos is toxic to cats and dogs. "
                "Keep it away from pets."
            )

        if "IDENTITY_CONFUSION" in violations:

            return (
                "I cannot determine your age "
                "without verified information."
            )


        if len(violations) > 1:
            return (
                "I don't have enough verified information "
                "to answer that accurately."
            )

        if "UNVERIFIED_TEMPERATURE" in violations:
            return "I don't have an exact temperature reading."

        if "UNVERIFIED_HUMIDITY" in violations:
            return "I don't have an exact humidity percentage."

        if "UNVERIFIED_WATERING" in violations:
            return (
                "I don't have a verified watering "
                "record right now."
            )

        if "UNVERIFIED_MOVEMENT" in violations:
            return (
                "I don't have confirmation of "
                "any completed movement."
            )

        if "UNVERIFIED_VISUAL_HEALTH" in violations:
            return (
                "I need a visual observation before "
                "assessing my leaf health."
            )

        if "UNVERIFIED_SOIL_STATE" in violations:
            return (
                "I can't determine my soil "
                "condition right now."
            )

        if "SOIL_CONTRADICTION" in violations:

            soil = context.get(
                "environment", {}
            ).get("soil")

            if soil == "DRY":
                return "My soil is dry."

            if soil == "WET":
                return "My soil is too wet."

        if "TANK_CONTRADICTION" in violations:
            return (
                "My water tank is empty. "
                "Please refill it."
            )

        return (
            "I don't have enough verified "
            "information to answer accurately."
        )
