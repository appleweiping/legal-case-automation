from __future__ import annotations

import logging
import os
from dataclasses import dataclass

try:
    from dotenv import find_dotenv, load_dotenv
except Exception:  # pragma: no cover - optional import guard
    find_dotenv = None
    load_dotenv = None


LOGGER = logging.getLogger(__name__)
DEFAULT_OPENAI_MODEL = "gpt-5.5"
DEFAULT_DEEPSEEK_MODEL = "deepseek-chat"
DEFAULT_LLM_TIMEOUT_SECONDS = 60.0
_DOTENV_LOADED = False


def _llm_timeout() -> float:
    """Request timeout (seconds) for LLM calls, overridable via LLM_TIMEOUT_SECONDS.

    A hung provider connection must not block the whole pipeline indefinitely.
    """
    raw = os.getenv("LLM_TIMEOUT_SECONDS")
    if not raw:
        return DEFAULT_LLM_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_LLM_TIMEOUT_SECONDS
    return value if value > 0 else DEFAULT_LLM_TIMEOUT_SECONDS


@dataclass
class ProviderStatus:
    openai_available: bool
    deepseek_available: bool
    openai_model: str
    deepseek_model: str


@dataclass(frozen=True)
class ProviderFailure:
    provider: str
    model: str
    message: str


@dataclass(frozen=True)
class ProviderResult:
    content: str | None = None
    failure: ProviderFailure | None = None

    @property
    def ok(self) -> bool:
        return self.content is not None and self.failure is None


def _load_env() -> None:
    global _DOTENV_LOADED
    if _DOTENV_LOADED or load_dotenv is None:
        return
    if find_dotenv is not None:
        dotenv_path = find_dotenv(usecwd=True)
        if dotenv_path:
            load_dotenv(dotenv_path=dotenv_path, override=False)
    else:
        load_dotenv(override=False)
    _DOTENV_LOADED = True


def provider_status() -> ProviderStatus:
    _load_env()
    return ProviderStatus(
        openai_available=bool(os.getenv("OPENAI_API_KEY")),
        deepseek_available=bool(os.getenv("DEEPSEEK_API_KEY")),
        openai_model=os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", DEFAULT_DEEPSEEK_MODEL),
    )


def summarize_with_provider(text: str, instruction: str) -> str | None:
    result = summarize_with_provider_result(text, instruction)
    return result.content


def summarize_with_provider_result(text: str, instruction: str) -> ProviderResult:
    status = provider_status()
    if status.deepseek_available:
        return _deepseek_chat(text, instruction, status.deepseek_model)
    if status.openai_available:
        return _openai_response(text, instruction, status.openai_model)
    return ProviderResult()


def _openai_response(text: str, instruction: str, model: str) -> ProviderResult:
    try:
        from openai import OpenAI

        client = OpenAI(timeout=_llm_timeout())
        resp = client.responses.create(
            model=model,
            input=[{"role": "system", "content": instruction}, {"role": "user", "content": text[:20000]}],
        )
        return ProviderResult(content=getattr(resp, "output_text", None))
    except Exception as exc:
        LOGGER.exception("OpenAI request failed for model %s", model)
        return ProviderResult(failure=ProviderFailure(provider="openai", model=model, message=str(exc)))


def _deepseek_chat(text: str, instruction: str, model: str) -> ProviderResult:
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            timeout=_llm_timeout(),
        )
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": instruction}, {"role": "user", "content": text[:20000]}],
            temperature=0.2,
        )
        return ProviderResult(content=resp.choices[0].message.content)
    except Exception as exc:
        LOGGER.exception("DeepSeek request failed for model %s", model)
        return ProviderResult(failure=ProviderFailure(provider="deepseek", model=model, message=str(exc)))
