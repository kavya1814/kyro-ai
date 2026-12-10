"""Environment-based configuration. Secrets are read only on the backend."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    groq_api_key: str | None = field(default_factory=lambda: os.getenv("GROQ_API_KEY") or None)
    groq_base_url: str = field(default_factory=lambda: os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1"))
    groq_model: str = field(default_factory=lambda: os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"))
    groq_fallback_model: str = field(default_factory=lambda: os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b"))
    frontend_url: str = field(default_factory=lambda: os.getenv("FRONTEND_URL", "http://localhost:5173"))
    environment: str = field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))
    max_upload_bytes: int = field(default_factory=lambda: _int("MAX_UPLOAD_BYTES", 10 * 1024 * 1024))
    max_document_chars: int = field(default_factory=lambda: _int("MAX_DOCUMENT_CHARS", 60_000))
    max_context_messages: int = field(default_factory=lambda: _int("MAX_CONTEXT_MESSAGES", 20))
    max_context_chars: int = field(default_factory=lambda: _int("MAX_CONTEXT_CHARS", 24_000))
    rate_limit_per_minute: int = field(default_factory=lambda: _int("RATE_LIMIT_PER_MINUTE", 30))
    groq_timeout_seconds: float = field(default_factory=lambda: float(os.getenv("GROQ_TIMEOUT_SECONDS", "90")))
    hf_token: str = field(default_factory=lambda: os.getenv("HF_TOKEN", ""))
    hf_models_enabled: bool = field(default_factory=lambda: os.getenv("ENABLE_HF_MODELS", "false").lower() == "true")
    inlegalbert_model: str = field(default_factory=lambda: os.getenv("INLEGALBERT_MODEL", "law-ai/InLegalBERT"))
    jurimind_model: str = field(default_factory=lambda: os.getenv("JURIMIND_MODEL", "rizju/JuriMind-Indian-Law-RAFT"))
    web_search_enabled: bool = field(default_factory=lambda: os.getenv("ENABLE_WEB_SEARCH", "true").lower() == "true")

    @property
    def allowed_origins(self) -> list[str]:
        # FRONTEND_URL may be a comma-separated allowlist. Never use "*" with credentials.
        origins = [o.strip().rstrip("/") for o in self.frontend_url.split(",") if o.strip()]
        if self.environment != "production":
            for dev in ("http://localhost:5173", "http://127.0.0.1:5173"):
                if dev not in origins:
                    origins.append(dev)
        return origins

    def resolve_model(self, requested: str | None) -> str:
        if requested in (None, "", "primary", self.groq_model):
            return self.groq_model
        if requested in ("secondary", self.groq_fallback_model):
            return self.groq_fallback_model
        raise ValueError("Unsupported model selection.")
