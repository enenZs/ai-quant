# 风控闸门

所有决策从 AI 出来到 Trader 执行之间，必须经过 [`RiskGate.check()`](../backend/app/core/risk/gates.py)。失败或降级的决策不会下单。

## RiskConfig 字段

| 字段 | 默认 | 含义 |
|------|------|------|
| `min_confidence` | 0.55 | AI 置信度阈值，低于此值直接拒绝 |
| `max_size_quote` | 10,000 | 单笔名义金额上限（USDT） |
| `max_total_exposure_quote` | 50,000 | 总持仓敞口上限 |
| `allow_open` | true | 是否允许开仓（熔断时切 false） |

`min_confidence` 和 `max_size_quote` 可按策略独立设置（`strategies` 表字段），其余来自全局配置。

## 检查链

```mermaid
flowchart TD
    Start[Decision 进入] --> Hold{action == HOLD?}
    Hold -->|是| Pass1[通过]
    Hold -->|否| Conf{confidence ≥ min_confidence?}
    Conf -->|否| Reject1[拒绝: 置信度不足]
    Conf -->|是| Open{is OPEN_*?}
    Open -->|否| Pass2[通过 CLOSE/ADJUST]
    Open -->|是| AllowOpen{allow_open?}
    AllowOpen -->|否| Reject2[拒绝: 禁止开仓]
    AllowOpen -->|是| Size{size_quote ≤ max_size_quote?}
    Size -->|否| Reject3[拒绝: 单笔超限]
    Size -->|是| Total{敞口 + size ≤ max_total?}
    Total -->|否| Reject4[拒绝: 总敞口超限]
    Total -->|是| Pass3[通过]
```

## 失败后的行为

当 `RiskGate.check` 返回 `(False, reason)`：

- `decision_logs.risk_passed = false`
- `decision_logs.execution_message = reason`
- `executed = false`
- 前端决策页的"风控"列显示红色"拒绝"
- **不会下单**，也不会写 `orders` 表

## HOLD 降级策略

当前实现：AI 返回 HOLD 会直接跳过 Trader（不触发风控），这是"观望"语义。

如果未来希望把"低置信度"也显式映射为 HOLD（而不是拒绝），可以在 `strategy_runner.py` 添加：

```python
if decision.confidence < strategy.min_confidence:
    decision = decision.model_copy(update={"action": Action.HOLD})
```

## 建议的生产风控叠加（路线图）

现有 `RiskGate` 较基础。推荐按需补齐：

### 1. 每日亏损熔断

```python
async def daily_loss_circuit_breaker(session, threshold_quote=-500):
    today_pnl = await ...  # SUM(orders PnL) where date = today
    if today_pnl < threshold_quote:
        config.allow_open = False
```

### 2. 冷却期

同标的 N 分钟内不重复开仓：

```python
async def cooldown(session, symbol, minutes=30):
    last = await session.execute(
        select(DecisionLog)
          .where(DecisionLog.parsed_action.in_(["open_long","open_short"]))
          .order_by(DecisionLog.id.desc()).limit(1)
    )
    if last and (now - last.created_at).minutes < minutes:
        return False, "冷却期"
```

### 3. 黑白名单

`RiskConfig` 加 `blacklist_symbols: set[str]` / `whitelist_symbols`。

### 4. 止损必填

```python
if decision.action in (OPEN_LONG, OPEN_SHORT) and decision.stop_loss is None:
    return False, "必须提供止损"
```

### 5. 强制挂单（交易所端）

`RealTrader.place_stop_orders` 已实现，但未严格要求"下单成功必须挂单成功"。可以改成挂单失败则反向平仓回滚。

## 审计与合规

- 所有决策（含被拒的）都落在 `decision_logs` 表
- 所有订单（含失败的）都落在 `orders` 表
- 完整 prompt / response 留证，配合 AI 响应原文可作合规审计材料
- 交易所 Key 加密存储（Fernet），查询 API 不返回明文

## 典型被拒日志示例

```json
{
  "decision": { "action": "open_long", "confidence": 0.42, "size_quote": 500 },
  "risk_ok": false,
  "risk_message": "置信度 0.42 < 0.55",
  "dry_run": false,
  "executed": false
}
```

前端「决策日志」页可直接看到 `risk_passed = 拒绝` 标记。
