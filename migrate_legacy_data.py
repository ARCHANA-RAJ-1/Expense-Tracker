
from config import (
    users_collection,
    transactions_collection,
    budgets_collection
)

def migrate_data():
    email = input("Enter your registered RupeeFlow email: ").strip().lower()

    user = users_collection.find_one({"email": email})

    if not user:
        print("Account not found. No changes made.")
        return

    print("\nAccount found:")
    print("Name:", user["name"])
    print("Email:", user["email"])

    user_id = str(user["_id"])

    legacy_filter = {
        "$or": [
            {"user_id": {"$exists": False}},
            {"user_id": None}
        ]
    }

    transaction_count = transactions_collection.count_documents(
        legacy_filter
    )

    budget_count = budgets_collection.count_documents(
        legacy_filter
    )

    print("\nRecords awaiting migration:")
    print("Transactions:", transaction_count)
    print("Budgets:", budget_count)

    confirmation = input(
        "\nIs this your account and are these your records? Type YES to continue: "
    )

    if confirmation != "YES":
        print("Migration cancelled. No changes made.")
        return

    transaction_result = transactions_collection.update_many(
        legacy_filter,
        {"$set": {"user_id": user_id}}
    )

    budget_result = budgets_collection.update_many(
        legacy_filter,
        {"$set": {"user_id": user_id}}
    )

    print("\nMigration completed!")
    print("Transactions assigned:", transaction_result.modified_count)
    print("Budgets assigned:", budget_result.modified_count)


if __name__ == "__main__":
    migrate_data()
