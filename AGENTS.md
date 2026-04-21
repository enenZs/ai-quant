# AGENTS.md — AI 量化交易系统

本文件为 AI 编程助手提供项目上下文。项目中文注释为主，回复请用中文。

---

## 文档同步规则（每次改完代码必查）

**每完成一次代码修改后，必须在回复结尾评估本次改动是否影响文档，并在必要时主动询问用户是否同步更新 `AGENTS.md` 与 `wiki/`。**

### 触发更新的改动类型

出现以下任一情况，视为**可能需要更新文档**：

| 改动类型 | 影响文件 |
|---|---|
| 改动 `run_strategy_once` 执行步骤、顺序或语义 | `AGENTS.md` 架构要点 / `wiki/Strategy-Guide.md` / `wiki/Backend-Overview.md` |
| 新增/删除/重命名 `Action` 枚举或 `Decision` 字段 | `AGENTS.md` 决策契约 / `wiki/Strategy-Guide.md` / 前端决策页 |
| 新增/改动触发器类型（`interval` / `kline_close` / `event`） | `AGENTS.md` 调度模型表 / `wiki/Strategy-Guide.md` |
| 新增/删除 AI Provider | `AGENTS.md` 新增 Provider 流程 / `wiki/AI-Providers.md` |
| 修改数据库表结构（加/删字段、加/删表） | `AGENTS.md` 数据库约定 / `wiki/Database-Schema.md` |
| 新增/删除 HTTP 路由或 WebSocket 通道 | `AGENTS.md` 子系统表 / `wiki/API-Reference.md` |
| 改动 `config.py` 的 Settings 字段或 `.env.example` | `AGENTS.md` 配置约定 / `wiki/Configuration.md` / `backend/.env.example` |
| 改动风控规则（`RiskGate.check`） | `AGENTS.md` 关键约定 / `wiki/Risk-Management.md` |
| 新增/删除 CLI 命令 | `AGENTS.md` 本地调试 / `wiki/Development.md` |
| 改动部署方式（systemd / pm2 / launchd / Nginx 配置） | `wiki/Deployment.md` |
| 改动项目目录结构 | `AGENTS.md` 关键代码位置 / `wiki/Architecture.md` |

### 检查与询问流程

1. **修改完成后自检**：对照上表判断本次改动是否命中任一条目
2. **命中 → 在回复末尾明确列出**：
   - 改了什么（一句话）
   - 建议同步哪些文档（给出文件列表 + 需要改的章节）
3. **用 `AskQuestion` 询问用户**，选项至少包含：
   - 立即更新这些文档
   - 只更新 `AGENTS.md`
   - 只更新 `wiki/`
   - 暂不更新（用户自行处理）
4. **未命中 → 无需询问**，但在回复结尾一句话声明「本次改动不影响 AGENTS/wiki」

### 反面示例

- ❌ 加了字段却什么都不说，等用户发现
- ❌ 每次都无差别询问（没有改动文档相关内容也问）
- ❌ 自作主张更新文档却不告知用户

---

## 项目定位

Python 3.12（FastAPI + CCXT + `instructor`）后端 + Nuxt 4 前端的加密货币 AI 量化交易系统。按策略提示词自动拉取 K 线 → 调用多家 AI 产出结构化决策 → 经风控后在交易所以 **paper（本地撮合）** 或 **real（CCXT 实盘）** 执行。无容器部署，单 `uvicorn` 进程 + SQLite 即可运行。

---

## 架构要点

### 策略执行流水线（唯一关键路径）

所有触发入口（CLI / 定时任务 / HTTP 手动运行）最终都调用同一个函数：[`backend/app/services/strategy_runner.py`](backend/app/services/strategy_runner.py) 的 `run_strategy_once`。步骤：

