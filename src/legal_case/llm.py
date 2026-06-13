from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class ProviderStatus:
    openai_available: bool
    deepseek_available: bool
    openai_model: str
    deepseek_model: str


def provider_status() -> ProviderStatus:
    return ProviderStatus(
        openai_available=bool(os.getenv("OPENAI_API_KEY")),
        deepseek_available=bool(os.getenv("DEEPSEEK_API_KEY")),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.5"),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
    )


def summarize_with_provider(text: str, instruction: str) -> str | None:
    status = provider_status()
    if status.deepseek_available:
        return _deepseek_chat(text, instruction, status.deepseek_model)
    if status.openai_available:
        return _openai_response(text, instruction, status.openai_model)
    return None


def _openai_response(text: str, instruction: str, model: str) -> str | None:
    try:
        from openai import OpenAI

        client = OpenAI()
        resp = client.responses.create(
            model=model,
            input=[{"role": "system", "content": instruction}, {"role": "user", "content": text[:20000]}],
        )
        return getattr(resp, "output_text", None)
    except Exception as exc:
        return f"[OpenAI调用失败，已降级为规则输出：{exc}]"


def _deepseek_chat(text: str, instruction: str, model: str) -> str | None:
    try:
        from openai import OpenAI

        client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"))
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": instruction}, {"role": "user", "content": text[:20000]}],
            temperature=0.2,
        )
        return resp.choices[0].message.content
    except Exception as exc:
        return f"[DeepSeek调用失败，已降级为规则输出：{exc}]"
