from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any
from datetime import datetime
import uuid

from .session import SessionMessage


class ChatRequest(BaseModel):
    """Request model for chat messages."""
    message: str
    session_id: Optional[str] = None
    model: str = "claude-sonnet-4-20250514"  # Default to Sonnet 4


class ChatResponse(BaseModel):
    """Response model for chat messages."""
    message: Optional[SessionMessage] = None
    session_id: str
    screenshots: List[str] = []
