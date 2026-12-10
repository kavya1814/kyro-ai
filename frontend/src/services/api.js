// KYROAI API client. The Groq API key never reaches the browser — all AI
// calls go through the FastAPI backend.
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export function getSessionId() {
  let id = localStorage.getItem("kyroai_session_id");
  if (!id) {
    id = crypto.randomUUID ? crypto.randomUUID() : `s-${Date.now()}-${Math.random().toString(36).slice(2)}`;
    localStorage.setItem("kyroai_session_id", id);
  }
  return id;
}

function headers(extra = {}) {
  return { "X-Session-Id": getSessionId(), ...extra };
}

async function parseError(response) {
  let message = `Request failed (HTTP ${response.status}). Please retry.`;
  let retryAfter = null;
  try {
    const data = await response.json();
    if (data?.error?.message) message = data.error.message;
    retryAfter = data?.error?.retry_after_seconds ?? null;
  } catch {
    /* keep default message */
  }
  const err = new Error(message);
  err.status = response.status;
  err.retryAfter = retryAfter;
  return err;
}

export async function fetchConversations() {
  const res = await fetch(`${API_BASE}/api/conversations`, { headers: headers() });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export async function fetchConversation(id) {
  const res = await fetch(`${API_BASE}/api/conversations/${id}`, { headers: headers() });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export async function deleteConversation(id) {
  const res = await fetch(`${API_BASE}/api/conversations/${id}`, {
    method: "DELETE",
    headers: headers(),
  });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export async function clearConversation(id) {
  const res = await fetch(`${API_BASE}/api/conversations/${id}/messages`, {
    method: "DELETE",
    headers: headers(),
  });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

export async function uploadDocument({ file, conversationId, question, mode, model }) {
  const form = new FormData();
  form.append("file", file);
  if (conversationId) form.append("conversation_id", conversationId);
  form.append("question", question || "");
  form.append("mode", mode || "document");
  if (model) form.append("model", model);
  const res = await fetch(`${API_BASE}/api/documents/upload`, {
    method: "POST",
    headers: headers(),
    body: form,
  });
  if (!res.ok) throw await parseError(res);
  return res.json();
}

// Streaming chat over Server-Sent Events (POST + fetch reader).
export async function streamChat({ message, conversationId, mode, model, memoryContext, language, detail }, { onMeta, onDelta }) {
  const res = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: headers({ "Content-Type": "application/json" }),
    body: JSON.stringify({
      message,
      conversation_id: conversationId || null,
      mode,
      model: model || null,
      memory_context: memoryContext || null,
      language: language || "auto",
      detail: detail || "balanced",
    }),
  });
  if (!res.ok || !res.body) throw await parseError(res);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let donePayload = null;

  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let boundary;
    while ((boundary = buffer.indexOf("\n\n")) >= 0) {
      const rawEvent = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      let event = "message";
      let data = "";
      for (const line of rawEvent.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (!data) continue;
      const payload = JSON.parse(data);
      if (event === "meta") onMeta?.(payload);
      else if (event === "delta") onDelta?.(payload.text);
      else if (event === "done") donePayload = payload;
      else if (event === "error") {
        const err = new Error(payload.message || "The AI service is unavailable. Please retry.");
        err.retryAfter = payload.retry_after_seconds ?? null;
        throw err;
      }
    }
  }
  if (!donePayload) throw new Error("The response stream ended unexpectedly. Please retry.");
  return donePayload;
}
