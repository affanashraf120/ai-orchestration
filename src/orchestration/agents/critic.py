async def critic_node(state: dict, worker_out: dict) -> dict:
    # very simple critic: if nothing found, request one retry
    found = worker_out.get("structured", {}).get("fetched")
    if not found or len(found) == 0:
        return {"action": "retry_worker", "reason": "no findings"}
    return {"action": "ok"}