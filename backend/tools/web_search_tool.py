from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from core.registry import register_tool

# Instantiate the standard LangChain DuckDuckGo Search
# We can pass region="us-en" or leave the default
ddg_tool = DuckDuckGoSearchRun()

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
    return ddg_tool.run(query)
