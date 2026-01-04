import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from .config import settings
from .api.routes import router
from .services.mcp_client import mcp_client
from .services.session_manager import session_manager
from .services.screenshot_handler import screenshot_handler
from .services.database import database
from .utils.logger import setup_logging

# Setup logging
setup_logging()
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting AI Browser Automation Assistant")

    # Connect to database
    await database.connect()

    # Initialize services
    await screenshot_handler.initialize()
    await session_manager.start()

    # Connect to MCP server
    try:
        await mcp_client.connect()
        logger.info("MCP client connected")
    except Exception as e:
        logger.warning("Failed to connect to MCP server on startup",
                      error=str(e))

    yield

    # Cleanup
    logger.info("Shutting down...")
    await session_manager.stop()
    await mcp_client.disconnect()
    await database.disconnect()


# Create FastAPI app
app = FastAPI(
    title="AI Browser Automation Assistant",
    description="Control web browsers through natural language commands",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS - allow all origins in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router, prefix="/api")


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AI Browser Automation Assistant",
        "version": "1.0.0",
        "status": "running",
        "docs_url": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
