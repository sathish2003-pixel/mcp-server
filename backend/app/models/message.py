from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any
from datetime import datetime
import uuid

from .session import SessionMessage


class ChatRequest(BaseModel):
    """Request model for chat messages."""
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Response model for chat messages."""
    message: Optional[SessionMessage] = None
    session_id: str
    screenshots: List[str] = []
