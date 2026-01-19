# MCP Server Configuration Guide

## Overview

This document explains how to configure MCP (Model Context Protocol) servers in the Browser AI system, including the dynamic auto-snapshot feature.

---

## Configuration File

**Location:** `backend/mcp_servers.json`

This JSON file defines all MCP servers that the backend will connect to and their configurations.

---

## Basic Server Configuration

### Minimal Configuration

```json
{
  "servers": {
    "my_server": {
      "command": "npx",
      "args": ["-y", "@some/mcp-server@latest"],
      "enabled": true
    }
  }
}
```

### Complete Configuration

```json
{
  "servers": {
    "my_server": {
      "command": "npx",
      "args": ["-y", "@some/mcp-server@latest", "arg1", "arg2"],
      "env": {
        "API_KEY": "your_key_here",
        "CONFIG_PATH": "/path/to/config"
      },
      "description": "Human-readable description of this server",
      "enabled": true,
      "auto_snapshot": {
        "enabled": true,
        "tool_patterns": ["tool_name1", "tool_name2", "pattern_*"],
        "cache_duration_seconds": 5
      }
    }
  }
}
```

---

## Configuration Fields

### Required Fields

- **`command`** (string): The command to execute the MCP server
  - Usually `"npx"` for Node.js MCP servers
  - Can be any executable: `"python"`, `"node"`, custom binary

- **`args`** (array of strings): Command-line arguments
  - For npx: `["-y", "@package/name@version", ...additional args]`
  - The `-y` flag auto-accepts package installation

### Optional Fields

- **`enabled`** (boolean, default: `true`): Whether to start this server
  - Set to `false` to disable without removing configuration

- **`env`** (object, default: `{}`): Environment variables for the server
  - API keys, tokens, configuration paths
  - Values can reference system environment variables

- **`description`** (string, default: `""`): Human-readable description
  - Displayed in UI and logs

