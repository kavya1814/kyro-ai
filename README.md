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
| Deployment | Vercel Hobby (free) via Vercel Services; Render config retained as an alternative |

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
├── vercel.json               # Vercel Services: Vite frontend + FastAPI backend
├── render.yaml               # alternative one-service Render configuration
├── .env.example
└── README.md
```

**Deployment shape:** one Vercel project using Vercel Services. The Vite
React frontend and FastAPI backend deploy together from this repository;
`/api/*` and `/health` route to FastAPI, and all other paths route to the
frontend. The original single-service Render configuration is retained in
`render.yaml` as an alternative, but the current free deployment target is
Vercel Hobby because Render required card verification for the account.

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
  memory for the anonymous session and may be lost when a serverless instance
  is replaced or the app is redeployed. SQLite/ChromaDB files would not be a
  reliable persistence layer on Vercel either; they are deliberately not used
  as a false promise of permanence.
- **Vercel Hobby:** usage limits apply, functions are serverless rather than
  an always-on server, and conversation/rate-limit state is instance-local.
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
Large local models will not be loaded into the free backend.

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
| `GROQ_API_KEY` | Backend / Vercel only | Groq credentials (secret) |
| `GROQ_MODEL` | Backend | Primary model (default `openai/gpt-oss-120b`) |
| `GROQ_FALLBACK_MODEL` | Backend | Secondary model (default `openai/gpt-oss-20b`) |
| `GROQ_BASE_URL` | Backend | Default `https://api.groq.com/openai/v1` |
| `FRONTEND_URL` | Backend | CORS allowlist origin(s), comma-separated |
| `ENVIRONMENT` | Backend | `development` / `production` |
| `VITE_API_BASE_URL` | Frontend build (optional) | Only for split deployment; never put secrets here |

Optional tuning: `MAX_UPLOAD_BYTES`, `MAX_DOCUMENT_CHARS`,
`MAX_CONTEXT_MESSAGES`, `MAX_CONTEXT_CHARS`, `RATE_LIMIT_PER_MINUTE`,
`GROQ_TIMEOUT_SECONDS`.

## Deploying to Vercel (Hobby / free)

1. Push this repository to GitHub (`.gitignore` already excludes secrets,
   `node_modules`, `.vercel`, and build output).
2. In Vercel, choose **Add New → Project** and import the GitHub repository.
   Keep the root directory as the repository root so Vercel reads
   `vercel.json`.
3. Confirm the project is on the **Hobby** plan. Do not add paid add-ons.
4. Add these environment variables for Production (and Preview if desired):
   - `GROQ_API_KEY` — secret, backend only
   - `GROQ_MODEL=openai/gpt-oss-120b`
   - `GROQ_FALLBACK_MODEL=openai/gpt-oss-20b`
   - `GROQ_BASE_URL=https://api.groq.com/openai/v1`
   - `ENVIRONMENT=production`
   - `FRONTEND_URL=https://<your-project>.vercel.app` after the production
     URL is known
5. Deploy, then verify `https://<your-project>.vercel.app/health` returns
   `"groq_configured": true`, open the site, and ask a question.

`render.yaml` remains in the repository as an alternative deployment
configuration, but it is not used by Vercel.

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


## Verified accuracy layer

KYROAI includes a narrow official-source evidence pack for priority Indian Acts
(IT Act, DPDP Act, Consumer Protection Act, BNS, BNSS, and BSA) in
`backend/services/legal_evidence.py`. Relevant propositions are retrieved
lexically and supplied to Groq with official India Code/MeitY source URLs and
`[S#]` citation IDs. If no evidence is retrieved, the model is instructed not
to present specific sections, penalties, deadlines, thresholds, citations, or
commencement status as verified fact.

This is not a complete legal database and does not make answers 100% accurate.
Expand the evidence pack only from primary official sources, record the check
date, and add cases to `backend/tests/accuracy_cases.json` before relying on
new coverage.

## Recent search, HF legal models, and cross-chat memory

- Recent/research questions can retrieve official Indian government/court web results and cite them as `[W#]`; verified statutory evidence remains authoritative.
- Optional Hugging Face adapters support InLegalBERT reranking and a JuriMind second opinion in research/statutory modes. They are disabled unless `HF_TOKEN` is set and `ENABLE_HF_MODELS=true`, because HF inference allowances can change and KYROAI must remain zero-cost.
- Cross-chat memory is browser-local, user-controlled in Settings, and persists across chats/reloads on the same device. It is not account-synced across devices.
