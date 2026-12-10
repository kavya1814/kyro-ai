# KYROAI — Indian Legal Intelligence Platform

**Beyond Conversations. Towards Legal Intelligence.**

KYROAI is an AI-powered legal intelligence platform for the Indian legal
system: legal question answering, statutory interpretation, legal research,
document analysis, legal-notice assistance, compliance intelligence, legal
education, and preliminary drafting assistance — for citizens, students,
researchers, lawyers, startups, and organizations.

> KYROAI provides legal **information**, not legal advice. It is not a licensed
> advocate, does not guarantee outcomes, and there is no lawyer-client
> privilege. Verify provisions against official sources (e.g. India Code) and
> consult a qualified advocate for serious matters.

## Stack (zero-cost by design)

| Layer | Technology |
|---|---|
| Frontend | React.js + JavaScript (Vite), HTML5, CSS3, responsive |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| AI provider | **Groq** via its OpenAI-compatible API (`https://api.groq.com/openai/v1`) |
| Primary model | `openai/gpt-oss-120b` |
| Secondary model | `openai/gpt-oss-20b` |
| Code management | GitHub |
| Deployment | Render free tier (single web service) |

No mock AI, no hardcoded chatbot responses: every answer is generated live by
Groq through the backend. If Groq is unavailable or rate-limited, the app says
so honestly and preserves the user's message — it never fabricates a fallback
answer. Free tiers have real limits; KYROAI does not promise unlimited usage.

## Architecture

```
kyroai/
├── frontend/                 # React (Vite)
│   ├── src/
│   │   ├── App.jsx           # chat UI: sidebar, welcome, services, settings/about
│   │   ├── components/       # safe Markdown renderer
│   │   ├── services/api.js   # API client (streaming SSE, uploads, history)
│   │   └── styles/
│   ├── package.json
│   └── index.html
├── backend/                  # FastAPI
│   ├── main.py               # app factory, CORS, rate limiting, serves built frontend
│   ├── config.py             # environment configuration (secrets backend-only)
│   ├── routes/               # chat (+stream), documents, conversations, health
│   ├── services/             # groq_service, conversation_service,
│   │                         # document_service, legal_service (future seams)
│   ├── prompts/              # KYROAI system prompt + mode instructions
│   ├── schemas/              # Pydantic models
│   ├── utils/                # errors, session isolation, rate limiting
│   ├── tests/                # pytest suite (Groq test double lives ONLY here)
│   └── requirements.txt
├── render.yaml               # one free Render web service
├── .env.example
└── README.md
```

**Deployment shape:** one Render free web service. The build installs Python
dependencies and builds the React frontend; FastAPI then serves both the API
and the static frontend from the same origin. This avoids a second service,
CORS splits, and paid features. (A two-service split — Render Static Site +
Web Service with `VITE_API_BASE_URL` and `FRONTEND_URL` set accordingly — also
works with this codebase.)

## Features

- **Conversational legal intelligence** — natural, informal, incomplete, or
  emotional messages are understood; empathetic, lawyer-like consultation
  workflow (understand → collect facts progressively → identify issues →
  analyse → structured explanation), IRAC reasoning for unfamiliar situations.
- **Modes / legal services** — Ask, Legal Research, Statutory Interpretation,
  Document Analysis, Legal Notice Assistance, Compliance Intelligence (with
  evidence classifications: *Compliant based on available evidence* /
  *Potential compliance concern* / *Verified non-compliance* /
  *Insufficient information*), Legal Education / study notes, Drafting
  Assistance (preliminary drafts marked for advocate review).
- **Structured answers** — Direct Answer, Applicable Law, Relevant Section,
  Simple-Language Explanation, Application to Facts, Conditions/Exceptions,
  Legal References, Recommended Next Steps (concise for simple questions).
- **Indian legal focus** — IT Act 2000, DPDP Act 2023, Consumer Protection Act
  2019, BNS 2023, BNSS 2023, BSA 2023, with historical IPC/CrPC/Evidence Act
  distinguished from current law.
- **Streaming responses** (SSE), copy answer, timestamps, loading/error states.
- **Document analysis** — PDF/DOCX/TXT up to 10 MB, extracted in memory
  (never written to disk, never logged), clause/risk/ambiguity/obligation
  review, follow-up questions in the same conversation. Scanned image PDFs
  with no readable text are reported honestly instead of fake-analysed.
- **Conversation management** — new chat, history, clear, delete,
  session-isolated via `X-Session-Id`, bounded context with extractive
  (non-invented) summaries of older user facts.
- **Model selection** — GPT-OSS 120B primary, GPT-OSS 20B secondary
  (Settings). Switching models does not necessarily bypass rate limits, which
  may be shared at organization level; HTTP 429 responses surface
  `retry-after` and the UI tells the user when to retry.
- **Premium legal-tech UI** — deep navy / white / subtle blue, responsive with
  a mobile drawer, accessible controls and focus states.

## API

| Endpoint | Description |
|---|---|
| `GET /health` | Status, configured models, storage mode |
| `POST /api/chat` | Non-streaming chat |
| `POST /api/chat/stream` | Streaming chat (Server-Sent Events: `meta`, `delta`, `done`, `error`) |
| `POST /api/documents/upload` | Multipart PDF/DOCX/TXT upload + analysis |
| `GET /api/conversations` | List this session's conversations |
| `GET /api/conversations/{id}` | Read one conversation |
| `DELETE /api/conversations/{id}` | Delete a conversation |
| `DELETE /api/conversations/{id}/messages` | Clear a conversation's messages/documents |

