# AI 量化交易系统

> 📚 完整文档见 **[Wiki](./wiki/Home.md)**（架构 / API / 策略编写 / 部署 / FAQ）


Python（FastAPI + CCXT + instructor）后端 + Nuxt 4 前端：按策略提示词拉取 K 线、调用多 AI Provider 产出结构化决策，经风控后在 **模拟盘（paper）** 或 **实盘（real）** 执行。

## 环境要求

- Python **3.12**（推荐用 `uv` 管理，项目已 pin 在 `backend/.python-version`）
- Node **20+**、**pnpm**

## 后端

```bash
cd backend
uv sync
cp .env.example .env   # 编辑 API Key、SECRET_KEY 等
uv run ai-quant init-db
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- 健康检查：<http://127.0.0.1:8000/api/health>
- 一次性执行示例策略（需配置 `OPENAI_API_KEY` 等）：

```bash
uv run ai-quant run-once --strategy-id 1 --dry-run
```

- 数据库默认：`backend/data/quant.db`（SQLite）
- 若构建前端静态资源到 `frontend/.output/public`，后端启动后会自动挂载为站点根路径（与 `/api` 共存）。

## 前端

```bash
cd frontend
pnpm install
pnpm dev --host 127.0.0.1 --port 3000
```

开发时可将 `NUXT_PUBLIC_API_BASE=http://127.0.0.1:8000` 写入 `frontend/.env`。

生产构建：

```bash
pnpm build
```

## 配置说明

| 变量 | 说明 |
|------|------|
| `SECRET_KEY` | 用于加密存储交易所 / AI 的密钥（务必修改） |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `OPENROUTER_API_KEY` | AI 调用（也可在前端「设置」页写入数据库） |
| `DEFAULT_TRADING_MODE` | `paper` 或 `real` |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | 可选：策略调度执行后推送 |

## 调度与触发

策略表字段 `trigger_type`：`interval`（cron）、`kline_close`（默认按周期映射 cron）、`event`（轮询间隔 `poll_minutes`）。  
修改策略后调用 `POST /api/strategies/engine/reload` 或重启后端。

## 安全提示

- 交易所 API Key 仅开通交易权限，**不要开通提币**。
- 实盘前务必充分使用 **dry-run** 与 **paper** 模式。

## 一键开发脚本

```bash
chmod +x scripts/run-dev.sh
./scripts/run-dev.sh
```

（需本地已安装 `uv` 与 `pnpm`。）
