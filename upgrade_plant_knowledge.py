import json
from pathlib import Path

path = Path("data/knowledge/plant_knowledge.json")

entries = json.loads(
    path.read_text(encoding="utf-8")
)

NC = (
    "North Carolina State University Extension",
    "https://plants.ces.ncsu.edu/plants/epipremnum-aureum/"
)

PSU = (
    "Penn State Extension",
    "https://extension.psu.edu/pothos-as-a-houseplant"
)

CARE = (
    "Penn State Extension",
    "https://extension.psu.edu/the-argument-for-houseplants"
)

WATER = (
    "University of Minnesota Extension",
    "https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/watering-houseplants"
)

LIGHT = (
    "University of Minnesota Extension",
    "https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/lighting-for-indoor-plants"
)

SPRING = (
    "University of Minnesota Extension",
    "https://extension.umn.edu/houseplants/spring-houseplant-care"
)

DIAGNOSIS = (
    "Penn State Extension",
    "https://extension.psu.edu/diagnosing-poor-plant-health"
)

PESTS = (
    "University of Minnesota Extension",
    "https://extension.umn.edu/garden-and-home/yard-and-garden/yard-and-garden-insects/insects-on-indoor-plants"
)

REPOT = (
    "Penn State Extension",
    "https://extension.psu.edu/repotting-houseplants"
)


def add(number, topic, keywords, content, reference):

    source, url = reference

    entry = {
        "id": f"KB{number:03d}",
        "topic": topic,
        "keywords": keywords,
        "content": content,
        "source": source,
        "url": url,
        "species": "Pothos"
    }

    entries[:] = [
        item for item in entries
        if item["id"] != entry["id"]
    ]

    entries.append(entry)


add(
    9,
    "Pothos Identification",
    [
        "scientific name",
        "epipremnum aureum",
        "devils ivy",
        "pothos identification"
    ],
    "Common pothos is Epipremnum aureum, an evergreen climbing plant belonging to the Araceae family.",
    NC
)

add(
    10,
    "Pothos Watering",
    [
        "how often should i water",
        "when should i water",
        "watering frequency",
        "water pothos",
        "watering schedule"
    ],
    "Water pothos when roughly the top inch of its potting mix has dried. Avoid a fixed watering schedule because drying rates vary.",
    CARE
)

add(
    11,
    "Pothos Soil",
    [
        "best soil",
        "potting mix",
        "soil type",
        "well drained soil",
        "pothos soil"
    ],
    "Pothos needs a growing medium that drains freely rather than remaining saturated.",
    NC
)

add(
    12,
    "Pothos Lighting",
    [
        "best light",
        "light requirements",
        "indirect light",
        "low light",
        "sunlight requirements"
    ],
    "Pothos tolerates relatively low light and grows in indirect light. Strong direct sunlight can damage its foliage.",
    CARE
)

add(
    13,
    "Pothos Humidity",
    [
        "humidity requirements",
        "dry air",
        "ideal humidity",
        "air humidity"
    ],
    "Pothos can benefit from increased surrounding humidity. A humidifier is one possible way to raise it.",
    NC
)

add(
    14,
    "Yellow Leaves",
    [
        "yellow leaves",
        "leaves turn yellow",
        "yellowing",
        "yellow foliage"
    ],
    "Yellow foliage may result from environmental stress, unsuitable watering, inadequate light or other causes. Color alone does not establish the cause.",
    DIAGNOSIS
)

add(
    15,
    "Brown Leaves",
    [
        "brown leaves",
        "leaves turn brown",
        "brown tips",
        "browning",
        "brown edges"
    ],
    "Brown foliage can reflect environmental stress or damage. Examine watering, growing conditions and the distribution of symptoms before deciding on a cause.",
    DIAGNOSIS
)

add(
    16,
    "Wet Soil Problems",
    [
        "wet soil",
        "saturated soil",
        "soggy soil",
        "overwatered pothos",
        "too much water"
    ],
    "Persistent excess moisture can harm pothos roots and contribute to root rot. Allow the growing medium to dry appropriately before watering again.",
    PSU
)

add(
    17,
    "Dry Soil Assessment",
    [
        "dry soil",
        "underwatering",
        "dehydration",
        "soil is dry"
    ],
    "Check moisture within the potting mix, not just its surface, before deciding whether a plant requires water.",
    WATER
)

