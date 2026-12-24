
from config import (
    users_collection,
    transactions_collection,
    budgets_collection
)

email = input("Enter your registered email: ").strip().lower()
user = users_collection.find_one({"email": email})

if not user:
    print("User not found!")
else:
    user_id = str(user["_id"])

    transactions = transactions_collection.count_documents(
        {"user_id": user_id}
    )

    budgets = budgets_collection.count_documents(
        {"user_id": user_id}
    )

    print("\nRupeeFlow Data Verification")
    print("---------------------------")
    print("Account:", user["email"])
    print("Transactions:", transactions)
    print("Budgets:", budgets)
