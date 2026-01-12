"""Service for tracking and storing token usage in MongoDB."""
import structlog
from typing import Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from ..config import settings
from ..models.token_usage import TokenUsage, TokenUsageStats

logger = structlog.get_logger()


class TokenTrackerService:
    """Service for tracking token usage across sessions."""

    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.collection_name = "token_usage"

    async def connect(self):
        """Connect to MongoDB."""
        if self.client is None:
            self.client = AsyncIOMotorClient(settings.mongo_db_uri)
            self.db = self.client[settings.mongo_db_name]
            logger.info("Token tracker connected to MongoDB", collection=self.collection_name)

            # Create indexes for better query performance
            await self.db[self.collection_name].create_index("session_id")
            await self.db[self.collection_name].create_index("timestamp")
            await self.db[self.collection_name].create_index([("session_id", 1), ("timestamp", -1)])

    async def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None
            logger.info("Token tracker disconnected from MongoDB")

    async def track_tokens(
        self,
        session_id: str,
        message_id: str,
        model: str,
        role: str,
        input_tokens: int,
        output_tokens: int
    ) -> TokenUsage:
        """Track token usage for a message.

        Args:
            session_id: The session ID
            message_id: The message ID
            model: The AI model used
            role: The message role (user/assistant)
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            TokenUsage object
        """
        if self.db is None:
            await self.connect()

        token_usage = TokenUsage(
            session_id=session_id,
            message_id=message_id,
            model=model,
            role=role,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            timestamp=datetime.utcnow()
        )

        try:
            await self.db[self.collection_name].insert_one(token_usage.model_dump())
            logger.info(
                "Token usage tracked",
                session_id=session_id,
                message_id=message_id,
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=token_usage.total_tokens
            )
        except Exception as e:
            logger.error("Failed to track token usage", error=str(e))

        return token_usage

    async def get_session_stats(self, session_id: str) -> Optional[TokenUsageStats]:
        """Get aggregated token usage statistics for a session.

        Args:
            session_id: The session ID

        Returns:
            TokenUsageStats object or None if no data found
        """
        if self.db is None:
            await self.connect()

        try:
            # Aggregate token usage for the session
            pipeline = [
                {"$match": {"session_id": session_id}},
                {
                    "$group": {
                        "_id": "$session_id",
                        "total_messages": {"$sum": 1},
                        "total_input_tokens": {"$sum": "$input_tokens"},
                        "total_output_tokens": {"$sum": "$output_tokens"},
                        "total_tokens": {"$sum": "$total_tokens"},
                        "models_used": {"$addToSet": "$model"},
                        "first_message": {"$min": "$timestamp"},
                        "last_message": {"$max": "$timestamp"}
                    }
                }
            ]

            result = await self.db[self.collection_name].aggregate(pipeline).to_list(1)

            if not result:
                return None

            stats_data = result[0]
            return TokenUsageStats(
                session_id=session_id,
                total_messages=stats_data["total_messages"],
                total_input_tokens=stats_data["total_input_tokens"],
                total_output_tokens=stats_data["total_output_tokens"],
                total_tokens=stats_data["total_tokens"],
                models_used=stats_data["models_used"],
                first_message=stats_data["first_message"],
                last_message=stats_data["last_message"]
            )
        except Exception as e:
            logger.error("Failed to get session stats", error=str(e), session_id=session_id)
            return None

    async def get_session_history(self, session_id: str, limit: int = 100) -> List[TokenUsage]:
        """Get token usage history for a session.

        Args:
            session_id: The session ID
            limit: Maximum number of records to return

        Returns:
            List of TokenUsage objects
        """
        if self.db is None:
            await self.connect()

        try:
            cursor = self.db[self.collection_name].find(
                {"session_id": session_id}
            ).sort("timestamp", -1).limit(limit)

            records = await cursor.to_list(length=limit)
            return [TokenUsage(**record) for record in records]
        except Exception as e:
            logger.error("Failed to get session history", error=str(e), session_id=session_id)
            return []

    async def get_all_sessions_stats(self) -> List[TokenUsageStats]:
        """Get aggregated token usage statistics for all sessions.

        Returns:
            List of TokenUsageStats objects
        """
        if self.db is None:
            await self.connect()

        try:
            pipeline = [
                {
                    "$group": {
                        "_id": "$session_id",
                        "total_messages": {"$sum": 1},
                        "total_input_tokens": {"$sum": "$input_tokens"},
                        "total_output_tokens": {"$sum": "$output_tokens"},
                        "total_tokens": {"$sum": "$total_tokens"},
                        "models_used": {"$addToSet": "$model"},
                        "first_message": {"$min": "$timestamp"},
                        "last_message": {"$max": "$timestamp"}
                    }
                },
                {"$sort": {"last_message": -1}}
            ]

            results = await self.db[self.collection_name].aggregate(pipeline).to_list(None)

            return [
                TokenUsageStats(
                    session_id=data["_id"],
                    total_messages=data["total_messages"],
                    total_input_tokens=data["total_input_tokens"],
                    total_output_tokens=data["total_output_tokens"],
                    total_tokens=data["total_tokens"],
                    models_used=data["models_used"],
                    first_message=data["first_message"],
                    last_message=data["last_message"]
                )
                for data in results
            ]
        except Exception as e:
            logger.error("Failed to get all sessions stats", error=str(e))
            return []


# Global token tracker instance
token_tracker = TokenTrackerService()
