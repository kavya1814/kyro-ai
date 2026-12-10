import io

from conftest import SESSION_A, SESSION_B


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["primary_model"] == "openai/gpt-oss-120b"
    assert body["secondary_model"] == "openai/gpt-oss-20b"
    assert body["groq_configured"] is True
    assert "test-key" not in res.text  # key never exposed


def test_chat_requires_session(client):
    res = client.post("/api/chat", json={"message": "Hello"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_session"


def test_chat_validation(client):
    res = client.post("/api/chat", json={"message": ""}, headers=SESSION_A)
    assert res.status_code == 422
    res = client.post(
        "/api/chat", json={"message": "Hi", "model": "some/other-model"}, headers=SESSION_A
    )
    assert res.status_code == 422
    res = client.post("/api/chat", json={"message": "Hi", "mode": "bogus"}, headers=SESSION_A)
    assert res.status_code == 422


def test_chat_roundtrip_and_context(client, fake_groq):
    res = client.post(
        "/api/chat",
        json={"message": "Explain Section 66 of the IT Act.", "mode": "statutory"},
        headers=SESSION_A,
    )
    assert res.status_code == 200
    body = res.json()
    conv_id = body["conversation_id"]
    assert body["message"]["role"] == "assistant"
    assert body["message"]["model"] == "openai/gpt-oss-120b"
    # System prompt applied server-side, with mode instruction.
    system = fake_groq.calls[0]["messages"][0]
    assert system["role"] == "system"
    assert "KYROAI" in system["content"]
    assert "Explain a law or section" in system["content"]
    assert "Be concise by default" in system["content"]
    assert res.headers["x-content-type-options"] == "nosniff"

    # Follow-up in same conversation carries context and can pick secondary model.
    res2 = client.post(
        "/api/chat",
        json={"message": "What is the punishment?", "conversation_id": conv_id, "model": "secondary"},
        headers=SESSION_A,
    )
    assert res2.status_code == 200
    assert res2.json()["message"]["model"] == "openai/gpt-oss-20b"
    sent = fake_groq.calls[1]["messages"]
    assert any("Section 66" in m["content"] for m in sent)


def test_chat_stream(client):
    with client.stream(
        "POST", "/api/chat/stream", json={"message": "Hello"}, headers=SESSION_A
    ) as res:
        assert res.status_code == 200
        text = "".join(res.iter_text())
    assert "event: meta" in text
    assert "event: delta" in text
    assert "event: done" in text
    assert "streamed test response" in text


def test_conversation_isolation_and_delete(client):
    res = client.post("/api/chat", json={"message": "Private question"}, headers=SESSION_A)
    conv_id = res.json()["conversation_id"]

    # Another session cannot see, read, or delete it.
    assert client.get("/api/conversations", headers=SESSION_B).json() == []
    assert client.get(f"/api/conversations/{conv_id}", headers=SESSION_B).status_code == 404
    assert client.delete(f"/api/conversations/{conv_id}", headers=SESSION_B).status_code == 404
    # Posting into someone else's conversation id is also refused.
    res = client.post(
        "/api/chat",
        json={"message": "inject", "conversation_id": conv_id},
        headers=SESSION_B,
    )
    assert res.status_code == 404

    # Owner can list, read, clear, and delete.
    listing = client.get("/api/conversations", headers=SESSION_A).json()
    assert len(listing) == 1 and listing[0]["message_count"] == 2
    cleared = client.delete(f"/api/conversations/{conv_id}/messages", headers=SESSION_A)
    assert cleared.status_code == 200 and cleared.json()["messages"] == []
    assert client.delete(f"/api/conversations/{conv_id}", headers=SESSION_A).status_code == 200
    assert client.get("/api/conversations", headers=SESSION_A).json() == []


def test_groq_rate_limit_surfaces_retry_after(rate_limited_client):
    res = rate_limited_client.post("/api/chat", json={"message": "Hi"}, headers=SESSION_A)
    assert res.status_code == 429
    body = res.json()
    assert body["error"]["code"] == "groq_rate_limited"
    assert body["error"]["retry_after_seconds"] == 42
    assert res.headers.get("retry-after") == "42"
    # No fabricated fallback answer and nothing persisted.
    assert rate_limited_client.get("/api/conversations", headers=SESSION_A).json()[0]["message_count"] == 0


def test_document_upload_txt(client, fake_groq):
    content = (
        b"NON-DISCLOSURE AGREEMENT\n"
        b"The Receiving Party shall keep all Confidential Information secret for five years. "
        b"This agreement is governed by the laws of India."
    )
    res = client.post(
        "/api/documents/upload",
        files={"file": ("nda.txt", io.BytesIO(content), "text/plain")},
        data={"question": "What are the key obligations?"},
        headers=SESSION_A,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["document"]["filename"] == "nda.txt"
    assert body["message"]["role"] == "assistant"
    # Document text reached the model wrapped as untrusted data.
    sent = fake_groq.calls[0]["messages"]
    assert any("<<<DOCUMENT>>>" in m["content"] and "untrusted" in m["content"] for m in sent)

    # Follow-up question has document context.
    res2 = client.post(
        "/api/chat",
        json={"message": "How long is the secrecy period?", "conversation_id": body["conversation_id"]},
        headers=SESSION_A,
    )
    assert res2.status_code == 200
    assert any("five years" in m["content"] for m in fake_groq.calls[1]["messages"])


def test_document_upload_docx(client):
    from docx import Document

    doc = Document()
    doc.add_paragraph("SERVICE AGREEMENT")
    doc.add_paragraph("The Provider shall deliver the services within thirty days of signing.")
    buffer = io.BytesIO()
    doc.save(buffer)
    res = client.post(
        "/api/documents/upload",
        files={
            "file": (
                "agreement.docx",
                io.BytesIO(buffer.getvalue()),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=SESSION_A,
    )
    assert res.status_code == 200
    assert res.json()["document"]["filename"] == "agreement.docx"


def test_document_upload_rejects_bad_type_and_empty(client):
    res = client.post(
        "/api/documents/upload",
        files={"file": ("malware.exe", io.BytesIO(b"MZ...."), "application/octet-stream")},
        headers=SESSION_A,
    )
    assert res.status_code == 415

    res = client.post(
        "/api/documents/upload",
        files={"file": ("empty.txt", io.BytesIO(b"hi"), "text/plain")},
        headers=SESSION_A,
    )
    assert res.status_code == 422  # too little readable text: no fake analysis


def test_document_upload_pdf_extraction():
    from services.document_service import extract_text

    # Minimal hand-built text PDF.
    stream = b"BT /F1 12 Tf 72 720 Td (This is a legal agreement governed by Indian law.) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()

    text, truncated = extract_text("agreement.pdf", "application/pdf", pdf, 60_000)
    assert "legal agreement" in text
    assert truncated is False
