"""Utility functions for session management."""
from datetime import datetime
from .client import sessions_collection


async def ensure_session_exists(session_id: str, user_id: str = None):
    """Ensure session exists in database, create if it doesn't.
    
    Args:
        session_id: Session identifier
        user_id: User identifier (optional, but recommended)
    """
    existing_session = await sessions_collection.find_one({"sessionId": session_id})
    if not existing_session:
        # Create new session
        now = datetime.utcnow()
        await sessions_collection.insert_one({
            "sessionId": session_id,
            "userId": user_id,
            "running_summary": None,
            "createdAt": now,
            "updatedAt": now,
        })
        return True  # Session was created
    return False  # Session already existed


async def update_session_timestamp(session_id: str):
    """Update session's updatedAt timestamp."""
    await sessions_collection.update_one(
        {"sessionId": session_id},
        {"$set": {"updatedAt": datetime.utcnow()}}
    )

