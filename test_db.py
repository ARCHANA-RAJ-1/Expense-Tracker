
from config import transactions_collection

transaction = {
    "title": "Lunch",
    "amount": 150,
    "category": "Food",
    "type": "expense"
}

result = transactions_collection.insert_one(transaction)

print("Transaction added successfully!")
print("Transaction ID:", result.inserted_id)
