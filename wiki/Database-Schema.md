# 数据库表结构

所有表在 [`backend/app/db/models.py`](../backend/app/db/models.py) 中用 SQLAlchemy 2.0 声明。默认使用 SQLite（`backend/data/quant.db`），也可切 PostgreSQL。

## ER 图

```mermaid
erDiagram
    exchange_accounts ||--o{ strategies : "可选绑定"
    ai_providers ||--o{ strategies : "可选绑定"
    strategies ||--o{ decision_logs : "触发"
    strategies ||--o{ orders : "产生"
    paper_account {
        int id
        float balance_quote
        json positions_json
    }
    backtest_runs

    exchange_accounts {
        int id PK
        str name
        str exchange_id
        text api_key_enc
        text secret_enc
        text password_enc
        bool sandbox
        str default_type
    }
    ai_providers {
        int id PK
        str name
        str provider
        text api_key_enc
        str model
        json extra_json
    }
    strategies {
        int id PK
        str name
        str symbol
        str timeframe
        text system_prompt
        text user_prompt_template
        str trigger_type
        json trigger_config
        float min_confidence
        float max_size_quote
        bool enabled
        int exchange_account_id FK
        int ai_provider_id FK
    }
    decision_logs {
        int id PK
        int strategy_id FK
        text prompt_system
        text prompt_user
        text response_json
        str parsed_action
        float confidence
        bool risk_passed
        bool executed
        text execution_message
    }
    orders {
        int id PK
        int strategy_id FK
        str mode
        str symbol
        str side
        float amount
        float price
        str status
        json raw
    }
```

## 表详细

### `exchange_accounts` — 交易所凭据

| 列 | 类型 | 说明 |
|---|---|---|
| `id` | INT PK | |
| `name` | str(128) | 显示名 |
| `exchange_id` | str(64) | CCXT id：`binance` / `okx` / `bybit` |
| `api_key_enc` | TEXT | Fernet 加密后的 API Key |
| `secret_enc` | TEXT | 加密 Secret |
| `password_enc` | TEXT NULL | 加密 Passphrase（OKX 等） |
| `sandbox` | BOOL | 是否测试网 |
| `default_type` | str(32) | `spot` / `swap` / `future` |
| `created_at` | DATETIME | UTC |

### `ai_providers` — AI 凭据

| 列 | 说明 |
|---|---|
| `provider` | `openai` / `anthropic` / `openrouter` |
| `model` | 模型 ID，如 `gpt-4o-mini` |
| `extra_json` | 预留（温度、top_p 等） |

### `strategies` — 策略定义

**核心字段**见 [Strategy-Guide · 策略字段](./Strategy-Guide.md#策略字段strategies-表)。

### `decision_logs` — AI 决策日志

每次 `run_strategy_once` 都会写一行，无论是否执行。

| 列 | 说明 |
|---|---|
| `strategy_id` | 外键（可空，CLI 直接调用时可为某策略） |
| `prompt_system` | 本次 system 提示词原文 |
| `prompt_user` | 本次 user 提示词渲染后原文 |
| `response_json` | `decision.model_dump_json()` |
| `parsed_action` | `open_long` / ... / `hold` |
| `confidence` | 0-1 |
| `risk_passed` | 风控结果 |
| `executed` | 是否真正成交 |
| `execution_message` | 风控拒绝原因 / dry_run / Trader 返回消息 |
| `created_at` | UTC |

### `orders` — 订单记录

仅在"执行成功 / 尝试但失败"时才会写（dry_run 和风控拒绝不写）。

| 列 | 说明 |
|---|---|
| `mode` | `paper` / `real` |
| `side` | action 字符串：`open_long` 等 |
| `amount` | 成交数量（可空） |
| `price` | 成交价（可空） |
| `status` | `filled` / `error` |
| `raw` | 交易所原始响应 JSON |

### `paper_account` — 模拟账户

单行表（`id=1`）。

| 列 | 说明 |
|---|---|
| `balance_quote` | 余额（USDT），默认 100,000 |
| `positions_json` | 当前持仓 JSON（当前版本持仓未完整持久化，简化实现） |

### `backtest_runs` — 回测记录

| 列 | 说明 |
|---|---|
| `params_json` | 入参（symbol / timeframe / limit） |
| `metrics_json` | 指标（buy_hold_return 等） |

## 建表方式

开发期默认用 `Base.metadata.create_all` 自动建表（在 `lifespan` 启动时执行）。

如果要切生产级迁移：

```bash
cd backend
uv run alembic init alembic
# 编辑 alembic/env.py 接入 app.db.base.Base.metadata
uv run alembic revision --autogenerate -m "init"
uv run alembic upgrade head
```

> 当前仓库预留了 alembic 依赖但未初始化迁移文件。

## 常用 SQL 查询

### 最近 10 次决策

```sql
SELECT id, strategy_id, parsed_action, confidence, risk_passed, executed,
       substr(execution_message, 1, 60) AS msg
FROM decision_logs
ORDER BY id DESC LIMIT 10;
```

### 今日 AI 调用量（按策略）

```sql
SELECT strategy_id, COUNT(*) AS calls,
       SUM(CASE WHEN executed THEN 1 ELSE 0 END) AS traded
FROM decision_logs
WHERE date(created_at) = date('now')
GROUP BY strategy_id;
```

### Paper 余额变化

```sql
SELECT balance_quote, updated_at FROM paper_account;
```

### 被风控拒绝最多的原因

```sql
SELECT execution_message, COUNT(*) c
FROM decision_logs
WHERE risk_passed = 0
GROUP BY execution_message
ORDER BY c DESC;
```

## 切换 PostgreSQL

修改 `.env`：

```
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/quant
```

然后 `uv add asyncpg`，重新启动即可。**首次启动会自动建表**，历史 SQLite 数据需要自行迁移。
