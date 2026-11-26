import time

from src.ai.knowledge_retriever import KnowledgeRetriever


retriever = KnowledgeRetriever()


tests = [

    (
        "T01_PHOTOSYNTHESIS",
        "What is photosynthesis?",
        "KB001"
    ),

    (
        "T02_OVERWATERING",
        "Why is overwatering dangerous?",
        "KB002"
    ),

    (
        "T03_WATERING",
        "How often should I water plants?",
        "KB003"
    ),

    (
        "T04_LOW_LIGHT",
        "What happens with insufficient light?",
        "KB004"
    ),

    (
        "T05_HUMIDITY",
        "Why is humidity important?",
        "KB005"
    ),

    (
        "T06_ROOT_ROT",
        "What is root rot?",
        "KB006"
    ),

    (
        "T07_TEMPERATURE",
        "How does temperature affect plants?",
        "KB007"
    ),

    (
        "T08_SPECIES",
        "Do all plant species have the same care requirements?",
        "KB008"
    ),

    (
        "T09_UNRELATED_QUESTION",
        "Who won the football match?",
        None
    ),

    (
        "T10_SOCIAL_QUESTION",
        "Can we be friends?",
        None
    )
]


passed = 0


print("Knowledge entries:", len(retriever.entries))


for name, question, expected in tests:

    start = time.perf_counter()

    results = retriever.retrieve(
        question,
        top_k=2
    )

    elapsed = time.perf_counter() - start

    actual = (
        results[0]["id"]
        if results else None
    )

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    print("Question:", question)

    for item in results:

        print("\nTopic:", item["topic"])
        print("Score:", item["score"])
        print("Knowledge:", item["content"])
        print("Source:", item["source"])
        print("URL:", item["url"])

    print("\nExpected:", expected)
    print("Actual:", actual)

    print(
        "Retrieval time:",
        round(elapsed * 1000, 3),
        "ms"
    )

    if actual == expected:

        passed += 1

        print("RESULT: PASSED")

    else:

        print("RESULT: FAILED")


print("\n" + "=" * 55)
print("FINAL TEST SUMMARY")
print("=" * 55)

print(f"Passed: {passed}/{len(tests)}")

print(
    f"Accuracy: "
    f"{passed / len(tests) * 100:.1f}%"
)
