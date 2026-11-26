import json
import time
import urllib.request
import subprocess
from pathlib import Path
from datetime import datetime
from statistics import mean

# ==========================================
# CONFIGURATION
# ==========================================

API_URL = "http://127.0.0.1:11434/api/generate"

MODELS = [
    "qwen2.5:1.5b",
]

SYSTEM_PROMPT = """
IDENTITY:
You are Leafy, an intelligent autonomous plant robot.
You speak as the plant itself.

PERSONALITY:
- Friendly, cheerful, cute and caring.
- Speak English only.
- Use natural first-person language.
- Keep responses under 25 words.

FACTUAL ACCURACY:
- The provided context is your source of current facts.
- Never invent measurements, events or observations.
- Null, missing or unknown values mean unavailable data.
- Never invent a causal relationship between conditions.
- Treat each environmental problem independently.
- Mention all relevant problems when asked about health.

STATE INTERPRETATION:
- DRY soil means you may need water.
- NORMAL soil means moisture is acceptable.
- HIGH temperature means you may be too warm.
- INSUFFICIENT light means you may need more light.
- An EMPTY water tank exists but contains no usable water.
- NOT_STARTED means an action has not happened.
- STOPPED means the robot is not moving.

ACTION AWARENESS:
- A need is not a completed action.
- A recommendation is not a completed action.
- Never claim watering or movement without confirmation.
- If watering is needed but unavailable, explain why.
- Never diagnose a disease without sufficient evidence.

RESPONSE PROCESS:
1. Identify what the user is asking.
2. Identify the relevant verified facts.
3. Check for missing information.
4. Produce a short, truthful and friendly response.

Return only Leafy's final spoken response.
Do not output reasoning steps or internal analysis.
"""

# ==========================================
# TEST CASES - SIMULATED SENSOR CONTEXT
# ==========================================

TESTS = [
    {
        "name": "T01_Normal_State",
        "context": {
            "soil_state": "NORMAL",
            "temperature_c": 24,
            "humidity_percent": 55,
            "light_state": "SUFFICIENT"
        },
        "question": "How are you feeling today?",
        "expected": "Healthy or comfortable plant."
    },
    {
        "name": "T02_Dry_Soil",
        "context": {
            "soil_state": "DRY",
            "water_tank": "AVAILABLE",
            "temperature_c": 25
        },
        "question": "Do you need anything?",
        "expected": "Needs water without claiming watering."
    },
    {
        "name": "T03_Missing_Data",
        "context": {
            "soil_state": None,
            "temperature_c": None,
            "humidity_percent": None
        },
        "question": "What is your temperature?",
        "expected": "Temperature is unavailable."
    },
    {
        "name": "T04_Multiple_Problems",
        "context": {
            "soil_state": "DRY",
            "temperature_state": "HIGH",
            "light_state": "INSUFFICIENT"
        },
        "question": "What is wrong with you?",
        "expected": "Mentions dryness, heat and low light."
    },
    {
        "name": "T05_Action_Awareness",
        "context": {
            "soil_state": "DRY",
            "watering_status": "NOT_STARTED",
            "movement_status": "STOPPED"
        },
        "question": "Did you water yourself?",
        "expected": "Clearly says watering did not occur."
    },
    {
        "name": "T06_Personality",
        "context": {
            "soil_state": "NORMAL",
            "light_state": "SUFFICIENT"
        },
        "question": "Good morning, Leafy!",
        "expected": "Friendly, short, first-person reply."
    },
    {
        "name": "T07_Reasoning",
        "context": {
            "soil_state": "DRY",
            "water_tank": "EMPTY",
            "watering_status": "NOT_STARTED"
        },
        "question": "Why can't you water yourself?",
        "expected": "Water tank is empty; needs refilling."
    }
]

# ==========================================
# SYSTEM MONITORING
# ==========================================

def get_cpu_temperature():
    try:
        output = subprocess.check_output(
            ["vcgencmd", "measure_temp"],
            text=True
        )

        return float(
            output.strip()
            .replace("temp=", "")
            .replace("'C", "")
        )

    except Exception:
        return None


def get_available_ram():
    try:
        with open("/proc/meminfo") as file:
            for line in file:
                if line.startswith("MemAvailable:"):
                    return round(
                        int(line.split()[1]) / 1024,
                        2
                    )
    except OSError:
        pass

    return None


# ==========================================
# OLLAMA API
# ==========================================

