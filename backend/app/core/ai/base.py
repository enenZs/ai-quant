"""AI Provider 抽象。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.decision.models import Decision


class AIProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def decide(self, system_prompt: str, user_prompt: str) -> "Decision":
        pass
