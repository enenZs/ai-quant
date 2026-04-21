# 交易模式（Paper vs Real）

系统有两种交易模式，统一通过 [`Trader`](../backend/app/core/trader/base.py) 抽象切换。

## 切换方式

| 范围 | 位置 | 方法 |
|------|------|------|
| 全局默认 | `.env` → `DEFAULT_TRADING_MODE` | `paper` 或 `real` |
| 单次运行 | `run_strategy_once(..., trading_mode="paper")` | 临时覆盖 |
| HTTP 手动运行 | `POST /api/strategies/1/run?dry_run=true` | `dry_run=true` 等价于"只决策不下单"（优先级最高） |

优先级：`dry_run` > `trading_mode` 参数 > `.env`

## Paper（模拟盘）

实现：[`core/trader/paper.py`](../backend/app/core/trader/paper.py)

- 本地虚拟账户 `paper_account` 表，初始余额 100,000 USDT
- 开仓：用 CCXT 当前 ticker 价 + 可配置滑点（默认 0.05%）作为成交价
- 平仓：同样用 ticker 价结算 PnL
- 手续费：可配置（默认 0.04%）
- **不对接交易所实际资金**，无法真正成交

适合场景：
- 调试策略提示词
- 让 AI 在几天~几周窗口"跑纸面"，观察胜率
- 演示与教学

限制：
- 当前版本撮合较简化，不模拟盘口深度冲击
- 不支持限价单、冰山单等高级类型
- 合约资金费率未计入 PnL

## Real（实盘）

实现：[`core/trader/real.py`](../backend/app/core/trader/real.py)

```mermaid
flowchart LR
    Decision --> Real[RealTrader.execute]
    Real -->|OPEN_*| Ticker[fetch_ticker 取当前价]
    Ticker --> Calc[size_quote / price = 数量]
    Calc --> Order[create_order market]
    Real -->|CLOSE| Pos[fetch_positions]
    Pos --> Close[reduceOnly market]
    Real -.成功.-> Stop[place_stop_orders<br/>STOP_MARKET / TP_MARKET]
```

下单逻辑：
- `OPEN_LONG` / `OPEN_SHORT`：市价单，名义金额换算成数量
- `CLOSE`：读持仓方向，以 `reduceOnly=true` 反向市价平
- 若 `decision.stop_loss` 非空：开仓成功后异步挂 STOP_MARKET（部分交易所要求特定参数名）

### 实盘接入步骤

1. 交易所后台创建 API Key
   - **仅开通交易权限**，禁用提币
   - 绑定服务器 IP 白名单
2. 在前端「设置 → 交易所」填入 Key（加密保存）
3. 为策略绑定 `exchange_account_id`（可通过 API）
4. 把 `.env` 的 `DEFAULT_TRADING_MODE` 改为 `real`（或仅在该策略 run 时传 `trading_mode=real`）
5. **先用小仓位** `max_size_quote=20` 试水

### 已知限制

- 目前 `place_stop_orders` 假定 Binance 风格的 `STOP_MARKET`；其他交易所可能参数不同，需要适配
- 杠杆设置未在下单时显式调用 `set_leverage`，需用户在交易所端预先设置，或扩展 `RealTrader`
- 做空开仓：默认假设账户是 **双向持仓**（hedge mode），部分交易所需要传 `positionSide`

## Dry-Run

`dry_run=true` 只走到 AI 决策并落库，**不调用 Trader**。记录中 `executed=false`、`execution_message='dry_run'`。

用途：
- 首次配置 Key 后冒烟测试
- 切换模型 / 修改提示词后对比输出
- CI / 自动化测试

## 三阶段灰度建议

```mermaid
flowchart LR
    A[1.Dry-Run<br/>验证 AI 输出合理] --> B[2.Paper<br/>跑 1~2 周观察 PnL]
    B --> C[3.Real 小仓<br/>max_size_quote=20~50]
    C --> D[4.扩大仓位]
```

## ExecutionResult 结构

`Trader.execute()` 返回：

```python
@dataclass
class ExecutionResult:
    success: bool
    message: str                      # 人类可读
    raw: dict[str, Any] | None = None # 交易所原始响应（real）或内部数据（paper）
```

落库到 `decision_logs.execution_message` 及 `orders.raw`。
