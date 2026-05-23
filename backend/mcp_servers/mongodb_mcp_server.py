"""
MongoDB MCP Server
==================
A FastMCP server that connects to a user-specified MongoDB database
and exposes tools for querying collections.

Connection details are passed via environment variables:
  MONGO_URI, MONGO_DATABASE, MONGO_COLLECTION
"""

import os
import json
from datetime import datetime, date
from typing import Dict, Any
from fastmcp import FastMCP
from bson import ObjectId

mcp = FastMCP(name="MongoDB Database Server")

_client = None
_db = None


class JSONEncoder(json.JSONEncoder):
    """Custom encoder to handle ALL MongoDB/BSON types safely."""
    def default(self, o):
        if isinstance(o, ObjectId):
            return str(o)
        if isinstance(o, datetime):
            return o.isoformat()
        if isinstance(o, date):
            return o.isoformat()
        if isinstance(o, bytes):
            return o.decode("utf-8", errors="replace")
        # Catch-all for any other non-serializable type
        try:
            return str(o)
        except Exception:
            return repr(o)


def _get_db():
    """Establish or return cached MongoDB connection."""
    global _client, _db
    if _db is not None:
        return _db

    from pymongo import MongoClient

    uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    database = os.environ.get("MONGO_DATABASE", "test")

    _client = MongoClient(uri)
    _db = _client[database]
    return _db


@mcp.tool
def list_mongodb_collections() -> Dict[str, Any]:
    """
    List all collections in the connected MongoDB database.

    Returns:
        Dictionary with collection names
    """
    try:
        db = _get_db()
        collections = db.list_collection_names()
        return {
            "success": True,
            "collections": collections,
            "database": os.environ.get("MONGO_DATABASE", ""),
            "collection_count": len(collections)
        }
    except Exception as e:
        return {"success": False, "message": f"Error listing collections: {str(e)}"}


@mcp.tool
def query_mongodb(collection_name: str, filter_json: str = "{}") -> Dict[str, Any]:
    """
    Query a MongoDB collection using a JSON filter.

    Args:
        collection_name: The name of the collection to query
        filter_json: A JSON string representing the MongoDB query filter (default: {} for all documents)

    Returns:
        Dictionary with matched documents or 'not found' message
    """
    try:
        db = _get_db()

        if collection_name not in db.list_collection_names():
            return {
                "success": False,
                "message": f"Collection '{collection_name}' does not exist in the database."
            }

        try:
            query_filter = json.loads(filter_json)
        except json.JSONDecodeError:
            return {"success": False, "message": f"Invalid JSON filter: {filter_json}"}

        collection = db[collection_name]
        cursor = collection.find(query_filter).limit(50)
        docs = []
        for doc in cursor:
            # Serialize ObjectId to string
            clean_doc = json.loads(JSONEncoder().encode(doc))
            docs.append(clean_doc)

        if not docs:
            return {
                "success": True,
                "message": "Data not found in the database.",
                "documents": [],
                "count": 0
            }

        return {
            "success": True,
            "documents": docs,
            "count": len(docs),
            "collection": collection_name
        }
    except Exception as e:
        return {"success": False, "message": f"Query error: {str(e)}"}


@mcp.tool
def count_mongodb_documents(collection_name: str, filter_json: str = "{}") -> Dict[str, Any]:
    """
    Count documents in a MongoDB collection matching the filter.

    Args:
        collection_name: The name of the collection
        filter_json: A JSON string representing the query filter (default: {} for all)

    Returns:
        Dictionary with document count
    """
    try:
        db = _get_db()

        try:
            query_filter = json.loads(filter_json)
        except json.JSONDecodeError:
            return {"success": False, "message": f"Invalid JSON filter: {filter_json}"}

        count = db[collection_name].count_documents(query_filter)
        return {
            "success": True,
            "collection": collection_name,
            "count": count
        }
    except Exception as e:
        return {"success": False, "message": f"Count error: {str(e)}"}


if __name__ == "__main__":
    mcp.run()
