import os
from dotenv import load_dotenv

# Load exactly from the absolute path known to have the environment variables
dotenv_path = "/Users/shyamghetiya/Desktop/original_chatbot/.env"
load_dotenv(dotenv_path)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
HF_TOKEN = os.getenv("HF_TOKEN")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# MongoDB Config
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.getenv("DATABASE_NAME", "chatbot_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "checkpoints")

# Auth Config
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "chatbot_super_secret_jwt_key_2026_xK9mP")
AUTH_DATABASE_NAME = os.getenv("AUTH_DATABASE_NAME", "chatbot_auth")

# We can enforce critical keys
if not GROQ_API_KEY:
    print("Warning: GROQ_API_KEY not found in environment.")
