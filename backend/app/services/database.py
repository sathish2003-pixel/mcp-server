from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import structlog

from ..config.settings import settings

logger = structlog.get_logger()


class Database:
    """MongoDB database connection manager."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None

    @classmethod
    async def connect(cls) -> None:
        """Connect to MongoDB."""
        # Log the actual settings to debug
        uri_preview = settings.mongo_db_uri[:30] + "..." if settings.mongo_db_uri and len(settings.mongo_db_uri) > 30 else settings.mongo_db_uri
        logger.info("Attempting MongoDB connection",
                   uri_configured=bool(settings.mongo_db_uri),
                   uri_preview=uri_preview,
                   db_name=settings.mongo_db_name)

        if not settings.mongo_db_uri:
            logger.warning("MongoDB URI not configured, using in-memory storage. Check your .env file!")
            return

        try:
            cls.client = AsyncIOMotorClient(settings.mongo_db_uri)
            cls.db = cls.client[settings.mongo_db_name]

            # Test the connection
            await cls.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB", database=settings.mongo_db_name)

            # Log collection counts for verification
            sessions_count = await cls.db[SESSIONS_COLLECTION].count_documents({})
            logger.info("Database status", sessions=sessions_count)
        except Exception as e:
            logger.error("Failed to connect to MongoDB", error=str(e))
            cls.client = None
            cls.db = None

    @classmethod
    async def disconnect(cls) -> None:
        """Disconnect from MongoDB."""
        if cls.client:
            cls.client.close()
            cls.client = None
            cls.db = None
            logger.info("Disconnected from MongoDB")

    @classmethod
    def get_database(cls) -> Optional[AsyncIOMotorDatabase]:
        """Get the database instance."""
        return cls.db

    @classmethod
    def is_connected(cls) -> bool:
        """Check if connected to MongoDB."""
        return cls.db is not None


# Collection names
SESSIONS_COLLECTION = "sessions"


database = Database()
