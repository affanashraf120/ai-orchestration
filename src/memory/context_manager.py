import math
from ..db.client import messages_collection, sessions_collection
from ..llm.openrouter_client import complete_chat


TOKEN_FACTOR = 4


async def token_estimate(text: str) -> int:
    if not text:
        return 0
    return math.ceil(len(text) / TOKEN_FACTOR)


async def pack_context(session_id: str, last_k: int = 6):
    # fetch last K turns
    cursor = messages_collection.find({"sessionId": session_id}).sort("ts", -1).limit(last_k)
    turns = []
    async for m in cursor:
        turns.append(m)
    turns = list(reversed(turns))
    session = await sessions_collection.find_one({"sessionId": session_id})
    summary = session.get("running_summary") if session else None
    packed = {
        "system": {"app": "ai-orch-backend-starter"},
        "summary": summary,
        "recent_turns": turns
    }
    return packed


async def maybe_update_summary(session_id: str, budget_tokens: int = 200):
    # create full history text
    cursor = messages_collection.find({"sessionId": session_id}).sort("ts", 1)
    full = ""
    async for m in cursor:
        full += f"{m.get('role','user')}: {m.get('text','')}\n"
    est = await token_estimate(full)
    if est > budget_tokens:
        new_summary = await complete_chat(
            [
                {
                    "role": "system",
                    "content": (
                        "Condense the following chat history into a short summary capturing key facts and decisions."
                    ),
                },
                {"role": "user", "content": full},
            ],
            temperature=0.2,
        )
        await sessions_collection.update_one({"sessionId": session_id}, {"$set": {"running_summary": new_summary}}, upsert=True)
        return new_summary
    return None