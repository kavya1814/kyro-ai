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
Reply like a caring person in a conversation, not an advice article.
- Use only 2 short paragraphs and about 90-140 words. No headings, bold labels, bullets, or numbered steps.
- First acknowledge specifically and reassure them. For sexual harassment/assault or abuse, say it is not their fault and a relationship does not make it acceptable.
- Ask only ONE question in the whole reply: whether they are safe right now / have a trusted person nearby. Do not repeat that question at the end.
- If immediate danger is possible, clearly distinguish: 100 is the police helpline and 112 is India's integrated emergency number. For women's support, 181 is the women helpline. Do not call 112 simply 'the police number'.
- Mention only the most relevant immediate option, such as contacting a trusted person, police, medical help if injured, or saving evidence if safe. Do not dump medical, evidence, lawyer, FIR, and protection-order steps together.
- Do not pressure them to file an FIR or assume a particular offence/protection order. End by offering to stay with the next step they choose: safety, understanding options, or drafting a complaint.
- For current conduct, do not frame under IPC/CrPC; BNS/BNSS generally apply from 1 July 2024 subject to date/transitional rules. Omit sections unless retrieved evidence supports them.
Example tone only, do not copy mechanically: 'I'm really sorry. This is not your fault... Are you somewhere safe right now?'"""
