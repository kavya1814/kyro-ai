import json
from pathlib import Path

from services.legal_evidence import EVIDENCE, evidence_context, retrieve


def test_accuracy_benchmark_retrieval():
    cases = json.loads((Path(__file__).parent / "accuracy_cases.json").read_text())
    for case in cases:
        found = [item.id for item in retrieve(case["question"])]
        for expected in case["expected"]:
            assert expected in found, (case["question"], found)
        if not case["expected"]:
            assert found == [], (case["question"], found)


def test_evidence_sources_are_official():
    for item in EVIDENCE:
        assert item.source_url.startswith("https://")
        assert ".nic.in/" in item.source_url or ".gov.in/" in item.source_url


def test_no_evidence_context_forces_abstention():
    context = evidence_context("What is the exact stamp duty for a gift deed in Maharashtra?")
    assert "none retrieved" in context
    assert "Do not present a specific section" in context


def test_guard_removes_invalid_citation_and_flags_section():
    from services.legal_evidence import guard_answer, retrieve

    hits = retrieve("Explain Section 66 of the IT Act")
    guarded = guard_answer("Section 66 applies [S1]. Section 999 also applies [S9].", hits)
    assert "[S9]" not in guarded
    assert "Verification note: section 999" in guarded


def test_synonym_retrieval_for_hacked_account():
    found = [item.id for item in retrieve("My account was hacked and data was copied")]
    assert "IT-66" in found or "IT-43" in found


def test_guard_removes_unretrieved_url_and_flags_deadline_without_evidence():
    from services.legal_evidence import guard_answer

    guarded = guard_answer(
        "File within 30 days. See https://example.com/fake-law",
        [],
    )
    assert "https://example.com/fake-law" not in guarded
    assert "penalty/deadline claim" in guarded
