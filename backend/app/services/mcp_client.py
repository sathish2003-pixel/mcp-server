import asyncio
import json
import structlog
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ..config import settings, mcp_settings
from ..models.tool_call import ToolDefinition, ToolResult

logger = structlog.get_logger()


class MCPClientService:
    """Service for communicating with MCP servers."""

    def __init__(self):
        self._session: Optional[ClientSession] = None
        self._tools: List[ToolDefinition] = []
        self._connected = False
        self._read = None
        self._write = None
        self._lock = asyncio.Lock()

    @property
    def is_connected(self) -> bool:
        """Check if connected to MCP server."""
        return self._connected and self._session is not None

    @property
    def tools(self) -> List[ToolDefinition]:
        """Get cached tool definitions."""
        return self._tools

    async def connect(self) -> None:
        """Connect to the MCP server."""
        async with self._lock:
            if self._connected:
                return

            try:
                config = mcp_settings.servers.get("playwright")
                if not config:
                    raise ValueError("Playwright MCP server not configured")

                server_params = StdioServerParameters(
                    command=config.command,
                    args=config.args,
                    env=config.env if config.env else None
                )

                # Create the stdio client connection
                self._read, self._write = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: (None, None)
                )

                logger.info("Connecting to MCP server", command=config.command, args=config.args)

                self._stdio_context = stdio_client(server_params)
                self._read, self._write = await self._stdio_context.__aenter__()

                self._session_context = ClientSession(self._read, self._write)
                self._session = await self._session_context.__aenter__()

                # Initialize the session
                await self._session.initialize()

                self._connected = True
                logger.info("Connected to MCP server successfully")

                # Cache available tools
                await self._refresh_tools()

            except Exception as e:
                logger.error("Failed to connect to MCP server", error=str(e))
                self._connected = False
                raise

    async def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        async with self._lock:
            if not self._connected:
                return

            try:
                if self._session:
                    await self._session_context.__aexit__(None, None, None)
                if self._stdio_context:
                    await self._stdio_context.__aexit__(None, None, None)

                self._session = None
                self._connected = False
                self._tools = []
                logger.info("Disconnected from MCP server")
            except Exception as e:
                logger.error("Error disconnecting from MCP server", error=str(e))

    async def _refresh_tools(self) -> None:
        """Refresh the list of available tools from the server."""
        if not self._session:
            return

        try:
            result = await self._session.list_tools()
            self._tools = [
                ToolDefinition(
                    name=tool.name,
                    description=tool.description or "",
                    parameters=tool.inputSchema if hasattr(tool, 'inputSchema') else {}
                )
                for tool in result.tools
            ]
            logger.info("Refreshed tools list", tool_count=len(self._tools))
        except Exception as e:
            logger.error("Failed to refresh tools", error=str(e))

    async def list_tools(self) -> List[ToolDefinition]:
        """List available tools from the MCP server."""
        if not self.is_connected:
            await self.connect()
        return self._tools

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> ToolResult:
        """Execute a tool with the given arguments."""
        if not self.is_connected:
            await self.connect()

        if not self._session:
            return ToolResult(
                success=False,
                error="Not connected to MCP server"
            )

        import time
        start_time = time.time()

        try:
            logger.info("Calling MCP tool", tool_name=name, arguments=arguments)

            result = await self._session.call_tool(name, arguments)

            execution_time = (time.time() - start_time) * 1000

            # Extract content from result
            content_data = None
            screenshots = []

            if result.content:
                for item in result.content:
                    if hasattr(item, 'text'):
                        content_data = item.text
                    elif hasattr(item, 'data') and hasattr(item, 'mimeType'):
                        if 'image' in item.mimeType:
                            screenshots.append(item.data)

            logger.info("Tool call completed",
                       tool_name=name,
                       execution_time_ms=execution_time,
                       has_content=content_data is not None)

            return ToolResult(
                success=True,
                data=content_data,
                screenshots=screenshots,
                execution_time_ms=execution_time
            )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error("Tool call failed", tool_name=name, error=str(e))
            return ToolResult(
                success=False,
                error=str(e),
                execution_time_ms=execution_time
            )

    async def get_tools_for_prompt(self) -> str:
        """Get formatted tool descriptions for AI prompt."""
        tools = await self.list_tools()
        if not tools:
            return "No tools available."

        lines = []
        for tool in tools:
            lines.append(f"- {tool.name}: {tool.description}")
        return "\n".join(lines)


# Global MCP client instance
mcp_client = MCPClientService()
