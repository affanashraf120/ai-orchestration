import json
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse
from ...orchestration.graph import run_orchestration_for_prompt
from ..models import ChatRequest
from ..auth import check_auth


router = APIRouter(prefix="/v1/chat")


@router.post("/stream")
async def stream_chat(req: ChatRequest, auth=Depends(check_auth)):
    """Stream chat responses with SSE events."""
    async def event_generator():
        async for ev in run_orchestration_for_prompt(
            req.sessionId,
            req.userId,
            req.prompt,
            short_term_k=req.short_term_k
        ):
            ev_type = ev.get("event", "message")
            data = ev.get("data", {})
            yield {"event": ev_type, "data": json.dumps(data, default=str)}
    
    return EventSourceResponse(event_generator())
