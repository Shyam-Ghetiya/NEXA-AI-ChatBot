"""
MySQL MCP Server
================
A FastMCP server that connects to a user-specified MySQL database
and exposes tools for natural language querying, table listing, and schema inspection.

Connection details are passed via environment variables:
  MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
"""

import os
from typing import Dict, Any, Optional
from fastmcp import FastMCP

mcp = FastMCP(name="MySQL Database Server")

_connection = None


def _get_connection():
    """Establish or return cached MySQL connection."""
    global _connection
    if _connection is not None:
        try:
            _connection.ping(reconnect=True)
            return _connection
        except Exception:
            _connection = None

    import mysql.connector

    host = os.environ.get("MYSQL_HOST", "localhost")
    port = int(os.environ.get("MYSQL_PORT", "3306"))
    user = os.environ.get("MYSQL_USER", "root")
    password = os.environ.get("MYSQL_PASSWORD", "")
    database = os.environ.get("MYSQL_DATABASE", "")

    _connection = mysql.connector.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database
    )
    return _connection


@mcp.tool
def list_mysql_tables() -> Dict[str, Any]:
    """
    List all tables in the connected MySQL database.

    Returns:
        Dictionary with table names
    """
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]
        cursor.close()
        return {
            "success": True,
            "tables": tables,
            "database": os.environ.get("MYSQL_DATABASE", ""),
            "table_count": len(tables)
        }
    except Exception as e:
        return {"success": False, "message": f"Error listing tables: {str(e)}"}


@mcp.tool
def describe_mysql_table(table_name: str) -> Dict[str, Any]:
    """
    Describe the schema of a MySQL table — column names, types, keys.

    Args:
        table_name: Name of the table to describe

    Returns:
        Dictionary with column definitions
    """
    try:
        conn = _get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f"DESCRIBE `{table_name}`")
        columns = cursor.fetchall()
        cursor.close()
        return {
            "success": True,
            "table": table_name,
            "columns": columns
        }
    except Exception as e:
        return {"success": False, "message": f"Error describing table: {str(e)}"}


@mcp.tool
def execute_mysql_query(sql_query: str) -> Dict[str, Any]:
    """
    Execute a read-only SQL SELECT query on the connected MySQL database.
    ONLY use SELECT statements. Do NOT use INSERT, UPDATE, DELETE, DROP, or ALTER.

    Args:
        sql_query: A valid SQL SELECT query to execute

    Returns:
        Dictionary with query results or error message
    """
    try:
        # Safety check: only allow SELECT
        normalized = sql_query.strip().upper()
        if not normalized.startswith("SELECT") and not normalized.startswith("SHOW"):
            return {
                "success": False,
                "message": "Only SELECT and SHOW queries are allowed for safety."
            }

        conn = _get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql_query)
        rows = cursor.fetchall()
        cursor.close()

        if not rows:
            return {
                "success": True,
                "message": "Data not found in the database.",
                "rows": [],
                "row_count": 0
            }

        return {
            "success": True,
            "rows": rows[:100],  # Cap at 100 rows for safety
            "row_count": len(rows),
            "truncated": len(rows) > 100
        }
    except Exception as e:
        return {"success": False, "message": f"Query execution error: {str(e)}"}


if __name__ == "__main__":
    mcp.run()
