"""
TruthGuard AI Backend - Configuration and Environment Settings
"""
import os
from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv

_ENV_PATH = Path(__file__).parents[1] / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=False)

class Settings(BaseModel):
    APP_NAME: str = "CRED LEARN AI Engine"
    API_V1_STR: str = "/api"
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    SERPER_API_KEY: str = os.getenv("SERPER_API_KEY", "")
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    PORT: int = int(os.getenv("PORT", "8000"))
    HOST: str = os.getenv("HOST", "127.0.0.1")

settings = Settings()
