
from flask_login import UserMixin
from bson import ObjectId
from config import users_collection


class User(UserMixin):

    def __init__(self, user_data):
        self.id = str(user_data["_id"])
        self.name = user_data["name"]
        self.email = user_data["email"]
        self.currency = user_data.get("currency", "INR")

        self.account_type = user_data.get(
            "account_type", "Personal"
        )

        self.company_name = user_data.get("company_name", "")
        self.organization_name = user_data.get("organization_name", "")
        self.department = user_data.get("department", "")
        self.institution_name = user_data.get("institution_name", "")
        self.course = user_data.get("course", "")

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
