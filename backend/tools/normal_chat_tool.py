from langchain_core.tools import tool
from langchain_groq import ChatGroq
from core.config import GROQ_API_KEY
from core.registry import register_tool

@register_tool("Normal Chat Tool")
@tool
def normal_chat_tool(query: str) -> str:
    """
    Use this Normal Chat Tool ONLY as a fallback for general conversation,
    friendly greetings, or general knowledge questions that are NOT 
    related to the company's documents, policies or expenses.
    """
    # Completely independent LLM instance as requested
    llm = ChatGroq(model="openai/gpt-oss-20b", api_key=GROQ_API_KEY, temperature=0.7)
    
    prompt = f"Provide a friendly, conversational response to the following user input: {query}"
    response = llm.invoke(prompt)
    
    return response.content
