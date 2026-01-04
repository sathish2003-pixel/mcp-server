from pydantic import BaseModel
from typing import List, Dict, Any
from .settings import settings


class MCPServerConfig(BaseModel):
    """MCP Server configuration."""
    command: str
    args: List[str]
    env: Dict[str, str] = {}


class MCPSettings(BaseModel):
    """MCP settings container."""
    servers: Dict[str, MCPServerConfig] = {}

    @classmethod
    def from_settings(cls) -> "MCPSettings":
        """Create MCP settings from environment settings."""
        args = settings.mcp_server_args.split(",")
        return cls(
            servers={
                "playwright": MCPServerConfig(
                    command=settings.mcp_server_command,
                    args=args
                )
            }
        )


mcp_settings = MCPSettings.from_settings()
