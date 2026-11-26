from src.ai.conversation_memory import ConversationMemory


memory = ConversationMemory(max_turns=4)

passed = 0
total = 0


def check(name, actual, expected):

    global passed, total

    total += 1

    print("\nTEST:", name)
    print("Actual:", actual)
    print("Expected:", expected)

    if actual == expected:
        passed += 1
        print("RESULT: PASSED")
    else:
        print("RESULT: FAILED")


# T01 - Unknown user name

check(
    "UNKNOWN_NAME",
    memory.recall("What is my name?"),
    "You haven't told me your name yet."
)


# T02 - Remember name

memory.extract_facts("My name is Sara.")

check(
    "REMEMBER_NAME",
    memory.recall("Do you remember my name?"),
    "Your name is Sara!"
)


# T03 - Remember favorite color

memory.extract_facts(
    "My favorite color is green."
)

check(
    "REMEMBER_COLOR",
    memory.recall(
        "What is my favorite color?"
    ),
    "Your favorite color is green!"
)


# T04 - Update user information

memory.extract_facts(
    "My favorite color is blue."
)

check(
    "UPDATE_COLOR",
    memory.user_facts["favorite_color"],
    "blue"
)


# T05 - Store conversation

memory.remember(
    "Hello Leafy!",
    "Hello, Sara!"
)

check(
    "STORE_CONVERSATION",
    len(memory.history),
    1
)


# T06 - Limit conversation history

for i in range(6):

    memory.remember(
        f"Question {i}",
        f"Answer {i}"
    )

check(
    "HISTORY_LIMIT",
    len(memory.history),
    4
)


# T07 - Keep user facts

check(
    "KEEP_USER_FACTS",
    memory.user_facts.get("name"),
    "Sara"
)


# T08 - Clear memory

memory.clear()

check(
    "CLEAR_HISTORY",
    len(memory.history),
    0
)

# T09 - Clear user facts

check(
    "CLEAR_USER_FACTS",
    memory.user_facts,
    {}
)

# T10 - Avoid extracting a hypothetical name

memory.extract_facts(
    "Imagine my name is Sara."
)

check(
    "HYPOTHETICAL_NAME",
    memory.user_facts,
    {}
)


print("\n" + "=" * 55)
print("FINAL TEST SUMMARY")
print("=" * 55)

print(f"Passed: {passed}/{total}")
print(f"Accuracy: {passed / total * 100:.1f}%")
