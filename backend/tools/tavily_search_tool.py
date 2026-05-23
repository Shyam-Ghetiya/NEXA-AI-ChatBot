import os
from langchain_core.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults
from core.registry import register_tool
from core.config import TAVILY_API_KEY

# Set it in the environment because TavilySearchResults expects it there
if TAVILY_API_KEY:
    os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY

# Initialize the tavily search tool
try:
    tavily_tool = TavilySearchResults(max_results=3)
except Exception:
    tavily_tool = None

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
    
    return tavily_tool.invoke({"query": query})
