# 开发与调试

## 开发环境准备

```bash
cd AI量化
cd backend && uv sync
cd ../frontend && pnpm install
```

## 一键启动（dev）

```bash
./scripts/run-dev.sh
```

等价于：
- `cd backend && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`（8000 端口，启用热重载）
- `cd frontend && pnpm dev`（默认 3000 端口）

两者独立进程，`Ctrl+C` 会同时杀掉。

## 推荐 VS Code 配置

`.vscode/settings.json`：

```json
{
  "python.analysis.typeCheckingMode": "basic",
  "python.defaultInterpreterPath": "backend/.venv/bin/python",
  "[python]": { "editor.defaultFormatter": "charliermarsh.ruff" },
  "[vue]": { "editor.defaultFormatter": "Vue.volar" },
  "ruff.lint.args": ["--config=backend/pyproject.toml"]
}
```

推荐扩展：
- `charliermarsh.ruff` - Python lint
- `Vue.volar` - Vue / Nuxt
- `ms-python.python` + `ms-python.vscode-pylance`
- `alexcvzz.vscode-sqlite` - SQLite 浏览

## 调试后端

### 方法 A：uvicorn `--reload`

```bash
cd backend
uv run uvicorn app.main:app --reload --log-level debug
```

修改 `app/` 下文件自动热重载。

### 方法 B：VS Code Launch

`.vscode/launch.json`：

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "debugpy",
      "request": "launch",
      "cwd": "${workspaceFolder}/backend",
      "module": "uvicorn",
      "args": ["app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"],
      "python": "${workspaceFolder}/backend/.venv/bin/python",
      "envFile": "${workspaceFolder}/backend/.env"
    },
    {
      "name": "CLI run-once",
      "type": "debugpy",
      "request": "launch",
      "cwd": "${workspaceFolder}/backend",
      "module": "run_cli",
      "args": ["run-once", "--strategy-id", "1", "--dry-run"],
      "python": "${workspaceFolder}/backend/.venv/bin/python",
      "envFile": "${workspaceFolder}/backend/.env"
    }
  ]
}
```

可以在任意业务代码打断点，从 CLI 触发 `run_strategy_once` 直接走断点。

## 调试 SQL

`.env` 里设 `DEBUG=true`，SQLAlchemy 会输出所有 SQL 与参数：

```
2026-04-21 03:15:20,123 INFO sqlalchemy.engine.Engine SELECT strategies.id, strategies.name …
2026-04-21 03:15:20,124 INFO sqlalchemy.engine.Engine [generated in 0.00008s] ()
```

## 直接操作 SQLite

```bash
cd backend
sqlite3 data/quant.db

sqlite> .tables
sqlite> SELECT id, name, enabled FROM strategies;
sqlite> SELECT id, parsed_action, confidence FROM decision_logs ORDER BY id DESC LIMIT 20;
```

## 调试 AI 调用

### 查看 prompt / response 原文

```sql
SELECT prompt_user, response_json FROM decision_logs WHERE id = <X>;
```

### 离线打印

在 `strategy_runner.py` 临时加：

```python
print("SYSTEM:", system_prompt)
print("USER:", user_prompt)
print("DECISION:", decision.model_dump_json(indent=2))
```

### 用 typer CLI 单独跑一次

```bash
uv run ai-quant run-once --strategy-id 1 --dry-run
```

## 调试前端

1. `pnpm dev` 启动
2. 浏览器打开 http://localhost:3000，DevTools 打开
3. Network 里能看到 fetch `http://127.0.0.1:8000/api/...` 请求
4. Console 里看 WS 事件日志

## 运行单次测试

**目前仓库未配置测试框架**。推荐做法：

```bash
cd backend
uv add --dev pytest pytest-asyncio
mkdir tests
```

例子 `tests/test_risk.py`：

```python
import pytest
from app.core.decision.models import Decision, Action
from app.core.risk.gates import RiskGate, RiskConfig

def test_low_confidence_rejected():
    gate = RiskGate(RiskConfig(min_confidence=0.7))
    d = Decision(action=Action.OPEN_LONG, symbol="BTC/USDT:USDT",
                 size_quote=10, confidence=0.5, reason="weak")
    ok, msg = gate.check(d)
    assert not ok
    assert "置信度" in msg
```

跑：`uv run pytest`

## Linter / 格式化

项目已在 `pyproject.toml` 配置 ruff：

```bash
cd backend
uv add --dev ruff
uv run ruff check app
uv run ruff format app
```

前端：

```bash
cd frontend
pnpm dlx @nuxt/eslint-config@latest init   # 可选
```

## Git 工作流建议

```
main            # 可部署分支
feat/xxx        # 功能分支
fix/xxx         # 修复分支
```

- `.gitignore` 已覆盖 `.venv` / `node_modules` / `data/` / `.env` / `.output/` / `.nuxt/`
- **千万不要提交 `.env`**（已在忽略列表）
- 数据库文件 `backend/data/*.db` 也在忽略列表

## 常用命令速查

| 任务 | 命令 |
|------|------|
| 建库 / 插入示例策略 | `uv run ai-quant init-db` |
| 单次运行策略 | `uv run ai-quant run-once --strategy-id 1 --dry-run` |
| 启动 API（dev） | `uv run uvicorn app.main:app --reload` |
| 启动前端（dev） | `cd frontend && pnpm dev` |
| 构建前端 | `cd frontend && pnpm build` |
| 一键起全栈 | `./scripts/run-dev.sh` |
| 看调度任务 | `curl http://127.0.0.1:8000/docs` 找 `/engine/reload` |
| 重载调度 | `curl -X POST http://127.0.0.1:8000/api/strategies/engine/reload` |
| 查 SQL | `sqlite3 backend/data/quant.db ".schema"` |
