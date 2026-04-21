# FAQ / 常见问题

## 安装与依赖

### ❓ `uv sync` 报 `llvmlite` 构建失败

**原因**：当前环境是 Python 3.14，`pandas-ta` 依赖的 `numba/llvmlite` 尚未支持。

**解决**：

```bash
cd backend
uv python install 3.12
uv python pin 3.12
uv sync
```

### ❓ `uv run ai-quant` 报 `ModuleNotFoundError: No module named 'app'`

**原因**：可编辑安装后 `app` 包不在 `site-packages`，而在项目根目录；cwd 不对时 Python 找不到。

**解决**：已有的 [`run_cli.py`](../backend/run_cli.py) 垫片会把项目根插入 `sys.path`，应该能直接运行。如还有问题：

```bash
cd backend
uv sync          # 重装可编辑包
uv run python -c "import app; print(app.__file__)"
```

### ❓ `pnpm install` 拉取失败 (ECONNRESET)

国内网络问题。设置镜像：

```bash
pnpm config set registry https://registry.npmmirror.com
```

---

## 启动与配置

### ❓ 后端启动报 `ValidationError: SECRET_KEY ...`

未配置 `.env` 或值为空。至少需要一个非空字符串：

```bash
cd backend
cp .env.example .env
```

### ❓ 前端访问 API 报 CORS 错误

`.env` 里的 `CORS_ORIGINS` 未包含前端地址。

```bash
CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]
```

### ❓ Nuxt dev 报 `WebSocket connection to 'ws://127.0.0.1:8000/ws' failed`

后端没起或不在 8000 端口。先验证：

```bash
curl http://127.0.0.1:8000/api/health
```

---

## 策略执行

### ❓ 跑 `run-once` 报 `未配置 OPENAI_API_KEY`

即使 `.env` 里已写，也可能是：

1. cwd 不在 `backend/`，pydantic-settings 找不到 `.env`
2. 变量名拼错（必须大写 `OPENAI_API_KEY`）

验证：

```bash
cd backend
uv run python -c "from app.config import get_settings; print(get_settings().openai_api_key)"
```

### ❓ 决策日志里 `execution_message = 置信度 0.45 < 0.55`

AI 返回置信度低于风控阈值 `min_confidence`。说明：
- 行情确实不明朗（这是**期望**行为）
- 如要执行，降低 `strategies.min_confidence` 字段

### ❓ `instructor.exceptions.InstructorRetryException`

AI 多次未能产出合法 `Decision`。处理：

1. 换更强的模型（`gpt-4o-mini` → `gpt-4o`）
2. 简化 user_prompt_template，去掉无关信息
3. 系统提示词里显式强调"只输出结构化字段"（已默认包含）

### ❓ CCXT 报 `bad symbol` / `market not found`

交易对格式不对：

| 市场 | 格式 |
|------|------|
| 现货 | `BTC/USDT` |
| U 本位永续 | `BTC/USDT:USDT` |
| 币本位永续 | `BTC/USD:BTC` |

也可能是 `default_type` 与 symbol 不匹配（`spot` 下不能用 `:USDT` 后缀）。

### ❓ `fetch_ohlcv` 很慢

CCXT 默认是 HTTPS REST 拉取。改善：

- 减少 `limit`（当前 120 根）
- 使用 ccxt.pro 的 WS 实时订阅（需要自行扩展 `exchange/` 模块）
- 切换到延迟更低的交易所（OKX / Bybit）

---

## 调度

### ❓ 改了 strategies 表但调度没刷新

APScheduler 只在启动时加载。修改后调用：

```bash
curl -X POST http://127.0.0.1:8000/api/strategies/engine/reload
```

或重启进程。

### ❓ `interval` 策略一直不触发

检查 cron 表达式：

```python
from apscheduler.triggers.cron import CronTrigger
CronTrigger.from_crontab("*/15 * * * *")  # 合法返回对象，非法抛异常
```

非法时会降级为 `IntervalTrigger(minutes=30)`。

