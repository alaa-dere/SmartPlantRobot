import json

from plant_health_history import PlantHealthHistory


history = PlantHealthHistory()

print("Health database initialized")

with open(
    "leafy_health_report.json",
    "r",
    encoding="utf-8"
) as file:

    report = json.load(file)

record_id = history.save_report(report)

if record_id is not None:
    print("Report saved with ID:", record_id)
else:
    print("Report already saved or invalid")

records = history.get_history()

print("Total retrieved reports:", len(records))

print("\n===== LATEST REPORT =====")

print(
    json.dumps(
        history.get_latest_report(),
        indent=4
    )
)

print("\n===== HEALTH CHANGES =====")

print(
    json.dumps(
        history.compare_latest(),
        indent=4
    )
)

print("\nHEALTH HISTORY TEST COMPLETED")
