import logging
import sys
from types import SimpleNamespace

import pytest

import legal_case.llm as llm


def test_llm_is_off_even_when_keys_are_exported(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-some-other-project")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-also-unrelated")

    settings = llm.settings_from_env()

    assert settings.enabled is False
    assert llm.summarize("text", "summarize", settings).content is None


def test_provider_and_model_selection(monkeypatch):
    monkeypatch.setenv("LEGALCASE_LLM", "openai")
    assert llm.settings_from_env().model == llm.DEFAULT_MODELS["openai"]

    monkeypatch.setenv("OPENAI_MODEL", "my-model")
    assert llm.settings_from_env().model == "my-model"
    assert llm.settings_from_env(model="flag-model").model == "flag-model"
    assert llm.settings_from_env(provider="deepseek").model == "deepseek-chat"
    assert llm.settings_from_env(provider="off").enabled is False

    with pytest.raises(ValueError):
        llm.settings_from_env(provider="claude-in-a-box")


def test_missing_key_is_reported_not_sent():
    settings = llm.settings_from_env(provider="deepseek")

    assert llm.missing_key(settings) == "DEEPSEEK_API_KEY"
    result = llm.summarize("text", "summarize", settings)
    assert result.content is None
    assert result.failure is not None and "DEEPSEEK_API_KEY" in result.failure.message


def test_llm_timeout_parsing(monkeypatch):
    assert llm.llm_timeout() == llm.DEFAULT_LLM_TIMEOUT_SECONDS
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "12.5")
    assert llm.llm_timeout() == 12.5
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "not-a-number")
    assert llm.llm_timeout() == llm.DEFAULT_LLM_TIMEOUT_SECONDS
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0")
    assert llm.llm_timeout() == llm.DEFAULT_LLM_TIMEOUT_SECONDS


class _BrokenOpenAI:
    def __init__(self, *_args, **_kwargs):
        self.responses = SimpleNamespace(create=self._fail)

    @staticmethod
    def _fail(**_kwargs):
        raise RuntimeError("bad credentials")


def test_provider_failure_is_typed_and_logged(monkeypatch, caplog):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=_BrokenOpenAI))
    caplog.set_level(logging.ERROR, logger="legal_case.llm")

    result = llm.summarize("source text", "summarize", llm.settings_from_env(provider="openai"))

    assert result.content is None
    assert result.failure is not None
    assert result.failure.provider == "openai"
    assert "bad credentials" in result.failure.message
    assert "OpenAI request failed" in caplog.text


class _RecordingOpenAI:
    last_kwargs: dict | None = None
    last_request: dict | None = None

    def __init__(self, *_args, **kwargs):
        type(self).last_kwargs = kwargs
        self.responses = SimpleNamespace(create=self._create)

    @classmethod
    def _create(cls, **kwargs):
        cls.last_request = kwargs
        return SimpleNamespace(output_text="ok summary")


def test_openai_request_uses_configured_model_and_timeout(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "33")
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=_RecordingOpenAI))

    settings = llm.settings_from_env(provider="openai", model="picked-model")
    result = llm.summarize("source text", "summarize", settings)

    assert result.content == "ok summary"
    assert _RecordingOpenAI.last_kwargs == {"timeout": 33.0}
    assert _RecordingOpenAI.last_request["model"] == "picked-model"


def test_load_local_env_reads_only_the_current_directory(monkeypatch, tmp_path):
    parent = tmp_path / "parent"
    child = parent / "child"
    child.mkdir(parents=True)
    (parent / ".env").write_text("LEGALCASE_LLM=openai\nOPENAI_API_KEY=from-parent\n", encoding="utf-8")
    monkeypatch.chdir(child)

    assert llm.load_local_env() is False
    assert llm.settings_from_env().enabled is False

    (child / ".env").write_text("LEGALCASE_LLM=deepseek\nDEEPSEEK_MODEL=local-model\n", encoding="utf-8")
    assert llm.load_local_env() is True
    settings = llm.settings_from_env()
    assert (settings.provider, settings.model) == ("deepseek", "local-model")
