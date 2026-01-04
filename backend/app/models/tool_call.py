from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, Literal, List
from datetime import datetime
import uuid


ToolCallStatus = Literal["pending", "running", "completed", "failed"]


class ToolParameter(BaseModel):
    """Tool parameter definition."""
    name: str
    type: str
    description: str
    required: bool = False


class ToolDefinition(BaseModel):
    """Tool definition from MCP server."""
    name: str
    description: str
    parameters: Dict[str, Any] = {}


class ToolCall(BaseModel):
    """Record of a tool call execution."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    parameters: Dict[str, Any]
    status: ToolCallStatus = "pending"
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolResult(BaseModel):
    """Result of a tool execution."""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    screenshots: List[str] = []
    execution_time_ms: float = 0
