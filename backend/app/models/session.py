from pydantic import BaseModel, Field, computed_field
from typing import Optional, List, Literal, Any
from datetime import datetime
import random
import uuid


SessionStatus = Literal["active", "inactive", "closed"]
MessageRole = Literal["user", "assistant", "system"]


def generate_session_id() -> str:
    """Generate a session ID in format chat-XXXX."""
    return f"chat-{random.randint(1000, 9999)}"


class MessageMetadata(BaseModel):
    """Metadata attached to a message."""
    tool_calls: Optional[List[str]] = None
    screenshots: Optional[List[str]] = None
    error: Optional[bool] = None
    execution_time_ms: Optional[float] = None


class SessionMessage(BaseModel):
    """Message embedded within a session."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[MessageMetadata] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Session(BaseModel):
    """Browser session model with embedded messages."""
    id: str = Field(default_factory=generate_session_id)
    user_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)
    current_url: Optional[str] = None
    page_title: Optional[str] = None
    status: SessionStatus = "active"
    messages: List[SessionMessage] = Field(default_factory=list)

    @computed_field
    @property
    def message_count(self) -> int:
        """Get the number of messages in this session."""
        return len(self.messages)

    def touch(self) -> None:
        """Update last activity timestamp."""
        self.last_activity_at = datetime.utcnow()

    def add_message(self, role: MessageRole, content: str, metadata: Optional[MessageMetadata] = None) -> SessionMessage:
        """Add a message to this session."""
        message = SessionMessage(role=role, content=content, metadata=metadata)
        self.messages.append(message)
        self.touch()
        return message

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class SessionCreate(BaseModel):
    """Request model for creating a session."""
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))


class SessionInfo(BaseModel):
    """Public session information."""
    id: str
    created_at: datetime
    last_activity_at: datetime
    current_url: Optional[str] = None
    page_title: Optional[str] = None
    status: SessionStatus
    message_count: int
