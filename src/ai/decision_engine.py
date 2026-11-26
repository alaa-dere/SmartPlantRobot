class DecisionEngine:

    PRIORITIES = {
        "REFILL_TANK": 100,
        "COOLER_ENVIRONMENT": 90,
        "WATER": 85,
        "WARMER_ENVIRONMENT": 80,
        "LESS_LIGHT": 75,
        "MORE_LIGHT": 60,
        "HIGHER_HUMIDITY": 40,
        "LOWER_HUMIDITY": 40
    }

    ACTION_MAP = {
        "REFILL_TANK": "REQUEST_TANK_REFILL",
        "COOLER_ENVIRONMENT": "ASSESS_COOLER_LOCATION",
        "WATER": "ASSESS_WATERING",
        "WARMER_ENVIRONMENT": "ASSESS_WARMER_LOCATION",
        "LESS_LIGHT": "ASSESS_SHADE",
        "MORE_LIGHT": "ASSESS_LIGHT_SEARCH",
        "HIGHER_HUMIDITY": "MONITOR_LOW_HUMIDITY",
        "LOWER_HUMIDITY": "MONITOR_HIGH_HUMIDITY"
    }

    def evaluate(self, plant_state):

        needs = plant_state.get("needs", [])
        problems = plant_state.get("problems", [])
        unknown = plant_state.get(
            "unknown_conditions", []
        )

        watering_status = plant_state.get(
            "watering_status", "UNVERIFIED"
        )

        ranked_needs = sorted(
            needs,
            key=lambda need: self.PRIORITIES.get(
                need, 0
            ),
            reverse=True
        )

        recommendations = []
        blocked_actions = []

        for need in ranked_needs:

            action = self.ACTION_MAP.get(need)

            if action is None:
                continue

            # Watering restrictions
            if need == "WATER":

                if watering_status != "CANDIDATE":

                    blocked_actions.append({
                        "action": action,
                        "reason": plant_state.get(
                            "watering_reason",
                            "Watering is unverified"
                        )
                    })

                    continue

            # Light and temperature conflict
            if need == "MORE_LIGHT":

                if "HIGH_TEMPERATURE" in problems:

                    blocked_actions.append({
                        "action": action,
                        "reason": (
                            "High temperature must "
                            "be assessed first"
                        )
                    })

                    continue

                if "temperature" in unknown:

                    blocked_actions.append({
                        "action": action,
                        "reason": (
                            "Temperature is unknown"
                        )
                    })

                    continue

            recommendations.append({
                "need": need,
                "action": action,
                "priority": self.PRIORITIES[need],
                "status": "RECOMMENDED",
                "authorized": False
            })

        # Identify wet soil
        if "WET_SOIL" in problems:

            recommendations.append({
                "need": "PREVENT_OVERWATERING",
                "action": "AVOID_WATERING",
                "priority": 95,
                "status": "RECOMMENDED",
                "authorized": False
            })

        recommendations.sort(
            key=lambda item: item["priority"],
            reverse=True
        )

        # Determine the primary recommendation
        if recommendations:

            primary_action = recommendations[0][
                "action"
            ]

        elif unknown:

            primary_action = "REQUEST_SENSOR_DATA"

        elif blocked_actions:

            primary_action = "WAIT_FOR_SAFE_CONDITIONS"

        else:

            primary_action = "CONTINUE_MONITORING"

        return {
            "overall_state": plant_state.get(
                "overall_state", "UNKNOWN"
            ),
            "ranked_needs": ranked_needs,
            "primary_action": primary_action,
            "recommendations": recommendations,
            "blocked_actions": blocked_actions,
            "missing_information": unknown,
            "execution_authorized": False
        }
