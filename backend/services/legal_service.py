"""Legal-intelligence architecture seams.

IMPORTANT HONESTY NOTE: A narrow official-source evidence pack with lexical
retrieval is active in services/legal_evidence.py. InLegalBERT, JuriMind,
ChromaDB semantic search, and a deterministic compliance engine remain
PLANNED components and must not be claimed as active. This module defines the interfaces they will plug into:

    user question
      -> intent understanding        (future: InLegalBERT classifier)
      -> legal issue identification  (system prompt + Groq today)
      -> legal knowledge retrieval   (future: ChromaDB + BM25 hybrid RAG
                                      over verified Acts/sections/judgments)
      -> statutory provisions        (future: verified knowledge base)
      -> legal analysis              (Groq today)
      -> evidence-backed response    (future: retrieved citations attached)

A stored legal document in the future knowledge base should carry: title,
Act name, section number, source URL, publication date, commencement date,
amendment information, last verification date, and document version.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class LegalSource:
    title: str
    act_name: str
    section: str | None
    source_url: str
    publication_date: str | None = None
    commencement_date: str | None = None
    amendment_info: str | None = None
    last_verified: str | None = None
    version: str | None = None
    excerpt: str = ""


class LegalRetriever(Protocol):
    """Future RAG retriever (ChromaDB semantic + BM25 keyword hybrid)."""

    async def retrieve(self, query: str, limit: int = 5) -> list[LegalSource]:
        ...


class ComplianceEngine(Protocol):
    """Future deterministic statutory/regulatory checker.

    Classifications it may return: 'Compliant based on available evidence',
    'Potential compliance concern', 'Verified non-compliance',
    'Insufficient information'.
    """

    async def check(self, facts: dict) -> list[dict]:
        ...


# The active evidence-pack retriever lives in legal_evidence.py. No semantic
# retriever or compliance engine is wired in yet.
active_retriever: LegalRetriever | None = None
active_compliance_engine: ComplianceEngine | None = None
