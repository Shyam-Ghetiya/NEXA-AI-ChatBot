import uuid
import uvicorn
import json
import os
import shutil
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager
from langchain.messages import HumanMessage

from tools.mcp_tool import (
    init_mcp_client,
    connect_pdf_mcp,
    connect_mysql_mcp,
    connect_mongodb_mcp,
    get_active_sources
)
from orchestrator import build_graph, get_user_graph, rebuild_user_graph
from models import ChatRequest, ChatResponse, SessionResponse, HistoryResponse, RegisterRequest, LoginRequest, AuthResponse
from core.db import get_db, get_auth_db, get_user_db
from core.config import GROQ_API_KEY
from core.auth import hash_password, verify_password, create_token, get_current_user
from langchain_groq import ChatGroq
from tools.rag_tool import rebuild_rag_index

graph = None  # Legacy global graph (kept for backward compat during startup)
title_llm = ChatGroq(model="openai/gpt-oss-20b", api_key=GROQ_API_KEY, temperature=0.7)


def _seed_default_user():
    """
    Seed the default user (shyamdummy10@gmail.com / shyam123) on startup.
    Also migrate existing chatbot_db data to db_app_1.
    """
    auth_db = get_auth_db()
    users_col = auth_db["users"]

    existing = users_col.find_one({"email": "shyamdummy10@gmail.com"})
    if existing:
        print(f"Seed user already exists with user_id={existing['user_id']}")
        return

    # Create user with user_id 1
    hashed = hash_password("shyam123")
    users_col.insert_one({
        "user_id": 1,
        "email": "shyamdummy10@gmail.com",
        "password": hashed,
    })

    # Set the counter so next user gets user_id=2
    auth_db["counters"].update_one(
        {"_id": "user_id"},
        {"$set": {"seq": 1}},
        upsert=True
    )

    # Migrate existing data to db_app_1
    from core.db import _get_client
    client = _get_client()
    new_db = get_user_db(1)

    # 1. Migrate thread_titles from chatbot_db
    old_titles_db = get_db()  # chatbot_db
    try:
        docs = list(old_titles_db["thread_titles"].find())
        if docs and new_db["thread_titles"].count_documents({}) == 0:
            for doc in docs:
                doc.pop("_id", None)
            new_db["thread_titles"].insert_many(docs)
            print(f"  Migrated {len(docs)} thread titles from chatbot_db → db_app_1")
    except Exception as e:
        print(f"  Migration warning for thread_titles: {e}")

    # 2. Migrate checkpoints from checkpointing_db (MongoDBSaver's default db)
    old_checkpoint_db = client["checkpointing_db"]
    for col_name in ["checkpoints", "checkpoint_writes", "checkpoint_blobs"]:
        try:
            docs = list(old_checkpoint_db[col_name].find())
            if docs and new_db[col_name].count_documents({}) == 0:
                for doc in docs:
                    doc.pop("_id", None)
                new_db[col_name].insert_many(docs)
                print(f"  Migrated {len(docs)} docs from checkpointing_db.{col_name} → db_app_1.{col_name}")
            elif not docs:
                print(f"  checkpointing_db.{col_name}: no docs to migrate")
        except Exception as e:
            print(f"  Migration warning for {col_name}: {e}")

    print("Seed user created: shyamdummy10@gmail.com (user_id=1)")