add(
    18,
    "Natural Variegation",
    [
        "variegation",
        "natural yellow",
        "yellow patterns",
        "white patterns",
        "golden pothos"
    ],
    "Some pothos cultivars naturally have yellow or cream markings, so these colors are not automatically evidence of disease.",
    PSU
)

add(
    19,
    "Pothos Propagation",
    [
        "propagate",
        "propagation",
        "stem cutting",
        "grow a new pothos",
        "root in water"
    ],
    "Pothos can be propagated using stem sections containing a node. Suitable cuttings can develop roots in water.",
    PSU
)

add(
    20,
    "Plant Toxicity",
    [
        "toxic",
        "poisonous",
        "safe for cats",
        "safe for dogs",
        "eat pothos",
        "pets"
    ],
    "Pothos contains irritating calcium oxalate crystals. Keep it away from pets and children who might chew or swallow its tissues.",
    NC
)

add(
    21,
    "Pothos Pruning",
    [
        "prune",
        "pruning",
        "trim leaves",
        "cut stems",
        "remove dead leaves"
    ],
    "Prune elongated stems when needed and remove damaged or declining leaves using clean tools.",
    SPRING
)

add(
    22,
    "Pothos Growth Habit",
    [
        "climbing",
        "vine",
        "trailing",
        "growth habit",
        "aerial roots"
    ],
    "Pothos produces trailing or climbing vines and can form aerial roots along its stems.",
    NC
)

add(
    23,
    "Root Rot Assessment",
    [
        "rotting roots",
        "root rot",
        "root damage",
        "unhealthy roots"
    ],
    "Excess moisture increases root rot risk. Inspect root condition instead of diagnosing rot from leaf color alone.",
    PSU
)

add(
    24,
    "Sunburn",
    [
        "sunburn",
        "leaf scorch",
        "too much sunlight",
        "strong direct sunlight"
    ],
    "Sudden exposure to intense sunlight may scorch the foliage of indoor pothos plants.",
    SPRING
)

add(
    25,
    "Low Light Symptoms",
    [
        "leggy growth",
        "pale foliage",
        "long stems",
        "insufficient light"
    ],
    "Inadequate illumination may produce pale foliage and excessive spacing between leaf nodes.",
    LIGHT
)

add(
    26,
    "Pothos Repotting",
    [
        "repot",
        "repotting",
        "bigger pot",
        "change pot"
    ],
    "When repotting houseplants, select a suitable container and growing medium, and ensure that excess irrigation water can drain away.",
    REPOT
)

add(
    27,
    "Pothos Drainage",
    [
        "drainage holes",
        "pot drainage",
        "standing water",
        "drain excess water"
    ],
    "A container should allow excess irrigation water to escape. Empty collected water rather than allowing the growing medium to remain saturated.",
    REPOT
)

add(
    28,
    "Plant Pests",
    [
        "pests",
        "insects",
        "spider mites",
        "mealybugs",
        "fungus gnats"
    ],
    "Inspect foliage, stems and growing medium for pests. Visible leaf damage alone does not identify a specific insect.",
    PESTS
)

add(
    29,
    "Leaf Cleaning",
    [
        "clean leaves",
        "dusty leaves",
        "leaf cleaning",
        "wipe leaves"
    ],
    "Gently remove accumulated dust from houseplant foliage. Avoid unnecessary leaf-shine products.",
    SPRING
)

add(
    30,
    "Seasonal Watering",
    [
        "winter watering",
        "summer watering",
        "seasonal care",
        "seasonal watering"
    ],
    "Watering needs change with growing conditions and seasonal growth. Inspect the potting mix instead of assuming a constant frequency.",
    WATER
)

add(
    31,
    "Leaf Spot Assessment",
    [
        "dark spots",
        "black spots",
        "leaf spots",
        "brown spots",
        "leaf lesions"
    ],
    "Leaf spots have multiple possible causes. Reliable diagnosis requires examining their appearance, distribution and the plant's growing conditions.",
    DIAGNOSIS
)

add(
    32,
    "Plant Health Assessment",
    [
        "diagnose plant",
        "plant stress",
        "plant health",
        "unhealthy plant"
    ],
    "Assess plant symptoms alongside root condition, watering, illumination and other environmental factors. A single symptom is insufficient for reliable diagnosis.",
    DIAGNOSIS
)


entries.sort(key=lambda item: item["id"])

path.write_text(
    json.dumps(
        entries,
        indent=4,
        ensure_ascii=False
    ) + "\n",
    encoding="utf-8"
)

print("Knowledge database updated.")
print("Total entries:", len(entries))
