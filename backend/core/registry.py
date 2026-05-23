# A simple registry pattern to make adding new tools effortless.

_TOOLS = []

def register_tool(name: str):
    """
    Decorator to register a LangChain @tool into the global registry.
    """
    def decorator(tool_func):
        # We assume tool_func is already wrapped with Langchain's @tool
        _TOOLS.append(tool_func)
        return tool_func
    return decorator

def register_mcp_tools(tools_list: list):
    """
    Helper to bulk register tools fetched via an MCP Client
    """
    _TOOLS.extend(tools_list)

def get_registered_tools():
    return _TOOLS
