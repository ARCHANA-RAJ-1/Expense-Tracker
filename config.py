
from pymongo import MongoClient

# Connect to local MongoDB
client = MongoClient("mongodb://localhost:27017/")

# Select database
db = client["expense_tracker"]

# Select collection
transactions_collection = db["transactions"]
budgets_collection = db["budgets"]
print("MongoDB connected successfully!")
