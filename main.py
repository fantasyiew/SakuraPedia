"""
Main FastAPI application for Japan Tourist Attractions Encyclopedia.

Provides:
- Document upload and vector database building
- AI-powered Q&A with RAG
- RAG evaluation and strategy comparison
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.japan_tourist.api import api_router
from src.japan_tourist.config import get_config
from src.japan_tourist.logging_config import setup_logging

# Setup logging
config = get_config()
setup_logging(level=config.logging.level, use_json=(config.logging.format == "json"))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting Japan Tourist Attractions Encyclopedia API")

    # Initialize services on startup
    # (Vector store is lazily initialized on first use)

    yield

    logger.info("Shutting down Japan Tourist Attractions Encyclopedia API")


app = FastAPI(
    title="Japan Tourist Attractions Encyclopedia",
    description="AI-powered RAG system for Tokyo tourist attractions",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "message": "Japan Tourist Attractions Encyclopedia API",
        "docs": "/docs",
        "version": "0.1.0",
    }


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
