import json

from src.ai.brain import LeafyBrain


brain = LeafyBrain()


SCENARIOS = {

    "1": {
        "name": "NORMAL PLANT",

        "conditions": {
            "soil_state": "NORMAL",
            "temperature_state": "NORMAL",
            "light_state": "SUFFICIENT",
            "humidity_state": "NORMAL",
            "water_tank_state": "AVAILABLE"
        }
    },

    "2": {
        "name": "THIRSTY PLANT",

        "conditions": {
            "soil_state": "DRY",
            "temperature_state": "NORMAL",
            "light_state": "SUFFICIENT",
            "humidity_state": "NORMAL",
            "water_tank_state": "AVAILABLE"
        }
    },

    "3": {
        "name": "EMPTY WATER TANK",

        "conditions": {
            "soil_state": "DRY",
            "water_tank_state": "EMPTY"
        }
    },

    "4": {
        "name": "MULTIPLE PROBLEMS",

        "conditions": {
            "soil_state": "DRY",
            "temperature_state": "HIGH",
            "light_state": "INSUFFICIENT",
            "humidity_state": "LOW",
            "water_tank_state": "EMPTY"
        }
    },

    "5": {
        "name": "UNKNOWN SENSOR DATA",

        "conditions": {}
    },

    "6": {
        "name": "WET SOIL",

        "conditions": {
            "soil_state": "WET",
            "water_tank_state": "AVAILABLE"
        }
    }
}


def select_scenario():

    print("\nSELECT PLANT SCENARIO")

    for key, scenario in SCENARIOS.items():

        print(key, "-", scenario["name"])

    while True:

        choice = input("\nScenario: ").strip()

        if choice in SCENARIOS:

            return SCENARIOS[choice]

        print("Invalid choice")


scenario = select_scenario()


print("\nLEAFY AI BRAIN READY")
print("SIMULATION MODE - NOT REAL SENSOR DATA")
print("Current scenario:", scenario["name"])

print("\nCommands:")
print("/state  - Show AI context")
print("/change - Change plant scenario")
print("/exit   - Exit conversation")
print("/memory - Show conversation memory")
print("/forget - Clear conversation memory")


while True:

    question = input("\nYou: ").strip()

    if not question:
        continue

    if question == "/exit":
        break

    if question == "/memory":

        print(json.dumps(
            brain.memory.get_context(),
            indent=2
        ))

        continue

    if question == "/forget":

        brain.memory.clear()

        print("Conversation memory cleared.")

        continue    

    if question == "/change":

        scenario = select_scenario()

        brain.memory.history.clear()

        print(
            "New scenario:",
            scenario["name"]
        )

        continue

    if question == "/state":

        context = brain.think(
            scenario["conditions"]
        )

        print(json.dumps(
            context,
            indent=2
        ))

        continue

    print("Leafy is thinking...")

    result = brain.chat(
        question,
        scenario["conditions"]
    )

    response = result["response"]

    print("\nLeafy:", response["answer"])

    if response.get("sources"):

        print("\n[KNOWLEDGE SOURCES]")

        for source in response["sources"]:

            print("Topic:", source["topic"])
            print("Source:", source["source"])
            print("URL:", source["url"])

    if response["success"]:

        print(
            "Response time:",
            response["response_seconds"],
            "seconds"
        )
    else:
        print(
            "Error:",
            response.get("error")
        )
