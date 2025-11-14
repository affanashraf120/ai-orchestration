from typing import Any, AsyncGenerator, Dict, List

from ...llm.openrouter_client import complete_chat, complete_chat_stream


def _format_turns(turns: List[Dict[str, Any]]) -> str:
    formatted = []
    for turn in turns:
        role = turn.get("role", "user")
        text = turn.get("text") or turn.get("content") or ""
        formatted.append(f"{role.upper()}: {text}")
    return "\n".join(formatted)


async def synthesizer_node_stream(state: dict, worker_out: dict) -> AsyncGenerator[str, None]:
    """Synthesizer agent that produces final answer with streaming."""
    context = state.get("context", {})
    summary = context.get("summary") or "No summary available."
    turns = _format_turns(context.get("recent_turns", []))
    findings = worker_out.get("structured", {})

    base_messages = [
        {
            "role": "system",
            "content": (
                "You are the final responder in a collaborative agent pipeline. "
                "Write a thoughtful assistant reply that references available findings and suggests next steps."
            ),
        },
    ]
    
    if summary:
        base_messages.append({
            "role": "system",
            "content": f"Conversation summary:\n{summary}",
        })
    
    if turns:
        base_messages.append({
            "role": "system",
            "content": f"Recent conversation turns:\n{turns}",
        })
    
    if findings:
        base_messages.append({
            "role": "system",
            "content": f"Structured findings collected by tools:\n{findings}",
        })
    
    base_messages.append({"role": "user", "content": state.get("prompt", "")})

    # Stream the response
    async for token in complete_chat_stream(base_messages, temperature=0.4):
        yield token


async def synthesizer_node_get_suggestions(full_text: str) -> List[str]:
    """Generate suggestions based on the full text."""
    suggestions_text = await complete_chat(
        [
            {
                "role": "system",
                "content": (
                    "Provide exactly three concise suggestions (one per line, no bullets) "
                    "that guide the user after receiving the assistant reply. "
                    "Each suggestion should be actionable and relevant."
                ),
            },
            {"role": "user", "content": f"Based on this response, suggest 3 next steps:\n{full_text}"},
        ],
        temperature=0.5,
    )

    suggestions: List[str] = []
    for line in suggestions_text.splitlines():
        stripped = line.strip(" -*•\n")
        if stripped and len(stripped) > 5:  # Filter out very short lines
            suggestions.append(stripped)
    
    # Ensure exactly 3 suggestions
    while len(suggestions) < 3:
        suggestions.append(f"Continue discussion about: {suggestions[0] if suggestions else 'this topic'}")
    
    return suggestions[:3]