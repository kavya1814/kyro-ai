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
