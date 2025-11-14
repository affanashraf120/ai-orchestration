"""Database models and schemas for MongoDB collections."""
from typing import Any, Dict, List, Optional
from datetime import datetime
from bson import ObjectId


class Message:
    """Message document schema."""
    def __init__(
        self,
        sessionId: str,
        userId: str,
        role: str,
        text: str,
        ts: float,
        toolCalls: Optional[List[Dict[str, Any]]] = None,
        plan: Optional[List[str]] = None,
        critic: Optional[Dict[str, Any]] = None,
        suggestions: Optional[List[str]] = None,
        timings: Optional[Dict[str, Any]] = None,
    ):
        self.sessionId = sessionId
        self.userId = userId
        self.role = role
        self.text = text
        self.ts = ts
        self.toolCalls = toolCalls or []
        self.plan = plan or []
        self.critic = critic or {}
        self.suggestions = suggestions or []
        self.timings = timings or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sessionId": self.sessionId,
            "userId": self.userId,
            "role": self.role,
            "text": self.text,
            "ts": self.ts,
            "toolCalls": self.toolCalls,
            "plan": self.plan,
            "critic": self.critic,
            "suggestions": self.suggestions,
            "timings": self.timings,
        }


class Session:
    """Session document schema."""
    def __init__(
        self,
        sessionId: str,
        userId: str,
        running_summary: Optional[str] = None,
        createdAt: Optional[datetime] = None,
        updatedAt: Optional[datetime] = None,
    ):
        self.sessionId = sessionId
        self.userId = userId
        self.running_summary = running_summary
        self.createdAt = createdAt or datetime.utcnow()
        self.updatedAt = updatedAt or datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sessionId": self.sessionId,
            "userId": self.userId,
            "running_summary": self.running_summary,
            "createdAt": self.createdAt,
            "updatedAt": self.updatedAt,
        }


class ToolCall:
    """Tool call document schema."""
    def __init__(
        self,
        sessionId: str,
        userId: str,
        tool: str,
        args: Dict[str, Any],
        ok: bool,
        latencyMs: int,
        result: Optional[Any] = None,
        collection: Optional[str] = None,
        ts: Optional[float] = None,
    ):
        self.sessionId = sessionId
        self.userId = userId
        self.tool = tool
        self.args = args
        self.ok = ok
        self.latencyMs = latencyMs
        self.result = result
        self.collection = collection
        self.ts = ts

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sessionId": self.sessionId,
            "userId": self.userId,
            "tool": self.tool,
            "args": self.args,
            "ok": self.ok,
            "latencyMs": self.latencyMs,
            "result": self.result,
            "collection": self.collection,
            "ts": self.ts,
        }

