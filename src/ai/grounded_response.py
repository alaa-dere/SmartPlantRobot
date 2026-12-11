class GroundedResponseEngine:

    PROBLEM_MESSAGES = {
        "DRY_SOIL": "my soil is dry",
        "WET_SOIL": "my soil is too wet",
        "HIGH_TEMPERATURE": "I'm too warm",
        "LOW_TEMPERATURE": "I'm too cold",
        "LOW_LIGHT": "I need more light",
        "EXCESSIVE_LIGHT": "I'm getting too much light",
        "LOW_HUMIDITY": "my humidity is low",
        "HIGH_HUMIDITY": "my humidity is high",
        "EMPTY_WATER_TANK": "my water tank is empty"
    }

    ACTION_MESSAGES = {
        "REQUEST_TANK_REFILL":
            "Please refill my water tank first.",

        "ASSESS_COOLER_LOCATION":
            "Please help me find a cooler spot.",

        "ASSESS_WATERING":
            "I need water, but safety checks come first.",

        "ASSESS_WARMER_LOCATION":
            "I may need a warmer spot.",

        "ASSESS_SHADE":
            "I may need some shade.",

        "ASSESS_LIGHT_SEARCH":
            "I should check for a brighter spot.",

        "AVOID_WATERING":
            "Please don't water me right now.",

        "MONITOR_LOW_HUMIDITY":
            "Please check my low humidity.",

        "MONITOR_HIGH_HUMIDITY":
            "Please check my high humidity.",

        "REQUEST_SENSOR_DATA":
            "I need more sensor information first.",

        "WAIT_FOR_SAFE_CONDITIONS":
            "I need to wait for safe conditions.",

        "CONTINUE_MONITORING":
            "My monitored conditions look fine."
    }

    def answer(self, intent, context):

        environment = context.get("environment", {})
        sensors = context.get("sensor_values", {})
        decision = context.get("decision", {})
        problems = context.get("problems", [])

        soil = environment.get("soil", "UNKNOWN")
        tank = environment.get("water_tank", "UNKNOWN")

        # =====================================
        # HUMIDITY
        # =====================================

        if intent == "HUMIDITY_VALUE":

            value = sensors.get("humidity")

            if value is not None:
                return f"My air humidity is {value}%."

            state = environment.get("humidity")

            if state in ("LOW", "HIGH", "NORMAL"):
                return (
                    f"My humidity is {state.lower()}, "
                    "but I don't have an exact percentage."
                )

            return "I don't have a humidity reading."

        # =====================================
        # TEMPERATURE
        # =====================================

        if intent == "TEMPERATURE_VALUE":

            value = sensors.get("temperature")

            if value is not None:
                return f"My surrounding temperature is {value} degrees Celsius."

            state = environment.get("temperature")

            if state in ("HIGH", "LOW", "NORMAL"):
                return (
                    f"My temperature condition is {state.lower()}, "
                    "but I don't have an exact reading."
                )

            return "I don't have a current temperature reading."

        # =====================================
        # SOIL
        # =====================================

        if intent == "SOIL_MOISTURE_VALUE":

            return (
                "I don't have a verified soil moisture "
                "percentage available right now."
            )

        if intent == "SOIL_STATUS":

            replies = {
                "DRY": "My soil is dry.",
                "NORMAL": "My soil moisture looks fine.",
                "WET": "My soil is too wet."
            }

            return replies.get(
                soil,
                "I can't determine my soil condition right now."
            )

        # =====================================
        # WATER TANK
        # =====================================

        if intent == "TANK_STATUS":

            replies = {
                "EMPTY":
                    "My water tank is empty. Please refill it.",

                "AVAILABLE":
                    "I have water available, but I don't know my exact tank level."
            }

            return replies.get(
                tank,
                "I need to check my water tank level."
            )

        # =====================================
        # WATER NEED
        # =====================================

        if intent == "WATER_NEED":

            if soil == "DRY":

                if tank == "EMPTY":
                    return (
                        "I'm thirsty, but my water tank is empty. "
                        "Please refill it."
                    )

                return "My soil is dry, so I may need water."

            if soil in ("NORMAL", "WET"):
                return "I don't need watering right now."

            return "I need to check my soil before deciding."

        # =====================================
        # WATERING REASON
        # =====================================

        if intent == "WATERING_REASON":

            watering = context.get(
                "watering_assessment", {}
            )

            if watering.get("status") == "BLOCKED":
                return "I can't water myself because my water tank is empty."

            if watering.get("status") == "CANDIDATE":
                return "I may need water, but safety checks are required first."

            if watering.get("status") == "NOT_NEEDED":
                return "My current soil condition doesn't indicate a need for watering."

            return "I don't have enough information to decide about watering."

        # =====================================
        # LIGHT DECISION
        # =====================================

        if intent == "LIGHT_REASON":

            for item in decision.get(
                "blocked_actions", []
            ):

                if item["action"] == "ASSESS_LIGHT_SEARCH":

                    if environment.get("temperature") == "HIGH":
                        return (
                            "I'm already too warm, so I need "
                            "to address the heat before searching for light."
                        )

                    return (
                        "I need to check my temperature "
                        "before searching for light."
                    )

            if environment.get("light") == "INSUFFICIENT":
                return "I need more light, but movement requires safety checks."

            if environment.get("light") == "SUFFICIENT":
                return "My light condition is already sufficient."

            return "I don't have enough light information."

        # =====================================
        # PRIMARY ACTION
        # =====================================

        if intent == "PRIMARY_ACTION":

            action = decision.get("primary_action")

            return self.ACTION_MESSAGES.get(
                action,
                "I need more information before deciding."
            )

        # =====================================
        # PLANT HEALTH
        # =====================================

        if intent == "PLANT_HEALTH":

            messages = [
                self.PROBLEM_MESSAGES[p]
                for p in problems
                if p in self.PROBLEM_MESSAGES
            ]

            if messages:

                answer = "I need some care: "
                answer += "; ".join(messages) + "."

                if context.get("unknown_conditions"):
                    answer += " Some readings are still unknown."

                return answer

            if context.get("current_condition") == "NORMAL":
                return (
                    "My monitored conditions look good, "
                    "but that doesn't confirm my overall health."
                )

            return "I don't have enough information to assess my condition."

        # =====================================
        # HISTORY
        # =====================================

        if intent == "WATERING_HISTORY":
            return "I don't have a verified watering record available right now."

        if intent == "HISTORY":
            return "I don't have the historical information needed to answer that yet."

        # General conversation goes to the LLM
        return None