1. `fetch_ohlcv_sync` 拉 120 根 K 线（`asyncio.to_thread` 包装同步 ccxt）
2. `add_common_indicators` 追加 RSI / MACD / BBands
3. `render_prompt`（Jinja2 `StrictUndefined`）渲染 `user_prompt_template`
4. `AIProvider.decide(system, user)` → Pydantic `Decision`（`instructor` 强制结构化）
5. 写 `decision_logs`（不管是否执行）
6. `RiskGate.check(decision)`
7. `HOLD` / dry_run / 风控拒绝 → 不下单，仅更新日志
8. `paper` → `PaperTrader`（本地账户 + 滑点 + 手续费），`real` → `RealTrader`（ccxt.create_order + 可选 STOP_MARKET）
9. 写 `orders`、更新 `paper_account.balance_quote`、commit

### 调度模型

[`backend/app/engine.py`](backend/app/engine.py) 使用 `AsyncIOScheduler`（单进程单事件循环）。`trigger_type` → 触发器映射：

| trigger_type | 实现 | 缺省行为 |
|---|---|---|
| `interval` | `CronTrigger.from_crontab(cfg.cron)` | `*/30 * * * *` |
| `kline_close` | 同上，按 timeframe 自动映射 cron | 1h→`0 * * * *`、4h→`0 */4 * * *`… |
| `event` | `IntervalTrigger(minutes=cfg.poll_minutes)` | 5min |

**修改策略触发器后必须调 `POST /api/strategies/engine/reload`**（FastAPI 启动时 `lifespan` 只加载一次）。

### WebSocket 广播

[`backend/app/api/broadcast.py`](backend/app/api/broadcast.py) 的 `hub` 是进程内单例。`_run_strategy_job` 执行完后 `hub.publish({"type":"decision", ...})`，所有连接 `/ws` 的客户端收到广播。**多进程部署需换 Redis Pub/Sub**。

### 主要子系统

| 子系统 | 文件 | 职责 |
|---|---|---|
| 交易所封装 | `backend/app/core/exchange/ccxt_client.py` | 构建 `ccxt.Exchange`、同步 `fetch_ohlcv` |
| 指标计算 | `backend/app/core/market/indicators.py` | pandas-ta 指标 + 提示词切片 |
| 决策模型 | `backend/app/core/decision/models.py` | `Action` Enum + `Decision` Pydantic（**全局契约**） |
| AI Provider | `backend/app/core/ai/{base,openai_provider,anthropic_provider,factory}.py` | `instructor.from_openai` / `from_anthropic`，工厂按 provider 名分发 |
| 策略模板 | `backend/app/core/strategy/template.py` | Jinja2 渲染 + 内置 system prompt |
| 风控 | `backend/app/core/risk/gates.py` | `RiskGate.check` 返回 `(ok, reason)` |
| Trader | `backend/app/core/trader/{base,paper,real}.py` | `Trader` ABC + `ExecutionResult` |
| 密钥加密 | `backend/app/core/security/crypto.py` | Fernet（SECRET_KEY 派生），所有 API Key 加密落库 |
| 通知 | `backend/app/core/notify/telegram.py` | 可选推送 |
| 调度器 | `backend/app/engine.py` | `reload_jobs` / `_run_strategy_job` |
| 编排 | `backend/app/services/strategy_runner.py` | **唯一**策略执行管线 |
| HTTP/WS | `backend/app/main.py` + `backend/app/api/routes/*` | FastAPI 路由、WebSocket、静态托管 |
| CLI | `backend/run_cli.py` + `backend/app/cli.py` | `ai-quant init-db` / `ai-quant run-once` |

### 关键约定

- **Decision 是全系统唯一契约**，AI 输出、风控判定、Trader 执行、日志落库都围绕它。改字段需同时修改 `decision/models.py` 与 `db/models.py` 的 `decision_logs`、前端决策页。
- **所有外部 IO 都要 `await`**：ccxt 是同步 SDK，统一用 `asyncio.to_thread(...)` 包装；绝不能在 async 函数里直接调 `exchange.fetch_*`。
- **API Key 不允许明文持久化**：`exchange_accounts.api_key_enc` / `ai_providers.api_key_enc` 必须用 `encrypt_text(plain, settings.secret_key)`，读出时 `decrypt_text`。修改 `SECRET_KEY` 会让旧数据不可解密。
- **数据库时间一律 UTC**：`_utcnow()` 生成 `datetime.now(timezone.utc)`，不要用 `datetime.utcnow()`（已废弃）。
- **Enum 以 `str` 存字符串**：`TriggerType.INTERVAL.value`，避免跨版本反序列化问题。

