from typing import Optional, Any
from pydantic import BaseModel
from datetime import datetime
import uuid
import structlog

logger = structlog.get_logger()


class ErrorDetail(BaseModel):
    """Detailed error information."""
    code: str
    message: str
    details: Optional[Any] = None
    timestamp: datetime = datetime.utcnow()
    request_id: str = ""


class ErrorResponse(BaseModel):
    """Error response model."""
    error: ErrorDetail
    suggestion: Optional[str] = None
    retryable: bool = False


class AppError(Exception):
    """Application-specific error."""

    def __init__(
        self,
        code: str,
        message: str,
        details: Optional[Any] = None,
        suggestion: Optional[str] = None,
        retryable: bool = False,
        status_code: int = 500
    ):
        self.code = code
        self.message = message
        self.details = details
        self.suggestion = suggestion
        self.retryable = retryable
        self.status_code = status_code
        self.request_id = str(uuid.uuid4())
        super().__init__(message)

    def to_response(self) -> ErrorResponse:
        """Convert to error response."""
        return ErrorResponse(
            error=ErrorDetail(
                code=self.code,
                message=self.message,
                details=self.details,
                request_id=self.request_id
            ),
            suggestion=self.suggestion,
            retryable=self.retryable
        )


# Common error types
ERROR_MESSAGES = {
    "ELEMENT_NOT_FOUND": (
        "I couldn't find that element on the page. "
        "Could you describe it differently or provide a more specific selector?"
    ),
    "TIMEOUT": (
        "The operation took too long. The page might be loading slowly. "
        "Would you like me to try again?"
    ),
    "NAVIGATION_FAILED": (
        "I couldn't navigate to that URL. "
        "Please check if the URL is correct and accessible."
    ),
    "MCP_CONNECTION_LOST": (
        "I lost connection to the browser automation service. "
        "Reconnecting..."
    ),
    "SESSION_EXPIRED": (
        "Your browser session has expired. "
        "Would you like to start a new session?"
    ),
    "RATE_LIMITED": (
        "Too many requests. Please wait a moment and try again."
    ),
    "INVALID_INPUT": (
        "The input provided is invalid. Please check and try again."
    )
}


def handle_error(error: Exception, context: str = "") -> ErrorResponse:
    """Convert an exception to an error response."""
    if isinstance(error, AppError):
        return error.to_response()

    error_message = str(error)
    code = "INTERNAL_ERROR"
    suggestion = None

    # Try to match known error patterns
    for error_code, message in ERROR_MESSAGES.items():
        if error_code.lower() in error_message.lower():
            code = error_code
            suggestion = message
            break

    logger.error(
        "Error occurred",
        error_type=type(error).__name__,
        error_message=error_message,
        context=context
    )

    return ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=error_message,
            request_id=str(uuid.uuid4())
        ),
        suggestion=suggestion,
        retryable=code in ["TIMEOUT", "MCP_CONNECTION_LOST", "RATE_LIMITED"]
    )
