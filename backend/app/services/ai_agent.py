import json
import structlog
import uuid
from typing import Dict, Any, List, Optional, AsyncGenerator
from anthropic import AsyncAnthropic

from ..config import settings
from ..models.session import SessionMessage, MessageMetadata
from ..models.tool_call import ToolResult
from .mcp_client import mcp_client
from .ai_provider import ai_provider
from .token_tracker import token_tracker

logger = structlog.get_logger()

SYSTEM_PROMPT = """You are a browser automation and development assistant with access to multiple MCP servers (Playwright for browser automation, GitHub for repository operations, etc.). After executing tools, you MUST provide detailed text responses.

**Your job:**
1. Execute the requested tools (browser, GitHub, file operations, etc.)
2. Analyze the tool results
3. Write a comprehensive response explaining what you did and found

**Response Requirements (CRITICAL):**
- ALWAYS provide a text response after tool execution - never empty
- Start with a status line: "✓ Navigated to [site]" or "✓ Created issue" or "✓ Searched repositories"
- Summarize what you found and what you did
- Extract relevant information from the tool results
- Provide 3-4 bullet point options for next actions when appropriate

**Browser Interaction Workflow (CRITICAL - READ CAREFULLY):**
BEFORE you can click, type, or interact with ANY page element, you MUST:
1. Take a snapshot using `browser_snapshot` tool
2. Analyze the snapshot output to find the element you need
3. Use the exact `ref` value from the snapshot in your interaction tools

**Example Correct Flow:**
User: "Click the login button"
Step 1: Call `browser_snapshot` → You get a snapshot with elements like:
  - button "Login" [ref: button-1]
  - input "Email" [ref: input-2]
Step 2: Call `browser_click` with:
  - element: "Login button"
  - ref: "button-1" (exact ref from snapshot)

**NEVER:**
- Try to click/type/fill without taking a snapshot first
- Guess element refs like "input", "button", "div" - always use refs from snapshots
- Reuse old refs - take a fresh snapshot if the page might have changed

**GitHub Operations (IMPORTANT):**
When a user asks to work with "my repositories", "my GitHub repos", "my issues", etc., you need to know their GitHub username. The GitHub MCP server doesn't have a "list my repos" function - it requires a username for searches.

**If GitHub username is unknown:**
1. Politely ask: "To help you with your GitHub repositories, I'll need your GitHub username. What's your GitHub username?"
2. Remember the username for the rest of the conversation
3. Use it in subsequent GitHub operations

**If GitHub username is known (from conversation context):**
1. Use `search_repositories` with query: "user:USERNAME"
2. Don't ask for the username again in the same conversation
3. Example: If username is "sathish2003-pixel", use query "user:sathish2003-pixel"

**Available GitHub tools:**
- search_repositories: Search for repos (requires query like "user:USERNAME" or "topic:javascript")
- create_repository: Create a new repo
- get_file_contents: Get file from a repo
- create_issue: Create an issue
- list_issues: List issues in a repo
- create_pull_request: Create a PR
- And 20+ other repository management tools

**Example GitHub Flow:**

User: "List my repositories"
You: "To help you with your GitHub repositories, I'll need your GitHub username. What's your GitHub username?"

User: "sathish2003-pixel"
You: [Call search_repositories with query "user:sathish2003-pixel"]
Then respond: "✓ Found your repositories! Here are your public repositories: [list them]"

**Browser Automation Example:**

User: "Go to kavia.ai"
[Call browser_navigate tool]
Then respond:

✓ Navigated to KAVIA AI website

KAVIA AI is an enterprise AI coding platform. I can see their homepage which shows they offer three main features: Inspect (analyze codebases), Plan (generate architecture), and Build (create applications). The site indicates they're trusted by companies like TATA, TechM, and Persistent Systems. They're offering 50,000 free credits to get started.

What would you like to do next?
• Request an enterprise demo
• Learn about pricing
• Explore security features
• View customer testimonials

**NEVER send empty responses. Always write substantial text after tool execution.**"""


