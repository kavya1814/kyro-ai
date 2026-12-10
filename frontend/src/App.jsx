import React, { useCallback, useEffect, useRef, useState } from "react";
import Markdown from "./components/Markdown.jsx";
import {
  clearConversation,
  deleteConversation,
  fetchConversation,
  fetchConversations,
  streamChat,
  uploadDocument,
} from "./services/api.js";
import { clearMemory, loadMemory, memoryContext, rememberFromMessage, saveMemory } from "./services/memory.js";

const SERVICES = [
  { mode: "ask", label: "Ask a legal question" },
  { mode: "research", label: "Legal research" },
  { mode: "statutory", label: "Explain a law or section" },
  { mode: "document", label: "Review a document" },
  { mode: "notice", label: "Understand a legal notice" },
  { mode: "compliance", label: "Check compliance" },
  { mode: "study", label: "Study notes" },
  { mode: "drafting", label: "Draft a document" },
];

const SUGGESTED_PROMPTS = [
  "I received a legal notice. What should I do?",
  "Explain Section 66 of the IT Act simply.",
  "Draft a police complaint for an FIR.",
  "Draft a legal notice for me.",
];

const LANGUAGES = ["auto","English","Hindi","Hinglish","Telugu","Tamil","Kannada","Malayalam","Marathi","Bengali","Gujarati","Punjabi","Odia","Assamese","Urdu"];
const MAX_FILE_BYTES = 10 * 1024 * 1024;

