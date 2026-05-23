from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langchain.messages import RemoveMessage, HumanMessage
from langchain_groq import ChatGroq

from core.registry import get_registered_tools
from core.db import get_mongodb_saver, get_user_mongodb_saver
from core.config import GROQ_API_KEY
import datetime
import tools.rag_tool
import tools.web_search_tool
import tools.tavily_search_tool
import tools.normal_chat_tool

llm = ChatGroq(model="openai/gpt-oss-20b", api_key=GROQ_API_KEY, temperature=0)

class ChatState(MessagesState):
    summary: str

def should_summarize(state: ChatState):
    """Return next node based on message count to prevent token overflow.
    Threshold raised to 12 so summarization (an extra LLM call) runs less often.
    """
    if len(state["messages"]) > 12:
        return "summarize"
    return "chat"

def summarize_conversation(state: ChatState):
    existing_summary = state.get("summary", "")
    if existing_summary:
        prompt = f"Existing summary:\n{existing_summary}\n\nExtend the summary using the new conversation above."
    else:
        prompt = "Summarize the conversation above."
        
    messages_for_summary = state["messages"] + [HumanMessage(content=prompt)]
    response = llm.invoke(messages_for_summary)
    
    # Keep last 2 messages (trim the rest)
    messages_to_delete = state["messages"][:-2]
    return {
        "summary": response.content,
        "messages": [RemoveMessage(id=m.id) for m in messages_to_delete],
    }

# Cache compiled graphs per user_id to avoid rebuilding on every request
_user_graphs = {}

async def build_graph(user_id: int = None):
    """
    Build the LangGraph orchestrator.
    If user_id is provided, uses a per-user MongoDB checkpointer (db_app_{user_id}).
    If user_id is None, falls back to the default global checkpointer.
    """
    # Make sure we got all tools from the registry
    tools = get_registered_tools()
    llm_with_tools = llm.bind_tools(tools)

    def chat_node(state: ChatState):
        messages = []
        summary = state.get("summary", "")
        if summary:
            messages.append({
                "role": "system",
                "content": f"Conversation summary:\n{summary}"
            })
        
        # System instructions for smart routing - kept terse to reduce token cost / TTFT
        current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        messages.append({
            "role": "system",
            "content": (
                f"You are a helpful AI Assistant. Today is {current_time}. "
                "Route the user's query to the right tool:\n"
                "- policies/documents (no PDF MCP active): rag_tool\n"
                "- expenses: Expense Tracker Server tools\n"
                "- facts/current events/internet: prefer tavily_search_tool (fallback: web_search_tool). "
                "For time-sensitive queries, include the explicit current date in the search query.\n"
                "- uploaded PDF (PDF MCP active): search_pdf\n"
                "- MySQL data: list_mysql_tables or describe_mysql_table first, then execute_mysql_query (SELECT only)\n"
                "- MongoDB data: list_mongodb_collections first, then query_mongodb\n"
                "- anything else (greetings, general chat): normal_chat_tool. Never answer directly.\n"
                "Never repeat the 'Conversation summary' back to the user."
            )
        })
        messages.extend(state["messages"])
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(tools)

    builder = StateGraph(ChatState)
    builder.add_node("chat", chat_node)
    builder.add_node("tools", tool_node)
    builder.add_node("summarize", summarize_conversation)

    builder.add_conditional_edges(START, should_summarize)
    builder.add_edge("summarize", "chat")
    builder.add_conditional_edges("chat", tools_condition)
    builder.add_edge("tools", "chat")

    if user_id is not None:
        checkpointer = get_user_mongodb_saver(user_id)
    else:
        checkpointer = get_mongodb_saver()
    
    graph = builder.compile(checkpointer=checkpointer)
    return graph


async def get_user_graph(user_id: int):
    """
    Get or create a cached graph for a specific user.
    Each user gets their own graph with their own checkpointer.
    """
    if user_id not in _user_graphs:
        _user_graphs[user_id] = await build_graph(user_id=user_id)
    return _user_graphs[user_id]


async def rebuild_user_graph(user_id: int):
    """Force rebuild a user's graph (e.g., after connecting new data sources)."""
    _user_graphs[user_id] = await build_graph(user_id=user_id)
    return _user_graphs[user_id]
