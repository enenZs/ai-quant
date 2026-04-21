"""根据配置构造 AI Provider。"""

from __future__ import annotations

from app.config import Settings
from app.core.ai.anthropic_provider import AnthropicProvider
from app.core.ai.base import AIProvider
from app.core.ai.openai_provider import OpenAIProvider, OpenRouterProvider


def build_ai_provider(
    settings: Settings,
    *,
    provider: str = "openai",
    api_key: str | None = None,
    model: str | None = None,
) -> AIProvider:
    provider = provider.lower().strip()
    if provider == "openai":
        key = api_key or settings.openai_api_key
        if not key:
            raise ValueError("未配置 OPENAI_API_KEY")
        return OpenAIProvider(
            api_key=key,
            model=model or settings.openai_model,
            base_url=settings.openai_base_url,
        )
    if provider == "anthropic":
        key = api_key or settings.anthropic_api_key
        if not key:
            raise ValueError("未配置 ANTHROPIC_API_KEY")
        return AnthropicProvider(api_key=key, model=model or settings.anthropic_model)
    if provider == "openrouter":
        key = api_key or settings.openrouter_api_key
        if not key:
            raise ValueError("未配置 OPENROUTER_API_KEY")
        return OpenRouterProvider(
            api_key=key,
            model=model or settings.openrouter_model,
            base_url=settings.openrouter_base_url,
        )
    raise ValueError(f"未知 AI provider: {provider}")
