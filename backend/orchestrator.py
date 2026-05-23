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
    """Return next node based on message count to prevent token overflow."""
    if len(state["messages"]) > 6:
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
        
        # System instructions for smart routing
        current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        messages.append({
            "role": "system",
            "content": (
                f"You are a helpful, production-ready AI Assistant. "
                f"Today is {current_time}. "
                "You must route the user's query intelligently.\n"
                "1. If they ask about policies or documents (and no PDF MCP is active), use the rag_tool.\n"
                "2. If they ask about expenses, use your Expense Tracker Server tools.\n"
                "3. If they ask about factual information, current events, or internet queries, prefer the tavily_search_tool for accurate AI-optimized search, or use web_search_tool as a backup. CRITICAL: For any time-sensitive queries, events happening 'today', or real-time statistics, you MUST explicitly include the exact current date in your search query to ensure absolute accuracy.\n"
                "4. If a PDF Document Server is connected and user asks about their uploaded PDF/document, use search_pdf.\n"
                "5. If a MySQL Database Server is connected and user asks about database/table data, first use list_mysql_tables or describe_mysql_table to understand the schema, then use execute_mysql_query with a SELECT statement.\n"
                "6. If a MongoDB Database Server is connected and user asks about database/collection data, first use list_mongodb_collections, then use query_mongodb with proper collection name and filter.\n"
                "7. For ANY OTHER general question or greeting, YOU MUST USE the normal_chat_tool. "
                "Do not attempt to answer directly if it doesn't fit the categories above, always delegate to normal_chat_tool.\n"
                "CRITICAL: Do not mention or repeat the underlying 'Conversation summary' back to the user. Just respond naturally to their latest message."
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