function formatTime(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? ""
    : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

function Icon({ name, size = 18 }) {
  const paths = {
    menu: <><path d="M4 7h16M4 12h16M4 17h16" /></>,
    pen: <><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" /></>,
    trash: <><path d="M3 6h18M8 6V4h8v2M6 6l1 15h10l1-15M10 11v6M14 11v6" /></>,
    x: <><path d="m6 6 12 12M18 6 6 18" /></>,
    paperclip: <><path d="m21 12.5-8.5 8.5a5.5 5.5 0 0 1-7.8-7.8L13 5a3.7 3.7 0 0 1 5.2 5.2l-8.2 8.2a1.8 1.8 0 0 1-2.6-2.6L15 8.2" /></>,
    check: <><path d="m4 12.5 5 5L20 6.5" /></>,
    scale: <><path d="M12 3v18M7 21h10M12 6H5m7 0h7M5 6l-2.5 6a3.5 3.5 0 0 0 5 0L5 6Zm14 0-2.5 6a3.5 3.5 0 0 0 5 0L19 6Z" /></>,
    plus: <><path d="M12 5v14M5 12h14" /></>,
    arrow: <><path d="M12 19V5m-6 6 6-6 6 6" /></>,
  };
  return (
    <svg className="ui-icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {paths[name]}
    </svg>
  );
}

export default function App() {
  const [conversations, setConversations] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [input, setInput] = useState("");
  const [mode, setMode] = useState("ask");
  const [model, setModel] = useState("primary");
  const [busy, setBusy] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [error, setError] = useState("");
  const [attachment, setAttachment] = useState(null);
  const [uploadStatus, setUploadStatus] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [panel, setPanel] = useState(null); // "settings" | "about" | null
  const [copiedId, setCopiedId] = useState(null);
  const [memory, setMemory] = useState(loadMemory);
  const [plusOpen, setPlusOpen] = useState(false);
  const [prefs, setPrefs] = useState(() => { try { return { language:"auto", detail:"balanced", ...JSON.parse(localStorage.getItem("kyroai_prefs") || "{}") }; } catch { return { language:"auto", detail:"balanced",  }; } });
  const [feedback, setFeedback] = useState({});
  const updatePrefs = (patch) => setPrefs((prev) => { const next={...prev,...patch}; localStorage.setItem("kyroai_prefs", JSON.stringify(next)); return next; });
  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const scrollRef = useRef(null);

  const refreshHistory = useCallback(async () => {
    try {
      setConversations(await fetchConversations());
    } catch {
      /* history is best-effort; chat still works */
    }
  }, []);

  useEffect(() => {
    refreshHistory();
  }, [refreshHistory]);

  useEffect(() => {
    const closePlus = (event) => {
      if (event.key === "Escape") setPlusOpen(false);
    };
    window.addEventListener("keydown", closePlus);
    return () => window.removeEventListener("keydown", closePlus);
  }, []);

  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, streamingText, busy]);

  const newChat = () => {
    setActiveId(null);
    setMessages([]);
    setDocuments([]);
    setInput("");
    setAttachment(null);
    setError("");
    setSidebarOpen(false);
    textareaRef.current?.focus();
  };

  const openConversation = async (id) => {
    try {
      const conv = await fetchConversation(id);
      setActiveId(conv.id);
      setMessages(conv.messages);
      setDocuments(conv.documents || []);
      setError("");
      setSidebarOpen(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const removeConversation = async (id) => {
    try {
      await deleteConversation(id);
      if (id === activeId) newChat();
      await refreshHistory();
    } catch (err) {
      setError(err.message);
    }
  };

  const clearCurrent = async () => {
    if (!activeId) {
      newChat();
      return;
    }
    try {
      const conv = await clearConversation(activeId);
      setMessages(conv.messages);
      setDocuments([]);
      await refreshHistory();
    } catch (err) {
      setError(err.message);
    }
  };

  const chooseService = (serviceMode) => {
    setMode(serviceMode);
    setSidebarOpen(false);
    setPlusOpen(false);
    if (serviceMode === "document") fileInputRef.current?.click();
    else textareaRef.current?.focus();
  };

  const onFileChosen = (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!/\.(pdf|docx|txt)$/i.test(file.name)) {
      setError("Unsupported file type. Please attach a PDF, DOCX, or TXT document.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("Document exceeds the 10 MB limit.");
      return;
    }
    setError("");
    setAttachment(file);
    if (mode === "ask") setMode("document");
  };

  const copyMessage = async (message) => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopiedId(message.id);
      setTimeout(() => setCopiedId(null), 1600);
    } catch {
      setError("Copy failed — your browser blocked clipboard access.");
    }
  };

  const markFeedback = (message, value) => { setFeedback((prev)=>({...prev,[message.id]:value})); try { const old=JSON.parse(localStorage.getItem("kyroai_feedback")||"[]"); localStorage.setItem("kyroai_feedback", JSON.stringify([...old.slice(-49),{id:message.id,value,at:new Date().toISOString()}])); } catch {} };

  const send = async (rawText) => {
    const text = (rawText ?? input).trim();
    if (busy) return;
    if (!text && !attachment) return;
    setError("");
    setBusy(true);
    const userMessage = {
      id: `local-${Date.now()}`,
      role: "user",
      content: attachment ? `[Uploaded ${attachment.name}] ${text || "Please analyse this document."}` : text,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    if (text) setMemory(rememberFromMessage(text));
    setInput("");

    try {
      if (attachment) {
        setUploadStatus(`Uploading and analysing ${attachment.name}…`);
        const result = await uploadDocument({
          file: attachment,
          conversationId: activeId,
          question: text,
          mode: mode === "ask" ? "document" : mode,
          model,
        });
        setActiveId(result.conversation_id);
        setDocuments((prev) => [...prev, result.document]);
        setMessages((prev) => [...prev, result.message]);
        setAttachment(null);
        setUploadStatus("");
      } else {
        setStreamingText("");
        const result = await streamChat(
          { message: text, conversationId: activeId, mode, model, memoryContext: memoryContext(), language: prefs.language, detail: prefs.detail },
          {
            onMeta: (meta) => setActiveId(meta.conversation_id),
            onDelta: (delta) => setStreamingText((prev) => prev + delta),
          }
        );
        setActiveId(result.conversation_id);
        setMessages((prev) => [...prev, result.message]);
        setStreamingText("");
      }
      await refreshHistory();
    } catch (err) {
      // Preserve the user's typed message so nothing is lost on API failure.
      setInput(text);
      setStreamingText("");
      setUploadStatus("");
      const retry = err.retryAfter ? ` You can retry in about ${err.retryAfter} seconds.` : "";
      setError(`${err.message}${retry} Your message has been restored in the input box.`);
    } finally {
      setBusy(false);
    }
  };

  const onComposerKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      send();
    }
  };

  const showWelcome = messages.length === 0 && !busy;

  return (
    <div className="app-shell">
      <button
        className="drawer-toggle"
        aria-label={sidebarOpen ? "Close menu" : "Open menu"}
        aria-expanded={sidebarOpen}
        onClick={() => setSidebarOpen((open) => !open)}
      >
        <Icon name="menu" />
      </button>
      {sidebarOpen && <div className="scrim" onClick={() => setSidebarOpen(false)} aria-hidden="true" />}

      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`} aria-label="KYROAI navigation">
        <div className="brand">
          <img className="brand-logo" src="/logo.svg?v=black-white-2" alt="" aria-hidden="true" />
          <div><div className="brand-name">KYROAI</div><div className="brand-byline">by Kavya Chalichemala</div></div>
        </div>

        <button className="new-chat" onClick={newChat}><Icon name="pen" size={16} /> New chat</button>

        <nav className="sidebar-section" aria-label="Recent conversations">
          <h2>Chats</h2>
          {conversations.length === 0 ? (
            <p className="muted small">No chats yet.</p>
          ) : (
            <ul className="history-list">
              {conversations.map((conv) => (
                <li key={conv.id} className={conv.id === activeId ? "active" : ""}>
                  <button className="history-title" onClick={() => openConversation(conv.id)} title={conv.title}>
                    {conv.title}
                  </button>
                  <button
                    className="icon-button"
                    aria-label={`Delete conversation: ${conv.title}`}
                    onClick={() => removeConversation(conv.id)}
                  >
                    <Icon name="trash" size={15} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </nav>

        <div className="sidebar-footer">
          <button className="footer-link" onClick={() => setPanel("settings")}>Settings</button>
          <button className="footer-link" onClick={() => setPanel("about")}>About KyroAI</button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="topbar-title">
            <strong>KYROAI</strong>
            <span>{SERVICES.find((s) => s.mode === mode)?.label}</span>
          </div>
          {messages.length > 0 && (
            <button className="ghost-button" onClick={clearCurrent} disabled={busy}>
              Clear chat
            </button>
          )}
        </header>

        <div className="chat-scroll" ref={scrollRef}>
          {showWelcome ? (
            <section className="welcome" aria-label="Welcome">
              <img className="welcome-logo" src="/logo.svg?v=black-white-2" alt="KYROAI logo by Kavya Chalichemala" />
              <h1>What legal help do you need?</h1>
              <p className="welcome-subtitle">Ask in your own words. KYROAI will keep it clear and step by step.</p>
              <div className="trust-row" aria-label="KYROAI strengths">
                <span>Official-source RAG</span><span>Emotionally aware</span><span>Drafting help</span>
              </div>
              <div className="prompt-grid">
                {SUGGESTED_PROMPTS.map((prompt) => (
                  <button key={prompt} className="prompt-card" onClick={() => send(prompt)} disabled={busy}>
                    {prompt}
                  </button>
                ))}
              </div>
            </section>
          ) : (
            <div className="messages" aria-live="polite">
              {documents.length > 0 && (
                <div className="document-chips" aria-label="Documents in this conversation">
                  {documents.map((doc) => (
                    <span key={doc.id} className="document-chip">
                      {doc.filename}
                      {doc.truncated ? " (partially reviewed — truncated)" : ""}
                    </span>
                  ))}
                </div>
              )}
              {messages.map((message) => (
                <article key={message.id} className={`message ${message.role}`}>
                  {message.role === "assistant" ? (
                    <>
                      <Markdown text={message.content} />
                      <div className="message-actions">
                        <button className="copy-button" onClick={() => copyMessage(message)}>{copiedId === message.id ? "Copied" : "Copy"}</button>
                        <button className="copy-button" onClick={() => markFeedback(message,"helpful")}>{feedback[message.id]==="helpful"?"Marked helpful":"Helpful"}</button>
                        <button className="copy-button" onClick={() => markFeedback(message,"incorrect")}>{feedback[message.id]==="incorrect"?"Marked incorrect":"Incorrect"}</button>
                      </div>
                    </>
                  ) : (
                    <p className="user-text">{message.content}</p>
                  )}
                </article>
              ))}
              {busy && streamingText && (
                <article className="message assistant" aria-label="KYROAI is responding">
                  <Markdown text={streamingText} />
                </article>
              )}
              {busy && !streamingText && (
                <div className="typing" role="status" aria-label="KYROAI is thinking">
                  <span /><span /><span />
                </div>
              )}
            </div>
          )}
        </div>

        {error && (
          <div className="error-banner" role="alert">
            {error}
            <button className="icon-button" aria-label="Dismiss error" onClick={() => setError("")}><Icon name="x" size={15} /></button>
          </div>
        )}
        {uploadStatus && <div className="upload-status" role="status">{uploadStatus}</div>}

        <div className="composer-wrap">
          {attachment && (
            <div className="attachment-chip">
              {attachment.name} ({Math.max(1, Math.round(attachment.size / 1024))} KB)
              <button className="icon-button" aria-label="Remove attachment" onClick={() => setAttachment(null)}>
                <Icon name="x" size={15} />
              </button>
            </div>
          )}
          {mode !== "ask" && (
            <div className="mode-chip">
              {SERVICES.find((s) => s.mode === mode)?.label}
              <button aria-label="Use general legal question mode" onClick={() => setMode("ask")}><Icon name="x" size={13} /></button>
            </div>
          )}
          <div className="composer">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt"
              className="visually-hidden"
              aria-label="Attach a PDF, DOCX, or TXT document"
              onChange={onFileChosen}
            />
            <div className="plus-wrap">
              <button
                className="attach-button"
                aria-label="Add file or choose a legal tool"
                aria-expanded={plusOpen}
                onClick={() => { setSidebarOpen(false); setPlusOpen((open) => !open); }}
                disabled={busy}
              >
                <Icon name="plus" size={21} />
              </button>
              {plusOpen && (
                <>
                <button className="plus-backdrop" aria-label="Close files and legal tools" onClick={() => { setPlusOpen(false); textareaRef.current?.focus(); }} />
                <div className="plus-menu" role="menu" aria-label="Files and legal tools">
                  <button role="menuitem" onClick={() => { setPlusOpen(false); fileInputRef.current?.click(); }}>
                    <Icon name="paperclip" /><span><strong>Add file</strong><small>PDF, DOCX or TXT · up to 10 MB</small></span>
                  </button>
                  <div className="plus-divider" />
                  <p>Legal tools</p>
                  {SERVICES.map((service) => (
                    <button key={service.mode} role="menuitem" className={mode === service.mode ? "selected" : ""} onClick={() => chooseService(service.mode)}>
                      <Icon name={mode === service.mode ? "check" : "scale"} size={16} /><span>{service.label}</span>
                    </button>
                  ))}
                </div>
                </>
              )}
            </div>
            <label className="visually-hidden" htmlFor="kyroai-input">
              Describe your legal concern or ask a question
            </label>
            <textarea
              id="kyroai-input"
              ref={textareaRef}
              value={input}
              onFocus={() => setPlusOpen(false)}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={onComposerKeyDown}
              placeholder="Message KYROAI"
              rows={1}
              maxLength={8000}
              disabled={busy}
            />
            <button
              className="send-button"
              onClick={() => send()}
              disabled={busy || (!input.trim() && !attachment)}
            >
              {busy ? <span className="send-loading" aria-hidden="true" /> : <Icon name="arrow" size={19} />}
            </button>
          </div>
        </div>
      </main>

      {panel && (
        <div className="modal-backdrop" onClick={() => setPanel(null)}>
          <div
            className={`modal ${panel}-modal`}
            role="dialog"
            aria-modal="true"
            aria-label={panel === "settings" ? "Settings" : "About KyroAI"}
            onClick={(event) => event.stopPropagation()}
          >
            <button className="icon-button modal-close" aria-label="Close" onClick={() => setPanel(null)}>
              <Icon name="x" size={16} />
            </button>
            {panel === "settings" ? (
              <>
                <div className="panel-hero"><img src="/logo.svg?v=black-white-2" alt="" /><div><h2>Settings</h2><p>Make KYROAI feel personal, calm and yours.</p></div></div>
                <label htmlFor="model-select">AI model (via Groq)</label>
                <select id="model-select" value={model} onChange={(event) => setModel(event.target.value)}>
                  <option value="primary">GPT-OSS 120B — primary (openai/gpt-oss-120b)</option>
                  <option value="secondary">GPT-OSS 20B — secondary (openai/gpt-oss-20b)</option>
                </select>
                <p className="muted small">
                  The secondary model is a lighter alternative; rate limits may be shared across
                  models, so switching does not guarantee bypassing a usage limit.
                </p>
                <label htmlFor="language-select">Reply language</label>
                <select id="language-select" value={prefs.language} onChange={(e)=>updatePrefs({language:e.target.value})}>{LANGUAGES.map((l)=><option key={l} value={l}>{l==="auto"?"Auto (match my language)":l}</option>)}</select>
                <label htmlFor="detail-select">Answer style</label>
                <select id="detail-select" value={prefs.detail} onChange={(e)=>updatePrefs({detail:e.target.value})}><option value="simple">Simple</option><option value="balanced">Balanced</option><option value="detailed">Detailed</option></select>
                <label>
                  <input
                    type="checkbox"
                    checked={memory.enabled}
                    onChange={(event) => {
                      const next = { ...memory, enabled: event.target.checked };
                      setMemory(next);
                      saveMemory(next);
                    }}
                  />{" "}
                  Cross-chat memory on this device
                </label>
                <label htmlFor="memory-profile">About you / preferences</label>
                <textarea
                  id="memory-profile"
                  value={memory.profile}
                  maxLength={1000}
                  placeholder="Example: I am a law student in Maharashtra. Prefer simple Hindi-English answers."
                  onChange={(event) => {
                    const next = { ...memory, profile: event.target.value };
                    setMemory(next);
                    saveMemory(next);
                  }}
                />
                <p className="muted small">
                  Memory is stored in this browser and used across KYROAI chats on this device.
                  It is not synced to other devices. Do not save Aadhaar, passwords, OTPs, or bank details.
                </p>
                <button className="footer-link" onClick={() => setMemory(clearMemory())}>
                  Clear cross-chat memory
                </button>
                <p className="muted small">
                  Conversations are stored only in server memory for your anonymous session and are
                  lost on restart. Uploaded documents are processed in memory and never written to
                  disk. The Groq API key exists only on the backend.
                </p>
              </>
            ) : (
              <>
                <div className="panel-hero about-hero"><img src="/logo.svg?v=black-white-2" alt="KYROAI logo" /><div><h2>KYROAI</h2><p>Beyond Conversations. Towards Legal Intelligence.</p></div></div>
                <p>
                  <strong>KYROAI</strong> is an Indian Legal Intelligence platform for citizens,
                  students, researchers, lawyers, startups, and organizations.
                </p>
                <div className="about-grid"><span>Official-source RAG</span><span>Emotional intelligence</span><span>Legal drafting</span><span>Cross-chat memory</span></div>
                <p className="creator-line">Created with care by <strong>Kavya Chalichemala</strong></p>
                <p>
                  Understand the person. Analyse the problem. Verify the law. Explain the solution.
                </p>
                <p className="muted small">
                  Coverage prioritises the IT Act 2000, DPDP Act 2023, Consumer Protection Act 2019,
                  Bharatiya Nyaya Sanhita 2023, Bharatiya Nagarik Suraksha Sanhita 2023, and
                  Bharatiya Sakshya Adhiniyam 2023, with historical codes (IPC, CrPC, Evidence Act)
                  distinguished where relevant. KYROAI is an AI assistant, not a licensed advocate,
                  and does not guarantee legal outcomes.
                </p>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
