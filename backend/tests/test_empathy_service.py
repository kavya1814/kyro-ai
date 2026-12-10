from services.empathy_service import sensitive_context

def test_sensitive_case_is_human_first():
    ctx=sensitive_context('i was sexually harrased by my boyfriend and threated')
    assert 'HUMAN FIRST' in ctx
    assert 'not their fault' in ctx
    assert 'safe right now' in ctx
    assert 'do not frame' in ctx.lower()
    assert 'no headings' in ctx.lower()
    assert '100 is the police helpline' in ctx
    assert '112 is India' in ctx
    assert 'only one question' in ctx.lower()

def test_ordinary_question_has_no_sensitive_context():
    assert sensitive_context('Explain Section 66 of the IT Act') == ''
