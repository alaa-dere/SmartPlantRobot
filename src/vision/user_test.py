from user_manager import UserManager

manager = UserManager()

print("Database initialized")

user = manager.register_user(
    "Alaa Test",
    "owner"
)

try:

    print("User registered:", user["name"])

    identified = manager.identify_user(
        user["token"]
    )

    assert identified is not None
    assert identified["name"] == "Alaa Test"

    print("User identification: PASS")

    manager.record_visit(user["id"])

    updated = manager.identify_user(
        user["token"]
    )

    assert updated["visit_count"] == 1

    print("Visit counter: PASS")

    assert manager.identify_user(
        "invalid_token"
    ) is None

    print("Unknown user handling: PASS")

finally:

    manager.delete_user(user["id"])

print("Test user deleted")
print("ALL TESTS PASSED")
