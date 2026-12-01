"""
TruthGuard AI - FastAPI Application
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.endpoints import analyze

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("truthguard.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("TruthGuard AI Backend Starting Up...")
    logger.info(f"Gemini API Key configured: {'YES' if settings.GEMINI_API_KEY else 'NO (Demonstration & Heuristic mode active)'}")
    yield
    logger.info("TruthGuard AI Backend Shutting Down...")

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Backend API for TruthGuard AI Browser Agent Fact-Checking Extension",
    lifespan=lifespan
)

# Configure CORS so Chrome extension content scripts and side panel can connect smoothly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(analyze.router, prefix="/api", tags=["Verification"])

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "CRED LEARN AI Engine",
        "version": "1.2.0",
        "gemini_active": bool(settings.GEMINI_API_KEY),
        "default_mode": "Gemini Live AI" if settings.GEMINI_API_KEY else "CRED LEARN Verification Engine"
    }

@app.get("/")
async def root():
    return {
        "message": "CRED LEARN AI Backend is active and ready.",
        "documentation": "/docs"
    }
