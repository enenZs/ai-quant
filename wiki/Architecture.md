# 系统架构

## 整体数据流

```mermaid
flowchart LR
    Scheduler["触发器<br/>APScheduler"] --> Runner["策略执行器<br/>run_strategy_once"]
    CCXT["CCXT 行情<br/>fetch_ohlcv"] --> Runner
    Runner --> Indicators["指标计算<br/>pandas-ta"]
    Indicators --> Prompt["提示词渲染<br/>Jinja2"]
    Prompt --> AI["AI Provider<br/>OpenAI/Claude/OpenRouter"]
    AI --> Decision["结构化决策<br/>Pydantic + instructor"]
    Decision --> Risk["风控闸门<br/>RiskGate"]
    Risk --> Trader{交易模式}
    Trader -->|paper| Paper["PaperTrader<br/>本地撮合"]
    Trader -->|real| Real["RealTrader<br/>ccxt.create_order"]
    Paper --> DB[("SQLite / PostgreSQL")]
    Real --> DB
    DB --> API["FastAPI / WebSocket"]
    API --> UI["Nuxt 前端"]
    Runner -.推送.-> Hub[WS Hub]
    Hub --> UI
    Runner -.通知.-> TG[Telegram]
```

## 分层结构

系统按职责分为 5 层，每层只依赖其下层：

```mermaid
graph TB
    L1["表现层<br/>api/ · frontend/"]
    L2["调度与编排层<br/>engine.py · services/"]
    L3["业务核心层<br/>core/ (ai/exchange/market/risk/trader/strategy)"]
    L4["基础设施层<br/>db/ · config.py · core/security · core/notify"]
    L5["外部依赖<br/>CCXT · OpenAI API · Anthropic API · SQLite"]

    L1 --> L2
    L2 --> L3
    L3 --> L4
    L3 --> L5
    L4 --> L5
```

## 关键执行路径

### 单次策略执行

入口：`run_strategy_once(session, settings, strategy, dry_run, trading_mode)`（[`backend/app/services/strategy_runner.py`](../backend/app/services/strategy_runner.py)）

```mermaid
sequenceDiagram
    participant Caller as 调用方<br/>(CLI/Scheduler/API)
    participant Runner as strategy_runner
    participant Exchange as CCXT
    participant AI as AI Provider
    participant Risk as RiskGate
    participant Trader as Paper/Real Trader
    participant DB as Database

    Caller->>Runner: run_strategy_once(strategy)
    Runner->>Exchange: fetch_ohlcv(symbol, timeframe, 120)
    Runner->>Runner: 追加 RSI/MACD/BBands
    Runner->>Runner: 渲染 Jinja2 提示词
    Runner->>AI: decide(system, user)
    AI-->>Runner: Decision (Pydantic)
    Runner->>DB: 写 DecisionLog
    Runner->>Risk: check(decision)
    Risk-->>Runner: (ok, message)

    alt 风控拒绝 / dry_run / HOLD
        Runner-->>Caller: 返回摘要 (未执行)
    else 通过
        Runner->>Trader: execute(decision)
        Trader-->>Runner: ExecutionResult
        Runner->>DB: 更新 log.executed / 写 OrderRecord
        Runner-->>Caller: 返回摘要 (已执行)
    end
```

### 调度引擎启动

FastAPI 启动时 `lifespan` 钩子会：

1. `init_db()` 建表
2. `ensure_sample_strategy()` 插入示例策略
3. `reload_jobs(session)` 从 `strategies` 表加载启用中的策略
4. `start_scheduler()` 启动 APScheduler

见 [`backend/app/main.py`](../backend/app/main.py#L20-L28) 与 [`backend/app/engine.py`](../backend/app/engine.py#L58-L91)。

## 触发器模型

所有触发都通过 APScheduler 驱动，最终都调用 `_run_strategy_job(strategy_id)`。

| trigger_type | 底层触发器 | trigger_config 字段 | 默认值 |
|---|---|---|---|
| `interval` | `CronTrigger.from_crontab` | `cron` | `*/30 * * * *` |
| `kline_close` | `CronTrigger.from_crontab` | `cron`（若缺省按 timeframe 映射） | `1h=0 * * * *`、`4h=0 */4 * * *` 等 |
| `event` | `IntervalTrigger(minutes=N)` | `poll_minutes` | `5` |

`kline_close` 的本质是按 K 线周期对齐的 cron，例如 `4h` 策略会在每天 0/4/8/12/16/20 时整点触发。真正的"K 线收盘推送"需要 ccxt.pro WebSocket，已预留接口但目前用 cron 近似。

`event` 模式的本地信号过滤逻辑（价格涨跌幅 / 指标穿越）留给策略提示词自行判断，AI 返回 HOLD 即等价于未触发。

## 核心抽象

| 抽象 | 基类 / 协议 | 实现 |
|---|---|---|
| AI Provider | [`AIProvider`](../backend/app/core/ai/base.py) | `OpenAIProvider` / `OpenRouterProvider` / `AnthropicProvider` |
| Trader | [`Trader`](../backend/app/core/trader/base.py) | `PaperTrader` / `RealTrader` |
| Decision | [`Decision`](../backend/app/core/decision/models.py) Pydantic BaseModel | 全局唯一契约 |

新增 AI 厂商只需实现 `AIProvider.decide(system_prompt, user_prompt) -> Decision` 并在 [`factory.py`](../backend/app/core/ai/factory.py) 注册。

## 进程模型

默认单进程：

```
uvicorn app.main:app
 ├── FastAPI HTTP (同进程)
 ├── WebSocket /ws  (同进程)
 └── AsyncIOScheduler (同事件循环的后台任务)
```

高并发或策略数量大时，可将调度单独拆到独立进程（只跑 `engine.py`，不启动 API），多副本 API 通过共享数据库通信。

## WebSocket 广播

[`Hub`](../backend/app/api/broadcast.py) 是一个进程内的单例，所有已连接 WS 客户端在 `hub.publish()` 时收到广播。`_run_strategy_job` 执行完成后会广播 `{"type": "decision", ...}`，前端 `useDecisionStream` 显示。

> **注意**：当前 Hub 仅进程内有效，多进程需换成 Redis Pub/Sub 或 NATS。
