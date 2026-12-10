"""Human-first response guidance for sensitive personal legal problems."""
from __future__ import annotations
import re

_SENSITIVE = re.compile(
    r"\b(sexual(?:ly)?\s+(?:harass\w*|assault\w*|abus\w*)|harras\w*|harass\w*|rape\w*|molest\w*|"
    r"domestic violence|beaten|hit me|threaten\w*|threat\w*|stalk\w*|blackmail\w*|"
    r"suicid\w*|self[- ]harm|kill myself|scared|afraid|terrified|panic|unsafe)\b",
    re.IGNORECASE,
)

def sensitive_context(message: str) -> str:
    if not _SENSITIVE.search(message or ""):
        return ""
    return """SENSITIVE PERSONAL CASE — HUMAN FIRST, LAW SECOND
The user may be frightened or unsafe. Do not open with a heading, statute, section, or legal conclusion.
1. Begin with 1-2 warm, specific sentences acknowledging what they shared. For sexual harassment/assault or abuse, clearly say it is not their fault and a relationship does not make non-consensual conduct acceptable.
2. Ask whether they are safe right now and whether a trusted person is nearby. If there is immediate danger, tell them to move to a safe public place/trusted person and call India's emergency number 112.
3. Keep the whole reply around 120-200 words, conversational, with no headings and no long numbered legal checklist. Offer at most three calm next steps.
4. Do not pressure them to file an FIR. Explain they can seek medical help if injured/assaulted, preserve messages/evidence only if safe, and approach police or a qualified advocate when ready.
5. Do not assume facts, a Domestic Violence Act relationship, a protection order, or a particular offence. Ask one gentle question only if needed.
6. For current conduct, do not frame the answer under the IPC or CrPC. BNS/BNSS generally apply from 1 July 2024, subject to the date and transitional rules; mention old codes only for historical conduct. Omit section numbers unless retrieved evidence supports them.
Sound like a caring human conversation, not a legal report."""
