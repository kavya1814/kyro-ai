// Browser-local cross-chat memory. It survives new chats and page reloads on
// this device/browser, but is not synced to an account or other devices.
const KEY = "kyroai_cross_chat_memory_v1";
const DEFAULT = { enabled: true, profile: "", facts: [] };

export function loadMemory() {
  try {
    return { ...DEFAULT, ...(JSON.parse(localStorage.getItem(KEY)) || {}) };
  } catch {
    return { ...DEFAULT };
  }
}

export function saveMemory(memory) {
  localStorage.setItem(KEY, JSON.stringify(memory));
}

export function clearMemory() {
  localStorage.removeItem(KEY);
  return { ...DEFAULT };
}

export function rememberFromMessage(text) {
  const memory = loadMemory();
  if (!memory.enabled) return memory;
  const clean = text.trim().replace(/\s+/g, " ");
  const patterns = [
    /^(?:please\s+)?remember(?:\s+that)?\s+(.+)$/i,
    /^(?:my name is|i am|i'm|call me)\s+(.+)$/i,
    /^(?:i live in|i am from|i'm from|my state is|my city is)\s+(.+)$/i,
    /^(?:i prefer|please answer|answer in|respond in)\s+(.+)$/i,
  ];
  let fact = "";
  for (const pattern of patterns) {
    const match = clean.match(pattern);
    if (match) {
      fact = clean.slice(0, 240);
      break;
    }
  }
  if (!fact) return memory;
  const facts = [...memory.facts.filter((item) => item.toLowerCase() !== fact.toLowerCase()), fact].slice(-30);
  const next = { ...memory, facts };
  saveMemory(next);
  return next;
}

export function memoryContext() {
  const memory = loadMemory();
  if (!memory.enabled) return null;
  const parts = [];
  if (memory.profile.trim()) parts.push(`Profile/preferences: ${memory.profile.trim()}`);
  if (memory.facts.length) parts.push(`Remembered facts:\n- ${memory.facts.join("\n- ")}`);
  return parts.join("\n").slice(0, 3000) || null;
}
