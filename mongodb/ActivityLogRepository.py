from pymongo.errors import PyMongoError


class ActivityLogRepository:
    def __init__(self, connection):
        self.collection = connection.collection

    def insert(self, document):
        try:
            return self.collection.insert_one(document).inserted_id
        except PyMongoError as error:
            raise ConnectionError(f"Could not write activity_log: {error}") from error

    def list_recent(self, limit=100):
        try:
            return list(self.collection.find({}).sort("timestamp", -1).limit(limit))
        except PyMongoError as error:
            raise ConnectionError(f"Could not read activity_log: {error}") from error
