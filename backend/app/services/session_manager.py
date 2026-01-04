import asyncio
import structlog
from typing import Dict, Optional, List
from datetime import datetime, timedelta

from ..config.settings import settings
from ..models.session import Session, SessionMessage, MessageMetadata
from ..utils.logger import SessionLogger
from .database import database, SESSIONS_COLLECTION

logger = structlog.get_logger()


class SessionManager:
    """Manages browser sessions with embedded messages in MongoDB."""

    def __init__(self):
        self._cleanup_task: Optional[asyncio.Task] = None
        # In-memory cache for active sessions
        self._session_cache: Dict[str, Session] = {}

    async def start(self) -> None:
        """Start the session manager and cleanup task."""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("Session manager started")

    async def stop(self) -> None:
        """Stop the session manager."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
        logger.info("Session manager stopped")

    async def _cleanup_loop(self) -> None:
        """Periodically clean up inactive sessions."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                await self._cleanup_inactive_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Session cleanup error", error=str(e))

    async def _cleanup_inactive_sessions(self) -> None:
        """Remove sessions that have been inactive too long."""
        timeout = timedelta(minutes=settings.session_timeout_minutes)
        now = datetime.utcnow()

        if database.is_connected():
            # Update inactive sessions in DB
            collection = database.db[SESSIONS_COLLECTION]
            cutoff_time = now - timeout
            await collection.update_many(
                {
                    "status": "active",
                    "last_activity_at": {"$lt": cutoff_time.isoformat()}
                },
                {"$set": {"status": "inactive"}}
            )

        # Clear stale cache entries
        sessions_to_remove = []
        for session_id, session in self._session_cache.items():
            if session.status == "closed":
                sessions_to_remove.append(session_id)
            elif now - session.last_activity_at > timeout:
                sessions_to_remove.append(session_id)
                SessionLogger.info(session_id, "Session timed out due to inactivity")
                logger.info("Session timed out", session_id=session_id)

        for session_id in sessions_to_remove:
            self._session_cache.pop(session_id, None)
            SessionLogger.close_session_logger(session_id)

    async def create_session(self, user_id: str) -> Session:
        """Create a new session."""
        # Check concurrent session limit
        active_count = await self._count_active_sessions()

        if active_count >= settings.max_concurrent_sessions:
            raise ValueError("Maximum concurrent sessions reached")

        session = Session(user_id=user_id)

        # Save to MongoDB
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            session_data = session.model_dump(mode='json')
            await collection.insert_one(session_data)
            logger.info("Session saved to MongoDB", session_id=session.id)

        # Cache locally
        self._session_cache[session.id] = session

        # Initialize session logger
        SessionLogger.info(
            session.id,
            "Session created",
            user_id=user_id,
            created_at=session.created_at.isoformat()
        )

        logger.info("Session created", session_id=session.id, user_id=user_id)
        return session

    async def _count_active_sessions(self) -> int:
        """Count active sessions."""
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            return await collection.count_documents({"status": "active"})
        return sum(1 for s in self._session_cache.values() if s.status == "active")

    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID."""
        # Check cache first
        if session_id in self._session_cache:
            return self._session_cache[session_id]

        # Load from MongoDB
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            doc = await collection.find_one({"id": session_id})
            if doc:
                doc.pop('_id', None)
                session = Session(**doc)
                self._session_cache[session_id] = session
                return session

        return None

    async def get_or_create_session(self, session_id: Optional[str], user_id: str) -> Session:
        """Get existing session or create new one."""
        if session_id:
            session = await self.get_session(session_id)
            if session and session.status == "active":
                session.touch()
                await self._update_session(session)
                return session

        return await self.create_session(user_id)

    async def list_sessions(self, user_id: Optional[str] = None) -> List[Session]:
        """List all sessions, optionally filtered by user."""
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            query = {}
            if user_id:
                query["user_id"] = user_id

            cursor = collection.find(query).sort("last_activity_at", -1)
            sessions = []
            async for doc in cursor:
                doc.pop('_id', None)
                sessions.append(Session(**doc))
            return sessions

        # Fallback to cache
        sessions = list(self._session_cache.values())
        if user_id:
            sessions = [s for s in sessions if s.user_id == user_id]
        return sorted(sessions, key=lambda s: s.last_activity_at, reverse=True)

    async def close_session(self, session_id: str) -> bool:
        """Close a session and clean up resources."""
        session = await self.get_session(session_id)
        if not session:
            return False

        session.status = "closed"

        # Update in MongoDB
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            await collection.update_one(
                {"id": session_id},
                {"$set": {"status": "closed"}}
            )

        # Log session closure
        SessionLogger.info(
            session_id,
            "Session closed",
            message_count=session.message_count,
            duration_minutes=round((datetime.utcnow() - session.created_at).total_seconds() / 60, 2)
        )

        # Close session logger
        SessionLogger.close_session_logger(session_id)

        # Clean up cache
        self._session_cache.pop(session_id, None)

        logger.info("Session closed", session_id=session_id)
        return True

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[MessageMetadata] = None
    ) -> Optional[SessionMessage]:
        """Add a message to a session."""
        session = await self.get_session(session_id)
        if not session:
            logger.error("Session not found for adding message", session_id=session_id)
            return None

        # Add message to session
        message = session.add_message(role=role, content=content, metadata=metadata)

        # Update in MongoDB
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            await collection.update_one(
                {"id": session_id},
                {
                    "$push": {"messages": message.model_dump(mode='json')},
                    "$set": {"last_activity_at": session.last_activity_at.isoformat()}
                }
            )

        return message

    async def _update_session(self, session: Session) -> None:
        """Update session in database."""
        if database.is_connected():
            collection = database.db[SESSIONS_COLLECTION]
            await collection.update_one(
                {"id": session.id},
                {"$set": session.model_dump(mode='json')}
            )

    async def get_messages(self, session_id: str) -> List[SessionMessage]:
        """Get all messages for a session."""
        session = await self.get_session(session_id)
        if session:
            return session.messages
        return []

    async def clear_messages(self, session_id: str) -> None:
        """Clear message history for a session."""
        session = await self.get_session(session_id)
        if session:
            session.messages = []

            # Update in MongoDB
            if database.is_connected():
                collection = database.db[SESSIONS_COLLECTION]
                await collection.update_one(
                    {"id": session_id},
                    {"$set": {"messages": []}}
                )

    async def update_session_state(
        self,
        session_id: str,
        current_url: Optional[str] = None,
        page_title: Optional[str] = None
    ) -> None:
        """Update the browser state for a session."""
        session = await self.get_session(session_id)
        if session:
            update_fields = {}
            if current_url is not None:
                session.current_url = current_url
                update_fields["current_url"] = current_url
                SessionLogger.info(session_id, f"URL updated: {current_url}")
            if page_title is not None:
                session.page_title = page_title
                update_fields["page_title"] = page_title

            session.touch()
            update_fields["last_activity_at"] = session.last_activity_at.isoformat()

            if database.is_connected() and update_fields:
                collection = database.db[SESSIONS_COLLECTION]
                await collection.update_one(
                    {"id": session_id},
                    {"$set": update_fields}
                )


# Global session manager instance
session_manager = SessionManager()
