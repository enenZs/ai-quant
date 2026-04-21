# API Reference

> 完整 OpenAPI 文档：启动后端后访问 **http://127.0.0.1:8000/docs**（Swagger UI）或 **/redoc**。
>
> 下面是精简手册。

## 通用

- Base URL（默认）：`http://127.0.0.1:8000`
- 媒介类型：`application/json`
- 认证：**当前版本无鉴权**，请仅在内网 / 本机使用，或自行加反向代理 Basic Auth

## 健康

### `GET /api/health`

```json
{ "status": "ok" }
```

---

## 策略（Strategies）

### `GET /api/strategies`

返回所有策略（简略字段）。

**200 OK**
```json
[
  {
    "id": 1,
    "name": "示例 BTC 1h",
    "symbol": "BTC/USDT:USDT",
    "timeframe": "1h",
    "trigger_type": "interval",
    "enabled": true
  }
]
```

### `POST /api/strategies`

新建策略。

**请求体**
```json
{
  "name": "ETH 4h 趋势跟随",
  "symbol": "ETH/USDT:USDT",
  "timeframe": "4h",
  "system_prompt": "可选，留空用内置默认",
  "user_prompt_template": "最近 K 线：{{ klines }}。给决策。",
  "trigger_type": "kline_close",
  "trigger_config": { "cron": "0 */4 * * *" },
  "min_confidence": 0.6,
  "max_size_quote": 500,
  "enabled": true
}
```

**200 OK** 返回新增记录。

### `POST /api/strategies/{id}/run?dry_run=true`

立即执行一次策略。

| query | 类型 | 说明 |
|---|---|---|
| `dry_run` | bool | `true` 时只调用 AI 不下单 |

**200 OK**
```json
{
  "decision": {
    "action": "open_long",
    "symbol": "BTC/USDT:USDT",
    "size_quote": 100,
    "leverage": 3,
    "stop_loss": 62000,
    "take_profit": 68000,
    "confidence": 0.72,
    "reason": "..."
  },
  "risk_ok": true,
  "risk_message": "ok",
  "dry_run": false,
  "executed": true,
  "execution": "模拟开仓 long BTC/USDT:USDT @ 65123.4500 名义 100.0"
}
```

### `POST /api/strategies/engine/reload`

从数据库重新加载所有启用中的策略到 APScheduler（修改触发器 / 启停后调用）。

```json
{ "ok": true }
```

---

## 设置（Settings）

### `GET /api/settings/summary`

当前环境信息（不含 Key 明文）。

```json
{
  "default_trading_mode": "paper",
  "default_exchange_id": "binance",
  "has_openai": true,
  "has_anthropic": false,
  "has_openrouter": false
}
```

### `POST /api/settings/exchange`

新增交易所凭据（加密落库）。

```json
{
  "name": "主账户",
  "exchange_id": "binance",
  "api_key": "...",
  "secret": "...",
  "password": "仅部分交易所需要",
  "sandbox": false,
  "default_type": "swap"
}
```

### `POST /api/settings/ai`

新增 AI Provider 凭据。

```json
{
  "name": "OpenAI 主账号",
  "provider": "openai",
  "api_key": "sk-...",
  "model": "gpt-4o-mini"
}
```

`provider` 可选：`openai` / `anthropic` / `openrouter`。

### `GET /api/settings/exchanges` · `GET /api/settings/ai-providers`

列表查询（不返回 Key 明文）。

---

## 日志（Logs）

### `GET /api/decisions?limit=50`

```json
[
  {
    "id": 128,
    "strategy_id": 1,
    "parsed_action": "hold",
    "confidence": 0.4,
    "risk_passed": true,
    "executed": false,
    "execution_message": "dry_run"
  }
]
```

### `GET /api/orders?limit=50`

```json
[
  {
    "id": 12,
    "strategy_id": 1,
    "mode": "real",
    "symbol": "BTC/USDT:USDT",
    "side": "open_long",
    "status": "filled",
    "created_at": "2026-04-21T03:15:20+00:00"
  }
]
```

---

## 回测（Backtest，Phase 5 占位）

### `POST /api/backtest/simple`

```json
{
  "name": "demo",
  "symbol": "BTC/USDT:USDT",
  "timeframe": "1d",
  "limit": 180
}
```

**返回买入持有基准收益**：

```json
{
  "id": 3,
  "metrics": {
    "buy_hold_return": 0.18,
    "bars": 180,
    "start": "2025-10-23T00:00:00+00:00",
    "end": "2026-04-21T00:00:00+00:00"
  }
}
```

---

## WebSocket

### `WS /ws`

只需连接，无需发送任何消息。服务端在以下时机广播事件：

- 策略由调度器或手动触发执行完成
- 载荷示例：

```json
{
  "type": "decision",
  "strategy_id": 1,
  "result": {
    "decision": { "...": "Decision 全字段" },
    "risk_ok": true,
    "executed": true
  }
}
```

前端示例见 [Frontend-Overview · useDecisionStream](./Frontend-Overview.md#usedecisionstream---websocket)。

---

## 错误返回

FastAPI 默认错误结构：

```json
{ "detail": "strategy not found" }
```

常见状态码：

| 状态 | 场景 |
|------|------|
| 404 | 策略 / 资源不存在 |
| 422 | 请求体校验失败（Pydantic） |
| 500 | 内部异常（查后端日志） |
