"""Simple authentication utilities for development."""
from fastapi import HTTPException, Header
from typing import Optional


async def check_auth(authorization: Optional[str] = Header(None)):
    """Simple dev auth - check for Bearer devkey.
    
    For production, this should be replaced with proper JWT/OAuth authentication.
    """
    if not authorization or "devkey" not in authorization.lower():
        raise HTTPException(
            status_code=401,
            detail="Unauthorized. Use Authorization: Bearer devkey"
        )
    return True

