"""Test setup.

IMPORTANT: FakeGroq below is a TEST DOUBLE used only in tests, so the suite
can run without a real GROQ_API_KEY. The application itself contains no mock
or hardcoded AI responses — production always calls the real Groq API.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from services.groq_service import GroqRateLimited


class FakeGroq:
    """Records calls and returns a canned string — tests only."""

    configured = True

    def __init__(self, fail_with=None):
        self.calls = []
        self.fail_with = fail_with

    async def complete(self, messages, model):
        self.calls.append({"messages": messages, "model": model})
        if self.fail_with:
            raise self.fail_with
        return "Direct Answer: test response from the test double."

    async def stream(self, messages, model):
        self.calls.append({"messages": messages, "model": model})
        if self.fail_with:
            raise self.fail_with
        for chunk in ["Direct ", "Answer: ", "streamed test response."]:
            yield chunk


@pytest.fixture()
def fake_groq():
    return FakeGroq()


@pytest.fixture()
def client(fake_groq):
    settings = Settings(groq_api_key="test-key-not-real", environment="test")
    app = create_app(settings=settings, groq_service=fake_groq)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def rate_limited_client():
    fake = FakeGroq(fail_with=GroqRateLimited("limit reached", retry_after=42))
    settings = Settings(groq_api_key="test-key-not-real", environment="test")
    app = create_app(settings=settings, groq_service=fake)
    with TestClient(app) as test_client:
        yield test_client


SESSION_A = {"X-Session-Id": "session-aaaa-1111"}
SESSION_B = {"X-Session-Id": "session-bbbb-2222"}
