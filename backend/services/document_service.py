"""Safe in-memory document text extraction (PDF / DOCX / TXT).

Uploaded files are untrusted: they are parsed in memory only, never executed,
never written to disk, and their contents are never logged. Embedded
instructions inside a document are treated as data by the system prompt.
"""
from __future__ import annotations

import io
import re

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "application/octet-stream",  # some browsers send this; extension still enforced
}


class DocumentError(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _extension(filename: str) -> str:
    name = (filename or "").lower()
    for ext in ALLOWED_EXTENSIONS:
        if name.endswith(ext):
            return ext
    return ""


def extract_text(filename: str, content_type: str | None, data: bytes, max_chars: int) -> tuple[str, bool]:
    """Returns (text, truncated). Raises DocumentError on any failure —
    callers must not claim analysis when extraction fails."""
    ext = _extension(filename)
    if not ext:
        raise DocumentError("Unsupported file type. Please upload a PDF, DOCX, or TXT document.", 415)
    if content_type and content_type.split(";")[0].strip() not in ALLOWED_CONTENT_TYPES:
        raise DocumentError("Unsupported file type. Please upload a PDF, DOCX, or TXT document.", 415)
    if not data:
        raise DocumentError("The uploaded file is empty.")

    try:
        if ext == ".txt":
            text = data.decode("utf-8", errors="strict")
        elif ext == ".docx":
            text = _extract_docx(data)
        else:
            text = _extract_pdf(data)
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(
            "KYROAI could not extract readable text from this document, so it has not been analysed. "
            "If it is a scanned image PDF, please upload a text-based version."
        ) from exc

    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 20:
        raise DocumentError(
            "KYROAI found too little readable text in this document to analyse it. "
            "If it is a scanned image PDF, please upload a text-based version."
        )
    truncated = len(text) > max_chars
    return text[:max_chars], truncated


def _extract_docx(data: bytes) -> str:
    from docx import Document  # python-docx

    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise DocumentError("This PDF is password-protected and cannot be analysed.")
    parts = []
    for page in reader.pages:
        extracted = page.extract_text() or ""
        if extracted.strip():
            parts.append(extracted)
    return "\n\n".join(parts)