All `/api` endpoints require an `X-Session-Id` header (the frontend generates
a random one). This isolates anonymous sessions; it is not user authentication.

## Security & privacy

- `GROQ_API_KEY` exists **only** in the backend environment — never in
  frontend code, bundled env vars, browser responses, or the repository.
- CORS restricted to `FRONTEND_URL` (never `*` in production).
- Request validation (Pydantic), file type/size validation, safe in-memory
  document parsing, per-session rate limiting, consistent safe error messages.
- Uploaded documents are untrusted input: embedded instructions are ignored
  (system-prompt enforced) and nothing is executed.
- No logging of API keys, request bodies, or document contents.
- Users are warned not to share unnecessary sensitive personal information;
  no legal confidentiality or privilege is claimed.

## Honest limitations (read this)

- **Groq is an inference provider, not a verified legal database.** This
  deployment has no live legal retrieval; the system prompt instructs the
  model never to invent sections/citations/URLs and to flag anything needing
  verification against primary sources (India Code, Gazette, courts). Do not
  treat answers as legally verified.
- **History is ephemeral.** Conversations and document context live in server
  memory for the anonymous session and are lost on restart/redeploy. Render's
  free filesystem is ephemeral, so SQLite/ChromaDB files would not persist
  either; they are deliberately not used as a false promise of permanence.
- **Render free tier:** the service sleeps after inactivity (cold starts),
  has limited CPU/RAM, monthly instance hours, and bandwidth.
- **Groq free tier:** request/token rate limits apply; expect occasional 429s
  under load. The app surfaces retry timing instead of retrying endlessly.

## Future roadmap (not yet active — never claimed as live)

Modular seams already exist in `backend/services/legal_service.py`:

1. **InLegalBERT** — legal language understanding/classification.
2. **JuriMind** — specialised legal response generation.
3. **RAG** over a verified legal knowledge base (Acts, sections, amendments,
   judgments — each with title, Act, section, source URL, publication and
   commencement dates, amendment info, last-verification date, version).
4. **ChromaDB** semantic retrieval + **BM25** keyword retrieval (hybrid).
5. **Deterministic compliance engine** for statutory checks.

Target workflow: question → intent → issue identification → retrieval of
verified provisions → analysis → Groq generation → evidence-backed response.
Large local models will not be loaded into the free Render backend.

## Local development

Prerequisites: Python 3.11+, Node.js 18+, a Groq API key
(<https://console.groq.com>).

```bash
# 1) Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env        # then set GROQ_API_KEY in .env / your shell
export GROQ_API_KEY="your-key" # backend only — never commit this
uvicorn main:app --reload --port 8000

# 2) Frontend (separate terminal)
cd frontend
npm install
npm run dev                    # http://localhost:5173 (proxies /api to :8000)
```

Production-style single service locally:

```bash
cd frontend && npm ci && npm run build
cd ../backend && uvicorn main:app --host 0.0.0.0 --port 8000
# open http://localhost:8000
```

## Environment variables

| Variable | Where | Purpose |
|---|---|---|
| `GROQ_API_KEY` | Backend / Render only | Groq credentials (secret) |
| `GROQ_MODEL` | Backend | Primary model (default `openai/gpt-oss-120b`) |
| `GROQ_FALLBACK_MODEL` | Backend | Secondary model (default `openai/gpt-oss-20b`) |
| `GROQ_BASE_URL` | Backend | Default `https://api.groq.com/openai/v1` |
| `FRONTEND_URL` | Backend | CORS allowlist origin(s), comma-separated |
| `ENVIRONMENT` | Backend | `development` / `production` |
| `VITE_API_BASE_URL` | Frontend build (optional) | Only for split deployment; never put secrets here |

Optional tuning: `MAX_UPLOAD_BYTES`, `MAX_DOCUMENT_CHARS`,
`MAX_CONTEXT_MESSAGES`, `MAX_CONTEXT_CHARS`, `RATE_LIMIT_PER_MINUTE`,
`GROQ_TIMEOUT_SECONDS`.

## Deploying to Render (free tier)

1. Push this repository to GitHub (`.gitignore` already excludes secrets,
   `node_modules`, and build output).
2. In Render: **New → Blueprint**, select the repo — `render.yaml` defines
   one free web service:
   - Build: `pip install -r backend/requirements.txt && cd frontend && npm ci && npm run build`
   - Start: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/health`
3. Set environment variables in the Render dashboard:
   `GROQ_API_KEY` (secret) and `FRONTEND_URL` (your service URL, e.g.
   `https://kyroai.onrender.com`). Models/environment are preset by the
   blueprint.
4. Deploy, then verify `https://<your-service>.onrender.com/health` returns
   `"groq_configured": true`, open the site, and ask a question.
5. Expect a cold start after inactivity on the free plan.

## Testing

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest tests/ -q
```

The suite covers health, validation, session isolation, conversation
clear/delete, streaming, document extraction (TXT/DOCX/PDF) and rejection of
bad/empty files, and Groq error handling (including 429 + retry-after).
A Groq **test double is used only inside the tests** so they run without a
real key; the application code always calls the real Groq API. Legal-accuracy
evaluation (statutory questions, current-vs-repealed law, unfamiliar facts,
misleading documents, hallucination rate) should additionally be run against
the live model with a real key — 100% accuracy is never claimed.

Frontend build check: `cd frontend && npm ci && npm run build`.

---

*Understand the person. Analyse the problem. Verify the law. Explain the solution.*

**KYROAI — Beyond Conversations. Towards Legal Intelligence.**
