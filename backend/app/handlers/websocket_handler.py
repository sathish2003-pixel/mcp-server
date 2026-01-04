import json
import asyncio
import structlog
from typing import Dict, Any, Set
from fastapi import WebSocket, WebSocketDisconnect

from ..models.message import ChatRequest
from .chat_handler import chat_handler

logger = structlog.get_logger()


class ConnectionManager:
    """Manages WebSocket connections."""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str) -> None:
        """Accept a WebSocket connection."""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info("WebSocket connected", client_id=client_id)

    def disconnect(self, client_id: str) -> None:
        """Remove a WebSocket connection."""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info("WebSocket disconnected", client_id=client_id)

    async def send_message(self, client_id: str, message: Dict[str, Any]) -> None:
        """Send a message to a specific client."""
        if client_id in self.active_connections:
            websocket = self.active_connections[client_id]
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error("Failed to send message",
                           client_id=client_id,
                           error=str(e))

    async def broadcast(self, message: Dict[str, Any]) -> None:
        """Broadcast a message to all connected clients."""
        for client_id, websocket in self.active_connections.items():
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error("Failed to broadcast",
                           client_id=client_id,
                           error=str(e))


class WebSocketHandler:
    """Handles WebSocket communication."""

    def __init__(self):
        self.manager = ConnectionManager()

    async def handle_connection(
        self,
        websocket: WebSocket,
        client_id: str
    ) -> None:
        """Handle a WebSocket connection."""
        await self.manager.connect(websocket, client_id)

        try:
            while True:
                data = await websocket.receive_json()
                await self._handle_message(client_id, data)

        except WebSocketDisconnect:
            self.manager.disconnect(client_id)
        except Exception as e:
            logger.error("WebSocket error",
                        client_id=client_id,
                        error=str(e))
            self.manager.disconnect(client_id)

    async def _handle_message(
        self,
        client_id: str,
        data: Dict[str, Any]
    ) -> None:
        """Handle an incoming WebSocket message."""
        event_type = data.get("type")

        if event_type == "send_message":
            await self._handle_chat_message(client_id, data)
        elif event_type == "cancel_execution":
            await self._handle_cancel(client_id, data)
        elif event_type == "new_session":
            await self._handle_new_session(client_id, data)
        elif event_type == "ping":
            await self.manager.send_message(client_id, {"type": "pong"})
        else:
            logger.warning("Unknown event type",
                         client_id=client_id,
                         event_type=event_type)

    async def _handle_chat_message(
        self,
        client_id: str,
        data: Dict[str, Any]
    ) -> None:
        """Handle a chat message."""
        message = data.get("message", "")
        session_id = data.get("session_id")

        if not message:
            await self.manager.send_message(client_id, {
                "type": "error",
                "content": "Message cannot be empty"
            })
            return

        # Send typing indicator
        await self.manager.send_message(client_id, {
            "type": "typing_indicator",
            "active": True
        })

        request = ChatRequest(message=message, session_id=session_id)

        try:
            async for chunk in chat_handler.process_message(request, client_id):
                await self.manager.send_message(client_id, chunk)

        except Exception as e:
            logger.error("Chat processing error",
                        client_id=client_id,
                        error=str(e))
            await self.manager.send_message(client_id, {
                "type": "error",
                "content": f"An error occurred: {str(e)}"
            })

        finally:
            await self.manager.send_message(client_id, {
                "type": "typing_indicator",
                "active": False
            })

    async def _handle_cancel(
        self,
        client_id: str,
        data: Dict[str, Any]
    ) -> None:
        """Handle a cancel execution request."""
        # TODO: Implement cancellation logic
        await self.manager.send_message(client_id, {
            "type": "execution_cancelled"
        })

    async def _handle_new_session(
        self,
        client_id: str,
        data: Dict[str, Any]
    ) -> None:
        """Handle a new session request."""
        from ..services.session_manager import session_manager

        session = session_manager.create_session(client_id)
        await self.manager.send_message(client_id, {
            "type": "session_created",
            "session_id": session.id
        })


# Global WebSocket handler instance
ws_handler = WebSocketHandler()
