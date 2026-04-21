# 配置与环境变量

所有配置都通过 `pydantic-settings` 在 [`backend/app/config.py`](../backend/app/config.py) 读取。

## 环境变量优先级

```
shell 环境变量  >  backend/.env  >  代码默认值
```

## 完整变量表

| 变量 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `APP_NAME` | str | `AI Quant` | FastAPI 标题 |
| `DEBUG` | bool | `false` | 为 `true` 时 SQLAlchemy 输出全部 SQL |
| `SECRET_KEY` | str | `change-me-...` | **务必修改**。用于派生 Fernet 加密密钥 |
| `DATABASE_URL` | str | `sqlite+aiosqlite:///./data/quant.db` | SQLAlchemy 异步 URL |
| `CORS_ORIGINS` | list[str] | `["http://localhost:3000","http://127.0.0.1:3000"]` | 允许的前端源 |
| `STATIC_DIR` | path \| null | null | 自定义前端静态目录；为空时自动探测 `frontend/.output/public` |
| `DEFAULT_EXCHANGE_ID` | str | `binance` | 未绑定 `exchange_account_id` 的策略使用 |
| `DEFAULT_TRADING_MODE` | `paper` \| `real` | `paper` | 全局默认交易模式 |
| `OPENAI_API_KEY` | str \| null | null | OpenAI Key |
| `OPENAI_BASE_URL` | str \| null | null | 自定义 base URL（Azure / 代理） |
| `OPENAI_MODEL` | str | `gpt-4o-mini` | 默认模型 |
| `ANTHROPIC_API_KEY` | str \| null | null | |
| `ANTHROPIC_MODEL` | str | `claude-3-5-sonnet-20241022` | |
| `OPENROUTER_API_KEY` | str \| null | null | |
| `OPENROUTER_BASE_URL` | str | `https://openrouter.ai/api/v1` | |
| `OPENROUTER_MODEL` | str | `openai/gpt-4o-mini` | |
| `TELEGRAM_BOT_TOKEN` | str \| null | null | 推送 Bot Token |
| `TELEGRAM_CHAT_ID` | str \| null | null | 推送目标 chat_id |

## .env 模板

[`backend/.env.example`](../backend/.env.example)：

```bash
SECRET_KEY=change-me-to-a-long-random-string

DATABASE_URL=sqlite+aiosqlite:///./data/quant.db

DEFAULT_TRADING_MODE=paper
DEFAULT_EXCHANGE_ID=binance

OPENAI_API_KEY=
# OPENAI_BASE_URL=
OPENAI_MODEL=gpt-4o-mini

ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

OPENROUTER_API_KEY=
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL=openai/gpt-4o-mini

# TELEGRAM_BOT_TOKEN=
# TELEGRAM_CHAT_ID=

# CORS_ORIGINS=["http://127.0.0.1:3000"]
```

## 生成强 SECRET_KEY

```bash
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

## Nuxt 前端环境变量

| 变量 | 默认 | 说明 |
|------|------|------|
| `NUXT_PUBLIC_API_BASE` | `http://127.0.0.1:8000` | 后端 HTTP URL |
| `NUXT_PUBLIC_WS_BASE` | `ws://127.0.0.1:8000` | 后端 WS URL |

在 `frontend/.env` 覆盖。

## 配置优先级关系图（AI Provider）

```mermaid
flowchart TD
    Start[run_strategy_once] --> HasPid{strategy.ai_provider_id?}
    HasPid -->|有| DB[从 ai_providers 表<br/>解密取 key+model]
    HasPid -->|无| Env[从 Settings 取<br/>OPENAI_/ANTHROPIC_/OPENROUTER_]
    DB --> Factory[build_ai_provider]
    Env --> Factory
    Factory --> Provider[AIProvider 实例]
```

## 安全建议

1. **SECRET_KEY 必须足够长** —— 使用前务必 `openssl rand -hex 32` 生成
2. **别把 `.env` 提交到 Git** —— 根目录 `.gitignore` 已包含
3. **交易所 Key 用 IP 白名单** —— 交易所后台绑定服务器固定 IP
4. **禁用提币权限** —— 即使 Key 泄露，攻击者也无法把币转走
5. **PostgreSQL 生产环境启用 SSL** —— `DATABASE_URL=postgresql+asyncpg://...?ssl=require`
6. **反向代理鉴权** —— 当前 FastAPI 无鉴权，建议在 Nginx / Caddy 前加 Basic Auth 或 OAuth2 Proxy

## 配置变更的生效时机

| 变量 | 生效方式 |
|------|----------|
| AI Key / 模型 | 下次策略执行时生效（配置由 `@lru_cache` 缓存，需重启进程才能重读 `.env`） |
| 策略字段（DB） | 立即生效（每次执行都读 DB），但调度器需要 `POST /api/strategies/engine/reload` |
| `DEFAULT_TRADING_MODE` | 需重启进程 |
| `CORS_ORIGINS` | 需重启进程 |

## 多环境部署示例

```
/opt/ai-quant/
├── prod.env       DEFAULT_TRADING_MODE=real   SECRET_KEY=...
├── test.env       DEFAULT_TRADING_MODE=paper  SECRET_KEY=...
└── app/
```

启动：

```bash
uv run --env-file /opt/ai-quant/prod.env uvicorn app.main:app --port 8000
```
