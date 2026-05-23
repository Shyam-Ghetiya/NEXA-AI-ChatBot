import asyncio
import os
import sys
from langchain_mcp_adapters.client import MultiServerMCPClient
from core.registry import register_mcp_tools

# The server configuration exactly as defined in the existing project
SERVERS = {
    "Expense Tracker Server": {
        "transport" : "stdio",
        "command": "/Library/Frameworks/Python.framework/Versions/3.14/bin/uv",
        "args": [
            "run",
            "--with",
            "fastmcp",
            "--with",
            "pymongo",
            "fastmcp",
            "run",
            "/Users/shyamghetiya/Desktop/mcp_server/mongo_with_mcp/main.py"
        ],
        "env": {}
    },
}

_mcp_client = None

# Track dynamically connected data source MCP clients
_dynamic_clients = {}
_active_sources = set()

# Path to the mcp_servers directory
MCP_SERVERS_DIR = os.path.join(os.path.dirname(__file__), "../mcp_servers")

# UV binary path
UV_BIN = "/Library/Frameworks/Python.framework/Versions/3.14/bin/uv"


async def init_mcp_client():
    """
    Initializes the MultiServerMCPClient and registers all underlying tools.
    Required because MCP tools fetching is async.
    """
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MultiServerMCPClient(SERVERS)
        tools = await _mcp_client.get_tools()
        # Register the dynamically fetched tools into our global registry
        register_mcp_tools(tools)
    
    return _mcp_client


def get_mcp_client():
    return _mcp_client


def get_active_sources():
    """Return which data sources are currently connected."""
    return list(_active_sources)


async def connect_pdf_mcp():
    """Spawn the PDF MCP server and register its tools."""
    global _dynamic_clients, _active_sources

    server_path = os.path.join(MCP_SERVERS_DIR, "pdf_mcp_server.py")
    data_dir = os.path.join(os.path.dirname(__file__), "../data_store")

    config = {
        "PDF Document Server": {
            "transport": "stdio",
            "command": UV_BIN,
            "args": [
                "run",
                "--with", "fastmcp",
                "--with", "pymongo",
                "--with", "langchain-community",
                "--with", "langchain-huggingface",
                "--with", "faiss-cpu",
                "--with", "pypdf",
                "--with", "sentence-transformers",
                "fastmcp", "run", server_path
            ],
            "env": {"PDF_DATA_DIR": data_dir}
        }
    }

    # Close existing PDF client if any
    if "pdf" in _dynamic_clients:
        try:
            old = _dynamic_clients.pop("pdf")
            # Client will be garbage collected
        except Exception:
            pass

    client = MultiServerMCPClient(config)
    tools = await client.get_tools()
    register_mcp_tools(tools)
    _dynamic_clients["pdf"] = client
    _active_sources.add("pdf")

    return tools


async def connect_mysql_mcp(host: str, port: int, user: str, password: str, database: str):
    """Spawn the MySQL MCP server with user credentials and register its tools."""
    global _dynamic_clients, _active_sources

    server_path = os.path.join(MCP_SERVERS_DIR, "mysql_mcp_server.py")

    config = {
        "MySQL Database Server": {
            "transport": "stdio",
            "command": UV_BIN,
            "args": [
                "run",
                "--with", "fastmcp",
                "--with", "mysql-connector-python",
                "fastmcp", "run", server_path
            ],
            "env": {
                "MYSQL_HOST": host,
                "MYSQL_PORT": str(port),
                "MYSQL_USER": user,
                "MYSQL_PASSWORD": password,
                "MYSQL_DATABASE": database
            }
        }
    }

    if "mysql" in _dynamic_clients:
        try:
            old = _dynamic_clients.pop("mysql")
        except Exception:
            pass

    client = MultiServerMCPClient(config)
    tools = await client.get_tools()
    register_mcp_tools(tools)
    _dynamic_clients["mysql"] = client
    _active_sources.add("mysql")

    return tools


async def connect_mongodb_mcp(uri: str, database: str, collection: str = ""):
    """Spawn the MongoDB MCP server with user credentials and register its tools."""
    global _dynamic_clients, _active_sources

    server_path = os.path.join(MCP_SERVERS_DIR, "mongodb_mcp_server.py")

    env_vars = {
        "MONGO_URI": uri,
        "MONGO_DATABASE": database,
    }
    if collection:
        env_vars["MONGO_COLLECTION"] = collection

    config = {
        "MongoDB Database Server": {
            "transport": "stdio",
            "command": UV_BIN,
            "args": [
                "run",
                "--with", "fastmcp",
                "--with", "pymongo",
                "fastmcp", "run", server_path
            ],
            "env": env_vars
        }
    }

    if "mongodb" in _dynamic_clients:
        try:
            old = _dynamic_clients.pop("mongodb")
        except Exception:
            pass

    client = MultiServerMCPClient(config)
    tools = await client.get_tools()
    register_mcp_tools(tools)
    _dynamic_clients["mongodb"] = client
    _active_sources.add("mongodb")

    return tools