def _get_next_user_id():
    """Get the next auto-incremented user_id from the auth DB counter."""
    auth_db = get_auth_db()
    result = auth_db["counters"].find_one_and_update(
        {"_id": "user_id"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=True
    )
    return result["seq"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    global graph
    print("Seeding default user...")
    _seed_default_user()
    print("Initializing MCP Client & dynamically fetching tools...")
    await init_mcp_client()
    print("Building LangGraph Orchestrator (default)...")
    graph = await build_graph()
    print("Backend Ready!")
    yield

app = FastAPI(title="Beautiful Chatbot API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────  Helper: Rebuild Graph  ─────────────────────

async def _rebuild_graph_for_user(user_id: int):
    """Rebuild the orchestrator graph for a specific user so newly registered tools become visible."""
    await rebuild_user_graph(user_id)
    print(f"Graph rebuilt for user_id={user_id} with updated tool registry.")


async def _rebuild_graph():
    """Rebuild the global graph (legacy, used for MCP connections that are session-global)."""
    global graph
    graph = await build_graph()
    print("Global graph rebuilt with updated tool registry.")

# ─────────────────────  Auth Endpoints  ─────────────────────

@app.post("/register")
async def register(req: RegisterRequest):
    email = req.email.strip().lower()
    password = req.password.strip()

    # Validation
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required.")
    if "@" not in email or "." not in email:
        raise HTTPException(status_code=400, detail="Invalid email format.")
    if len(password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters.")

    auth_db = get_auth_db()
    users_col = auth_db["users"]

    # Check duplicate
    if users_col.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    # Create user
    user_id = _get_next_user_id()
    hashed = hash_password(password)

    users_col.insert_one({
        "user_id": user_id,
        "email": email,
        "password": hashed,
    })

    token = create_token({"user_id": user_id, "email": email})
    return {"token": token, "email": email, "user_id": user_id}


@app.post("/login")
async def login(req: LoginRequest):
    email = req.email.strip().lower()
    password = req.password.strip()

    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required.")

    auth_db = get_auth_db()
    users_col = auth_db["users"]

    user = users_col.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if not verify_password(password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_token({"user_id": user["user_id"], "email": user["email"]})
    return {"token": token, "email": user["email"], "user_id": user["user_id"]}


@app.get("/me")
async def get_me(request: Request):
    user = get_current_user(request)
    return {"user_id": user["user_id"], "email": user["email"]}

# ─────────────────────  Streaming Chat  ─────────────────────

@app.post("/stream_chat")
async def stream_chat_endpoint(request: Request):
    user = get_current_user(request)
    user_id = user["user_id"]
    user_graph = await get_user_graph(user_id)
    user_db = get_user_db(user_id)

    body = await request.json()
    message = body.get("message", "")
    thread_id = body.get("thread_id", "") or str(uuid.uuid4())

    config = {"configurable": {"thread_id": thread_id}}
    
    if not body.get("thread_id"):
        def generate_and_save_title():
            try:
                few_shot = (
                    "Context: You are titling a chat. Be concise (max 4-5 words).\n"
                    "User: Write a python loop\nTitle: Python Loop Example\n"
                    "User: What is the weather in NYC?\nTitle: NYC Weather Query\n"
                    f"User: {message}\nTitle:"
                )
                res = title_llm.invoke([{"role": "user", "content": few_shot}])
                title = res.content.strip().replace('"', '')
                if not title: title = "New Conversation"
                user_db["thread_titles"].insert_one({"thread_id": thread_id, "title": title})
            except Exception as e:
                pass
                
        import asyncio
        asyncio.create_task(asyncio.to_thread(generate_and_save_title))

    DELIM = chr(10)

    # Friendly status text per tool so the user sees what's actually happening
    TOOL_STATUS = {
        "tavily_search_tool": "Searching the web for the latest info...",
        "web_search_tool": "Searching the web...",
        "rag_tool": "Searching your documents...",
        "search_pdf": "Reading your PDF...",
        "execute_mysql_query": "Querying MySQL...",
        "list_mysql_tables": "Inspecting MySQL schema...",
        "describe_mysql_table": "Inspecting MySQL schema...",
        "query_mongodb": "Querying MongoDB...",
        "list_mongodb_collections": "Inspecting MongoDB collections...",
    }

    async def event_generator():
        yield json.dumps({"type": "thread_id", "value": thread_id}) + DELIM

        max_retries = 3
        for attempt in range(max_retries):
            try:
                last_node = ""
                announced_tool = None
                saw_normal_chat = False
                async for msg, metadata in user_graph.astream({"messages": [HumanMessage(content=message)]}, stream_mode="messages", config=config):
                    node = metadata.get("langgraph_node", "")

                    # Detect tool name from AIMessage tool_calls before tool node runs
                    tool_calls = getattr(msg, "tool_calls", None)
                    if node == "chat" and tool_calls:
                        for tc in tool_calls:
                            tname = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
                            if tname == "normal_chat_tool":
                                saw_normal_chat = True
                                continue
                            if tname and tname != announced_tool:
                                announced_tool = tname
                                status_text = TOOL_STATUS.get(tname, f"Running {tname}...")
                                yield json.dumps({"type": "status", "value": status_text}) + DELIM

                    # Fallback generic status when entering tool execution (skip for normal chat)
                    if node == "tools" and last_node != "tools" and not announced_tool and not saw_normal_chat:
                        yield json.dumps({"type": "status", "value": "Searching data sources..."}) + DELIM

                    # Only stream text content from the chat node (final LLM response)
                    if node == "chat" and msg.content and isinstance(msg.content, str):
                        yield json.dumps({"type": "chunk", "value": msg.content}) + DELIM

                    last_node = node
                # Success - break out of retry loop
                break
            except Exception as e:
                error_str = str(e)
                print(f"Stream error (attempt {attempt+1}/{max_retries}):", error_str)
                
                # Handle rate limit errors with retry
                if "429" in error_str or "rate_limit" in error_str.lower() or "rate limit" in error_str.lower():
                    if attempt < max_retries - 1:
                        wait_time = [3, 5, 8][attempt]
                        yield json.dumps({"type": "status", "value": f"Rate limited, retrying in {wait_time}s..."}) + DELIM
                        import asyncio
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        yield json.dumps({"type": "error", "value": "Rate limit exceeded. Please wait a moment and try again."}) + DELIM
                # Handle tool choice errors with fallback
                elif "tool choice" in error_str.lower() or "tool_choice" in error_str.lower():
                    try:
                        from langchain_groq import ChatGroq as _FallbackLLM
                        fallback_llm = _FallbackLLM(model="openai/gpt-oss-20b", api_key=GROQ_API_KEY, temperature=0)
                        fallback_response = fallback_llm.invoke([{"role": "user", "content": message}])
                        if fallback_response.content:
                            yield json.dumps({"type": "chunk", "value": fallback_response.content}) + DELIM
                        else:
                            yield json.dumps({"type": "error", "value": "Generation stopped unexpectedly."}) + DELIM
                    except Exception as fallback_err:
                        print("Fallback error:", fallback_err)
                        yield json.dumps({"type": "error", "value": "Generation stopped unexpectedly."}) + DELIM
                    break
                else:
                    yield json.dumps({"type": "error", "value": "Generation stopped unexpectedly."}) + DELIM
                    break

    return StreamingResponse(event_generator(), media_type="text/plain")

# ─────────────────────  Legacy Chat (non-streaming)  ─────────────────────

@app.post("/chat")
async def chat(request: Request):
    user = get_current_user(request)
    user_id = user["user_id"]
    user_graph = await get_user_graph(user_id)
    user_db = get_user_db(user_id)

    body = await request.json()
    message = body.get("message", "")
    thread_id = body.get("thread_id", "")
    is_new = False
    
    if not thread_id:
        thread_id = str(uuid.uuid4())
        is_new = True
        
    # Generate Title if new
    if is_new:
        try:
            title_prompt = f"""Generate a short, descriptive title (max 4-5 words) for a chat conversation that starts with this message: "{message}"

Examples:
- "What is machine learning?" -> "Machine Learning Basics"
- "How to cook pasta?" -> "Pasta Cooking Guide"
- "Help with Python code" -> "Python Programming Help"
- "Tell me a joke" -> "Jokes and Humor"

Title:"""
            title_res = title_llm.invoke(title_prompt).content.strip()
            # Clean quotes if any
            if title_res.startswith('"') and title_res.endswith('"'):
                title_res = title_res[1:-1]
            if len(title_res) > 25:
                title_res = title_res[:22] + "..."
            user_db["thread_titles"].insert_one({"thread_id": thread_id, "title": title_res})
        except Exception as e:
            fallback = message[:20] + "..." if len(message) > 20 else message
            user_db["thread_titles"].insert_one({"thread_id": thread_id, "title": fallback})
            print("Title generation failed, used fallback:", e)
        
    config = {"configurable": {"thread_id": thread_id}}
    
    try:
        result = await user_graph.ainvoke(
            {"messages": [HumanMessage(content=message)]}, 
            config=config
        )
        messages = result.get("messages", [])
        if messages:
            last_message = messages[-1].content
        else:
            last_message = "No response generated."
            
        return {"response": last_message, "thread_id": thread_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ─────────────────────  History & Chat Management  ─────────────────────

@app.get("/history/{thread_id}")
async def get_history(thread_id: str, request: Request):
    user = get_current_user(request)
    user_id = user["user_id"]
    user_graph = await get_user_graph(user_id)
    user_db = get_user_db(user_id)
    
    config = {"configurable": {"thread_id": thread_id}}
    
    messages_out = []
    # Convert streaming history to list and reverse it to parse chronologically (oldest to newest)
    history_snapshots = list(user_graph.get_state_history(config))
    history_snapshots.reverse()
    
    seen_ids = set()
    summary_text = ""
    
    for state_snap in history_snapshots:
        vals = state_snap.values
        if "summary" in vals:
            summary_text = vals["summary"] # Will hold newest summary by the end
            
        # extract messages chronologically
        for m in vals.get("messages", []):
            mid = getattr(m, "id", None)
            if mid and mid not in seen_ids:
                seen_ids.add(mid)
                messages_out.append({"role": m.type, "content": m.content})
    
    title = ""
    title_doc = user_db["thread_titles"].find_one({"thread_id": thread_id})
    if title_doc:
        title = title_doc.get("title", "")
        
    return {
        "thread_id": thread_id,
        "messages": messages_out,
        "summary": summary_text,
        "title": title
    }

@app.get("/chats")
async def list_chats(request: Request):
    user = get_current_user(request)
    user_id = user["user_id"]
    user_db = get_user_db(user_id)
    
    try:
        # Filter explicitly to active threads that actually survived to title generation
        titles_cursor = user_db["thread_titles"].find()
        sessions = []
        for doc in titles_cursor:
            t_id = doc.get("thread_id")
            title = doc.get("title", f"Session: {t_id[:8]}...")
            if t_id:
                sessions.append({"thread_id": t_id, "last_message": title})
        # Reverse to show newest first generally (if MongoDB _id sorted naturally)
        return sessions[::-1]
    except Exception as e:
        print("Could not list distinct threads from checkpoints:", e)
        return []

# ─────────────────────  File Upload (Legacy)  ─────────────────────

@app.post("/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    user = get_current_user(request)
    
    target_dir = os.path.join(os.path.dirname(__file__), "data_store")
    os.makedirs(target_dir, exist_ok=True)
    
    target_path = os.path.join(target_dir, file.filename)
    try:
        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Re-initialize the FAISS index with the new files
        rebuild_rag_index()
        
        return {"status": "success", "message": f"{file.filename} uploaded and RAG indexed."}
    except Exception as e:
        print("Upload Error:", e)
        raise HTTPException(status_code=500, detail="Could not upload or index file.")

# ─────────────────────  Data Source Connections  ─────────────────────

@app.post("/connect/pdf")
async def connect_pdf(request: Request, file: UploadFile = File(...)):
    """Upload a PDF and spawn the PDF MCP server."""
    user = get_current_user(request)
    
    target_dir = os.path.join(os.path.dirname(__file__), "data_store")
    os.makedirs(target_dir, exist_ok=True)

    target_path = os.path.join(target_dir, file.filename)
    try:
        with open(target_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save PDF: {e}")

    try:
        tools = await connect_pdf_mcp()
        await _rebuild_graph_for_user(user["user_id"])
        tool_names = [t.name for t in tools]
        return {
            "status": "success",
            "message": f"{file.filename} uploaded. PDF MCP server connected.",
            "tools": tool_names
        }
    except Exception as e:
        print("PDF MCP connect error:", e)
        raise HTTPException(status_code=500, detail=f"PDF MCP server failed: {e}")


class MySQLConnectRequest(BaseModel):
    host: str = "localhost"
    port: int = 3306
    username: str = "root"
    password: str = ""
    database: str = ""

@app.post("/connect/mysql")
async def connect_mysql(req: MySQLConnectRequest, request: Request):
    """Connect to a MySQL database by spawning the MySQL MCP server."""
    user = get_current_user(request)
    
    try:
        tools = await connect_mysql_mcp(
            host=req.host,
            port=req.port,
            user=req.username,
            password=req.password,
            database=req.database
        )
        await _rebuild_graph_for_user(user["user_id"])
        tool_names = [t.name for t in tools]
        return {
            "status": "success",
            "message": f"Connected to MySQL database '{req.database}' at {req.host}:{req.port}.",
            "tools": tool_names
        }
    except Exception as e:
        print("MySQL MCP connect error:", e)
        raise HTTPException(status_code=500, detail=f"MySQL connection failed: {e}")


class MongoDBConnectRequest(BaseModel):
    uri: str = "mongodb://localhost:27017/"
    database: str = ""
    collection: str = ""

@app.post("/connect/mongodb")
async def connect_mongodb(req: MongoDBConnectRequest, request: Request):
    """Connect to a MongoDB database by spawning the MongoDB MCP server."""
    user = get_current_user(request)
    
    try:
        tools = await connect_mongodb_mcp(
            uri=req.uri,
            database=req.database,
            collection=req.collection
        )
        await _rebuild_graph_for_user(user["user_id"])
        tool_names = [t.name for t in tools]
        return {
            "status": "success",
            "message": f"Connected to MongoDB database '{req.database}'.",
            "tools": tool_names
        }
    except Exception as e:
        print("MongoDB MCP connect error:", e)
        raise HTTPException(status_code=500, detail=f"MongoDB connection failed: {e}")


@app.get("/datasource/status")
async def datasource_status():
    """Return currently active data source connections."""
    return {"active_sources": get_active_sources()}

# ─────────────────────  Delete Chat  ─────────────────────

@app.delete("/chats/{thread_id}")
async def delete_chat(thread_id: str, request: Request):
    user = get_current_user(request)
    user_id = user["user_id"]
    user_db = get_user_db(user_id)
    
    try:
        # Delete title reference so it vanishes from UI lists immediately
        user_db["thread_titles"].delete_many({"thread_id": thread_id})
        
        # Delete internal LangGraph checkpointing memory references
        user_db["checkpoints"].delete_many({"thread_id": thread_id})
        user_db["checkpoint_writes"].delete_many({"thread_id": thread_id})
        user_db["checkpoint_blobs"].delete_many({"thread_id": thread_id})
        
        return {"status": "success", "message": f"Thread {thread_id} deleted."}
    except Exception as e:
        print("Error deleting thread:", e)
        raise HTTPException(status_code=500, detail="Failed to delete thread")



if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
