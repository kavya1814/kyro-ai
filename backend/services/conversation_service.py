"""Session-isolated, in-memory conversation storage.

Free-tier reality: Render's filesystem is ephemeral and the service sleeps,
so history is intentionally session-scoped and NOT permanent. SQLite/Chroma
files on a free web service would not survive restarts either, so they are
not used as a false promise of persistence. Swap this class for a managed
database later without changing the routes.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Message:
    role: str
    content: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: datetime = field(default_factory=_now)
    model: str | None = None
    mode: str | None = None

    def to_out(self) -> dict:
        return {
            "id": self.id,
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at,
            "model": self.model,
            "mode": self.mode,
        }


@dataclass
class DocumentContext:
    filename: str
    text: str
    truncated: bool
    char_count: int
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    uploaded_at: datetime = field(default_factory=_now)

    def metadata(self) -> dict:
        return {
            "id": self.id,
            "filename": self.filename,
            "char_count": self.char_count,
            "truncated": self.truncated,
            "uploaded_at": self.uploaded_at.isoformat(),
        }


@dataclass
class Conversation:
    session_id: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    title: str = "New conversation"
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)
    messages: list[Message] = field(default_factory=list)
    documents: list[DocumentContext] = field(default_factory=list)

    def summary(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "message_count": len(self.messages),
        }

    def to_out(self) -> dict:
        return {
            **self.summary(),
            "messages": [m.to_out() for m in self.messages],
            "documents": [d.metadata() for d in self.documents],
        }


class ConversationStore:
    """Thread-safe in-memory store keyed by (session_id, conversation_id)."""

    def __init__(self, max_context_messages: int = 20, max_context_chars: int = 24_000):
        self._by_session: dict[str, dict[str, Conversation]] = {}
        self._lock = threading.Lock()
        self.max_context_messages = max_context_messages
        self.max_context_chars = max_context_chars

    def create(self, session_id: str, first_message: str | None = None) -> Conversation:
        conv = Conversation(session_id=session_id)
        if first_message:
            conv.title = " ".join(first_message.split())[:64] or conv.title
        with self._lock:
            self._by_session.setdefault(session_id, {})[conv.id] = conv
        return conv

    def get(self, session_id: str, conversation_id: str) -> Conversation | None:
        with self._lock:
            return self._by_session.get(session_id, {}).get(conversation_id)

    def get_or_create(
        self, session_id: str, conversation_id: str | None, first_message: str | None = None
    ) -> Conversation | None:
        """Returns None if an id was supplied but not found in this session."""
        if conversation_id:
            return self.get(session_id, conversation_id)
        return self.create(session_id, first_message)

    def list(self, session_id: str) -> list[Conversation]:
        with self._lock:
            convs = list(self._by_session.get(session_id, {}).values())
        return sorted(convs, key=lambda c: c.updated_at, reverse=True)

    def delete(self, session_id: str, conversation_id: str) -> bool:
        with self._lock:
            return self._by_session.get(session_id, {}).pop(conversation_id, None) is not None

    def clear_messages(self, session_id: str, conversation_id: str) -> Conversation | None:
        conv = self.get(session_id, conversation_id)
        if conv is None:
            return None
        with self._lock:
            conv.messages.clear()
            conv.documents.clear()
            conv.title = "New conversation"
            conv.updated_at = _now()
        return conv

    def append(self, conv: Conversation, message: Message) -> None:
        with self._lock:
            conv.messages.append(message)
            conv.updated_at = _now()
            if conv.title == "New conversation" and message.role == "user":
                conv.title = " ".join(message.content.split())[:64] or conv.title

    def build_context(self, conv: Conversation) -> list[dict]:
        """Bounded context: recent messages verbatim; older user facts quoted
        extractively (never paraphrased/invented) in a short summary note."""
        messages = conv.messages
        recent = messages[-self.max_context_messages :]
        older = messages[: len(messages) - len(recent)]
        context: list[dict] = []
        if older:
            facts = []
            for m in older:
                if m.role == "user":
                    facts.append("- " + " ".join(m.content.split())[:240])
            if facts:
                context.append(
                    {
                        "role": "system",
                        "content": (
                            "Earlier in this conversation the user stated (verbatim excerpts, "
                            "for continuity only):\n" + "\n".join(facts[-10:])
                        ),
                    }
                )
        total = sum(len(c["content"]) for c in context)
        trimmed: list[dict] = []
        for m in reversed(recent):
            if total + len(m.content) > self.max_context_chars and trimmed:
                break
            trimmed.append({"role": m.role, "content": m.content})
            total += len(m.content)
        context.extend(reversed(trimmed))
        return context
