"""风控闸门链。"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.decision.models import Action, Decision


@dataclass
class RiskConfig:
    min_confidence: float = 0.55
    max_size_quote: float = 10_000.0
    max_total_exposure_quote: float = 50_000.0
    allow_open: bool = True


class RiskGate:
    def __init__(self, config: RiskConfig) -> None:
        self.config = config

    def check(self, decision: Decision, current_exposure: float = 0.0) -> tuple[bool, str]:
        if decision.action == Action.HOLD:
            return True, "ok"
        if decision.confidence < self.config.min_confidence:
            return False, f"置信度 {decision.confidence} < {self.config.min_confidence}"
        if decision.action in (Action.OPEN_LONG, Action.OPEN_SHORT):
            if not self.config.allow_open:
                return False, "当前禁止开仓"
            if decision.size_quote > self.config.max_size_quote:
                return False, f"单笔超过上限 {self.config.max_size_quote}"
            if current_exposure + decision.size_quote > self.config.max_total_exposure_quote:
                return False, "总敞口超限"
        return True, "ok"
