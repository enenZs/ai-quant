"""Anthropic Claude + instructor。"""

from __future__ import annotations

from anthropic import AsyncAnthropic
from instructor import from_anthropic

from app.core.ai.base import AIProvider
from app.core.decision.models import Decision


class AnthropicProvider(AIProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022") -> None:
        raw = AsyncAnthropic(api_key=api_key)
        self._client = from_anthropic(raw)
        self._model = model

    async def decide(self, system_prompt: str, user_prompt: str) -> Decision:
        return await self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            response_model=Decision,
        )
