from config import Settings
from services.external_context import HuggingFaceLegalModels, _official


def test_official_web_filter():
    assert _official("https://www.meity.gov.in/example")
    assert _official("https://indiacode.nic.in/example")
    assert not _official("https://example.com/legal-news")


def test_hf_models_disabled_without_explicit_enablement(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "test-token")
    monkeypatch.delenv("ENABLE_HF_MODELS", raising=False)
    assert not HuggingFaceLegalModels(Settings()).configured