- **`auto_snapshot`** (object, default: disabled): Auto-snapshot configuration
  - See [Auto-Snapshot Configuration](#auto-snapshot-configuration) below

---

## Auto-Snapshot Configuration

### What is Auto-Snapshot?

Before executing certain browser interaction tools (like `browser_click`, `browser_type`), the system can automatically take a page snapshot to ensure element references are fresh.

### Why is it Needed?

- **Problem:** AI tries to click element with stale reference → "Ref not found" error
- **Solution:** Automatically take fresh snapshot before interactions

### Configuration Options

```json
"auto_snapshot": {
  "enabled": true,
  "tool_patterns": [
    "browser_click",
    "browser_type",
    "browser_*_form"
  ],
  "cache_duration_seconds": 5
}
```

#### Fields

- **`enabled`** (boolean, default: `false`): Enable auto-snapshot for this server

- **`tool_patterns`** (array of strings): Tool names/patterns that require snapshots
  - Supports exact matches: `"browser_click"`
  - Supports wildcards: `"browser_*"` matches `browser_click`, `browser_type`, etc.
  - Supports complex patterns: `"*_form"` matches `browser_fill_form`, `submit_form`, etc.

- **`cache_duration_seconds`** (number, default: `5`): Snapshot cache duration
  - If a snapshot was taken within this duration, skip taking a new one
  - Prevents excessive snapshots for rapid sequential interactions
  - Set to `0` to always take fresh snapshots

---

## Pattern Matching Examples

### Exact Match
```json
"tool_patterns": ["browser_click"]
```
- Matches: `browser_click`
- Doesn't match: `browser_type`, `click`

### Wildcard Prefix
```json
"tool_patterns": ["browser_*"]
```
- Matches: `browser_click`, `browser_type`, `browser_fill_form`
- Doesn't match: `filesystem_read`, `github_create_issue`

### Wildcard Suffix
```json
"tool_patterns": ["*_form"]
```
- Matches: `browser_fill_form`, `submit_form`, `validate_form`
- Doesn't match: `browser_click`, `form_submit`

### Multiple Patterns
```json
"tool_patterns": ["browser_click", "browser_type", "*_form", "*_button"]
```
- Matches: `browser_click`, `browser_type`, `fill_form`, `click_button`

### Match Everything
```json
"tool_patterns": ["*"]
```
- Matches all tools from this server
- ⚠️ Use with caution - may cause performance issues

---

## Example Configurations

### Playwright MCP (Browser Automation)

**With Auto-Snapshot (Recommended):**
```json
{
  "playwright": {
    "command": "npx",
    "args": ["-y", "@playwright/mcp@latest"],
    "description": "Browser automation with Playwright",
    "enabled": true,
    "auto_snapshot": {
      "enabled": true,
      "tool_patterns": [
        "browser_click",
        "browser_type",
        "browser_fill_form",
        "browser_select_option",
        "browser_hover",
        "browser_drag"
      ],
      "cache_duration_seconds": 5
    }
  }
}
```

**With Wildcard Pattern:**
```json
{
  "playwright": {
    "command": "npx",
    "args": ["-y", "@playwright/mcp@latest"],
    "enabled": true,
    "auto_snapshot": {
      "enabled": true,
      "tool_patterns": ["browser_*"],
      "cache_duration_seconds": 5
    }
  }
}
```

### Filesystem MCP (No Auto-Snapshot Needed)

```json
{
  "filesystem": {
    "command": "npx",
    "args": [
      "-y",
      "@modelcontextprotocol/server-filesystem@latest",
      "/path/to/allowed/directory"
    ],
    "description": "File system operations",
    "enabled": true,
    "auto_snapshot": {
      "enabled": false
    }
  }
}
```

### GitHub MCP (With API Token)

```json
{
  "github": {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-github@latest"],
    "env": {
      "GITHUB_TOKEN": "${GITHUB_TOKEN}"
    },
    "description": "GitHub repository operations",
    "enabled": true,
    "auto_snapshot": {
      "enabled": false
    }
  }
}
```

**Note:** `${GITHUB_TOKEN}` references system environment variable. You can also:
- Use empty string `""` and set `GITHUB_TOKEN` in system environment
- Hardcode (not recommended): `"GITHUB_TOKEN": "ghp_..."`

### Custom MCP Server

```json
{
  "custom_api": {
    "command": "python",
    "args": ["/path/to/custom_mcp_server.py"],
    "env": {
      "API_KEY": "your_api_key",
      "API_ENDPOINT": "https://api.example.com"
    },
    "description": "Custom API integration",
    "enabled": true,
    "auto_snapshot": {
      "enabled": false
    }
  }
}
```

---

## How Auto-Snapshot Works

### Flow Diagram

```
User: "Click the login button"
         ↓
AI Agent: Call browser_click(element="login", ref="button-1")
         ↓
MCP Client checks:
  1. Is auto_snapshot enabled for playwright server? ✓
  2. Does "browser_click" match any pattern? ✓
  3. Was snapshot taken in last 5 seconds? ✗
         ↓
MCP Client: Auto-take browser_snapshot
         ↓
Snapshot Result: Fresh page state with updated refs
         ↓
MCP Client: Execute browser_click with fresh context
         ↓
Result: ✓ Click successful!
```

### Code Implementation

The auto-snapshot logic is in `backend/app/services/mcp_client.py`:

```python
def _tool_requires_snapshot(self, tool_name: str, server_id: str) -> bool:
    """Check if a tool requires snapshot based on configured patterns."""
    connection = self._servers[server_id]

    if not connection.auto_snapshot_enabled:
        return False

    # Use fnmatch for wildcard pattern matching
    import fnmatch
    for pattern in connection.auto_snapshot_patterns:
        if fnmatch.fnmatch(tool_name, pattern):
            return True

    return False

async def call_tool(self, name, arguments, session_id):
    server_id = self._tool_to_server[name]

    # Check if snapshot needed
    if self._tool_requires_snapshot(name, server_id) and session_id:
        cache_duration = self._servers[server_id].auto_snapshot_cache_duration
        last_snapshot_time = self._last_snapshot.get(session_id, 0)

        if current_time - last_snapshot_time > cache_duration:
            # Take snapshot
            await self._execute_tool('browser_snapshot', {})
            self._last_snapshot[session_id] = current_time

    # Execute the actual tool
    return await self._execute_tool(name, arguments)
```

---

## Best Practices

### 1. Use Specific Patterns

❌ **Bad:**
```json
"tool_patterns": ["*"]  // Matches everything
```

✓ **Good:**
```json
"tool_patterns": ["browser_click", "browser_type", "browser_fill_form"]
```

### 2. Set Appropriate Cache Duration

- **Fast interactions (< 1s between actions):** `cache_duration_seconds: 2-3`
- **Normal interactions:** `cache_duration_seconds: 5` (recommended)
- **Slow/complex pages:** `cache_duration_seconds: 10`
- **Always fresh:** `cache_duration_seconds: 0` (performance cost)

### 3. Disable for Non-Browser Servers

```json
{
  "github": {
    ...
    "auto_snapshot": {
      "enabled": false  // GitHub doesn't need browser snapshots
    }
  }
}
```

### 4. Document Custom Servers

```json
{
  "custom_server": {
    "command": "python",
    "args": ["server.py"],
    "description": "Custom MCP server for XYZ integration - handles ABC operations",
    "enabled": true
  }
}
```

---

## Troubleshooting

### Auto-Snapshot Not Working

**Check:**
1. Is `"enabled": true` in `auto_snapshot` config?
2. Does tool name match patterns?
3. Check logs: `backend/logs/app_*.log` for "Auto-taking snapshot" messages

**Debug:**
```python
# In mcp_client.py, add logging
logger.info("Checking snapshot requirement",
           tool_name=name,
           server_id=server_id,
           patterns=connection.auto_snapshot_patterns,
           requires=self._tool_requires_snapshot(name, server_id))
```

### MCP Server Not Starting

**Check:**
1. Is server `"enabled": true`?
2. Is `npx` available? Run: `npx --version`
3. Check logs: `backend/logs/app_*.log` for connection errors
4. Test manually: `npx -y @playwright/mcp@latest`

### Pattern Not Matching

**Test patterns:**
```python
import fnmatch

tool_name = "browser_click"
patterns = ["browser_*", "*_click"]

for pattern in patterns:
    matches = fnmatch.fnmatch(tool_name, pattern)
    print(f"{tool_name} matches {pattern}: {matches}")
```

---

## Dynamic Configuration Updates

### Modifying Configuration

1. Edit `backend/mcp_servers.json`
2. Restart backend server (changes are loaded on startup)
3. Or use API endpoint (if implemented): `POST /api/mcp/reload`

### Adding New Server

1. Add server config to `mcp_servers.json`
2. Restart backend
3. Check `/api/health/mcp` to verify connection

### Disabling Server Temporarily

```json
{
  "my_server": {
    ...
    "enabled": false  // Change to false
  }
}
```

No need to delete the configuration - just toggle enabled flag.

---

## Performance Considerations

### Snapshot Cache Duration

- **Too short (< 1s):** Excessive snapshots, slower performance
- **Too long (> 10s):** Stale refs, "Ref not found" errors
- **Sweet spot:** 3-5 seconds for most use cases

### Pattern Complexity

- Simple patterns (`"browser_click"`) are fastest
- Wildcard patterns (`"browser_*"`) have minimal overhead
- Avoid overly complex patterns with nested wildcards

### Multiple Servers

- Each server runs in separate process
- Enable only servers you need
- Disable unused servers to save resources

---

## Advanced Configuration

### Conditional Environment Variables

```json
{
  "env": {
    "NODE_ENV": "${NODE_ENV:-production}",
    "API_KEY": "${MY_API_KEY}"
  }
}
```

### Custom Tool Patterns Per Environment

**Development:**
```json
"auto_snapshot": {
  "enabled": true,
  "tool_patterns": ["browser_*"],
  "cache_duration_seconds": 1  // Always fresh for debugging
}
```

**Production:**
```json
"auto_snapshot": {
  "enabled": true,
  "tool_patterns": ["browser_click", "browser_type"],
  "cache_duration_seconds": 5  // Optimized for performance
}
```

---

## Migration from Hardcoded Configuration

### Before (Hardcoded)

```python
# In mcp_client.py
self._interaction_tools = {
    'browser_click', 'browser_type', 'browser_fill_form'
}
```

### After (Configurable)

```json
// In mcp_servers.json
"playwright": {
  "auto_snapshot": {
    "enabled": true,
    "tool_patterns": [
      "browser_click",
      "browser_type",
      "browser_fill_form"
    ]
  }
}
```

**Benefits:**
- ✓ No code changes to add/remove tools
- ✓ Per-server configuration
- ✓ Easy to customize per environment
- ✓ Supports wildcards for future tools
- ✓ Dynamic cache duration tuning

---

## Summary

✅ **Auto-snapshot is now fully configurable**
✅ **No hardcoded tool lists**
✅ **Supports wildcards for flexibility**
✅ **Per-server configuration**
✅ **Adjustable cache duration**
✅ **Easy to extend for new MCP servers**

For questions or issues, check the logs in `backend/logs/` or refer to the main [ARCHITECTURE.md](../ARCHITECTURE.md) documentation.
