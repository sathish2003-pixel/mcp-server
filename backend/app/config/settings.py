from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache
from pathlib import Path

# Get the directory containing this file, then navigate to backend root for .env
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # AI Provider API Keys
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    google_api_key: str = ""

    # Database
    mongo_db_uri: str = ""
    mongo_db_name: str = "MCP-CHATBOT"

    # MCP Server Configuration
    mcp_server_command: str = "npx"
    mcp_server_args: str = "-y,@playwright/mcp@latest"

    # Server Configuration
    port: int = 8000
    host: str = "0.0.0.0"
    debug: bool = True
    frontend_url: str = "http://localhost:5173"

    # Session Configuration
    session_timeout_minutes: int = 30
    max_concurrent_sessions: int = 10

    # Execution Limits
    max_execution_time_seconds: int = 120
    default_navigation_timeout: int = 30000
    default_action_timeout: int = 10000

    # Storage
    screenshot_storage_path: str = "./screenshots"
    max_screenshot_size_mb: int = 5
    conversation_history_limit: int = 10  # Aggressive limit to prevent token issues

    # Logging
    log_level: str = "info"
    log_format: str = "json"

    class Config:
        env_file = ENV_FILE
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    print(f"[Settings] Loading configuration from: {ENV_FILE}")
    print(f"[Settings] .env file exists: {ENV_FILE.exists()}")
    s = Settings()
    print(f"[Settings] MongoDB URI configured: {bool(s.mongo_db_uri)}")
    print(f"[Settings] MongoDB DB Name: {s.mongo_db_name}")
    return s


settings = get_settings()
