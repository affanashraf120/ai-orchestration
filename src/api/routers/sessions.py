from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
from ...db.client import sessions_collection, messages_collection
from ..models import SessionResponse
from ..auth import check_auth


router = APIRouter(prefix="/v1/sessions")


@router.get("/{sessionId}", response_model=SessionResponse)
async def get_session(sessionId: str, auth=Depends(check_auth)):
    """Get session data."""
    session = await sessions_collection.find_one({"sessionId": sessionId})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Count messages
    message_count = await messages_collection.count_documents({"sessionId": sessionId})
    
    return SessionResponse(
        sessionId=session.get("sessionId", sessionId),
        userId=session.get("userId"),
        createdAt=session.get("createdAt"),
        updatedAt=session.get("updatedAt"),
        running_summary=session.get("running_summary"),
        messageCount=message_count,
    )


@router.get("")
async def list_sessions(userId: str = None, auth=Depends(check_auth)):
    """List sessions for a user. If userId is not provided, returns all sessions (dev mode)."""
    query = {}
    if userId:
        query["userId"] = userId
    
    cursor = sessions_collection.find(query).sort("updatedAt", -1).limit(50)
    sessions = []
    async for session in cursor:
        message_count = await messages_collection.count_documents({"sessionId": session.get("sessionId")})
        sessions.append({
            "sessionId": session.get("sessionId"),
            "userId": session.get("userId"),
            "createdAt": session.get("createdAt"),
            "updatedAt": session.get("updatedAt"),
            "messageCount": message_count,
        })
    return {"sessions": sessions, "total": len(sessions)}

