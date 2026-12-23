
import os
from datetime import datetime
from pymongo import MongoClient
from bson import json_util

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")

db = client["expense_tracker"]

# Create a timestamped backup folder
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_folder = f"RupeeFlow_Backup_{timestamp}"

os.makedirs(backup_folder, exist_ok=True)

# Back up every collection
collections = db.list_collection_names()

for collection_name in collections:

    collection = db[collection_name]

    records = list(collection.find())

    file_path = os.path.join(
        backup_folder,
        f"{collection_name}.json"
    )

    with open(file_path, "w", encoding="utf-8") as file:
        file.write(json_util.dumps(records, indent=4))

    print(f"Backed up {collection_name}: {len(records)} records")

client.close()

print("\nBackup completed successfully!")
print(f"Backup location: {backup_folder}")
