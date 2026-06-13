import logging
import sys
from types import SimpleNamespace

import legal_case.llm as llm


class _BrokenResponses:
    def create(self, **_kwargs):
        raise RuntimeError("bad credentials")


class _BrokenOpenAI:
    def __init__(self, *_args, **_kwargs):
        self.responses = _BrokenResponses()


def test_provider_failure_is_typed_and_logged(monkeypatch, caplog):
    monkeypatch.setattr(llm, "_DOTENV_LOADED", True)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=_BrokenOpenAI))
    caplog.set_level(logging.ERROR, logger="legal_case.llm")

    result = llm.summarize_with_provider_result("source text", "summarize")

    assert result.content is None
    assert result.failure is not None
    assert result.failure.provider == "openai"
    assert result.failure.model == llm.DEFAULT_OPENAI_MODEL
    assert "bad credentials" in result.failure.message
    assert "OpenAI request failed" in caplog.text
    assert llm.summarize_with_provider("source text", "summarize") is None


def test_llm_timeout_parsing(monkeypatch):
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    assert llm._llm_timeout() == llm.DEFAULT_LLM_TIMEOUT_SECONDS
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "12.5")
    assert llm._llm_timeout() == 12.5
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "not-a-number")
    assert llm._llm_timeout() == llm.DEFAULT_LLM_TIMEOUT_SECONDS
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0")
    assert llm._llm_timeout() == llm.DEFAULT_LLM_TIMEOUT_SECONDS


class _RecordingResponses:
    def create(self, **_kwargs):
        return SimpleNamespace(output_text="ok summary")


class _RecordingOpenAI:
    last_kwargs: dict | None = None

    def __init__(self, *_args, **kwargs):
        type(self).last_kwargs = kwargs
        self.responses = _RecordingResponses()


def test_openai_client_is_constructed_with_timeout(monkeypatch):
    monkeypatch.setattr(llm, "_DOTENV_LOADED", True)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "33")
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=_RecordingOpenAI))

    result = llm.summarize_with_provider_result("source text", "summarize")

    assert result.content == "ok summary"
    assert _RecordingOpenAI.last_kwargs is not None
    assert _RecordingOpenAI.last_kwargs.get("timeout") == 33.0


def test_provider_status_loads_local_dotenv(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_DOTENV_LOADED", False)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=local-key\nOPENAI_MODEL=test-model\n", encoding="utf-8")

    status = llm.provider_status()

    assert status.openai_available is True
    assert status.openai_model == "test-model"
    assert status.deepseek_available is False
