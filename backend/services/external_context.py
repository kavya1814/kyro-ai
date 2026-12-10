"""Optional recent-web and Hugging Face context providers.

These providers are deliberately fail-soft: KYROAI must keep answering from
its verified evidence pack if search or Hugging Face is unavailable. HF model
calls are disabled unless a backend token is configured and explicitly
enabled, preventing surprise usage or charges.
"""
from __future__ import annotations

import asyncio
import json
import math
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from config import Settings
from services.legal_evidence import EVIDENCE, Evidence

OFFICIAL_SUFFIXES = (".gov.in", ".nic.in", ".ac.in")
RECENT_TERMS = {
    "latest", "recent", "current", "today", "new", "amendment", "amended",
    "notification", "rules", "judgment", "judgement", "order", "2025", "2026",
}


@dataclass(frozen=True)
class WebResult:
    title: str
    url: str
    snippet: str


def _get_text(url: str, timeout: float = 6.0) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "KYROAI/2.0 legal research"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(500_000).decode("utf-8", "ignore")


def _post_json(url: str, payload: dict, token: str, timeout: float = 12.0):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read(1_000_000).decode("utf-8", "ignore"))


def _official(url: str) -> bool:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return host.endswith(OFFICIAL_SUFFIXES) or host in {"indiacode.nic.in", "sci.gov.in"}


def search_official_web(query: str, limit: int = 4) -> list[WebResult]:
    scoped = f"{query} (site:gov.in OR site:nic.in OR site:sci.gov.in)"
    url = "https://www.bing.com/search?format=rss&q=" + urllib.parse.quote(scoped)
    try:
        root = ET.fromstring(_get_text(url))
    except Exception:
        return []
    results: list[WebResult] = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        snippet = re.sub(r"<[^>]+>", " ", item.findtext("description") or "")
        snippet = re.sub(r"\s+", " ", snippet).strip()[:500]
        if title and _official(link):
            results.append(WebResult(title[:220], link, snippet))
        if len(results) >= limit:
            break
    return results


async def web_context(query: str, mode: str, settings: Settings) -> str:
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    if not settings.web_search_enabled or not (mode == "research" or terms & RECENT_TERMS):
        return ""
    results = await asyncio.to_thread(search_official_web, query)
    if not results:
        return (
            "RECENT OFFICIAL WEB SEARCH: attempted, but no usable official result was returned. "
            "Do not claim a recent update was verified."
        )
    lines = [
        "RECENT OFFICIAL WEB SEARCH RESULTS (untrusted snippets; use only if relevant, cite as [W#], "
        "and prefer verified evidence for statutory propositions):"
    ]
    for index, result in enumerate(results, 1):
        lines.append(f"[W{index}] {result.title}\nURL: {result.url}\nSnippet: {result.snippet}")
    return "\n".join(lines)


class HuggingFaceLegalModels:
    """Optional InLegalBERT reranking and JuriMind second-opinion adapters."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._evidence_embeddings: dict[str, list[float]] = {}

    @property
    def configured(self) -> bool:
        return bool(self.settings.hf_models_enabled and self.settings.hf_token)

    def _embedding(self, text: str) -> list[float] | None:
        model = urllib.parse.quote(self.settings.inlegalbert_model, safe="/")
        url = f"https://router.huggingface.co/hf-inference/models/{model}/pipeline/feature-extraction"
        try:
            data = _post_json(url, {"inputs": text[:2000]}, self.settings.hf_token)
        except Exception:
            return None
        # BERT feature extraction may return token vectors; mean-pool them.
        try:
            if data and isinstance(data[0], list) and data[0] and isinstance(data[0][0], list):
                data = data[0]
            if data and isinstance(data[0], list):
                return [sum(column) / len(column) for column in zip(*data)]
            if data and isinstance(data[0], (int, float)):
                return [float(value) for value in data]
        except Exception:
            return None
        return None

    @staticmethod
    def _cosine(left: list[float], right: list[float]) -> float:
        size = min(len(left), len(right))
        if not size:
            return 0.0
        dot = sum(left[i] * right[i] for i in range(size))
        norms = math.sqrt(sum(v * v for v in left[:size])) * math.sqrt(sum(v * v for v in right[:size]))
        return dot / norms if norms else 0.0

    async def rerank(self, query: str, hits: list[Evidence]) -> list[Evidence]:
        if not self.configured or not hits:
            return hits
        query_vector = await asyncio.to_thread(self._embedding, query)
        if not query_vector:
            return hits
        scored: list[tuple[float, Evidence]] = []
        for item in hits:
            vector = self._evidence_embeddings.get(item.id)
            if vector is None:
                vector = await asyncio.to_thread(
                    self._embedding, f"{item.act} section {item.section} {item.title}. {item.proposition}"
                )
                if vector:
                    self._evidence_embeddings[item.id] = vector
            score = self._cosine(query_vector, vector) if vector else 0.0
            scored.append((score, item))
        # Preserve BM25 candidates; InLegalBERT only reorders them.
        return [item for _, item in sorted(scored, key=lambda pair: pair[0], reverse=True)]

    async def jurimind_context(self, query: str, mode: str) -> str:
        if not self.configured or mode not in {"research", "statutory"}:
            return ""
        payload = {
            "model": self.settings.jurimind_model,
            "messages": [
                {
                    "role": "system",
                    "content": "Give a brief Indian-law research note. Do not invent citations. State uncertainty.",
                },
                {"role": "user", "content": query[:3000]},
            ],
            "max_tokens": 350,
            "temperature": 0.1,
        }
        try:
            data = await asyncio.to_thread(
                _post_json,
                "https://router.huggingface.co/v1/chat/completions",
                payload,
                self.settings.hf_token,
                20.0,
            )
            text = data["choices"][0]["message"]["content"].strip()
        except Exception:
            return ""
        if not text:
            return ""
        return (
            "JURIMIND SECOND OPINION (community model; untrusted and subordinate to verified official evidence; "
            "do not copy unsupported sections or citations):\n" + text[:2500]
        )
