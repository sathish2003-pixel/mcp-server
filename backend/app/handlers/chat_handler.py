import structlog
from typing import Dict, Any, Optional, AsyncGenerator, List
from datetime import datetime
import uuid

from ..models.message import ChatRequest, ChatResponse
from ..models.session import SessionMessage, MessageMetadata
from ..services.ai_agent import ai_agent
from ..services.session_manager import session_manager
from ..services.screenshot_handler import screenshot_handler
from ..utils.logger import SessionLogger

logger = structlog.get_logger()


class ChatHandler:
    """Handles chat message processing."""

    async def process_message(
        self,
        request: ChatRequest,
        user_id: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Process a chat message and yield response chunks."""

        # Get or create session
        session = await session_manager.get_or_create_session(
            request.session_id, user_id
        )

        # Log to session file
        SessionLogger.info(
            session.id,
            "Processing user message",
            user_id=user_id,
            message_length=len(request.message),
            selected_model=request.model
        )

        # Create user message
        user_message = await session_manager.add_message(
            session_id=session.id,
            role="user",
            content=request.message
        )

        SessionLogger.info(
            session.id,
            f"User message: {request.message[:100]}{'...' if len(request.message) > 100 else ''}"
        )

        yield {
            "type": "message_received",
            "message_id": user_message.id if user_message else str(uuid.uuid4()),
            "session_id": session.id
        }

        # Process with AI agent
        screenshots = []

        async for chunk in ai_agent.process_message(
            session_id=session.id,
            user_message=request.message,
            current_url=session.current_url,
            page_title=session.page_title,
            model=request.model
        ):
            if chunk["type"] == "screenshot":
                # Save screenshot and get ID
                screenshot_id = screenshot_handler.save_screenshot(
                    chunk["data"], session.id
                )
                screenshots.append(screenshot_id)
                SessionLogger.info(session.id, f"Screenshot captured: {screenshot_id}")
                yield {
                    "type": "screenshot",
                    "screenshot_id": screenshot_id,
                    "url": screenshot_handler.get_screenshot_url(screenshot_id)
                }

            elif chunk["type"] == "tool_start":
                SessionLogger.info(
                    session.id,
                    f"Tool started: {chunk.get('tool_name')}",
                    parameters=str(chunk.get('parameters', {}))[:200]
                )
                yield chunk

            elif chunk["type"] == "tool_result":
                SessionLogger.info(
                    session.id,
                    f"Tool completed: {chunk.get('tool_name')}",
                    success=chunk.get('success'),
                    execution_time_ms=chunk.get('execution_time_ms')
                )
                yield chunk

            elif chunk["type"] == "complete":
                # Create assistant message
                metadata = MessageMetadata(screenshots=screenshots) if screenshots else None
                assistant_message = await session_manager.add_message(
                    session_id=session.id,
                    role="assistant",
                    content=chunk["content"],
                    metadata=metadata
                )

                SessionLogger.info(
                    session.id,
                    f"Assistant response: {chunk['content'][:100]}{'...' if len(chunk['content']) > 100 else ''}",
                    screenshots_count=len(screenshots)
                )

                yield {
                    "type": "message",
                    "message": assistant_message.model_dump(mode='json') if assistant_message else {},
                    "session_id": session.id
                }

            elif chunk["type"] == "error":
                SessionLogger.error(session.id, f"Error: {chunk.get('content')}")
                yield chunk

            elif chunk["type"] == "status":
                SessionLogger.info(session.id, f"Status: {chunk.get('content')}")
                yield chunk

            elif chunk["type"] == "plan":
                SessionLogger.info(session.id, f"Plan: {chunk.get('content')}")
                yield chunk

            elif chunk["type"] == "step_start":
                SessionLogger.info(
                    session.id,
                    f"Step {chunk.get('step')}/{chunk.get('total')} started: {chunk.get('action')}"
                )
                yield chunk

            elif chunk["type"] == "step_complete":
                SessionLogger.info(
                    session.id,
                    f"Step {chunk.get('step')} completed: {'✅ Success' if chunk.get('success') else '❌ Failed'}",
                    details=chunk.get('message', '')
                )
                yield chunk

            elif chunk["type"] == "step_retry":
                SessionLogger.warning(
                    session.id,
                    f"Step {chunk.get('step')} retry {chunk.get('retry')}"
                )
                yield chunk

            elif chunk["type"] == "task_failed":
                SessionLogger.error(
                    session.id,
                    f"Task failed: {chunk.get('reason')}",
                    partial_completion=chunk.get('partial_completion', '')
                )
                yield chunk

            elif chunk["type"] == "text":
                # Log AI's text responses during guided execution
                text_preview = chunk.get('content', '')[:100]
                SessionLogger.info(session.id, f"AI: {text_preview}{'...' if len(chunk.get('content', '')) > 100 else ''}")
                yield chunk

            else:
                yield chunk

        SessionLogger.info(session.id, "Message processing completed")
        yield {"type": "done", "session_id": session.id}

    async def get_response(
        self,
        request: ChatRequest,
        user_id: str
    ) -> ChatResponse:
        """Get a complete chat response (non-streaming)."""

        session = await session_manager.get_or_create_session(
            request.session_id, user_id
        )

        SessionLogger.info(
            session.id,
            "Processing message (non-streaming)",
            user_id=user_id
        )

        # Create user message
        await session_manager.add_message(
            session_id=session.id,
            role="user",
            content=request.message
        )

        SessionLogger.info(session.id, f"User message: {request.message}")

        # Get AI response
        response = await ai_agent.get_response(
            session_id=session.id,
            user_message=request.message,
            current_url=session.current_url,
            page_title=session.page_title,
            model=request.model
        )

        # Save screenshots
        screenshot_ids = []
        for screenshot_data in response.get("screenshots", []):
            screenshot_id = screenshot_handler.save_screenshot(
                screenshot_data, session.id
            )
            screenshot_ids.append(screenshot_id)

        # Create assistant message
        metadata = MessageMetadata(screenshots=screenshot_ids) if screenshot_ids else None
        assistant_message = await session_manager.add_message(
            session_id=session.id,
            role="assistant",
            content=response.get("text", ""),
            metadata=metadata
        )

        SessionLogger.info(
            session.id,
            f"Response generated",
            response_length=len(response.get("text", "")),
            screenshots_count=len(screenshot_ids)
        )

        return ChatResponse(
            message=assistant_message,
            session_id=session.id,
            screenshots=screenshot_ids
        )

    async def get_history(self, session_id: str) -> List[SessionMessage]:
        """Get chat history for a session."""
        return await session_manager.get_messages(session_id)

    async def clear_history(self, session_id: str) -> bool:
        """Clear chat history for a session."""
        SessionLogger.info(session_id, "Clearing chat history")
        await session_manager.clear_messages(session_id)
        ai_agent.clear_history(session_id)
        return True


# Global chat handler instance
chat_handler = ChatHandler()
