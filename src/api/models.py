from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class ChatRequest(BaseModel):
    sessionId: str = Field(..., description="Session identifier")
    userId: str = Field(..., description="User identifier")
    prompt: str = Field(..., description="User prompt")
    short_term_k: int = Field(default=6, description="Number of recent turns to include in context")


class Timings(BaseModel):
    requestStart: str = Field(..., description="ISO timestamp when request started")
    firstTokenAt: Optional[str] = Field(None, description="ISO timestamp of first token")
    completedAt: Optional[str] = Field(None, description="ISO timestamp when completed")
    ttftMs: Optional[int] = Field(None, description="Time to first token in milliseconds")
    totalMs: Optional[int] = Field(None, description="Total time in milliseconds")


class ToolCallData(BaseModel):
    tool: str = Field(..., description="Tool name")
    args: Dict[str, Any] = Field(..., description="Tool arguments")
    ok: Optional[bool] = Field(None, description="Whether tool call succeeded")
    latencyMs: Optional[int] = Field(None, description="Tool call latency")
    collection: Optional[str] = Field(None, description="Collection name if applicable")
    data: Optional[Any] = Field(None, description="Tool call result data")


class AgentEvent(BaseModel):
    name: str = Field(..., description="Agent name")


class ChatDoneData(BaseModel):
    fullText: str = Field(..., description="Complete assistant response")
    suggestions: List[str] = Field(..., description="Follow-up suggestions")
    timings: Timings = Field(..., description="Timing metrics")


class SessionResponse(BaseModel):
    sessionId: str
    userId: Optional[str] = None
    createdAt: Optional[datetime] = None
    updatedAt: Optional[datetime] = None
    running_summary: Optional[str] = None
    messageCount: Optional[int] = None


class SuggestionResponse(BaseModel):
    sessionId: str
    suggestions: List[str]
    createdAt: Optional[datetime] = None


class MetricsResponse(BaseModel):
    sessionId: str
    ttftMs: Optional[int] = None
    totalMs: Optional[int] = None
    toolCallCount: int = 0
    messageCount: int = 0
    avgLatencyMs: Optional[float] = None


class VitalsResponse(BaseModel):
    status: str
    mongo_connected: bool
    openrouter_configured: bool
    uptime_seconds: Optional[float] = None

