import json
import structlog
from typing import Dict, Any, List, Optional, AsyncGenerator
from anthropic import AsyncAnthropic

from ..config import settings
from ..models.session import SessionMessage, MessageMetadata
from ..models.tool_call import ToolResult
from .mcp_client import mcp_client

logger = structlog.get_logger()

SYSTEM_PROMPT = """You are a helpful browser automation assistant. You can control a web browser using Playwright tools.

Your capabilities:
- Navigate to websites
- Click on elements
- Fill forms and input fields
- Take screenshots
- Extract text and data from pages
- Handle multi-step workflows

Instructions:
1. Understand the user's intent from their natural language request
2. Select the appropriate tool(s) to accomplish the task
3. Provide clear, conversational updates about what you're doing
4. Take screenshots after significant actions to show results
5. Handle errors gracefully with helpful suggestions
6. Ask for clarification if the request is ambiguous

When describing actions:
- Use status indicators like "Navigating to...", "Clicking on...", "Filling form..."
- Report success with checkmarks
- Explain errors clearly and suggest alternatives

Remember: You have full access to browser automation tools. Be proactive and helpful."""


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
        # Trim history if too long
        if len(history) > settings.conversation_history_limit:
            history = history[-settings.conversation_history_limit:]
            self._conversation_histories[session_id] = history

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
        page_title: Optional[str] = None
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

            response = await self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                messages=messages,
                tools=tools if tools else None
            )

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

                    tool_result_content = [{
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": json.dumps({
                            "success": result.success,
                            "data": result.data,
                            "error": result.error
                        })
                    }]
                    self._add_to_history(session_id, "user", tool_result_content)

                    # Get follow-up response after tool use
                    follow_up = await self.client.messages.create(
                        model="claude-sonnet-4-20250514",
                        max_tokens=4096,
                        system=f"{SYSTEM_PROMPT}\n\nCurrent browser state:\n{context_str}",
                        messages=self._get_history(session_id),
                        tools=tools if tools else None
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
        page_title: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get a complete response (non-streaming)."""
        full_response = {
            "text": "",
            "screenshots": [],
            "tool_calls": [],
            "error": None
        }

        async for chunk in self.process_message(
            session_id, user_message, current_url, page_title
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
