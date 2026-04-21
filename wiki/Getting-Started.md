# Getting Started

5 分钟跑通 AI 量化交易系统（模拟盘）。

## 前置条件

| 工具 | 版本 | 安装 |
|------|------|------|
| Python | 3.12（不支持 3.14） | `uv python install 3.12` |
| [uv](https://docs.astral.sh/uv/) | latest | `brew install uv` / 官方脚本 |
| Node | 20+ | nvm / fnm |
| [pnpm](https://pnpm.io/) | latest | `npm i -g pnpm` 或 corepack |

## 1. 克隆 & 安装依赖

```bash
cd AI量化

# 后端
cd backend
uv sync                 # 自动创建 .venv、装依赖、可编辑安装 app 包

# 前端
cd ../frontend
pnpm install
```

## 2. 配置环境变量

```bash
cd backend
cp .env.example .env
```

编辑 `.env` 至少设置：

```bash
SECRET_KEY=任意长随机字符串-务必修改
OPENAI_API_KEY=sk-...
DEFAULT_TRADING_MODE=paper
```

完整变量见 [Configuration](./Configuration.md)。

## 3. 初始化数据库

```bash
cd backend
uv run ai-quant init-db
```

会自动在 `backend/data/quant.db` 创建 SQLite，并插入一条示例策略（BTC/USDT:USDT 1h 周期）。

## 4. 单次跑通策略（CLI）

```bash
uv run ai-quant run-once --strategy-id 1 --dry-run
```

`--dry-run` 模式只调用 AI 不下单，可用于验证 Key 与提示词。输出类似：

```json
{
  "decision": {
    "action": "hold",
    "symbol": "BTC/USDT:USDT",
    "size_quote": 0.0,
    "leverage": 1,
    "confidence": 0.4,
    "reason": "RSI 居中..."
  },
  "risk_ok": true,
  "risk_message": "ok",
  "dry_run": true,
  "executed": false
}
```

## 5. 启动后端 + 前端

**两个终端分别启动**，或使用根目录 `./scripts/run-dev.sh` 一键启动。

```bash
# 终端 A - 后端
cd backend
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 终端 B - 前端
cd frontend
pnpm dev
```

访问：

- 后端 API：http://127.0.0.1:8000/api/health
- 前端：http://localhost:3000
- OpenAPI 文档：http://127.0.0.1:8000/docs

## 6. 在前端体验

1. 打开「设置」页，（可选）填入交易所 / AI 凭据保存到数据库
2. 打开「策略」页，点击示例策略的「运行一次」→ 弹出 AI 决策 JSON
3. 打开「决策」页查看历史决策日志
4. 取消「Dry-run」后再运行，会走 Paper Trader 执行模拟下单

## 下一步

- 编写自己的策略提示词 → [Strategy-Guide](./Strategy-Guide.md)
- 切到实盘前 → [Trading-Modes](./Trading-Modes.md)
- 配置定时调度 → [Architecture#触发器模型](./Architecture.md#触发器模型)
