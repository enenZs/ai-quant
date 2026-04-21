"""交易执行抽象。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from app.core.decision.models import Decision


@dataclass
class ExecutionResult:
    success: bool
    message: str
    raw: dict[str, Any] | None = None


class Trader(ABC):
    mode: str = "base"

    @abstractmethod
    async def execute(self, decision: Decision) -> ExecutionResult:
        pass
