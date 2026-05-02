from pymongo import MongoClient, ASCENDING
from pymongo.errors import (
    ConnectionFailure, DuplicateKeyError,
    ServerSelectionTimeoutError, NetworkTimeout, AutoReconnect,
)
from bson import ObjectId

_DB_ERR = "Lost connection to MongoDB.\nMake sure MongoDB is running and try again."


class Database:
    def __init__(self, uri="mongodb://localhost:27017/", db_name="user_management"):
        self.client = None
        self.db = None
        self.users = None
        self._connect(uri, db_name)

    def _connect(self, uri, db_name):
        try:
            self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            self.client.admin.command("ping")
            self.db = self.client[db_name]
            self.users = self.db["users"]
            self.users.create_index([("phone_number", ASCENDING)], unique=True)
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            raise ConnectionError(
                f"Unable to connect to MongoDB at {uri}.\n"
                f"Please make sure MongoDB is installed and running.\n\nDetails: {e}"
            )

    def add_user(self, data):
        try:
            result = self.users.insert_one(data.copy())
            return str(result.inserted_id)
        except DuplicateKeyError:
            raise ValueError("A user with this phone number already exists.")
        except (ConnectionFailure, ServerSelectionTimeoutError,
                NetworkTimeout, AutoReconnect):
            raise ConnectionError(_DB_ERR)

    def get_all_users(self):
        try:
            return list(self.users.find().sort("last_name", ASCENDING))
        except (ConnectionFailure, ServerSelectionTimeoutError,
                NetworkTimeout, AutoReconnect):
            raise ConnectionError(_DB_ERR)

    def search_users(self, query):
        regex = {"$regex": query, "$options": "i"}
        try:
            return list(self.users.find({
                "$or": [
                    {"first_name": regex},
                    {"last_name": regex},
                    {"birth_date": regex},
                    {"birth_place": regex},
                    {"phone_number": regex},
                ]
            }))
        except (ConnectionFailure, ServerSelectionTimeoutError,
                NetworkTimeout, AutoReconnect):
            raise ConnectionError(_DB_ERR)

    def update_user(self, user_id, data):
        try:
            result = self.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": data}
            )
            return result.modified_count > 0
        except DuplicateKeyError:
            raise ValueError("A user with this phone number already exists.")
        except (ConnectionFailure, ServerSelectionTimeoutError,
                NetworkTimeout, AutoReconnect):
            raise ConnectionError(_DB_ERR)

    def delete_user(self, user_id):
        try:
            result = self.users.delete_one({"_id": ObjectId(user_id)})
            return result.deleted_count > 0
        except (ConnectionFailure, ServerSelectionTimeoutError,
                NetworkTimeout, AutoReconnect):
            raise ConnectionError(_DB_ERR)

    def close(self):
        if self.client:
            self.client.close()
