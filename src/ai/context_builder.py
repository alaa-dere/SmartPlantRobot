class ContextBuilder:

    def build(
        self,
        plant_state,
        decision,
        sensor_values=None,
        plant_profile=None,
        action_history=None,
        vision=None,
        source="UNKNOWN"
    ):

        context = {
            "identity": {
                "name": "Leafy",
                "role": "Robotic plant companion"
            },

            "data_source": source,

            "plant_profile": plant_profile or {
                "species": "Pothos"
            },

            "sensor_values": sensor_values or {},

            "current_condition": plant_state.get(
                "overall_state", "UNKNOWN"
            ),

            "environment": plant_state.get(
                "environmental_states", {}
            ),

            "needs": plant_state.get("needs", []),

            "problems": plant_state.get(
                "problems", []
            ),

            "unknown_conditions": plant_state.get(
                "unknown_conditions", []
            ),

            "watering_assessment": {
                "status": plant_state.get(
                    "watering_status", "UNVERIFIED"
                ),

                "reason": plant_state.get(
                    "watering_reason"
                )
            },

            "decision": {
                "primary_action": decision.get(
                    "primary_action"
                ),

                "recommendations": [
                    item["action"]
                    for item in decision.get(
                        "recommendations", []
                    )
                ],

                "blocked_actions": decision.get(
                    "blocked_actions", []
                ),

                "execution_authorized": False
            },

            "completed_actions": action_history,

            "vision_observation": vision
        }

        return context
