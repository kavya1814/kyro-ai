"""Legal-intelligence architecture seams.

IMPORTANT HONESTY NOTE: InLegalBERT, JuriMind, RAG, ChromaDB, BM25/hybrid
search, and a deterministic compliance engine are PLANNED components. They
are NOT active in this deployment, and nothing in the UI or responses may
claim otherwise. This module defines the interfaces they will plug into:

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


# No retriever/compliance engine is wired in yet. Routes check this and the
# system prompt tells the model it has no live retrieval, so responses never
# pretend to be source-verified.
active_retriever: LegalRetriever | None = None
active_compliance_engine: ComplianceEngine | None = None
