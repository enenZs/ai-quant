# AI Providers

系统支持 OpenAI、Anthropic Claude、OpenRouter 三类 Provider，通过 `instructor` 统一走 Pydantic 结构化输出。

## 统一抽象

[`core/ai/base.py`](../backend/app/core/ai/base.py)：

```python
class AIProvider(ABC):
    name: str

    @abstractmethod
    async def decide(self, system_prompt: str, user_prompt: str) -> Decision: ...
```

所有 Provider 的入口都是 `decide()`，返回强类型 `Decision`。

## 已实现的 Provider

### OpenAI

[`core/ai/openai_provider.py`](../backend/app/core/ai/openai_provider.py)

```python
OpenAIProvider(
    api_key="sk-...",
    model="gpt-4o-mini",     # 推荐 gpt-4o-mini / gpt-4o / o1-mini
    base_url=None,           # 兼容 Azure / 自建代理
)
```

使用 `instructor.from_openai` 启用 tool-use 结构化。

### OpenRouter

同 `OpenAIProvider`，只是 `base_url=https://openrouter.ai/api/v1`，`model` 带命名空间前缀：

```python
OpenRouterProvider(
    api_key="sk-or-...",
    model="anthropic/claude-3.5-sonnet",   # OpenRouter 内任意模型
)
```

优势：一个 Key 切所有模型、方便 A/B 对比 GPT vs Claude。

### Anthropic

[`core/ai/anthropic_provider.py`](../backend/app/core/ai/anthropic_provider.py)

```python
AnthropicProvider(
    api_key="sk-ant-...",
    model="claude-3-5-sonnet-20241022",
)
```

走 `instructor.from_anthropic` + Claude 原生 tool-use。

## 如何选择

| 场景 | 推荐 |
|------|------|
| 起步 / 成本敏感 | `gpt-4o-mini` |
| 需要更深推理（Claude 风格） | `claude-3-5-sonnet-20241022` |
| 想同时 A/B 多个模型 | OpenRouter（同一套 Key） |
| 国内网络 | OpenRouter 或 OpenAI 代理 `OPENAI_BASE_URL` |

## 配置方式

### 方式 A：`.env` 环境变量（全局默认）

```bash
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=             # 留空 = 官方

ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=openai/gpt-4o-mini
```

此时所有未绑定 `ai_provider_id` 的策略都走 `.env` 默认。

### 方式 B：数据库（每策略独立）

前端「设置」页 → **AI Provider** → 填名称 / provider 代号 / API Key / 模型 → 保存。
然后在创建策略时把 `ai_provider_id` 设为该记录的 ID，该策略就使用这组凭据。

**API**：

```bash
curl -X POST http://127.0.0.1:8000/api/settings/ai \
  -H 'content-type: application/json' \
  -d '{
    "name": "Claude 主",
    "provider": "anthropic",
    "api_key": "sk-ant-...",
    "model": "claude-3-5-sonnet-20241022"
  }'
```

## Factory 选择逻辑

[`core/ai/factory.py`](../backend/app/core/ai/factory.py) 的 `build_ai_provider` 按以下顺序：

1. 若策略绑定了 `ai_provider_id` → 从 DB 解密取 `api_key` 和 `model`
2. 否则从 `settings`（即 `.env`）取对应 `provider` 的 Key / Model
3. 若 Key 不存在 → 抛 `ValueError`

## 新增 Provider（示例：Gemini）

1. 安装 SDK

```bash
cd backend
uv add google-genai instructor
```

2. 新建文件 `app/core/ai/gemini_provider.py`

```python
from instructor import from_genai
from google.genai import Client

from app.core.ai.base import AIProvider
from app.core.decision.models import Decision


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash-exp"):
        self._client = from_genai(Client(api_key=api_key))
        self._model = model

    async def decide(self, system, user) -> Decision:
        return await self._client.chat.completions.create(
            model=self._model,
            response_model=Decision,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
        )
```

3. 在 `factory.py` 加入分支

```python
if provider == "gemini":
    ...
    return GeminiProvider(api_key=key, model=model or "gemini-2.0-flash-exp")
```

4. 在 `config.py` 添加 `gemini_api_key` 等字段（可选）

## 成本与性能优化

- **K 线条数**：`run_strategy_once` 当前拉 120 根，提示词里只给 24 根（`dataframe_to_prompt_slice(df, 24)`）。调低可降 Token 成本
- **模型选型**：`gpt-4o-mini` 约比 `gpt-4o` 便宜 10 倍，简单信号场景完全够用
- **触发频率**：1m / 5m 级别触发会放大 AI 调用成本，建议先用 4h / 1h
- **instructor 重试**：结构化解析失败自动重试，可能造成额外调用。监控 `decision_logs.response_json` 异常

## 故障排查

| 错误 | 可能原因 |
|------|---------|
| `未配置 OPENAI_API_KEY` | `.env` 没加载 / 启动时 cwd 不对，确认在 `backend/` 目录运行 |
| 401 unauthorized | Key 无效或已过期 |
| rate_limit_exceeded | 触发器频率太高，降低调度 |
| `instructor.ValidationError` | 模型多次未能产出合法 Decision，考虑换更强模型或简化提示词 |
| 国内连接超时 | 配置 `OPENAI_BASE_URL` 指向代理 |
