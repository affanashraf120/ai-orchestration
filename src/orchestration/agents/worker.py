from ..tools.db_tools import db_find, db_insert, db_aggregate


async def worker_node(state: dict, plan: dict, retry: bool = False) -> dict:
    """Worker agent that executes sub-tasks and calls DB tools."""
    tool_calls = []
    findings = {}
    session_id = state.get("session_id")
    user_id = state.get("user_id")
    
    for step in plan.get("subtasks", []):
        if not step.get("needs_db"):
            continue
        
        args = step.get("db_args", {})
        collection_name = args.get("collection")
        if not collection_name:
            continue
        
        tool_name = step.get("tool", "db.find")
        
        if tool_name == "db.find" or collection_name == "messages":
            filter_query = args.get("filter", {})
            limit = args.get("limit", 50)
            res = await db_find(
                collection_name,
                filter_query,
                limit=limit,
                session_id=session_id,
                user_id=user_id,
            )
            tool_calls.append({
                "tool": "db.find",
                "collection": collection_name,
                "args": {"filter": filter_query, "limit": limit},
                "ok": res.get("ok", True),
                "latencyMs": res.get("latencyMs", 0),
                "data": res.get("data", []),
            })
            findings.setdefault("fetched", []).extend(res.get("data", []))
        
        elif tool_name == "db.insert":
            payload = args.get("payload", {})
            res = await db_insert(
                collection_name,
                payload,
                session_id=session_id,
                user_id=user_id,
            )
            tool_calls.append({
                "tool": "db.insert",
                "collection": collection_name,
                "args": {"payload": payload},
                "ok": res.get("ok", True),
                "latencyMs": res.get("latencyMs", 0),
                "insertedId": res.get("insertedId"),
            })
            findings.setdefault("inserted", []).append(res.get("insertedId"))
        
        elif tool_name == "db.aggregate":
            pipeline = args.get("pipeline", [])
            res = await db_aggregate(
                collection_name,
                pipeline,
                session_id=session_id,
                user_id=user_id,
            )
            tool_calls.append({
                "tool": "db.aggregate",
                "collection": collection_name,
                "args": {"pipeline": pipeline},
                "ok": res.get("ok", True),
                "latencyMs": res.get("latencyMs", 0),
                "data": res.get("data", []),
            })
            findings.setdefault("aggregated", []).extend(res.get("data", []))
    
    return {"structured": findings, "tool_calls": tool_calls}