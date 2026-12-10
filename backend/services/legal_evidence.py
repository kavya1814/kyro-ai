"""Verified legal evidence pack and lightweight lexical retrieval.

The propositions below are deliberately narrow paraphrases of provisions in
official India Code / MeitY source material. They are not a complete legal
database. When retrieval finds no sufficiently relevant evidence, callers must
tell the model to avoid presenting specific sections, penalties, deadlines, or
citations as verified facts.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    id: str
    act: str
    section: str
    title: str
    proposition: str
    source_url: str
    keywords: tuple[str, ...]
    status: str = "Official source checked 2026-12-10"


IT = "https://www.indiacode.nic.in/bitstream/123456789/13116/1/it_act_2000_updated.pdf"
DPDP = "https://www.indiacode.nic.in/handle/123456789/22037"
DPDP_RULES = "https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa"
CONSUMER = "https://www.indiacode.nic.in/bitstream/123456789/15256/1/eng201935.pdf"
BNS = "https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf"
BNSS = "https://indiacode.nic.in/bitstream/123456789/20099/1/A202346.pdf"
BSA = "https://www.indiacode.nic.in/handle/123456789/20063"

EVIDENCE: tuple[Evidence, ...] = (
    Evidence("IT-43", "Information Technology Act, 2000", "43", "Unauthorised computer acts and compensation",
             "Section 43 covers specified acts done without permission of the owner or person in charge of a computer, computer system, or network, including unauthorised access, downloading/copying/extracting data, introducing a contaminant or virus, and damaging or disrupting systems or data; it provides liability to pay damages by way of compensation to the affected person.",
             IT, ("unauthorised access", "hacking", "computer damage", "data theft", "virus", "section 43")),
    Evidence("IT-66", "Information Technology Act, 2000", "66", "Computer-related offences",
             "Section 66 applies when a person dishonestly or fraudulently does an act referred to in section 43. The punishment stated in the provision is imprisonment up to three years, a fine up to five lakh rupees, or both.",
             IT, ("computer related offence", "hacking punishment", "dishonestly", "fraudulently", "section 66")),
    Evidence("IT-66C", "Information Technology Act, 2000", "66C", "Identity theft",
             "Section 66C covers fraudulent or dishonest use of another person's electronic signature, password, or other unique identification feature; the provision states imprisonment up to three years and a fine up to one lakh rupees.",
             IT, ("identity theft", "password misuse", "otp misuse", "unique identification", "section 66c")),
    Evidence("IT-66D", "Information Technology Act, 2000", "66D", "Cheating by personation using a computer resource",
             "Section 66D covers cheating by personation by means of a communication device or computer resource; the provision states imprisonment up to three years and a fine up to one lakh rupees.",
             IT, ("online impersonation", "fake profile cheating", "personation", "computer resource", "section 66d")),
    Evidence("IT-79", "Information Technology Act, 2000", "79", "Intermediary liability exemption",
             "Section 79 provides a conditional exemption from liability for intermediaries for third-party information, data, or communication links made available or hosted by them, subject to the conditions and due-diligence requirements in the Act and applicable rules.",
             IT, ("intermediary liability", "platform liability", "safe harbour", "social media platform", "section 79")),
    Evidence("DPDP-STATUS", "Digital Personal Data Protection Act, 2023", "1", "Commencement and rules status",
             "The DPDP Act was enacted in 2023 and its commencement is notification-based and phased. MeitY published the Digital Personal Data Protection Rules, 2025 and an enforcement timeline, so the current commencement position for a specific obligation must be checked against the latest MeitY notification/timeline rather than assumed from enactment alone.",
             DPDP_RULES, ("dpdp commencement", "dpdp rules 2025", "data protection act in force", "enforcement timeline")),
    Evidence("DPDP-4-6", "Digital Personal Data Protection Act, 2023", "4-6", "Grounds, notice, and consent",
             "Sections 4 to 6 provide that personal data may be processed only for a lawful purpose for which the Data Principal has given consent or for certain legitimate uses. Notice and consent requirements include informing the Data Principal and obtaining consent that is free, specific, informed, unconditional, and unambiguous, subject to the Act's detailed requirements.",
             DPDP, ("consent", "notice", "lawful purpose", "personal data processing", "data principal")),
    Evidence("DPDP-8", "Digital Personal Data Protection Act, 2023", "8", "Data Fiduciary obligations",
             "Section 8 places general obligations on a Data Fiduciary, including responsibility for compliance, engaging Data Processors under valid contract, reasonable security safeguards to prevent personal data breaches, breach notification duties, and erasure duties when consent is withdrawn or the specified purpose is no longer served, subject to legal retention requirements.",
             DPDP, ("data fiduciary obligations", "security safeguards", "data breach notification", "erasure", "data processor")),
    Evidence("DPDP-9", "Digital Personal Data Protection Act, 2023", "9", "Children's personal data",
             "Section 9 requires verifiable consent of a parent or lawful guardian before processing a child's personal data, subject to prescribed exceptions, and restricts processing likely to cause detrimental effect on a child's well-being and targeted advertising directed at children.",
             DPDP, ("child personal data", "parental consent", "targeted advertising children", "section 9 dpdp")),
    Evidence("DPDP-11-14", "Digital Personal Data Protection Act, 2023", "11-14", "Data Principal rights",
             "Sections 11 to 14 cover Data Principal rights to access information about personal data, correction and erasure, grievance redressal, and nomination, each subject to the Act's conditions and procedures.",
             DPDP, ("access personal data", "correction erasure", "grievance redressal", "nomination", "data principal rights")),
    Evidence("CPA-2", "Consumer Protection Act, 2019", "2(7)", "Who is a consumer",
             "Section 2(7) generally covers a person who buys goods or hires/avails services for consideration, including approved users/beneficiaries, but excludes obtaining goods for resale or a commercial purpose and availing services for a commercial purpose, subject to the livelihood/self-employment explanation.",
             CONSUMER, ("who is consumer", "commercial purpose", "resale", "consumer definition")),
    Evidence("CPA-17-21", "Consumer Protection Act, 2019", "17-21", "Central Consumer Protection Authority and misleading advertisements",
             "The Central Consumer Protection Authority framework includes complaint handling, investigation, recall directions, and directions and penalties concerning false or misleading advertisements under the Act's provisions.",
             CONSUMER, ("ccpa", "central consumer protection authority", "misleading advertisement", "false advertisement", "recall goods")),
    Evidence("CPA-35", "Consumer Protection Act, 2019", "35", "Manner of making a consumer complaint",
             "Section 35 sets out who may file a complaint with the District Commission and the manner in which a complaint may be made, including complaints by a consumer, recognised voluntary consumer association, government, Central Authority, consumers with the same interest, legal heir/representative, or parent/legal guardian for a minor.",
             CONSUMER, ("consumer complaint", "district commission complaint", "how to file consumer case", "section 35")),
    Evidence("CPA-38-39", "Consumer Protection Act, 2019", "38-39", "Consumer complaint procedure and relief",
             "Sections 38 and 39 address the District Commission's procedure after admission of a complaint and the findings/relief it may grant, which can include removing defects, replacing goods, refunding price or charges, compensation for loss or injury due to negligence, and discontinuing unfair or restrictive trade practices, depending on the case.",
             CONSUMER, ("consumer relief", "refund compensation", "replacement goods", "district commission findings")),
    Evidence("CPA-69", "Consumer Protection Act, 2019", "69", "Limitation period",
             "Section 69 states that a District, State, or National Commission shall not admit a complaint unless filed within two years from the date the cause of action arose, but a complaint may be admitted after that period if the complainant satisfies the Commission there was sufficient cause and the Commission records reasons.",
             CONSUMER, ("consumer limitation", "two years", "delay consumer complaint", "cause of action", "section 69")),
    Evidence("CPA-83", "Consumer Protection Act, 2019", "83", "Product liability action",
             "Section 83 permits a product liability action by a complainant against a product manufacturer, product service provider, or product seller for harm caused by a defective product, subject to the product-liability chapter.",
             CONSUMER, ("product liability", "defective product harm", "manufacturer liability", "product seller")),
    Evidence("BNS-STATUS", "Bharatiya Nyaya Sanhita, 2023", "1 and 358", "Commencement and repeal/savings",
             "The BNS generally commenced on 1 July 2024, except subsection (2) of section 106 as noted in the official text, and replaced the Indian Penal Code subject to repeal and savings/transitional rules. The date of the alleged conduct matters.",
             BNS, ("bns commencement", "ipc replaced", "1 july 2024", "repeal savings", "old ipc case")),
    Evidence("BNS-303", "Bharatiya Nyaya Sanhita, 2023", "303", "Theft",
             "Section 303 defines and punishes theft: dishonestly taking movable property out of another person's possession without consent, with the provision specifying punishment and enhanced treatment in specified repeat or value circumstances.",
             BNS, ("theft", "stolen property", "movable property", "section 303")),
    Evidence("BNS-316", "Bharatiya Nyaya Sanhita, 2023", "316", "Criminal breach of trust",
             "Section 316 covers criminal breach of trust, where a person entrusted with property or dominion over property dishonestly misappropriates, converts, uses, or disposes of it in violation of law or a legal contract, or wilfully allows another to do so.",
             BNS, ("criminal breach of trust", "entrusted property", "misappropriation", "section 316")),
    Evidence("BNS-318", "Bharatiya Nyaya Sanhita, 2023", "318", "Cheating",
             "Section 318 defines cheating as deceiving a person and fraudulently or dishonestly inducing delivery/retention of property, or intentionally inducing an act or omission the person would not otherwise do or omit, where the act or omission causes or is likely to cause damage or harm in body, mind, reputation, or property.",
             BNS, ("cheating", "deception property", "fraud inducement", "section 318")),
    Evidence("BNS-351", "Bharatiya Nyaya Sanhita, 2023", "351", "Criminal intimidation",
             "Section 351 covers criminal intimidation: threatening injury to a person, reputation, or property, or to someone in whom that person is interested, with intent to cause alarm or to compel an act/omission as a means of avoiding the threat.",
             BNS, ("criminal intimidation", "threatening", "threat injury reputation property", "section 351")),
    Evidence("BNS-85-86", "Bharatiya Nyaya Sanhita, 2023", "85-86", "Cruelty by husband or relatives",
             "Sections 85 and 86 address cruelty to a woman by her husband or a relative of her husband and define cruelty, including wilful conduct likely to drive her to suicide or cause grave injury/danger, and harassment connected with unlawful demands for property or valuable security.",
             BNS, ("cruelty husband", "498a equivalent", "dowry harassment", "section 85 bns")),
    Evidence("BNSS-STATUS", "Bharatiya Nagarik Suraksha Sanhita, 2023", "1", "Commencement and replacement of CrPC",
             "The BNSS generally commenced on 1 July 2024 and replaced the Code of Criminal Procedure subject to repeal, savings, and transitional rules; the date and stage of proceedings matter.",
             BNSS, ("bnss commencement", "crpc replaced", "1 july 2024", "old crpc case")),
    Evidence("BNSS-35", "Bharatiya Nagarik Suraksha Sanhita, 2023", "35", "When police may arrest without warrant",
             "Section 35 sets conditions for arrest without warrant. For specified cognizable offences punishable up to seven years, arrest requires reason to believe and satisfaction that arrest is necessary for listed purposes, with reasons recorded; different conditions apply to more serious offences and other listed situations.",
             BNSS, ("arrest without warrant", "police arrest conditions", "seven years arrest", "section 35 bnss")),
    Evidence("BNSS-173", "Bharatiya Nagarik Suraksha Sanhita, 2023", "173", "Information in cognizable cases / FIR",
             "Section 173 provides that information about a cognizable offence, irrespective of the area where it was committed, may be given orally or by electronic communication to an officer in charge of a police station, subject to signing/recording requirements; a copy must be given free of cost to the informant or victim.",
             BNSS, ("fir", "zero fir", "police complaint cognizable", "electronic communication fir", "section 173")),
    Evidence("BNSS-187", "Bharatiya Nagarik Suraksha Sanhita, 2023", "187", "Custody and remand procedure",
             "Section 187 governs the procedure when investigation cannot be completed within twenty-four hours and the accused is forwarded to a Magistrate, including judicial authorisation of detention subject to the provision's limits and safeguards.",
             BNSS, ("remand", "police custody", "judicial custody", "24 hours magistrate", "section 187")),
    Evidence("BNSS-478-480", "Bharatiya Nagarik Suraksha Sanhita, 2023", "478-480", "Bail framework",
             "Sections 478 to 480 form part of the BNSS bail framework, distinguishing release in bailable offences from when bail may be taken in non-bailable offences, subject to statutory conditions and court discretion where applicable.",
             BNSS, ("bail", "bailable offence", "non bailable bail", "section 480")),
    Evidence("BSA-STATUS", "Bharatiya Sakshya Adhiniyam, 2023", "1", "Commencement and replacement of Evidence Act",
             "The BSA commenced on 1 July 2024 and replaced the Indian Evidence Act subject to repeal and savings/transitional rules; the timing and stage of proceedings matter.",
             BSA, ("bsa commencement", "evidence act replaced", "1 july 2024", "old evidence act")),
    Evidence("BSA-61-63", "Bharatiya Sakshya Adhiniyam, 2023", "61-63", "Electronic or digital records",
             "Sections 61 to 63 provide that electronic or digital records are not denied admissibility merely because they are electronic/digital and, subject to section 63 conditions and certificate requirements for computer output, can have the same legal effect, validity, and enforceability as other documents.",
             BSA, ("electronic evidence", "digital record admissibility", "section 63 certificate", "whatsapp evidence", "screenshot evidence")),
    Evidence("BSA-104", "Bharatiya Sakshya Adhiniyam, 2023", "104", "Burden of proof",
             "Section 104 states the general rule that whoever desires a court to give judgment as to a legal right or liability dependent on facts they assert must prove those facts exist.",
             BSA, ("burden of proof", "who must prove", "section 104 bsa")),
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "the",
    "to", "under", "what", "when", "which", "who", "with",
}

ALIASES = {
    "it act": "information technology act",
    "dpdp": "digital personal data protection",
    "consumer act": "consumer protection act",
    "bns": "bharatiya nyaya sanhita",
    "bnss": "bharatiya nagarik suraksha sanhita",
    "bsa": "bharatiya sakshya adhiniyam",
    "fir": "information cognizable police station",
}


def _normalise(text: str) -> str:
    text = text.lower()
    for alias, expansion in ALIASES.items():
        text = re.sub(rf"\b{re.escape(alias)}\b", f"{alias} {expansion}", text)
    for word, expansion in SYNONYMS.items():
        text = re.sub(rf"\b{re.escape(word)}\b", f"{word} {expansion}", text)
    return text


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", _normalise(text)) if t not in STOPWORDS and len(t) > 1]


def retrieve(query: str, limit: int = 4) -> list[Evidence]:
    """Return only evidence with a meaningful lexical or exact-section match."""
    normalised = _normalise(query)
    query_tokens = Counter(_tokens(query))
    if not query_tokens:
        return []

    section_match = re.search(r"\bsection\s+(\d+[a-z]?)\b", normalised)
    requested_section = section_match.group(1) if section_match else None

    scored: list[tuple[float, Evidence]] = []
    for item in EVIDENCE:
        haystack = f"{item.act} section {item.section} {item.title} {item.proposition} {' '.join(item.keywords)}"
        doc_tokens = Counter(_tokens(haystack))
        score = 0.0
        doc_len = max(sum(doc_tokens.values()), 1)
        avg_len = 55.0
        for token, q_count in query_tokens.items():
            tf = doc_tokens.get(token, 0)
            if tf:
                df = sum(1 for other in EVIDENCE if token in _tokens(f"{other.act} {other.title} {other.proposition} {' '.join(other.keywords)}"))
                idf = math.log(1 + (len(EVIDENCE) - df + 0.5) / (df + 0.5))
                bm25 = idf * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * doc_len / avg_len))
                score += min(q_count, 2) * bm25
        for keyword in item.keywords:
            if keyword.lower() in normalised:
                score += 5.0
        if item.act.lower() in normalised:
            score += 4.0
        if requested_section:
            sections = {part.strip().lower() for part in re.split(r"[-,]", item.section)}
            if requested_section in sections:
                score += 8.0
            elif item.act.lower() in normalised:
                score -= 3.0
        if score >= 3.5:
            scored.append((score, item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def evidence_context(query: str, hits: list[Evidence] | None = None) -> str:
    hits = retrieve(query) if hits is None else hits
    if not hits:
        return (
            "VERIFIED EVIDENCE: none retrieved for this question from KYROAI's official-source evidence pack. "
            "Do not present a specific section, penalty, deadline, monetary threshold, citation, or commencement status as verified fact. "
            "You may give careful general guidance, identify what must be verified, and ask one focused question if needed."
        )

    lines = [
        "VERIFIED EVIDENCE FROM OFFICIAL SOURCES. Use only these propositions for specific legal claims. "
        "Do not add a section, penalty, deadline, threshold, citation, or commencement claim that is not supported below. "
        "Cite the supporting evidence ID like [S1] after the relevant legal claim. If the evidence does not answer part of the question, say that part needs verification."
    ]
    for index, item in enumerate(hits, start=1):
        lines.append(
            f"[S{index}] {item.act}, section {item.section} — {item.title}: {item.proposition} "
            f"Official source: {item.source_url}. {item.status}."
        )
    return "\n".join(lines)


SYNONYMS = {
    "hack": "unauthorised access computer offence",
    "hacked": "unauthorised access computer offence",
    "scam": "cheating deception fraud",
    "fraud": "cheating deception dishonestly",
    "refund": "consumer complaint relief compensation",
    "seller": "consumer opposite party product",
    "privacy": "personal data consent data principal",
    "arrested": "arrest bail custody magistrate",
    "threat": "criminal intimidation threatening",
    "stolen": "theft stolen property",
    "screenshot": "electronic digital record evidence",
}


def guard_answer(answer: str, hits: list[Evidence], allowed_urls: set[str] | None = None) -> str:
    """Remove invalid citations/URLs and flag unsupported specific claims."""
    valid = {f"S{i}" for i in range(1, len(hits) + 1)}
    cleaned = re.sub(
        r"\[([SW]\d+)\]",
        lambda m: m.group(0) if m.group(1) in valid or m.group(1).startswith("W") else "",
        answer,
    ).strip()
    allowed = {item.source_url for item in hits} | (allowed_urls or set())
    removed_url = False
    def clean_url(match):
        nonlocal removed_url
        url = match.group(0).rstrip(").,]")
        if url in allowed:
            return match.group(0)
        removed_url = True
        return "[official source link removed because it was not retrieved]"
    cleaned = re.sub(r"https?://[^\s<>]+", clean_url, cleaned)
    supported_sections = set()
    for item in hits:
        supported_sections.update(part.strip().lower() for part in re.split(r"[-,]", item.section))
        range_match = re.fullmatch(r"(\d+)-(\d+)", item.section.strip())
        if range_match:
            start, end = map(int, range_match.groups())
            supported_sections.update(str(n) for n in range(start, end + 1))
    mentioned = {m.group(1).lower() for m in re.finditer(r"\bsection\s+(\d+[a-z]?)\b", cleaned, flags=re.I)}
    unsupported = sorted(mentioned - supported_sections)
    notes = []
    if unsupported:
        notes.append("section " + ", ".join(unsupported) + " was not in retrieved official evidence")
    if not hits and re.search(r"\b(imprisonment|fine of|penalty of|within \d+ (?:days|months|years)|limitation period)\b", cleaned, re.I):
        notes.append("a penalty/deadline claim was not supported by retrieved official evidence")
    if removed_url:
        notes.append("an unretrieved URL was removed")
    if notes:
        cleaned += "\n\nVerification note: " + "; ".join(notes) + ". Verify from the official source before relying on it."
    return cleaned
