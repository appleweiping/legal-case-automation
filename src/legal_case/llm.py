"""Optional LLM summaries for evidence items.

Off by default. Case materials often contain ID numbers, phone numbers and bank
details, so nothing is sent to a model unless the user asks for it with
``--llm openai`` / ``--llm deepseek`` (or ``LEGALCASE_LLM``). Having an
``OPENAI_API_KEY`` in the environment is not enough on its own.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

LOGGER = logging.getLogger(__name__)

PROVIDERS = ("off", "openai", "deepseek")
DEFAULT_MODELS = {
    "openai": "gpt-5-mini",
    "deepseek": "deepseek-chat",
}
KEY_ENV = {"openai": "OPENAI_API_KEY", "deepseek": "DEEPSEEK_API_KEY"}
MODEL_ENV = {"openai": "OPENAI_MODEL", "deepseek": "DEEPSEEK_MODEL"}
DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_LLM_TIMEOUT_SECONDS = 60.0
MAX_INPUT_CHARS = 20000


@dataclass(frozen=True)
class LLMSettings:
    provider: str = "off"
    model: str = ""
    timeout: float = DEFAULT_LLM_TIMEOUT_SECONDS

    @property
    def enabled(self) -> bool:
        return self.provider != "off"

    def describe(self) -> str:
        if not self.enabled:
            return "未启用（全部在本地处理，没有调用任何模型）"
        return f"{self.provider} / {self.model}"


OFFLINE = LLMSettings()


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


def load_local_env(path: Path | None = None) -> bool:
    """Load ``./.env`` (or ``path``) without overriding variables already set.

    Only the given file is read. Parent directories are never searched, so an
    unrelated ``.env`` higher up the tree cannot switch the tool online.
    """
    env_path = path or Path.cwd() / ".env"
    if not env_path.is_file():
        return False
    try:
        from dotenv import load_dotenv
    except ImportError:  # pragma: no cover - python-dotenv is a core dependency
        return False
    return bool(load_dotenv(dotenv_path=env_path, override=False))


def llm_timeout() -> float:
    raw = os.getenv("LLM_TIMEOUT_SECONDS")
    if not raw:
        return DEFAULT_LLM_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_LLM_TIMEOUT_SECONDS
    return value if value > 0 else DEFAULT_LLM_TIMEOUT_SECONDS


def settings_from_env(provider: str | None = None, model: str | None = None) -> LLMSettings:
    """Build settings from CLI flags, falling back to environment variables."""
    chosen = (provider or os.getenv("LEGALCASE_LLM") or "off").strip().lower()
    if chosen not in PROVIDERS:
        raise ValueError(f"unknown LLM provider {chosen!r}; choose one of {', '.join(PROVIDERS)}")
    if chosen == "off":
        return OFFLINE
    chosen_model = model or os.getenv(MODEL_ENV[chosen]) or DEFAULT_MODELS[chosen]
    return LLMSettings(provider=chosen, model=chosen_model, timeout=llm_timeout())


def missing_key(settings: LLMSettings) -> str | None:
    """Name of the API key variable the provider needs but does not have."""
    if not settings.enabled:
        return None
    env = KEY_ENV[settings.provider]
    return None if os.getenv(env) else env


def summarize(text: str, instruction: str, settings: LLMSettings) -> ProviderResult:
    if not settings.enabled:
        return ProviderResult()
    key_env = missing_key(settings)
    if key_env:
        return ProviderResult(failure=ProviderFailure(settings.provider, settings.model, f"{key_env} is not set"))
    if settings.provider == "deepseek":
        return _deepseek_chat(text, instruction, settings)
    return _openai_response(text, instruction, settings)


def _openai_response(text: str, instruction: str, settings: LLMSettings) -> ProviderResult:
    try:
        from openai import OpenAI

        # OPENAI_API_KEY and OPENAI_BASE_URL are read by the SDK itself.
        client = OpenAI(timeout=settings.timeout)
        resp = client.responses.create(
            model=settings.model,
            input=[{"role": "system", "content": instruction}, {"role": "user", "content": text[:MAX_INPUT_CHARS]}],
        )
        return ProviderResult(content=getattr(resp, "output_text", None))
    except Exception as exc:
        LOGGER.exception("OpenAI request failed for model %s", settings.model)
        return ProviderResult(failure=ProviderFailure("openai", settings.model, str(exc)))


def _deepseek_chat(text: str, instruction: str, settings: LLMSettings) -> ProviderResult:
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url=os.getenv("DEEPSEEK_BASE_URL", DEFAULT_DEEPSEEK_BASE_URL),
            timeout=settings.timeout,
        )
        resp = client.chat.completions.create(
            model=settings.model,
            messages=[{"role": "system", "content": instruction}, {"role": "user", "content": text[:MAX_INPUT_CHARS]}],
            temperature=0.2,
        )
        return ProviderResult(content=resp.choices[0].message.content)
    except Exception as exc:
        LOGGER.exception("DeepSeek request failed for model %s", settings.model)
        return ProviderResult(failure=ProviderFailure("deepseek", settings.model, str(exc)))
