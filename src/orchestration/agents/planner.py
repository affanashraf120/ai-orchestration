from typing import AsyncGenerator, Dict, List

from ...llm.openrouter_client import complete_chat_stream


async def planner_node(state: Dict) -> AsyncGenerator[str, None]:
    """Planner agent that expands user prompt into sub-tasks with streaming."""
    context = state.get("context", {})
    summary = context.get("summary") or "No prior summary available."
    recent_turns = context.get("recent_turns", [])
    
    # Build context-aware messages
    messages = [
        {
            "role": "system",
            "content": (
                "You are a planning specialist in a multi-agent system. "
                "Produce a concise numbered plan (1-3 steps) describing how to satisfy the user request. "
                "Consider the conversation history and summary when planning."
            ),
        },
    ]
    
    if summary:
        messages.append({
            "role": "system",
            "content": f"Conversation summary:\n{summary}",
        })
    
    if recent_turns:
        recent_context = "\n".join([
            f"{turn.get('role', 'user').upper()}: {turn.get('text', '')}"
            for turn in recent_turns[-3:]  # Last 3 turns for context
        ])
        messages.append({
            "role": "system",
            "content": f"Recent conversation:\n{recent_context}",
        })
    
    messages.append({"role": "user", "content": state.get("prompt", "")})
    
    # Stream the plan generation
    async for token in complete_chat_stream(messages, temperature=0.3):
        yield token


async def planner_node_get_subtasks(state: Dict, plan_text: str) -> List[Dict]:
    """Extract subtasks from plan text. Called after streaming completes."""
    # Simple heuristic: if plan mentions data/history, add DB task
    needs_db = any(keyword in plan_text.lower() for keyword in ["history", "data", "previous", "past", "session"])
    
    subtasks = []
    if needs_db:
        subtasks.append({
            "id": "read_history",
            "needs_db": True,
            "db_args": {
                "collection": "messages",
                "filter": {"sessionId": state["session_id"]},
                "limit": 50,
            },
        })
    
    subtasks.append({"id": "synthesize_answer", "needs_db": False})
    return subtasks