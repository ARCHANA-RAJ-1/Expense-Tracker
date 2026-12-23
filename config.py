
import os
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
load_dotenv()

# MongoDB configuration
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://localhost:27017/"
)

client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=5000
)

# Verify database connection
client.admin.command("ping")

# Existing database — DO NOT CHANGE ITS NAME
db = client["expense_tracker"]

# Existing collections
transactions_collection = db["transactions"]
budgets_collection = db["budgets"]

# New collection for user accounts
users_collection = db["users"]

# Future feature collections
wallets_collection = db["wallets"]
savings_goals_collection = db["savings_goals"]
subscriptions_collection = db["subscriptions"]

# Create a unique email index
users_collection.create_index(
    "email",
    unique=True
)

print("RupeeFlow MongoDB connected successfully!")
