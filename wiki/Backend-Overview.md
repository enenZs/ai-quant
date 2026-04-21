# 后端代码结构

后端按"核心 (core) - 编排 (services) - 调度 (engine) - 接口 (api)"分层，所有业务实体定义在 `core/`，`services/` 只做编排，`api/` 只处理 HTTP/WS。

## 文件树（带职责）

```
backend/app/
├── main.py                       # FastAPI 入口 + lifespan + StaticFiles
├── cli.py                        # typer CLI: init-db / run-once
├── engine.py                     # APScheduler 调度：reload_jobs / _run_strategy_job
├── config.py                     # pydantic-settings（读 .env）
│
├── api/
│   ├── deps.py                   # FastAPI 依赖：get_db
│   ├── broadcast.py              # WebSocket Hub（进程内广播）
│   └── routes/
│       ├── strategies.py         # 策略 CRUD + 手动运行 + 重载调度
│       ├── settings_route.py     # 交易所 / AI Provider / 配置摘要
│       ├── logs.py               # 决策日志 / 订单列表
│       └── backtest.py           # 简易回测（Phase 5 占位）
│
├── core/                         # 业务核心（无 FastAPI / DB 依赖的纯逻辑）
│   ├── ai/
│   │   ├── base.py               # AIProvider 抽象基类
│   │   ├── openai_provider.py    # OpenAI / OpenRouter 实现
│   │   ├── anthropic_provider.py # Anthropic Claude 实现
│   │   └── factory.py            # build_ai_provider()
│   ├── decision/
│   │   └── models.py             # Pydantic Decision + Action enum
│   ├── exchange/
│   │   └── ccxt_client.py        # create_exchange / fetch_ohlcv_sync
│   ├── market/
│   │   └── indicators.py         # pandas-ta 指标 + 转提示词
│   ├── risk/
│   │   └── gates.py              # RiskGate + RiskConfig
│   ├── strategy/
│   │   └── template.py           # Jinja2 render + DEFAULT_SYSTEM_PROMPT
│   ├── trader/
│   │   ├── base.py               # Trader ABC + ExecutionResult
│   │   ├── paper.py              # PaperTrader + PaperAccount
│   │   └── real.py               # RealTrader (ccxt) + place_stop_orders
│   ├── security/
│   │   └── crypto.py             # Fernet 加解密（基于 SECRET_KEY）
│   └── notify/
│       └── telegram.py           # Telegram Bot 推送
│
├── db/
│   ├── base.py                   # DeclarativeBase
│   ├── models.py                 # 所有 ORM 模型（见 Database-Schema）
│   └── session.py                # 异步引擎 + async_sessionmaker + init_db
│
└── services/
    └── strategy_runner.py        # 唯一的策略执行管线 run_strategy_once
```

## 三层调用关系

### `api/routes/strategies.py` → `services` → `core`

```python
# 前端调用 POST /api/strategies/1/run?dry_run=false
@router.post("/{strategy_id}/run")
async def run_manual(strategy_id, dry_run, session):
    s = await session.get(Strategy, strategy_id)          # DB
    result = await run_strategy_once(session, settings,   # services 编排
                                     s, dry_run=dry_run)
    await hub.publish({"type": "decision", ...})          # WS 广播
    return result
```

### `engine.py` → `services` → `core`

```python
# APScheduler 定时触发
async def _run_strategy_job(strategy_id):
    async with async_session_factory() as session:
        strat = await session.get(Strategy, strategy_id)
        result = await run_strategy_once(session, settings, strat, ...)
        await hub.publish(...)
        await send_telegram(...)
```

### `cli.py` → `services` → `core`

```bash
uv run ai-quant run-once --strategy-id 1
# cli.py -> run_strategy_once(...)，与上面共用同一条管线
```

**关键收益**：CLI、定时任务、HTTP 请求都使用 **完全相同** 的 `run_strategy_once`，决策逻辑只有一处实现。

## 配置加载

[`app/config.py`](../backend/app/config.py) 使用 `pydantic-settings`：

- 优先级：环境变量 > `.env` 文件 > 代码默认值
- `@lru_cache` 缓存单例，任何地方 `get_settings()` 拿到同一实例
- 字段类型由 Pydantic 校验，`DEFAULT_TRADING_MODE` 限制为 `paper|real`

## 数据库

[`app/db/session.py`](../backend/app/db/session.py) 使用 SQLAlchemy 2.0 **异步风格**：

- 引擎：`create_async_engine(settings.database_url)`
- 会话工厂：`async_sessionmaker(engine, expire_on_commit=False)`
- FastAPI 依赖：`get_db()` 用 `async with` 保证每请求一个会话
- 启动时 `init_db()` 用 `conn.run_sync(Base.metadata.create_all)` 建表（开发方便；生产建议切 Alembic 迁移）

## 加密存储

[`app/core/security/crypto.py`](../backend/app/core/security/crypto.py)：

```python
# SECRET_KEY → SHA256 → base64 → Fernet 密钥
def encrypt_text(plain: str, secret: str) -> str
def decrypt_text(token: str, secret: str) -> str
```

所有交易所 Key、AI Key 在写入 `exchange_accounts` / `ai_providers` 表时都经 `encrypt_text` 处理，读出时 `decrypt_text`。**修改 `SECRET_KEY` 会导致旧数据无法解密**。

## 典型调试入口

| 需求 | 入口 |
|------|------|
| 调试一次 AI 决策 | `uv run ai-quant run-once --strategy-id 1 --dry-run` |
| 调试 HTTP API | http://127.0.0.1:8000/docs |
| 调试 SQL | 设置 `DEBUG=true`，SQLAlchemy 会输出所有 SQL |
| 调试 WS 推送 | 前端 Dashboard 页 + 触发 `POST /api/strategies/1/run` |
| 调试调度 | `POST /api/strategies/engine/reload` 重新加载所有任务 |

## 新增 API 路由的模板

```python
# backend/app/api/routes/my_route.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db

router = APIRouter(prefix="/api/my", tags=["my"])

@router.get("/hello")
async def hello(session: AsyncSession = Depends(get_db)) -> dict:
    return {"msg": "hi"}
```

然后在 `main.py` 加 `app.include_router(my_route.router)`。
