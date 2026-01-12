from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import uuid


class TokenUsage(BaseModel):
    """Model for tracking token usage per message."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    message_id: str
    model: str
    role: Literal["user", "assistant"]
    input_tokens: int
    output_tokens: int
    total_tokens: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "session_id": "session_123",
                "message_id": "msg_456",
                "model": "claude-sonnet-4-20250514",
                "role": "assistant",
                "input_tokens": 1500,
                "output_tokens": 500,
                "total_tokens": 2000,
                "timestamp": "2025-01-05T12:00:00"
            }
        }


class TokenUsageStats(BaseModel):
    """Aggregated token usage statistics for a session."""
    session_id: str
    total_messages: int
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    models_used: list[str]
    first_message: datetime
    last_message: datetime
