"""OpenAI / OpenRouter（OpenAI 兼容）结构化输出。"""

from __future__ import annotations

from openai import AsyncOpenAI

from instructor import from_openai

from app.core.ai.base import AIProvider
from app.core.decision.models import Decision


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str | None = None,
    ) -> None:
        client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self._client = from_openai(client)
        self._model = model

    async def decide(self, system_prompt: str, user_prompt: str) -> Decision:
        return await self._client.chat.completions.create(
            model=self._model,
            response_model=Decision,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )


class OpenRouterProvider(OpenAIProvider):
    """OpenRouter 使用 OpenAI 兼容 API。"""

    name = "openrouter"

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-4o-mini",
        base_url: str = "https://openrouter.ai/api/v1",
    ) -> None:
        super().__init__(api_key=api_key, model=model, base_url=base_url)
