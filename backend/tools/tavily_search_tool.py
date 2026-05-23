import os
import time
from langchain_core.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults
from core.registry import register_tool
from core.config import TAVILY_API_KEY

# Set it in the environment because TavilySearchResults expects it there
if TAVILY_API_KEY:
    os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY

# Initialize the tavily search tool - reduced max_results=2 for faster LLM processing
try:
    tavily_tool = TavilySearchResults(max_results=2)
except Exception:
    tavily_tool = None

# 5-minute TTL cache so identical queries return instantly
_CACHE_TTL = 300
_cache = {}


@register_tool("Tavily Search Tool")
@tool
def tavily_search_tool(query: str):
    """
    An advanced AI-optimized web search tool using Tavily.
    Use this tool whenever you need extremely accurate, comprehensive, and factual
    information from the web, especially for time-sensitive, complex queries, or latest news.
    CRITICAL: For any time-sensitive queries, events happening 'today', or current live statistics,
    your `query` must explicitly spell out the exact current date
    instead of using relative words like 'today' or 'yesterday' to ensure accuracy.
    """
    if not TAVILY_API_KEY or not tavily_tool:
        return "TAVILY_API_KEY is not configured in the environment. Please ask the user to provide it."

    key = query.strip().lower()
    now = time.time()
    cached = _cache.get(key)
    if cached and now - cached[0] < _CACHE_TTL:
        return cached[1]

    result = tavily_tool.invoke({"query": query})
    _cache[key] = (now, result)
    return result
