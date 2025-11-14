import json
import time
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, List

from .agents.planner import planner_node, planner_node_get_subtasks
from .agents.worker import worker_node
from .agents.critic import critic_node
from .agents.synthesizer import synthesizer_node_stream, synthesizer_node_get_suggestions
from ..memory.context_manager import pack_context, maybe_update_summary
from ..orchestration.tools.db_tools import db_insert_message
from ..db.session_utils import ensure_session_exists, update_session_timestamp


async def run_orchestration_for_prompt(
    session_id: str, user_id: str, prompt: str, short_term_k: int = 6
) -> AsyncGenerator[dict, None]:
    """Main orchestration pipeline with proper SSE event format and timings."""
    request_start = time.time()
    request_start_iso = datetime.utcnow().isoformat() + "Z"
    first_token_at = None
    first_token_sent = False
    
    # Ensure session exists (create if it doesn't)
    await ensure_session_exists(session_id, user_id)
    
    # Update session's updatedAt timestamp
    await update_session_timestamp(session_id)
    
    state: Dict[str, Any] = {
        "session_id": session_id,
        "user_id": user_id,
        "prompt": prompt
    }

    # Pack context
    context = await pack_context(session_id, short_term_k)
    state["context"] = context

    # Persist the incoming user prompt
    user_message_payload = {
        "sessionId": session_id,
        "userId": user_id,
        "role": "user",
        "text": prompt,
        "ts": request_start,
    }
    await db_insert_message("messages", user_message_payload)

    # Planner - with streaming
    yield {"event": "agent", "data": {"name": "planner"}}
    plan_text = ""
    async for token in planner_node(state):
        if not first_token_sent:
            first_token_at = time.time()
            first_token_sent = True
            first_token_iso = datetime.utcnow().isoformat() + "Z"
        plan_text += token
        yield {"event": "token", "data": {"text": token}}
    
    # Extract subtasks from plan
    subtasks = await planner_node_get_subtasks(state, plan_text)
    plan = {"subtasks": subtasks, "stream": [plan_text]}

    # Worker
    yield {"event": "agent", "data": {"name": "worker"}}
    worker_out = await worker_node(state, plan)
    tool_calls: List[Dict] = worker_out.get("tool_calls", [])
    
    for call in tool_calls:
        yield {
            "event": "tool_call_started",
            "data": {
                "tool": call.get("tool"),
                "args": call.get("args", {}),
            }
        }
        yield {
            "event": "tool_call_completed",
            "data": {
                "tool": call.get("tool"),
                "ok": call.get("ok", True),
                "latencyMs": call.get("latencyMs", 0),
                "collection": call.get("collection"),
            },
        }

    # Critic
    yield {"event": "agent", "data": {"name": "critic"}}
    critic_result = await critic_node(state, worker_out)
    
    if critic_result.get("action") == "retry_worker":
        yield {"event": "token", "data": {"text": f"\n[Critic requested retry: {critic_result.get('reason', 'no findings')}]\n"}}
        worker_out = await worker_node(state, plan, retry=True)
        # Re-emit tool calls for retry
        tool_calls = worker_out.get("tool_calls", [])
        for call in tool_calls:
            yield {
                "event": "tool_call_started",
                "data": {
                    "tool": call.get("tool"),
                    "args": call.get("args", {}),
                }
            }
            yield {
                "event": "tool_call_completed",
                "data": {
                    "tool": call.get("tool"),
                    "ok": call.get("ok", True),
                    "latencyMs": call.get("latencyMs", 0),
                    "collection": call.get("collection"),
                },
            }

    # Synthesizer - with streaming
    yield {"event": "agent", "data": {"name": "synthesizer"}}
    full_text = ""
    async for token in synthesizer_node_stream(state, worker_out):
        if not first_token_sent:
            first_token_at = time.time()
            first_token_sent = True
            first_token_iso = datetime.utcnow().isoformat() + "Z"
        full_text += token
        yield {"event": "token", "data": {"text": token}}
    
    # Generate suggestions
    suggestions = await synthesizer_node_get_suggestions(full_text)

    # Persist assistant response
    completed_at = time.time()
    completed_at_iso = datetime.utcnow().isoformat() + "Z"
    
    ttft_ms = int((first_token_at - request_start) * 1000) if first_token_at else None
    total_ms = int((completed_at - request_start) * 1000)
    
    timings = {
        "requestStart": request_start_iso,
        "firstTokenAt": first_token_iso if first_token_at else None,
        "completedAt": completed_at_iso,
        "ttftMs": ttft_ms,
        "totalMs": total_ms,
    }
    
    assistant_payload = {
        "sessionId": session_id,
        "userId": user_id,
        "role": "assistant",
        "text": full_text,
        "toolCalls": tool_calls,
        "plan": plan.get("stream", []),
        "critic": critic_result,
        "suggestions": suggestions,
        "timings": timings,
        "ts": completed_at,
    }
    await db_insert_message("messages", assistant_payload)

    # Update session's updatedAt timestamp after assistant response
    await update_session_timestamp(session_id)

    # Persist summary if needed (silently, no event needed)
    await maybe_update_summary(session_id)

    # Final done event with exact format from requirements
    yield {
        "event": "done",
        "data": {
            "fullText": full_text,
            "suggestions": suggestions,
            "timings": timings,
        },
    }
