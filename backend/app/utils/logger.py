import sys
import os
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional
import structlog
from ..config import settings

# Global logs directory
LOGS_DIR = Path("logs")
SESSIONS_LOGS_DIR = LOGS_DIR / "sessions"


def setup_logging() -> None:
    """Configure structured logging with file output."""
    # Create logs directories
    LOGS_DIR.mkdir(exist_ok=True)
    SESSIONS_LOGS_DIR.mkdir(exist_ok=True)

    # Setup standard logging for file output
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Main application log file
    main_log_file = LOGS_DIR / f"app_{datetime.now().strftime('%Y%m%d')}.log"

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(main_log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )

    # Structlog processors - simplified for compatibility
    processors = [
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    if settings.log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Log startup using standard logging
    std_logger = logging.getLogger(__name__)
    std_logger.info(f"Logging initialized - log_file={main_log_file}, log_level={settings.log_level}")


def get_logger(name: str = __name__) -> structlog.BoundLogger:
    """Get a logger instance."""
    return structlog.get_logger(name)


class SessionLogger:
    """Logger that writes to session-specific log files."""

    _loggers: dict = {}

    @classmethod
    def get_session_log_path(cls, session_id: str) -> Path:
        """Get the log file path for a session."""
        # Create log file directly with session ID as filename
        SESSIONS_LOGS_DIR.mkdir(parents=True, exist_ok=True)
        return SESSIONS_LOGS_DIR / f"{session_id}.log"

    @classmethod
    def get_logger(cls, session_id: str) -> logging.Logger:
        """Get or create a logger for a specific session."""
        if session_id not in cls._loggers:
            logger = logging.getLogger(f"session.{session_id}")
            logger.setLevel(logging.DEBUG)

            # Prevent propagation to root logger to avoid duplicate logs
            logger.propagate = False

            # Create session log file
            log_path = cls.get_session_log_path(session_id)

            # File handler for session
            file_handler = logging.FileHandler(log_path, encoding="utf-8")
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            ))

            logger.addHandler(file_handler)
            cls._loggers[session_id] = logger

            logger.info(f"Session logger initialized: {session_id}")

        return cls._loggers[session_id]

    @classmethod
    def log(cls, session_id: str, level: str, message: str, **kwargs) -> None:
        """Log a message for a specific session."""
        logger = cls.get_logger(session_id)
        extra_info = " | ".join(f"{k}={v}" for k, v in kwargs.items()) if kwargs else ""
        full_message = f"{message} | {extra_info}" if extra_info else message

        log_method = getattr(logger, level.lower(), logger.info)
        log_method(full_message)

    @classmethod
    def info(cls, session_id: str, message: str, **kwargs) -> None:
        """Log info message for session."""
        cls.log(session_id, "info", message, **kwargs)

    @classmethod
    def debug(cls, session_id: str, message: str, **kwargs) -> None:
        """Log debug message for session."""
        cls.log(session_id, "debug", message, **kwargs)

    @classmethod
    def warning(cls, session_id: str, message: str, **kwargs) -> None:
        """Log warning message for session."""
        cls.log(session_id, "warning", message, **kwargs)

    @classmethod
    def error(cls, session_id: str, message: str, **kwargs) -> None:
        """Log error message for session."""
        cls.log(session_id, "error", message, **kwargs)

    @classmethod
    def close_session_logger(cls, session_id: str) -> None:
        """Close and remove a session logger."""
        if session_id in cls._loggers:
            logger = cls._loggers[session_id]
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
            del cls._loggers[session_id]
