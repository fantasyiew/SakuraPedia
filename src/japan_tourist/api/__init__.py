"""
API routes for the Japan Tourist Attractions application.
"""

from fastapi import APIRouter

from .chat import router as chat_router
from .documents import router as documents_router
from .evaluation import router as evaluation_router

api_router = APIRouter()
api_router.include_router(documents_router)
api_router.include_router(chat_router)
api_router.include_router(evaluation_router)

__all__ = ["api_router"]
