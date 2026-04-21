"""策略提示词模板（Jinja2）。"""

from __future__ import annotations

from jinja2 import Environment, StrictUndefined


def render_prompt(template_str: str, context: dict) -> str:
    env = Environment(undefined=StrictUndefined, autoescape=False)
    return env.from_string(template_str).render(**context)


DEFAULT_SYSTEM_PROMPT = """你是加密货币量化交易助手。必须严格根据用户给出的 K 线与指标数据输出交易决策。
只输出结构化字段，不要输出多余解释（由系统解析）。
若信号不明确，action 应为 hold，confidence 应偏低。"""
