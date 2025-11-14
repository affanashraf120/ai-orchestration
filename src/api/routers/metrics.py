from fastapi import APIRouter, HTTPException, Depends
from ...db.client import messages_collection, tool_calls_collection
from ..models import MetricsResponse
from ..auth import check_auth


router = APIRouter(prefix="/v1/metrics")


@router.get("/{sessionId}", response_model=MetricsResponse)
async def get_metrics(sessionId: str, auth=Depends(check_auth)):
    """Get metrics for a session."""
    # Get latest assistant message with timings
    cursor = messages_collection.find({
        "sessionId": sessionId,
        "role": "assistant",
        "timings": {"$exists": True}
    }).sort("ts", -1).limit(1)
    
    message = None
    async for msg in cursor:
        message = msg
        break
    
    timings = message.get("timings", {}) if message else {}
    ttft_ms = timings.get("ttftMs")
    total_ms = timings.get("totalMs")
    
    # Count tool calls
    tool_call_count = await tool_calls_collection.count_documents({"sessionId": sessionId})
    
    # Count messages
    message_count = await messages_collection.count_documents({"sessionId": sessionId})
    
    # Calculate average latency from tool calls
    cursor_tools = tool_calls_collection.find({"sessionId": sessionId})
    latencies = []
    async for tool_call in cursor_tools:
        if tool_call.get("latencyMs"):
            latencies.append(tool_call.get("latencyMs"))
    avg_latency = sum(latencies) / len(latencies) if latencies else None
    
    return MetricsResponse(
        sessionId=sessionId,
        ttftMs=ttft_ms,
        totalMs=total_ms,
        toolCallCount=tool_call_count,
        messageCount=message_count,
        avgLatencyMs=avg_latency,
    )

