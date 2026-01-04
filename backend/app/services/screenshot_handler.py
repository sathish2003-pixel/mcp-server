import os
import base64
import uuid
import structlog
from typing import Optional
from datetime import datetime
import asyncio
from pathlib import Path

from ..config import settings

logger = structlog.get_logger()


class ScreenshotHandler:
    """Handles screenshot storage and retrieval."""

    def __init__(self):
        self._storage_path = Path(settings.screenshot_storage_path)
        self._screenshots: dict[str, str] = {}  # In-memory cache

    async def initialize(self) -> None:
        """Initialize screenshot storage."""
        self._storage_path.mkdir(parents=True, exist_ok=True)
        logger.info("Screenshot handler initialized",
                   storage_path=str(self._storage_path))

    def save_screenshot(self, data: str, session_id: str) -> str:
        """Save a screenshot and return its ID."""
        screenshot_id = f"{session_id}_{uuid.uuid4().hex[:8]}"

        # Store base64 data in memory
        self._screenshots[screenshot_id] = data

        # Optionally save to disk
        try:
            file_path = self._storage_path / f"{screenshot_id}.png"

            # Decode base64 if needed
            if data.startswith("data:"):
                # Remove data URL prefix
                data = data.split(",", 1)[1]

            image_data = base64.b64decode(data)

            # Check size limit
            max_size = settings.max_screenshot_size_mb * 1024 * 1024
            if len(image_data) > max_size:
                logger.warning("Screenshot exceeds size limit",
                             size=len(image_data),
                             max_size=max_size)

            with open(file_path, "wb") as f:
                f.write(image_data)

            logger.debug("Screenshot saved", screenshot_id=screenshot_id)

        except Exception as e:
            logger.error("Failed to save screenshot to disk",
                        screenshot_id=screenshot_id,
                        error=str(e))

        return screenshot_id

    def get_screenshot(self, screenshot_id: str) -> Optional[str]:
        """Get screenshot data by ID."""
        # Check memory cache first
        if screenshot_id in self._screenshots:
            return self._screenshots[screenshot_id]

        # Try to load from disk
        try:
            file_path = self._storage_path / f"{screenshot_id}.png"
            if file_path.exists():
                with open(file_path, "rb") as f:
                    data = base64.b64encode(f.read()).decode()
                    self._screenshots[screenshot_id] = data
                    return data
        except Exception as e:
            logger.error("Failed to load screenshot",
                        screenshot_id=screenshot_id,
                        error=str(e))

        return None

    def get_screenshot_url(self, screenshot_id: str) -> str:
        """Get URL for a screenshot."""
        return f"/api/screenshots/{screenshot_id}"

    def delete_screenshot(self, screenshot_id: str) -> bool:
        """Delete a screenshot."""
        # Remove from memory
        if screenshot_id in self._screenshots:
            del self._screenshots[screenshot_id]

        # Remove from disk
        try:
            file_path = self._storage_path / f"{screenshot_id}.png"
            if file_path.exists():
                file_path.unlink()
                logger.debug("Screenshot deleted", screenshot_id=screenshot_id)
                return True
        except Exception as e:
            logger.error("Failed to delete screenshot",
                        screenshot_id=screenshot_id,
                        error=str(e))

        return False

    async def cleanup_old_screenshots(self, max_age_hours: int = 24) -> int:
        """Clean up screenshots older than max_age_hours."""
        deleted = 0
        cutoff = datetime.utcnow().timestamp() - (max_age_hours * 3600)

        try:
            for file_path in self._storage_path.glob("*.png"):
                if file_path.stat().st_mtime < cutoff:
                    file_path.unlink()
                    deleted += 1

            logger.info("Cleaned up old screenshots", deleted=deleted)

        except Exception as e:
            logger.error("Screenshot cleanup failed", error=str(e))

        return deleted


# Global screenshot handler instance
screenshot_handler = ScreenshotHandler()
