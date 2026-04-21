# 策略与提示词编写

策略 = **数据采样参数 + 提示词模板 + 触发器 + 风控参数**。本文介绍如何把一个想法变成可运行的策略。

## 策略字段（`strategies` 表）

| 字段 | 含义 | 示例 |
|------|------|------|
| `name` | 显示名 | `BTC 4h 趋势跟随` |
| `symbol` | CCXT 格式交易对 | `BTC/USDT:USDT`（永续） / `BTC/USDT`（现货） |
| `timeframe` | K 线周期 | `1m` `5m` `15m` `1h` `4h` `1d` |
| `system_prompt` | 系统提示词（留空用内置） | 见下文 |
| `user_prompt_template` | 用户提示词（Jinja2 模板） | 见下文 |
| `trigger_type` | 触发器类型 | `interval` / `kline_close` / `event` |
| `trigger_config` | 触发器参数 JSON | `{"cron": "0 */4 * * *"}` |
| `min_confidence` | 低于此阈值降级为 HOLD | `0.6` |
| `max_size_quote` | 单笔名义金额上限（计价货币） | `500` |
| `enabled` | 是否启用 | `true` |
| `exchange_account_id` | 绑定交易所（可空，空则用 `.env` 默认） | `1` |
| `ai_provider_id` | 绑定 AI Provider（可空） | `1` |

## 提示词模板变量

`user_prompt_template` 通过 Jinja2 渲染，可用的上下文变量：

| 变量 | 类型 | 内容 |
|------|------|------|
| `{{ symbol }}` | str | 策略绑定的交易对 |
| `{{ timeframe }}` | str | K 线周期 |
| `{{ klines }}` | str | 最近 24 根 K 线 + 指标（RSI/MACD/BBands）格式化表格 |
| `{{ indicators_note }}` | str | 固定说明文本（指标列解释） |

扩展变量需要修改 [`services/strategy_runner.py`](../backend/app/services/strategy_runner.py#L99-L104) 的 `ctx` 字典。

## 内置系统提示词

定义于 [`core/strategy/template.py`](../backend/app/core/strategy/template.py)：

```
你是加密货币量化交易助手。必须严格根据用户给出的 K 线与指标数据输出交易决策。
只输出结构化字段，不要输出多余解释（由系统解析）。
若信号不明确，action 应为 hold，confidence 应偏低。
```

由于走 `instructor` 的结构化输出，AI 会被自动强制按 Pydantic `Decision` 模型响应，无需在提示词里重复写 JSON 格式说明。

## 决策 Schema（AI 输出）

AI 实际输出的字段见 [`core/decision/models.py`](../backend/app/core/decision/models.py)：

```python
class Action(str, Enum):
    OPEN_LONG = "open_long"
    OPEN_SHORT = "open_short"
    CLOSE = "close"
    ADJUST = "adjust"
    HOLD = "hold"

class Decision(BaseModel):
    action: Action
    symbol: str
    size_quote: float = 0       # 下单名义金额（USDT）
    leverage: int = 1           # 1-125
    stop_loss: float | None
    take_profit: float | None
    confidence: float           # 0-1
    reason: str                 # 简要理由
```

## 策略示例

### 示例 1：保守的趋势跟随（BTC 4h）

**user_prompt_template**

```jinja
交易对：{{ symbol }}，周期 {{ timeframe }}。

最近 K 线与指标：
{{ klines }}

分析框架：
1. 判断当前 4H 级别趋势方向（上升 / 下降 / 震荡）
2. 结合 MACD 金叉死叉、RSI 是否超买超卖
3. 布林带位置（靠上轨、靠下轨、收口）

仓位策略：
- 仅在趋势明确且多指标共振时开仓（confidence ≥ 0.7）
- 开仓必填止损（距入场价 1.5%）与止盈（3%）
- 震荡行情一律 HOLD
- 单笔 size_quote 不超过 200 USDT
```

**trigger_config**：`{"cron": "0 */4 * * *"}`

### 示例 2：反转抄底（ETH 1h，event 模式）

**user_prompt_template**

```jinja
交易对：{{ symbol }}，周期 {{ timeframe }}。

K 线与指标：
{{ klines }}

只关注：
- RSI < 30 且收出下影线长于实体 2 倍以上
- 量能较前 5 根均量放大 1.5 倍

满足 → open_long，size_quote=100，stop_loss=最近低点-0.5%，take_profit=+3%
不满足 → hold
```

**trigger_type**：`event`、**trigger_config**：`{"poll_minutes": 5}`

## 调试策略

### 1. 手动 dry-run

前端策略页勾选 Dry-run 运行，或：

```bash
curl -X POST 'http://127.0.0.1:8000/api/strategies/1/run?dry_run=true'
```

### 2. CLI

```bash
cd backend
uv run ai-quant run-once --strategy-id 1 --dry-run
```

### 3. 查看完整 prompt / response

`decision_logs` 表保留了每次 AI 调用的 `prompt_system` / `prompt_user` / `response_json`，可用 SQLite 工具直接查看：

```bash
sqlite3 backend/data/quant.db \
  "SELECT id, parsed_action, confidence, length(prompt_user) FROM decision_logs ORDER BY id DESC LIMIT 5"
```

## 常见陷阱

1. **K 线不够**：`fetch_ohlcv` 默认拉 120 根，但初期交易对可能返回少量数据，策略需要容忍空指标
2. **交易对格式**：永续合约用 `BTC/USDT:USDT`（冒号后缀是结算币），现货用 `BTC/USDT`
3. **confidence 过低**：默认 `min_confidence=0.5`，AI 输出 0.4 会被风控降级为"未执行"，建议为每个策略明确调参
4. **HOLD 不是错误**：HOLD 表示"观望"，会写入 `decision_logs` 但不下单，这是正常行为
5. **Jinja2 严格未定义**：模板里引用了不存在变量会抛异常，建议只用内置四个变量，或修改 `strategy_runner` 扩展 `ctx`

## 进阶：自定义指标

[`core/market/indicators.py`](../backend/app/core/market/indicators.py) 的 `add_common_indicators` 只加了 RSI / MACD / BBands。自定义例子：

```python
def add_common_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["rsi_14"] = ta.rsi(df["close"], length=14)
    df["ema_20"] = ta.ema(df["close"], length=20)
    df["ema_50"] = ta.ema(df["close"], length=50)
    df["atr_14"] = ta.atr(df["high"], df["low"], df["close"], length=14)
    # ...
    return df
```

完整指标列表参考 [pandas-ta 文档](https://github.com/twopirllc/pandas-ta)。
