import time
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from core.registry import register_tool

# Instantiate the standard LangChain DuckDuckGo Search
ddg_tool = DuckDuckGoSearchRun()

# 5-minute TTL cache so identical queries return instantly
_CACHE_TTL = 300
_cache = {}


@register_tool("Web Search Tool")
@tool
def web_search_tool(query: str):
    """
    A wrapper to execute reliable DuckDuckGo searches for factual queries.
    Use this tool when you need real-world facts.
    CRITICAL: For any time-sensitive queries, events happening 'today', or current live statistics,
    your `query` must explicitly spell out the exact current date
    instead of using relative words like 'today' or 'yesterday' to ensure accuracy.
    """
    key = query.strip().lower()
    now = time.time()
    cached = _cache.get(key)
    if cached and now - cached[0] < _CACHE_TTL:
        return cached[1]

    result = ddg_tool.run(query)
    _cache[key] = (now, result)
    return result
