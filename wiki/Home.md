# AI 量化交易系统 · Wiki

> 基于 Python（FastAPI + CCXT + instructor）和 Nuxt 4 的加密货币 AI 量化交易系统。
> AI 按策略提示词自动拉取 K 线分析行情并输出结构化决策，经风控后在交易所（实盘 / 模拟盘）自动下单。

---

## 快速导航

| 主题 | 文档 |
|------|------|
| 项目概览 & 快速开始 | [Getting-Started](./Getting-Started.md) |
| 系统架构与数据流 | [Architecture](./Architecture.md) |
| 后端代码分层 | [Backend-Overview](./Backend-Overview.md) |
| 前端代码分层 | [Frontend-Overview](./Frontend-Overview.md) |
| REST + WebSocket API | [API-Reference](./API-Reference.md) |
| 策略与提示词编写 | [Strategy-Guide](./Strategy-Guide.md) |
| AI Provider 接入 | [AI-Providers](./AI-Providers.md) |
| 交易模式（Paper / Real）| [Trading-Modes](./Trading-Modes.md) |
| 风控闸门 | [Risk-Management](./Risk-Management.md) |
| 数据库表结构 | [Database-Schema](./Database-Schema.md) |
| 环境变量与配置 | [Configuration](./Configuration.md) |
| 生产部署 | [Deployment](./Deployment.md) |
| 开发 & 调试 | [Development](./Development.md) |
| 常见问题 | [FAQ](./FAQ.md) |

---

## 核心特性

- **多 AI Provider**：OpenAI / Anthropic Claude / OpenRouter，`instructor` 强制 Pydantic 结构化输出
- **多交易所**：CCXT 统一接入 100+ 交易所（默认 Binance）
- **双模式交易**：Paper（本地撮合，用于验证）/ Real（CCXT 实盘下单）
- **三种触发器**：`interval`（cron）、`kline_close`（K 线收盘）、`event`（轮询）
- **完整风控闸门**：置信度阈值、单笔/总敞口上限、HOLD 降级
- **Web 管理台**：策略 CRUD、决策日志、订单查询、回测、WS 实时推送
- **加密存储**：交易所与 AI Key 使用 Fernet（AES-128-CBC + HMAC）加密落库
- **零容器部署**：SQLite + 单 uvicorn 进程 + Nuxt 静态产物

---

## 目录结构

```
AI量化/
├── backend/                  # Python 后端
│   ├── app/                  # 应用代码
│   │   ├── api/              # FastAPI 路由 + WebSocket
│   │   ├── core/             # 业务核心（ai/decision/exchange/market/risk/trader/strategy/security/notify）
│   │   ├── db/               # SQLAlchemy 模型与异步 Session
│   │   ├── services/         # 策略执行管线（编排 core 各模块）
│   │   ├── config.py         # pydantic-settings 配置
│   │   ├── engine.py         # APScheduler 调度引擎
│   │   ├── main.py           # FastAPI 入口
│   │   └── cli.py            # typer CLI
│   ├── run_cli.py            # CLI 入口垫片（sys.path 注入）
│   ├── pyproject.toml
│   └── .env.example
├── frontend/                 # Nuxt 4 前端
│   └── app/
│       ├── app.vue
│       ├── layouts/default.vue
│       ├── pages/            # dashboard / strategies / decisions / orders / settings / backtest
│       └── composables/      # useApi / useWs
├── scripts/                  # 一键运行 / 构建脚本
├── wiki/                     # 本 Wiki
└── README.md
```

更多细节：[Backend-Overview](./Backend-Overview.md) · [Frontend-Overview](./Frontend-Overview.md)

---

## 关键技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | Python 3.12 · FastAPI · SQLAlchemy 2.0（异步） · Pydantic v2 |
| 依赖管理 | [uv](https://docs.astral.sh/uv/) |
| 交易所 | [ccxt](https://github.com/ccxt/ccxt) |
| 指标计算 | pandas · pandas-ta · numpy |
| AI SDK | openai · anthropic · [instructor](https://python.useinstructor.com/) |
| 调度 | APScheduler（AsyncIO） |
| 前端 | Nuxt 4 · Vue 3 `<script setup>` · Pinia |
| 数据库 | SQLite（默认） / PostgreSQL（可选） |

---

## 安全声明（请务必阅读）

- 交易所 API Key 建议**只开通交易权限**（禁用提币 + IP 白名单）
- 所有 Key 通过 `SECRET_KEY` 派生的 Fernet 密钥加密后入库，内存中使用时再解密
- 实盘前必须先经过：`dry_run` → `paper` → 小额 `real` 三阶段验证
- AI 决策不构成投资建议，使用者自行承担亏损风险

详见 [Risk-Management](./Risk-Management.md) 与 [Configuration](./Configuration.md#安全建议)。
