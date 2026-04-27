"""Pydantic request/response schemas."""
from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Single chat message in the history."""
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    """Incoming chat request payload."""
    message: str = Field(..., min_length=1, description="User's latest message")
    history: List[ChatMessage] = Field(default_factory=list, description="Prior conversation turns")
    stream: bool = Field(default=True, description="Whether to stream the response")


class SourceCitation(BaseModel):
    """A retrieved document source displayed to the user."""
    source: str
    page: Optional[int] = None
    snippet: str
    score: Optional[float] = None


class ChatResponse(BaseModel):
    """Non-streaming chat response payload."""
    answer: str
    sources: List[SourceCitation] = Field(default_factory=list)
    trace: List[dict] = Field(default_factory=list)


class IngestRequest(BaseModel):
    """Document ingestion payload (text-based)."""
    documents: List[str] = Field(..., description="Raw document texts to embed")
    metadatas: Optional[List[dict]] = Field(default=None, description="Optional metadata per document")
    ids: Optional[List[str]] = Field(default=None, description="Optional explicit IDs")


class IngestResponse(BaseModel):
    """Response from the ingestion endpoint."""
    ingested: int
    collection: str
    message: str


class HealthResponse(BaseModel):
    """Healthcheck payload."""
    status: str
    groq_configured: bool
    model: str
    embed_model: str
    collection: str
    chunk_count: int