---

## 关键代码位置

| 关注点 | 文件 | 函数 / 符号 |
|---|---|---|
| FastAPI 入口 + lifespan | `backend/app/main.py` | `create_app` / `lifespan` |
| 单次策略执行 | `backend/app/services/strategy_runner.py` | `run_strategy_once` |
| 调度刷新 | `backend/app/engine.py` | `reload_jobs` / `_run_strategy_job` |
| AI Provider 工厂 | `backend/app/core/ai/factory.py` | `build_ai_provider` |
| 风控 | `backend/app/core/risk/gates.py` | `RiskGate.check` |
| Paper 撮合 | `backend/app/core/trader/paper.py` | `PaperTrader.execute` |
| Real 下单 + 止损挂单 | `backend/app/core/trader/real.py` | `_sync_execute` / `RealTrader.place_stop_orders` |
| 决策契约 | `backend/app/core/decision/models.py` | `Action` / `Decision` |
| 提示词渲染 | `backend/app/core/strategy/template.py` | `render_prompt` / `DEFAULT_SYSTEM_PROMPT` |
| ORM 全量 | `backend/app/db/models.py` | 见「数据库约定」 |
| 异步 Session | `backend/app/db/session.py` | `async_session_factory` / `init_db` |
| WebSocket Hub | `backend/app/api/broadcast.py` | `hub.publish` |
| CLI 垫片（注入 sys.path） | `backend/run_cli.py` | `main` |
| 前端 API 封装 | `frontend/app/composables/useApi.ts` | `useApi().fetchJson` |
| 前端 WS 订阅 | `frontend/app/composables/useWs.ts` | `useDecisionStream` |
| 前端路由 | `frontend/app/pages/` | `index` / `strategies/index` / `decisions` / `orders` / `settings` / `backtest` |

---

## 数据库约定

- SQLAlchemy 2.0 异步（`sqlite+aiosqlite`，默认 `backend/data/quant.db`；可切 `postgresql+asyncpg`）
- **无 Alembic 迁移**，开发期在 `lifespan` 里 `Base.metadata.create_all`。新增字段要么直接删库重建，要么自己初始化 Alembic。
- 核心表（均在 [`backend/app/db/models.py`](backend/app/db/models.py)）：

| 表 | 作用 | 关键字段 |
|---|---|---|
| `exchange_accounts` | 交易所凭据 | `api_key_enc` / `secret_enc` / `password_enc`（全加密）/ `default_type` |
| `ai_providers` | AI 凭据 | `provider`（openai/anthropic/openrouter）/ `model` / `api_key_enc` |
| `strategies` | 策略 | `trigger_type`（**字符串而非 Enum**）/ `trigger_config` JSON / `min_confidence` / `max_size_quote` / `enabled` / 可空 FK |
| `decision_logs` | 每次 AI 调用留证 | `prompt_system` / `prompt_user` / `response_json` / `parsed_action` / `risk_passed` / `executed` / `execution_message` |
| `orders` | 订单（成功或失败的真实尝试） | `mode`（paper/real）/ `side`（action 字符串）/ `raw` JSON / `status`（filled/error） |
| `paper_account` | 单行（`id=1`）模拟账户 | `balance_quote` 初始 100000，`positions_json` 简化未完整还原 |
| `backtest_runs` | 回测记录 | `metrics_json`（目前仅 buy_hold） |

- `decision_logs` **永远写**（dry_run、风控拒绝、HOLD 也写），`orders` 只在真正调用 Trader 时写
- 启动时会 `ensure_sample_strategy` 插入示例 BTC 1h 策略（便于新环境冒烟测试）

---

## 配置约定

