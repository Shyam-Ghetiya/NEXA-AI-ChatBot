from pymongo import MongoClient
from langgraph.checkpoint.mongodb import MongoDBSaver
from core.config import MONGODB_URI, DATABASE_NAME, COLLECTION_NAME, AUTH_DATABASE_NAME

# Global MongoClient instance
mongo_client = None


def _get_client():
    """Get or create the global MongoClient."""
    global mongo_client
    if mongo_client is None:
        mongo_client = MongoClient(MONGODB_URI)
    return mongo_client


def get_mongodb_saver():
    """
    Initializes and returns a MongoDBSaver instance for LangGraph checkpoints.
    Uses the default DATABASE_NAME (legacy/global).
    """
    client = _get_client()
    return MongoDBSaver(client)


def get_db():
    """
    Helper function to get the raw pymongo Database.
    Can be used for fetching user threads/history decoupled from LangGraph if needed.
    """
    client = _get_client()
    return client[DATABASE_NAME]


def get_auth_db():
    """
    Returns the central auth database (chatbot_auth).
    Used for storing users collection.
    """
    client = _get_client()
    return client[AUTH_DATABASE_NAME]


def get_user_db(user_id: int):
    """
    Returns a per-user database: db_app_{user_id}.
    Each user gets their own isolated database for chat data.
    """
    client = _get_client()
    db_name = f"db_app_{user_id}"
    return client[db_name]


def get_user_mongodb_saver(user_id: int):
    """
    Returns a MongoDBSaver targeting the user's individual database.
    Used for LangGraph checkpointing scoped to a specific user.
    """
    client = _get_client()
    db_name = f"db_app_{user_id}"
    return MongoDBSaver(client, db_name=db_name)


def close_db():
    global mongo_client
    if mongo_client:
        mongo_client.close()
