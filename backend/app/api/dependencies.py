from fastapi import Request, Header
from typing import Optional
import uuid


async def get_user_id(
    x_user_id: Optional[str] = Header(None, alias="X-User-ID")
) -> str:
    """Get or generate a user ID from request headers."""
    if x_user_id:
        return x_user_id
    return str(uuid.uuid4())
