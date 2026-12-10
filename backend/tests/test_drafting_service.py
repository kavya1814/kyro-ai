from services.drafting_service import drafting_context


def test_fir_drafting_template():
    context = drafting_context("Draft an FIR complaint for phone theft", "ask")
    assert "Written complaint requesting registration of FIR" in context
    assert "not an official FIR copy" in context
    assert "Never invent" in context


def test_legal_notice_template():
    context = drafting_context("Prepare a legal notice for unpaid money", "drafting")
    assert "TEMPLATE: Legal notice" in context


def test_non_drafting_question_has_no_template():
    assert drafting_context("Explain Section 66 of the IT Act", "ask") == ""
