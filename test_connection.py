from config import (
    db,
    transactions_collection,
    budgets_collection,
    users_collection
)

print("Database:", db.name)

print("Transactions:", transactions_collection.count_documents({}))

print("Budgets:", budgets_collection.count_documents({}))

print("Users:", users_collection.count_documents({}))

print("RupeeFlow database test successful!")