"""Connect to only the configured MongoDB activity_log collection."""
from pymongo import MongoClient
from pymongo.errors import PyMongoError


class MongoDBConnection:
    COLLECTION_NAME = "activity_log"

    def __init__(self, config, client_factory=MongoClient):
        self.database_name = config.get("mongodb", "database").strip()
        collection_name = config.get("mongodb", "collection").strip()
        if not self.database_name or self.database_name.upper().startswith("REPLACE_"):
            raise ValueError("Set the existing Telehealth MongoDB database name in config.ini.")
        if collection_name != self.COLLECTION_NAME:
            raise ValueError("Telehealth is restricted to the single activity_log collection.")
        self.client = client_factory(
            config.get("mongodb", "uri"),
            serverSelectionTimeoutMS=config.getint("mongodb", "server_selection_timeout_ms", 3000),
            tz_aware=True,
        )
        self.collection = self.client[self.database_name][self.COLLECTION_NAME]

    def verify_connection(self):
        try:
            return self.client.admin.command("ping")
        except PyMongoError as error:
            raise ConnectionError(f"MongoDB is unavailable: {error}") from error

    def close(self):
        self.client.close()
