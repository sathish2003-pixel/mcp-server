import asyncio
import json
import structlog
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ..config import settings, mcp_settings
from ..models.tool_call import ToolDefinition, ToolResult

logger = structlog.get_logger()


class MCPServerConnection:
    """Represents a single MCP server connection."""

    def __init__(self, server_id: str, config: Dict[str, Any]):
        self.server_id = server_id
        self.config = config
        self.session: Optional[ClientSession] = None
        self.connected = False
        self.stdio_context = None
        self.session_context = None
        self.read = None
        self.write = None
        self.tools: List[ToolDefinition] = []

        # Auto-snapshot configuration
        auto_snapshot_config = config.get("auto_snapshot", {})
        self.auto_snapshot_enabled = auto_snapshot_config.get("enabled", False)
        self.auto_snapshot_patterns = auto_snapshot_config.get("tool_patterns", [])
        self.auto_snapshot_cache_duration = auto_snapshot_config.get("cache_duration_seconds", 5)


class MCPClientService:
    """Service for communicating with multiple MCP servers."""

    def __init__(self):
        self._servers: Dict[str, MCPServerConnection] = {}
        self._tool_to_server: Dict[str, str] = {}  # Maps tool name to server ID
        self._lock = asyncio.Lock()
        self._config_file = Path(__file__).parent.parent.parent / "mcp_servers.json"
        # Track last snapshot time per session for auto-snapshot feature
        self._last_snapshot: Dict[str, float] = {}

    def _load_server_config(self) -> Dict[str, Any]:
        """Load server configuration from JSON file."""
        if not self._config_file.exists():
            logger.warning("MCP servers config file not found", path=str(self._config_file))
            return {"servers": {}}

        try:
            with open(self._config_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error("Failed to load MCP server config", error=str(e))
            return {"servers": {}}

    @property
    def is_connected(self) -> bool:
        """Check if any server is connected."""
        return any(server.connected for server in self._servers.values())

    @property
    def tools(self) -> List[ToolDefinition]:
        """Get cached tool definitions from all servers."""
        all_tools = []
        for server in self._servers.values():
            if server.connected:
                all_tools.extend(server.tools)
        return all_tools

    async def connect(self) -> None:
        """Connect to all enabled MCP servers."""
        async with self._lock:
            config_data = self._load_server_config()
            servers_config = config_data.get("servers", {})

            # Connect to each enabled server
            for server_id, server_config in servers_config.items():
                if not server_config.get("enabled", True):
                    logger.info("Skipping disabled server", server_id=server_id)
                    continue

                if server_id in self._servers and self._servers[server_id].connected:
                    logger.info("Server already connected", server_id=server_id)
                    continue

                try:
                    await self._connect_server(server_id, server_config)
                except Exception as e:
                    logger.error("Failed to connect to server, skipping",
                               server_id=server_id,
                               error=str(e))

    async def _connect_server(self, server_id: str, config: Dict[str, Any]) -> None:
        """Connect to a single MCP server."""
        try:
            connection = MCPServerConnection(server_id, config)

            server_params = StdioServerParameters(
                command=config["command"],
                args=config.get("args", []),
                env=config.get("env", {}) or None
            )

            logger.info("Connecting to MCP server",
                       server_id=server_id,
                       command=config["command"],
                       args=config.get("args", []))

            connection.stdio_context = stdio_client(server_params)
            connection.read, connection.write = await connection.stdio_context.__aenter__()

            connection.session_context = ClientSession(connection.read, connection.write)
            connection.session = await connection.session_context.__aenter__()

            # Initialize the session
            await connection.session.initialize()

            connection.connected = True
            self._servers[server_id] = connection

            logger.info("Connected to MCP server successfully", server_id=server_id)

            # Cache available tools
            await self._refresh_server_tools(server_id)

        except Exception as e:
            logger.error("Failed to connect to MCP server",
                        server_id=server_id,
                        error=str(e))
            raise

    async def disconnect(self) -> None:
        """Disconnect from all MCP servers."""
        async with self._lock:
            for server_id, connection in list(self._servers.items()):
                await self._disconnect_server(server_id)

    async def _disconnect_server(self, server_id: str) -> None:
        """Disconnect from a single MCP server."""
        if server_id not in self._servers:
            return

        connection = self._servers[server_id]
        if not connection.connected:
            return

        try:
            # Gracefully close the session first
            if connection.session and connection.session_context:
                try:
                    await connection.session_context.__aexit__(None, None, None)
                except Exception as e:
                    logger.warning("Error closing session context", server_id=server_id, error=str(e))

            # Then close the stdio connection
            if connection.stdio_context:
                try:
                    await connection.stdio_context.__aexit__(None, None, None)
                except Exception as e:
                    logger.warning("Error closing stdio context", server_id=server_id, error=str(e))

            connection.session = None
            connection.connected = False
            connection.tools = []

            # Remove tool mappings for this server
            tools_to_remove = [tool_name for tool_name, sid in self._tool_to_server.items() if sid == server_id]
            for tool_name in tools_to_remove:
                del self._tool_to_server[tool_name]

            del self._servers[server_id]

            logger.info("Disconnected from MCP server", server_id=server_id)
        except Exception as e:
            logger.error("Error disconnecting from MCP server", server_id=server_id, error=str(e))

    async def _refresh_server_tools(self, server_id: str) -> None:
        """Refresh the list of available tools from a specific server."""
        if server_id not in self._servers:
            return

        connection = self._servers[server_id]
        if not connection.session:
            return

        try:
            result = await connection.session.list_tools()
            connection.tools = [
                ToolDefinition(
                    name=tool.name,
                    description=f"{tool.description or ''} [Server: {server_id}]",
                    parameters=tool.inputSchema if hasattr(tool, 'inputSchema') else {}
                )
                for tool in result.tools
            ]

            # Map tools to this server
            for tool in connection.tools:
                self._tool_to_server[tool.name] = server_id

            logger.info("Refreshed tools list",
                       server_id=server_id,
                       tool_count=len(connection.tools))
        except Exception as e:
            logger.error("Failed to refresh tools", server_id=server_id, error=str(e))

    async def list_tools(self) -> List[ToolDefinition]:
        """List available tools from all connected MCP servers."""
        if not self.is_connected:
            await self.connect()
        return self.tools

    def _tool_requires_snapshot(self, tool_name: str, server_id: str) -> bool:
        """
        Check if a tool requires an auto-snapshot before execution.

        Uses hybrid approach:
        1. If tool_patterns configured: Use those (explicit control)
        2. If tool_patterns empty: Auto-detect based on tool schema (smart defaults)

        Auto-detection looks for:
        - Tools with "ref" or "element" parameters
        - Tools with interaction keywords in description

        Args:
            tool_name: Name of the tool to check
            server_id: ID of the server providing the tool

        Returns:
            True if tool requires snapshot, False otherwise
        """
        if server_id not in self._servers:
            return False

        connection = self._servers[server_id]

        # Check if auto-snapshot is enabled for this server
        if not connection.auto_snapshot_enabled:
            return False

        # If patterns are configured, use them (explicit control)
        if connection.auto_snapshot_patterns:
            import fnmatch
            for pattern in connection.auto_snapshot_patterns:
                if fnmatch.fnmatch(tool_name, pattern):
                    return True
            return False

        # If no patterns configured, use auto-detection (smart defaults)
        return self._auto_detect_snapshot_requirement(tool_name, server_id)

    def _auto_detect_snapshot_requirement(self, tool_name: str, server_id: str) -> bool:
        """
        Auto-detect if a tool requires a snapshot based on its schema.

        Detection criteria:
        - Has "ref" or "element" parameter → Likely needs snapshot
        - Description contains interaction keywords → Likely needs snapshot
        - Tool name suggests interaction → Likely needs snapshot

        Args:
            tool_name: Name of the tool
            server_id: Server providing the tool

        Returns:
            True if tool likely needs snapshot
        """
        connection = self._servers.get(server_id)
        if not connection:
            return False

        # Find tool definition
        tool_def = None
        for tool in connection.tools:
            if tool.name == tool_name:
                tool_def = tool
                break

        if not tool_def:
            return False

        # Check 1: Does tool have "ref" or "element" parameter?
        params = tool_def.parameters.get("properties", {}) if tool_def.parameters else {}
        if "ref" in params or "element" in params:
            logger.debug("Auto-detected snapshot need: has ref/element parameter",
                        tool_name=tool_name)
            return True

        # Check 2: Does description mention interaction keywords?
        description = (tool_def.description or "").lower()
        interaction_keywords = [
            "click", "type", "fill", "select", "hover", "drag",
            "interact", "press", "input", "choose", "pick"
        ]
        if any(keyword in description for keyword in interaction_keywords):
            logger.debug("Auto-detected snapshot need: interaction keyword in description",
                        tool_name=tool_name,
                        description=description[:100])
            return True

        # Check 3: Does tool name suggest interaction?
        name_lower = tool_name.lower()
        if any(keyword in name_lower for keyword in interaction_keywords):
            logger.debug("Auto-detected snapshot need: interaction keyword in name",
                        tool_name=tool_name)
            return True

        # Default: No snapshot needed
        return False

    async def call_tool(self, name: str, arguments: Dict[str, Any], session_id: Optional[str] = None) -> ToolResult:
        """Execute a tool with the given arguments on the appropriate server."""
        if not self.is_connected:
            await self.connect()

        # Find which server provides this tool
        server_id = self._tool_to_server.get(name)
        if not server_id:
            return ToolResult(
                success=False,
                error=f"Tool '{name}' not found in any connected server"
            )

        # Auto-snapshot feature: If tool requires snapshot, check if we need one
        if self._tool_requires_snapshot(name, server_id) and session_id:
            import time
            current_time = time.time()
            last_snapshot_time = self._last_snapshot.get(session_id, 0)

            # Get cache duration from server config
            connection = self._servers.get(server_id)
            cache_duration = connection.auto_snapshot_cache_duration if connection else 5

            # If no snapshot in cache duration, take a fresh one
            if current_time - last_snapshot_time > cache_duration:
                logger.info("Auto-taking snapshot before interaction",
                          tool_name=name,
                          session_id=session_id,
                          server_id=server_id,
                          cache_duration=cache_duration)

                # Take snapshot first
                snapshot_result = await self._execute_tool('browser_snapshot', {})

                if snapshot_result.success:
                    self._last_snapshot[session_id] = current_time
                    logger.info("Auto-snapshot completed successfully")
                else:
                    logger.warning("Auto-snapshot failed", error=snapshot_result.error)

        # Track snapshot calls to update last snapshot time
        if name == 'browser_snapshot' and session_id:
            import time
            self._last_snapshot[session_id] = time.time()

        return await self._execute_tool(name, arguments)

    async def _execute_tool(self, name: str, arguments: Dict[str, Any]) -> ToolResult:
        """Internal method to execute a tool."""
        # Find which server provides this tool
        server_id = self._tool_to_server.get(name)
        if not server_id:
            return ToolResult(
                success=False,
                error=f"Tool '{name}' not found in any connected server"
            )

        if server_id not in self._servers:
            return ToolResult(
                success=False,
                error=f"Server '{server_id}' not connected"
            )

        connection = self._servers[server_id]
        if not connection.session:
            return ToolResult(
                success=False,
                error=f"Server '{server_id}' session not available"
            )

        import time
        start_time = time.time()

        try:
            logger.info("Calling MCP tool",
                       tool_name=name,
                       server_id=server_id,
                       arguments=arguments)

            result = await connection.session.call_tool(name, arguments)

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
                       server_id=server_id,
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
            logger.error("Tool call failed",
                        tool_name=name,
                        server_id=server_id,
                        error=str(e))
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

    def get_server_info(self) -> Dict[str, Any]:
        """Get information about all configured servers."""
        config_data = self._load_server_config()
        servers_config = config_data.get("servers", {})

        server_info = {}
        for server_id, config in servers_config.items():
            connection = self._servers.get(server_id)
            server_info[server_id] = {
                "id": server_id,
                "description": config.get("description", ""),
                "enabled": config.get("enabled", True),
                "connected": connection.connected if connection else False,
                "tool_count": len(connection.tools) if connection and connection.connected else 0
            }

        return server_info

    async def enable_server(self, server_id: str) -> bool:
        """Enable and connect to a server."""
        config_data = self._load_server_config()
        servers_config = config_data.get("servers", {})

        if server_id not in servers_config:
            logger.error("Server not found in config", server_id=server_id)
            return False

        server_config = servers_config[server_id]
        server_config["enabled"] = True

        # Save config
        try:
            with open(self._config_file, 'w') as f:
                json.dump(config_data, f, indent=2)
        except Exception as e:
            logger.error("Failed to save config", error=str(e))
            return False

        # Connect to server
        try:
            await self._connect_server(server_id, server_config)
            # Check if connection was successful
            if server_id in self._servers and self._servers[server_id].connected:
                return True
            else:
                logger.warning("Server enabled but failed to connect", server_id=server_id)
                return False
        except Exception as e:
            logger.error("Failed to enable server", server_id=server_id, error=str(e))
            return False

    async def disable_server(self, server_id: str) -> bool:
        """Disable and disconnect from a server."""
        config_data = self._load_server_config()
        servers_config = config_data.get("servers", {})

        if server_id not in servers_config:
            logger.error("Server not found in config", server_id=server_id)
            return False

        servers_config[server_id]["enabled"] = False

        # Save config
        with open(self._config_file, 'w') as f:
            json.dump(config_data, f, indent=2)

        # Disconnect from server
        await self._disconnect_server(server_id)
        return True


# Global MCP client instance
mcp_client = MCPClientService()