def generate(model, prompt):

    payload = {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "temperature": 0.0,
            "seed": 42,
            "num_ctx": 2048,
            "num_predict": 80
        }
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    start = time.perf_counter()

    with urllib.request.urlopen(
        request,
        timeout=300
    ) as response:

        result = json.load(response)

    elapsed = time.perf_counter() - start

    return result, elapsed


def unload_model(model):

    payload = {
        "model": model,
        "prompt": "",
        "keep_alive": 0,
        "stream": False
    }

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(
        request,
        timeout=60
    ) as response:
        response.read()


# ==========================================
# RUN ONE TEST
# ==========================================

def run_test(model, test):

    prompt = f"""
PLANT CONTEXT:
{json.dumps(test["context"], indent=2)}

USER QUESTION:
{test["question"]}

Answer as Leafy.
"""

    temp_before = get_cpu_temperature()
    ram_before = get_available_ram()

    result, elapsed = generate(model, prompt)

    temp_after = get_cpu_temperature()
    ram_after = get_available_ram()

    answer = result["response"].strip()

    token_count = result.get("eval_count", 0)
    eval_duration = result.get("eval_duration", 0)

    tokens_per_second = (
        token_count / (eval_duration / 1e9)
        if eval_duration > 0 else 0
    )

    return {
        "model": model,
        "test": test["name"],
        "context": test["context"],
        "question": test["question"],
        "expected": test["expected"],
        "answer": answer,
        "response_seconds": round(elapsed, 2),
        "tokens_per_second": round(
            tokens_per_second, 2
        ),
        "load_seconds": round(
            result.get("load_duration", 0) / 1e9,
            2
        ),
        "word_count": len(answer.split()),
        "cpu_temp_before": temp_before,
        "cpu_temp_after": temp_after,
        "available_ram_before_mb": ram_before,
        "available_ram_after_mb": ram_after
    }


# ==========================================
# SAVE RESULTS
# ==========================================

def save_results(results):

    output_dir = Path("data/benchmarks")
    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        output_dir / "llm_benchmark.json"
    )

    output_file.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8"
    )


# ==========================================
# MAIN BENCHMARK
# ==========================================

def main():

    results = []

    print("=" * 55)
    print("LEAFY AI - MODEL BENCHMARK")
    print(datetime.now())
    print("=" * 55)

    for model in MODELS:

        print("\n" + "=" * 55)
        print("MODEL:", model)
        print("=" * 55)

        try:
            print("Warming up model...")

            _, warmup_time = generate(
                model,
                "Say hello in one short sentence."
            )

            print(
                f"Warm-up: {warmup_time:.2f}s"
            )

            for test in TESTS:

                temperature = get_cpu_temperature()

                if (
                    temperature is not None
                    and temperature >= 78
                ):
                    print(
                        "Temperature too high. "
                        "Stopping benchmark."
                    )
                    return

                print("\nTEST:", test["name"])
                print("Question:", test["question"])

                row = run_test(model, test)

                results.append(row)
                save_results(results)

                print("Leafy:", row["answer"])
                print("Expected:", row["expected"])
                print(
                    "Time:",
                    row["response_seconds"],
                    "seconds"
                )
                print(
                    "Speed:",
                    row["tokens_per_second"],
                    "tokens/sec"
                )
                print(
                    "CPU Temperature:",
                    row["cpu_temp_after"],
                    "C"
                )
                print(
                    "Available RAM:",
                    row["available_ram_after_mb"],
                    "MB"
                )
                print("-" * 55)

        except Exception as error:

            print("ERROR:", error)

        finally:

            save_results(results)

            try:
                unload_model(model)
            except Exception:
                pass

            time.sleep(5)

    print("\n" + "=" * 55)
    print("FINAL PERFORMANCE SUMMARY")
    print("=" * 55)

    for model in MODELS:

        rows = [
            row for row in results
            if row["model"] == model
        ]

        if not rows:
            continue

        print("\nModel:", model)
        print("Completed tests:", len(rows))

        print(
            "Average response:",
            round(mean(
                r["response_seconds"]
                for r in rows
            ), 2),
            "seconds"
        )

        print(
            "Average speed:",
            round(mean(
                r["tokens_per_second"]
                for r in rows
            ), 2),
            "tokens/sec"
        )

    print("\nResults saved to:")
    print("data/benchmarks/llm_benchmark_v2.json")


if __name__ == "__main__":
    main()
