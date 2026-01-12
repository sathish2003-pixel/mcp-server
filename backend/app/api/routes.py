from fastapi import APIRouter, Depends, HTTPException, WebSocket, Response
from fastapi.responses import JSONResponse, StreamingResponse
from typing import List, Optional
import json

from ..models.message import ChatRequest, ChatResponse
from ..models.session import Session, SessionCreate, SessionInfo, SessionMessage
from ..models.tool_call import ToolDefinition
from ..models.token_usage import TokenUsage, TokenUsageStats
from ..handlers.chat_handler import chat_handler
from ..handlers.websocket_handler import ws_handler
from ..services.session_manager import session_manager
from ..services.mcp_client import mcp_client
from ..services.screenshot_handler import screenshot_handler
from ..services.token_tracker import token_tracker
from .dependencies import get_user_id

router = APIRouter()


# Health check
@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "mcp_connected": mcp_client.is_connected
    }


# Chat endpoints
@router.post("/chat/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    user_id: str = Depends(get_user_id)
):
    """Send a chat message and get a response."""
    try:
        response = await chat_handler.get_response(request, user_id)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/message/stream")
async def send_message_stream(
    request: ChatRequest,
    user_id: str = Depends(get_user_id)
):
    """Send a chat message and stream the response."""
    async def generate():
        async for chunk in chat_handler.process_message(request, user_id):
            yield f"data: {json.dumps(chunk)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/chat/history/{session_id}", response_model=List[SessionMessage])
async def get_chat_history(session_id: str):
    """Get conversation history for a session."""
    messages = await chat_handler.get_history(session_id)
    return messages


@router.post("/chat/clear/{session_id}")
async def clear_chat_history(session_id: str):
    """Clear conversation history for a session."""
    await chat_handler.clear_history(session_id)
    # Also clear AI agent's in-memory history
    from ..services.ai_agent import ai_agent
    ai_agent.clear_history(session_id)
    return {"status": "cleared", "session_id": session_id}


@router.post("/chat/clear-all-history")
async def clear_all_history():
    """Clear all conversation histories (emergency use)."""
    from ..services.ai_agent import ai_agent
    # Clear all in-memory histories
    ai_agent._conversation_histories.clear()
    return {"status": "all_histories_cleared", "message": "All conversation histories have been cleared"}


# Session endpoints
@router.post("/chat/session/new", response_model=SessionInfo)
async def create_session(
    request: SessionCreate = None,
    user_id: str = Depends(get_user_id)
):
    """Create a new browser session."""
    try:
        actual_user_id = request.user_id if request else user_id
        session = await session_manager.create_session(actual_user_id)
        return SessionInfo(
            id=session.id,
            created_at=session.created_at,
            last_activity_at=session.last_activity_at,
            current_url=session.current_url,
            page_title=session.page_title,
            status=session.status,
            message_count=session.message_count
        )
    except ValueError as e:
        raise HTTPException(status_code=429, detail=str(e))


@router.get("/chat/sessions", response_model=List[SessionInfo])
async def list_sessions():
    """List all sessions."""
    # List all sessions without user filtering for demo purposes
    sessions = await session_manager.list_sessions()
    return [
        SessionInfo(
            id=s.id,
            created_at=s.created_at,
            last_activity_at=s.last_activity_at,
            current_url=s.current_url,
            page_title=s.page_title,
            status=s.status,
            message_count=s.message_count
        )
        for s in sessions
    ]


@router.get("/chat/session/{session_id}", response_model=SessionInfo)
async def get_session(session_id: str):
    """Get session information."""
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return SessionInfo(
        id=session.id,
        created_at=session.created_at,
        last_activity_at=session.last_activity_at,
        current_url=session.current_url,
        page_title=session.page_title,
        status=session.status,
        message_count=session.message_count
    )


@router.delete("/chat/session/{session_id}")
async def close_session(session_id: str):
    """Close a browser session."""
    success = await session_manager.close_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "closed", "session_id": session_id}


# Tools endpoint
@router.get("/tools", response_model=List[ToolDefinition])
async def list_tools():
    """List available Playwright tools."""
    try:
        tools = await mcp_client.list_tools()
        return tools
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Screenshots endpoint
@router.get("/screenshots/{screenshot_id}")
async def get_screenshot(screenshot_id: str):
    """Get a screenshot by ID."""
    data = screenshot_handler.get_screenshot(screenshot_id)
    if not data:
        raise HTTPException(status_code=404, detail="Screenshot not found")

    # Return as base64 data URL or decode to binary
    import base64
    try:
        image_data = base64.b64decode(data)
        return Response(
            content=image_data,
            media_type="image/png"
        )
    except Exception:
        return {"data": data}


# MCP Server management endpoints
@router.get("/mcp/servers")
async def get_mcp_servers():
    """Get information about all configured MCP servers."""
    try:
        server_info = mcp_client.get_server_info()
        return {
            "servers": server_info,
            "total_servers": len(server_info),
            "enabled_servers": sum(1 for s in server_info.values() if s["enabled"]),
            "connected_servers": sum(1 for s in server_info.values() if s["connected"])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mcp/servers/{server_id}/enable")
async def enable_mcp_server(server_id: str):
    """Enable and connect to an MCP server."""
    try:
        success = await mcp_client.enable_server(server_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Server '{server_id}' not found or failed to enable")
        return {"status": "enabled", "server_id": server_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mcp/servers/{server_id}/disable")
async def disable_mcp_server(server_id: str):
    """Disable and disconnect from an MCP server."""
    try:
        success = await mcp_client.disable_server(server_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Server '{server_id}' not found")
        return {"status": "disabled", "server_id": server_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Token usage statistics endpoints
@router.get("/tokens/session/{session_id}/stats", response_model=TokenUsageStats)
async def get_session_token_stats(session_id: str):
    """Get aggregated token usage statistics for a session."""
    try:
        stats = await token_tracker.get_session_stats(session_id)
        if not stats:
            raise HTTPException(status_code=404, detail="No token usage data found for this session")
        return stats
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tokens/session/{session_id}/history", response_model=List[TokenUsage])
async def get_session_token_history(
    session_id: str,
    limit: int = 100
):
    """Get token usage history for a session."""
    try:
        history = await token_tracker.get_session_history(session_id, limit)
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tokens/stats/all", response_model=List[TokenUsageStats])
async def get_all_sessions_token_stats():
    """Get aggregated token usage statistics for all sessions."""
    try:
        stats = await token_tracker.get_all_sessions_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket endpoint
@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time communication."""
    await ws_handler.handle_connection(websocket, client_id)
