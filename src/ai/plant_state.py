class PlantStateEngine:

    def analyze(self, conditions):

        soil = conditions.get("soil_state", "UNKNOWN")
        temperature = conditions.get(
            "temperature_state", "UNKNOWN"
        )
        light = conditions.get("light_state", "UNKNOWN")
        humidity = conditions.get(
            "humidity_state", "UNKNOWN"
        )
        tank = conditions.get(
            "water_tank_state", "UNKNOWN"
        )

        needs = []
        problems = []
        unknown_conditions = []

        states = {
            "soil": soil,
            "temperature": temperature,
            "light": light,
            "humidity": humidity,
            "water_tank": tank
        }

        for name, state in states.items():
            if state is None or state == "UNKNOWN":
                unknown_conditions.append(name)

        # Soil condition
        if soil == "DRY":
            needs.append("WATER")
            problems.append("DRY_SOIL")

        elif soil == "WET":
            problems.append("WET_SOIL")

        # Temperature condition
        if temperature == "HIGH":
            needs.append("COOLER_ENVIRONMENT")
            problems.append("HIGH_TEMPERATURE")

        elif temperature == "LOW":
            needs.append("WARMER_ENVIRONMENT")
            problems.append("LOW_TEMPERATURE")

        # Light condition
        if light == "INSUFFICIENT":
            needs.append("MORE_LIGHT")
            problems.append("LOW_LIGHT")

        elif light == "EXCESSIVE":
            needs.append("LESS_LIGHT")
            problems.append("EXCESSIVE_LIGHT")

        # Humidity condition
        if humidity == "LOW":
            needs.append("HIGHER_HUMIDITY")
            problems.append("LOW_HUMIDITY")

        elif humidity == "HIGH":
            needs.append("LOWER_HUMIDITY")
            problems.append("HIGH_HUMIDITY")

        # Water tank condition
        if tank == "EMPTY":
            needs.append("REFILL_TANK")
            problems.append("EMPTY_WATER_TANK")

        # Watering assessment
        if soil == "DRY":

            if tank == "EMPTY":
                watering_status = "BLOCKED"
                watering_reason = "Water tank is empty"

            elif tank == "AVAILABLE":
                watering_status = "CANDIDATE"
                watering_reason = (
                    "Dry soil and water available. "
                    "Safety checks are still required."
                )

            else:
                watering_status = "UNVERIFIED"
                watering_reason = (
                    "Water tank level is unknown"
                )

        elif soil in ("NORMAL", "WET"):
            watering_status = "NOT_NEEDED"
            watering_reason = "Watering is not indicated"

        else:
            watering_status = "UNVERIFIED"
            watering_reason = "Soil condition is unknown"

        # Overall plant condition
        if problems:
            overall_state = "NEEDS_ATTENTION"

        elif unknown_conditions:
            overall_state = "UNKNOWN"

        else:
            overall_state = "NORMAL"

        return {
            "overall_state": overall_state,
            "environmental_states": states,
            "needs": needs,
            "problems": problems,
            "unknown_conditions": unknown_conditions,
            "watering_status": watering_status,
            "watering_reason": watering_reason,
            "watering_authorized": False
        }
