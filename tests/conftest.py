"""Keep every test offline and independent of the machine it runs on."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

LLM_ENV = [
    "LEGALCASE_LLM",
    "OPENAI_API_KEY",
    "OPENAI_BASE_URL",
    "OPENAI_MODEL",
    "DEEPSEEK_API_KEY",
    "DEEPSEEK_BASE_URL",
    "DEEPSEEK_MODEL",
    "LLM_TIMEOUT_SECONDS",
]


class _NoNetworkOpenAI:
    def __init__(self, *_args, **_kwargs):
        raise AssertionError("a test tried to construct a real OpenAI client")


@pytest.fixture(autouse=True)
def hermetic_env(monkeypatch, tmp_path):
    # Developer machines often have real keys exported; tests must not see them.
    # setenv-then-delenv makes monkeypatch remember the original value, so it is
    # restored even if a test loads a .env that writes os.environ directly.
    for name in LLM_ENV:
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    # Any provider call that slips through fails loudly instead of hitting the network.
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=_NoNetworkOpenAI))
    # Run from an empty directory so a stray ./.env cannot leak in.
    monkeypatch.chdir(tmp_path)
