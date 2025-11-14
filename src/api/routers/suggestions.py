from fastapi import APIRouter, HTTPException, Depends
from ...db.client import messages_collection
from ..models import SuggestionResponse
from ..auth import check_auth


router = APIRouter(prefix="/v1/suggestions")


@router.get("/{sessionId}", response_model=SuggestionResponse)
async def get_suggestions(sessionId: str, auth=Depends(check_auth)):
    """Get latest suggestions for a session."""
    # Get the most recent assistant message with suggestions
    cursor = messages_collection.find({
        "sessionId": sessionId,
        "role": "assistant",
        "suggestions": {"$exists": True, "$ne": []}
    }).sort("ts", -1).limit(1)
    
    message = None
    async for msg in cursor:
        message = msg
        break
    
    if not message:
        return SuggestionResponse(
            sessionId=sessionId,
            suggestions=[],
            createdAt=None,
        )
    
    return SuggestionResponse(
        sessionId=sessionId,
        suggestions=message.get("suggestions", []),
        createdAt=message.get("ts"),
    )