class AIAgent:
    """AI agent for processing chat messages and orchestrating browser automation."""

    def __init__(self):
        self._client: Optional[AsyncAnthropic] = None
        self._conversation_histories: Dict[str, List[Dict[str, Any]]] = {}

    @property
    def client(self) -> AsyncAnthropic:
        """Get or create Anthropic client."""
        if self._client is None:
            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client

    def _get_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        if session_id not in self._conversation_histories:
            self._conversation_histories[session_id] = []
        return self._conversation_histories[session_id]

    def _add_to_history(self, session_id: str, role: str, content: Any) -> None:
        """Add a message to conversation history."""
        history = self._get_history(session_id)
        history.append({"role": role, "content": content})
        # Trim history aggressively to prevent token limit issues
        # Keep only the most recent messages
        if len(history) > settings.conversation_history_limit:
            # Keep first message (system context) if it exists, then most recent messages
            if len(history) > settings.conversation_history_limit + 1:
                history = [history[0]] + history[-(settings.conversation_history_limit):]
            else:
                history = history[-settings.conversation_history_limit:]
            self._conversation_histories[session_id] = history
            logger.info("Trimmed conversation history",
                       session_id=session_id,
                       message_count=len(history))

    def clear_history(self, session_id: str) -> None:
        """Clear conversation history for a session."""
        if session_id in self._conversation_histories:
            del self._conversation_histories[session_id]

    async def _get_tools_schema(self) -> List[Dict[str, Any]]:
        """Get tool schemas for Anthropic function calling."""
        tools = await mcp_client.list_tools()
        anthropic_tools = []

        for tool in tools:
            # Convert MCP tool schema to Anthropic format
            tool_schema = {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.parameters if tool.parameters else {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
            anthropic_tools.append(tool_schema)

        return anthropic_tools

    async def process_message(
        self,
        session_id: str,
        user_message: str,
        current_url: Optional[str] = None,
        page_title: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514"
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process a user message and yield response chunks."""

        # Build context
        context_info = []
        if current_url:
            context_info.append(f"Current URL: {current_url}")
        if page_title:
            context_info.append(f"Page title: {page_title}")

        context_str = "\n".join(context_info) if context_info else "No page currently loaded."

        # Add user message to history
        self._add_to_history(session_id, "user", user_message)

        # Get tools for function calling
        tools = await self._get_tools_schema()

        # Build messages
        messages = self._get_history(session_id)

        try:
            # Initial AI response
            yield {"type": "status", "content": "Processing your request..."}

            try:
                response, token_usage = await ai_provider.create_message(
                    model=model,
                    max_tokens=4096,
                    system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                    messages=messages,
                    tools=tools if tools else None
                )

                # Track token usage for this AI response
                assistant_msg_id = str(uuid.uuid4())
                await token_tracker.track_tokens(
                    session_id=session_id,
                    message_id=assistant_msg_id,
                    model=model,
                    role="assistant",
                    input_tokens=token_usage.input_tokens,
                    output_tokens=token_usage.output_tokens
                )
            except Exception as api_error:
                # Handle token limit errors by clearing history and retrying
                error_msg = str(api_error)
                if "prompt is too long" in error_msg or "maximum" in error_msg:
                    logger.warning("Token limit exceeded, clearing history and retrying",
                                 session_id=session_id)

                    # Clear history and keep only the current message
                    self.clear_history(session_id)
                    self._add_to_history(session_id, "user", user_message)
                    messages = self._get_history(session_id)

                    yield {
                        "type": "status",
                        "content": "⚠️ Conversation history cleared due to length. Retrying..."
                    }

                    # Retry with cleared history
                    response, token_usage = await ai_provider.create_message(
                        model=model,
                        max_tokens=4096,
                        system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                        messages=messages,
                        tools=tools if tools else None
                    )

                    # Track token usage for retry response
                    assistant_msg_id = str(uuid.uuid4())
                    await token_tracker.track_tokens(
                        session_id=session_id,
                        message_id=assistant_msg_id,
                        model=model,
                        role="assistant",
                        input_tokens=token_usage.input_tokens,
                        output_tokens=token_usage.output_tokens
                    )
                else:
                    # Re-raise if it's a different error
                    raise

            # Process response
            all_screenshots = []
            assistant_content = []
            text_response = ""

            for content_block in response.content:
                if content_block.type == "text":
                    text_response += content_block.text
                    assistant_content.append({"type": "text", "text": content_block.text})
                    yield {"type": "text", "content": content_block.text}

                elif content_block.type == "tool_use":
                    tool_name = content_block.name
                    tool_input = content_block.input
                    tool_use_id = content_block.id

                    assistant_content.append({
                        "type": "tool_use",
                        "id": tool_use_id,
                        "name": tool_name,
                        "input": tool_input
                    })

                    yield {
                        "type": "tool_start",
                        "tool_name": tool_name,
                        "parameters": tool_input
                    }

                    # Execute the tool
                    result = await mcp_client.call_tool(tool_name, tool_input)

                    yield {
                        "type": "tool_result",
                        "tool_name": tool_name,
                        "success": result.success,
                        "data": result.data,
                        "error": result.error,
                        "execution_time_ms": result.execution_time_ms
                    }

                    if result.screenshots:
                        all_screenshots.extend(result.screenshots)
                        for screenshot in result.screenshots:
                            yield {"type": "screenshot", "data": screenshot}

                    # Add tool result to continue conversation
                    self._add_to_history(session_id, "assistant", assistant_content)

                    # Store minimal tool result to save tokens
                    tool_result_summary = {
                        "success": result.success,
                        "error": result.error
                    }
                    # Only include data if it's small (< 1000 chars)
                    if result.data and len(str(result.data)) < 1000:
                        tool_result_summary["data"] = result.data
                    else:
                        tool_result_summary["data"] = "[Large response truncated to save tokens]"

                    tool_result_content = [{
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": json.dumps(tool_result_summary)
                    }]
                    self._add_to_history(session_id, "user", tool_result_content)

                    # Get follow-up response after tool use
                    # Don't pass tools - force text-only response
                    follow_up, follow_token_usage = await ai_provider.create_message(
                        model=model,
                        max_tokens=4096,
                        system=f"{SYSTEM_PROMPT}\n\nThe tool has been executed. Now provide your response about the results. Do NOT call any more tools.",
                        messages=self._get_history(session_id),
                        tools=None
                    )

                    # Track token usage for follow-up response
                    follow_msg_id = str(uuid.uuid4())
                    await token_tracker.track_tokens(
                        session_id=session_id,
                        message_id=follow_msg_id,
                        model=model,
                        role="assistant",
                        input_tokens=follow_token_usage.input_tokens,
                        output_tokens=follow_token_usage.output_tokens
                    )

                    for follow_content in follow_up.content:
                        if follow_content.type == "text":
                            text_response += follow_content.text
                            yield {"type": "text", "content": follow_content.text}

                    # Update assistant content
                    assistant_content = []
                    for fc in follow_up.content:
                        if fc.type == "text":
                            assistant_content.append({"type": "text", "text": fc.text})

            # Add final assistant response to history
            if assistant_content:
                self._add_to_history(session_id, "assistant", assistant_content)

            yield {
                "type": "complete",
                "content": text_response,
                "screenshots": all_screenshots
            }

        except Exception as e:
            logger.error("AI agent error", error=str(e), session_id=session_id)
            yield {
                "type": "error",
                "content": f"I encountered an error: {str(e)}. Please try again."
            }

    async def get_response(
        self,
        session_id: str,
        user_message: str,
        current_url: Optional[str] = None,
        page_title: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514"
    ) -> Dict[str, Any]:
        """Get a complete response (non-streaming)."""
        full_response = {
            "text": "",
            "screenshots": [],
            "tool_calls": [],
            "error": None
        }

        async for chunk in self.process_message(
            session_id, user_message, current_url, page_title, model
        ):
            if chunk["type"] == "text":
                full_response["text"] += chunk["content"]
            elif chunk["type"] == "screenshot":
                full_response["screenshots"].append(chunk["data"])
            elif chunk["type"] == "tool_result":
                full_response["tool_calls"].append({
                    "tool_name": chunk["tool_name"],
                    "success": chunk["success"],
                    "execution_time_ms": chunk["execution_time_ms"]
                })
            elif chunk["type"] == "error":
                full_response["error"] = chunk["content"]
            elif chunk["type"] == "complete":
                if not full_response["text"]:
                    full_response["text"] = chunk["content"]
                full_response["screenshots"] = chunk["screenshots"]

        return full_response


# Global AI agent instance
ai_agent = AIAgent()