- 单一配置类：[`backend/app/config.py`](backend/app/config.py) 的 `Settings`（`pydantic-settings`），`@lru_cache` 缓存
- **必须改**：`SECRET_KEY`（加密密钥派生源）
- 按需改：`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `OPENROUTER_API_KEY`、`DEFAULT_TRADING_MODE=paper|real`、`DEFAULT_EXCHANGE_ID`
- AI Provider 选择优先级：**`strategies.ai_provider_id` 绑定的 DB 记录 > `.env` 默认**
- 前端：`NUXT_PUBLIC_API_BASE` / `NUXT_PUBLIC_WS_BASE`（默认指本机 8000）

---

## 开发注意事项

### 修改 `run_strategy_once` 时

1. 这是 **CLI / 调度 / HTTP 共用**的唯一管线，任何改动三处都受影响
2. 决策流程内先 `session.flush()` 写 `decision_logs`（避免执行失败导致 prompt 丢失），最后一起 `commit`
3. 别在这里吞异常：`_run_strategy_job` 外层会捕获并推 Telegram + 写日志

### 新增 AI Provider

1. 新建 `backend/app/core/ai/xxx_provider.py` 实现 `AIProvider.decide` 返回 `Decision`
2. `factory.py` 加分支 + `config.py` 加 Key 字段
3. 前端「设置」页 provider 下拉选项（`frontend/app/pages/settings.vue` 中硬编码为文本输入，无需改）

### 新增策略字段

1. `backend/app/db/models.py` 的 `Strategy`
2. `backend/app/api/routes/strategies.py` 的 `StrategyCreate` / `StrategyOut`
3. 需要则在 `strategy_runner.py` 的 `ctx` 暴露给 Jinja2，使提示词可访问
4. 前端策略页 `frontend/app/pages/strategies/index.vue`

### 新增 HTTP 路由

在 `backend/app/api/routes/*.py` 定义 `APIRouter`，再到 `backend/app/main.py` `create_app()` 里 `app.include_router(...)`。

### 改交易所 Enum / Action

`Decision.action` 的新枚举值需要：
1. `core/decision/models.py` 加项
2. `core/trader/paper.py` 与 `real.py` 的 `execute()` 分支处理
3. `core/risk/gates.py` 决定是否计入开仓/平仓风控

### 禁止事项

- **不要直接 print 或 json.dumps 明文 API Key**（即使是 debug 日志）
- **不要在 async 函数直接调 ccxt 同步方法**（阻塞事件循环，影响调度和 WS 广播）
- **不要把 `.env` 或 `backend/data/*.db` 提交进 Git**（已在 `.gitignore`）
- **不要改 `SECRET_KEY` 后不清理旧的 `*_enc` 字段**（无法解密）
- **不要把 Decision 设为 HOLD 时仍传 `size_quote > 0`**（HOLD 直接跳过 Trader，但风控和日志会混乱）

---

## 本地调试

```bash
# 1. 装依赖（Python 3.12，不支持 3.14）
cd backend && uv sync
cd ../frontend && pnpm install

# 2. 初始化配置 + 建库
cd backend
cp .env.example .env            # 至少改 SECRET_KEY 和 OPENAI_API_KEY
uv run ai-quant init-db

# 3. 单次决策冒烟测试（不下单）
uv run ai-quant run-once --strategy-id 1 --dry-run

# 4. 启动全栈（两个终端）
cd backend && uv run uvicorn app.main:app --reload
cd frontend && pnpm dev

# 或一键：
./scripts/run-dev.sh

# 5. 常用调试
curl http://127.0.0.1:8000/api/health
curl -X POST 'http://127.0.0.1:8000/api/strategies/1/run?dry_run=true'
curl -X POST http://127.0.0.1:8000/api/strategies/engine/reload

# 6. 直接看 DB
sqlite3 backend/data/quant.db \
  "SELECT id, parsed_action, confidence, risk_passed, executed FROM decision_logs ORDER BY id DESC LIMIT 10"
```

- Swagger: http://127.0.0.1:8000/docs
- 前端: http://localhost:3000
- WS 推送验证：前端 Dashboard 页 + `POST /api/strategies/1/run`

> 更完整的指南见 [`wiki/`](wiki/)，特别是 [Strategy-Guide](wiki/Strategy-Guide.md) / [Risk-Management](wiki/Risk-Management.md) / [FAQ](wiki/FAQ.md)。
