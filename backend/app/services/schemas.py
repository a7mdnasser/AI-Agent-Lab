"""Pydantic models: structured LLM outputs + API contracts."""
from typing import Literal

from pydantic import BaseModel, Field


# ---- Structured outputs (LLM) ----
class RouteDecision(BaseModel):
    route: Literal["rag", "tools", "chat"] = Field(description="Chosen route")
    reason: str = Field(description="One-sentence justification")


class Reflection(BaseModel):
    grounded: bool = Field(description="All claims supported by context")
    complete: bool = Field(description="Answer addresses the question")
    issues: list[str] = Field(default_factory=list)
    improved_query: str = Field(default="", description="Better retrieval query, if needed")


# ---- API ----
class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str = "default"
    provider: Literal["ollama"] | None = "ollama"
    temperature: float | None = Field(default=None, ge=0, le=1.5)


class Source(BaseModel):
    index: int
    source: str
    snippet: str


class TraceStep(BaseModel):
    step: str
    detail: str


class ChatResponse(BaseModel):
    answer: str
    route: str
    sources: list[Source] = []
    trace: list[TraceStep] = []
    provider: str
    grounded: bool | None = None
