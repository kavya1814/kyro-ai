"""Lawyer-style drafting scaffolds.

These are structural templates only. The model must fill them solely from facts
provided by the user, use placeholders for missing facts, and stay within the
verified-evidence rules for specific legal provisions.
"""
from __future__ import annotations

import re

COMMON = """
DRAFTING RULES
- Work like a careful junior legal drafter preparing a preliminary draft for advocate review; never claim to be a licensed advocate, sign as one, file, submit, or represent the user.
- Use only facts supplied by the user or document. Never invent names, dates, amounts, addresses, events, evidence, sections, or admissions.
- Put missing essential facts in clear placeholders such as [DATE], [POLICE STATION], or [AMOUNT]. After the draft, list only the placeholders/facts still needed.
- If the core incident/transaction itself is missing, do not fabricate a draft; ask up to five grouped intake questions.
- Keep allegations as allegations. Use a clear chronology, numbered paragraphs, precise relief/prayer, list of documents/annexures, and signature/verification blocks where appropriate.
- Mention specific legal sections only when supported by VERIFIED EVIDENCE; otherwise write [SECTION TO BE VERIFIED] or omit section numbers.
- Draft in the user's requested language; otherwise use clear formal English. Preserve names and quoted words exactly.
- Begin with one short line: 'Preliminary draft for review — check all facts and placeholders before use.'
"""

TEMPLATES = {
    "fir": (r"\b(fir|police complaint|complaint to police|station house officer|sho)\b", """
TEMPLATE: Written complaint requesting registration of FIR
To, The Station House Officer, [POLICE STATION], [DISTRICT, STATE]
Subject: Complaint regarding [OFFENCE/INCIDENT] on [DATE] at [PLACE]
Respected Sir/Madam,
1. Complainant identity and address (only as supplied).
2. Accused/suspect details, or 'unknown person(s)' if not known.
3. Chronological facts: date, time, place, what happened, who was present, loss/injury.
4. Evidence available: documents, messages, CCTV, medical records, transaction IDs, witnesses.
5. Prior complaint/reporting steps and response, if any.
Prayer: register an FIR, investigate, preserve/secure evidence, and take lawful action.
Place/Date; Complainant name, signature, phone/email placeholders.
Enclosures list.
Note: the police record the FIR; this document is the complainant's written information/complaint, not an official FIR copy.
"""),
    "legal_notice": (r"\b(legal notice|notice to|send notice|draft notice)\b", """
TEMPLATE: Legal notice
On behalf of [CLIENT], through [ADVOCATE NAME/ENROLMENT NO. — TO BE FILLED BY ADVOCATE]
To [RECIPIENT AND ADDRESS]
Subject; numbered facts/chronology; obligation or wrong; loss/demand; amount and calculation if supplied; deadline only if user supplied or clearly marked [DEADLINE TO CONFIRM]; consequence in measured language; call to respond/settle; reservation of rights; signature block for advocate/client as appropriate.
Do not threaten action that is unlawful or not instructed.
"""),
    "reply_notice": (r"\b(reply to (the )?notice|respond to (the )?notice|notice reply)\b", """
TEMPLATE: Reply to legal notice
Reference the notice date/sender; preliminary objections only if supported; para-wise response admitting/denying/not admitting each material allegation based only on user facts; correct chronology; documents relied on; settlement/denial/demand as instructed; reservation of rights; signature block.
Never admit liability or facts the user has not confirmed.
"""),
    "consumer": (r"\b(consumer complaint|consumer court|district commission)\b", """
TEMPLATE: Consumer complaint
Before the District Consumer Disputes Redressal Commission, [DISTRICT]
Complainant vs Opposite Party; jurisdiction/cause of action; purchase/service facts; defect/deficiency/unfair practice; communications; loss; limitation facts; prayer for refund/replacement/compensation/costs as instructed; verification; documents/annexures; signature block.
Do not state monetary jurisdiction thresholds unless verified evidence supports them.
"""),
    "bail": (r"\b(bail application|anticipatory bail|regular bail)\b", """
TEMPLATE: Bail application outline/draft
Court, case/FIR details placeholders; applicant and offences as supplied; custody/arrest status; brief facts; grounds based only on supplied facts (cooperation, roots, health, parity, delay, evidence stage) without inventing them; undertaking to cooperate and abide by conditions; prayer; affidavit/verification and advocate signature placeholders.
Flag that bail drafting and filing require an advocate and current case record.
"""),
    "affidavit": (r"\b(affidavit|sworn statement|declaration)\b", """
TEMPLATE: Affidavit
Deponent identity placeholders; numbered statements separating personal knowledge from information/belief; documents referred to; verification clause; place/date; deponent signature; identification and oath/affirmation block placeholders.
Warn not to swear to facts that are not true or not personally known where stated as such.
"""),
    "agreement": (r"\b(agreement|contract draft|nda|non-disclosure|mou|memorandum of understanding)\b", """
TEMPLATE: Agreement
Parties; recitals/background; definitions; scope/obligations; payment; term/termination; confidentiality/IP if instructed; liability; dispute resolution/governing law placeholders; notices; entire agreement/amendment; signature blocks and witness placeholders.
Flag tax, stamp duty, registration, sector regulation, and enforceability as items requiring verification when relevant.
"""),
    "rti": (r"\b(rti|right to information)\b", """
TEMPLATE: RTI application
To the Public Information Officer, [PUBLIC AUTHORITY]; applicant details placeholders; clear numbered information sought; period/records; preferred format; fee/BPL declaration placeholders to verify; signature/contact. Ask only for information, not opinions or grievance redressal.
"""),
    "privacy_terms": (r"\b(privacy policy|terms and conditions|terms of service|terms of use)\b", """
TEMPLATE: Privacy policy / terms draft
Operator identity; services; data collected and purpose; sharing/processors; retention; security; user rights/grievance contact; cookies if applicable; acceptable use; liability; changes; governing law/jurisdiction placeholders. Use only supplied business facts and flag DPDP/IT/consumer-law review.
"""),
    "employment_letter": (r"\b(employment letter|offer letter|resignation|termination letter|experience letter)\b", """
TEMPLATE: Employment letter
Employer/employee placeholders; role, dates, compensation/notice terms only as supplied; reason/effective date where instructed; handover/settlement; signature blocks. Flag contract, standing orders, and state labour-law verification.
"""),
    "complaint_letter": (r"\b(complaint letter|representation|application to|grievance letter)\b", """
TEMPLATE: Complaint/representation letter
Recipient authority; subject; applicant details; chronological facts; prior attempts/reference numbers; specific request/relief; documents enclosed; contact and signature block.
"""),
}


def drafting_context(message: str, mode: str) -> str:
    text = message.lower()
    wants_draft = mode == "drafting" or bool(
        re.search(r"\b(draft|prepare|write|make|create)\b", text)
        and re.search(r"\b(fir|notice|complaint|application|affidavit|agreement|contract|nda|mou|reply|letter|rti|privacy policy|terms|employment letter)\b", text)
    )
    if not wants_draft:
        return ""
    selected = [template for pattern, template in TEMPLATES.values() if re.search(pattern, text)]
    if not selected:
        selected = [TEMPLATES["complaint_letter"][1]]
    return COMMON + "\n" + "\n".join(selected[:2])
