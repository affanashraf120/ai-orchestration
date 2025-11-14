# db_tools.py
import time
from typing import Any, Dict, List
from copy import deepcopy
from bson import ObjectId
from ...db.client import db, tool_calls_collection


def _serialize_document(document: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Mongo-specific types to JSON-serializable values."""
    serializable = deepcopy(document)
    if isinstance(serializable.get("_id"), ObjectId):
        serializable["_id"] = str(serializable["_id"])
    return serializable


async def _log_tool_call(
    session_id: str,
    user_id: str,
    tool: str,
    args: Dict[str, Any],
    ok: bool,
    latency_ms: int,
    result: Any = None,
    collection: str = None,
):
    """Log tool call to tool_calls collection."""
    try:
        await tool_calls_collection.insert_one({
            "sessionId": session_id,
            "userId": user_id,
            "tool": tool,
            "args": args,
            "ok": ok,
            "latencyMs": latency_ms,
            "result": result,
            "collection": collection,
            "ts": time.time(),
        })
    except Exception as e:
        # Don't fail the tool call if logging fails
        print(f"Failed to log tool call: {e}")


async def db_find(
    collection: str,
    query: Dict[str, Any],
    limit: int = 50,
    session_id: str = None,
    user_id: str = None,
) -> Dict[str, Any]:
    """Find documents in a collection."""
    coll = db[collection]
    t0 = time.time()
    cursor = coll.find(query).limit(limit)
    items = []
    async for document in cursor:
        items.append(_serialize_document(document))
    latency = int((time.time() - t0) * 1000)
    
    # Log tool call
    if session_id and user_id:
        await _log_tool_call(
            session_id=session_id,
            user_id=user_id,
            tool="db.find",
            args={"collection": collection, "filter": query, "limit": limit},
            ok=True,
            latency_ms=latency,
            result={"count": len(items)},
            collection=collection,
        )
    
    return {"ok": True, "data": items, "latencyMs": latency, "count": len(items)}


async def db_insert(
    collection: str,
    payload: Dict[str, Any],
    session_id: str = None,
    user_id: str = None,
) -> Dict[str, Any]:
    """Insert a document into a collection."""
    coll = db[collection]
    t0 = time.time()
    result = await coll.insert_one(payload)
    latency = int((time.time() - t0) * 1000)
    
    # Log tool call
    if session_id and user_id:
        await _log_tool_call(
            session_id=session_id,
            user_id=user_id,
            tool="db.insert",
            args={"collection": collection, "payload": payload},
            ok=True,
            latency_ms=latency,
            result={"insertedId": str(result.inserted_id)},
            collection=collection,
        )
    
    return {"ok": True, "insertedId": str(result.inserted_id), "latencyMs": latency}


async def db_aggregate(
    collection: str,
    pipeline: List[Dict[str, Any]],
    session_id: str = None,
    user_id: str = None,
) -> Dict[str, Any]:
    """Run an aggregation pipeline on a collection."""
    coll = db[collection]
    t0 = time.time()
    cursor = coll.aggregate(pipeline)
    items = []
    async for document in cursor:
        items.append(_serialize_document(document))
    latency = int((time.time() - t0) * 1000)
    
    # Log tool call
    if session_id and user_id:
        await _log_tool_call(
            session_id=session_id,
            user_id=user_id,
            tool="db.aggregate",
            args={"collection": collection, "pipeline": pipeline},
            ok=True,
            latency_ms=latency,
            result={"count": len(items)},
            collection=collection,
        )
    
    return {"ok": True, "data": items, "latencyMs": latency, "count": len(items)}


async def db_insert_message(collection: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Insert a message (legacy function for backward compatibility)."""
    coll = db[collection]
    t0 = time.time()
    result = await coll.insert_one(payload)
    latency = int((time.time() - t0) * 1000)
    return {"ok": True, "insertedId": str(result.inserted_id), "latencyMs": latency}