### ❓ K 线 4h 周期实际触发在哪个时刻

`kline_close` 默认映射为 `0 */4 * * *`（UTC 0/4/8/12/16/20 时整点）。不同交易所可能按 UTC 时区或本地时区对齐 K 线，如果关注精确收盘时刻，建议切 `ccxt.pro` WebSocket。

---

## 交易

### ❓ Paper 模式余额不变

排查：
1. AI 输出的 `size_quote` 是 0？（HOLD 或保守）
2. 风控拒绝？查 `decision_logs.risk_passed`
3. `dry_run=true`？

### ❓ Real 模式报 `Insufficient margin`

- 账户余额不足
- 或杠杆未预先设置（在交易所端设置 `cross` 模式 + 对应杠杆）

### ❓ Real 止损挂单失败

当前 [`place_stop_orders`](../backend/app/core/trader/real.py) 使用 Binance 风格的 `STOP_MARKET`。其他交易所 API 差异较大：

- OKX：`ordType: "conditional"`
- Bybit：`triggerBy: LastPrice`

需要在 Provider 层做适配。暂时可在交易所 APP 手动挂止损。

---

## 数据库

### ❓ SQLite `database is locked`

并发写太多。降低调度频率，或切 PostgreSQL：

```bash
uv add asyncpg
# .env:
DATABASE_URL=postgresql+asyncpg://user:pass@host/db
```

### ❓ 误删了 `quant.db`

下次启动会自动重建表 + 插入示例策略，但历史决策日志永久丢失。备份策略见 [Deployment](./Deployment.md#备份)。

---

## 前端

### ❓ 页面一片空白 / 404

Nuxt 4 要求页面在 `app/pages/` 下。确认路径正确。

### ❓ `defineNuxtConfig is not defined`

`nuxt.config.ts` 需放在 `frontend/` 根目录（不是 `frontend/app/` 下）。

---

## AI 成本控制

### ❓ 账单爆了怎么办

1. 改 `timeframe`：`15m` → `1h` 或 `4h`
2. 切 `gpt-4o-mini`（比 `gpt-4o` 便宜 10 倍）
3. 在 `services/strategy_runner.py` 降低 `dataframe_to_prompt_slice(df, N)` 里的 N
4. 禁用暂时不用的策略（`strategies.enabled = false`）

### ❓ 想记录每次调用 Token / 成本

当前 `decision_logs` 未记录 tokens。扩展方法：

```python
# openai_provider.py
resp, raw = await self._client.chat.completions.create_with_completion(...)
# raw.usage.total_tokens 可拿
```

把 `total_tokens` 存进 `decision_logs.extra_json`（需添加字段）。

---

## 其它

### ❓ 如何切换到中文模型 / 国产模型

用 OpenRouter 接入任意模型，或自行实现 Provider：

```python
# 通义千问示例
import dashscope
class QwenProvider(AIProvider):
    async def decide(self, system, user) -> Decision:
        resp = dashscope.Generation.call(
            model="qwen-max",
            messages=[{"role":"system","content":system},
                      {"role":"user","content":user}],
            result_format="message",
            response_format={"type": "json_object"},
        )
        return Decision.model_validate_json(resp.output.choices[0].message.content)
```

### ❓ 能做现货 + 合约混合策略吗

可以，但需要一个策略管一个标的。两个策略分别绑 `default_type=spot` 和 `default_type=swap` 的 exchange_account 即可。

### ❓ 想做多交易对组合策略

修改 `strategy_runner.py`，把 `strategy.symbol` 改成列表，循环拉 K 线拼到 prompt，AI 返回一组决策。这是进阶改造，需要同步修改 `Decision` 模型为 `list[Decision]`。

### ❓ 如何让 AI 参考持仓信息

在 `run_strategy_once` 的 `ctx` 字典里加入当前持仓：

```python
positions = get_current_positions(exchange, strategy.symbol)
ctx["positions"] = json.dumps(positions, ensure_ascii=False)
```

然后提示词里用 `{{ positions }}`。
