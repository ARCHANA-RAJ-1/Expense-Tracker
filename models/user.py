
from flask_login import UserMixin
from bson import ObjectId
from config import users_collection


class User(UserMixin):

    def __init__(self, user_data):
        self.id = str(user_data["_id"])
        self.name = user_data["name"]
        self.email = user_data["email"]
        self.currency = user_data.get("currency", "INR")

    @staticmethod
    def get(user_id):
        try:
            user_data = users_collection.find_one({
                "_id": ObjectId(user_id)
            })

            if user_data:
                return User(user_data)

        except Exception:
            return None

        return None
