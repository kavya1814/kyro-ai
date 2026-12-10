"""Pydantic request/response schemas."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Mode(str, Enum):
    ask = "ask"
    research = "research"
    statutory = "statutory"
    document = "document"
    notice = "notice"
    compliance = "compliance"
    study = "study"
    drafting = "drafting"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(default=None, max_length=64)
    mode: Mode = Mode.ask
    # "primary" (GPT-OSS 120B) or "secondary" (GPT-OSS 20B); full model IDs also accepted.
    model: str | None = Field(default=None, max_length=100)
    memory_context: str | None = Field(default=None, max_length=3000)
    language: str = Field(default="auto", max_length=40)
    detail: Literal["simple", "balanced", "detailed"] = "balanced"




class MessageOut(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    model: str | None = None
    mode: str | None = None


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int


class ConversationOut(ConversationSummary):
    messages: list[MessageOut]
    documents: list[dict]


class ChatResponse(BaseModel):
    conversation_id: str
    title: str
    message: MessageOut


class DocumentUploadResponse(BaseModel):
    conversation_id: str
    title: str
    document: dict
    message: MessageOut


class ErrorResponse(BaseModel):
    error: dict
