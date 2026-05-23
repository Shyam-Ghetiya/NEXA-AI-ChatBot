from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    message: str
    thread_id: str

class ChatResponse(BaseModel):
    response: str

class SessionResponse(BaseModel):
    thread_id: str
    last_message: str

class HistoryResponse(BaseModel):
    thread_id: str
    messages: list
    summary: str

# ─────────────────────  Auth Models  ─────────────────────

class RegisterRequest(BaseModel):
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class AuthResponse(BaseModel):
    token: str
    email: str
    user_id: int
