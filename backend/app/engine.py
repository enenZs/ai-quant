"""调度引擎：APScheduler + 策略触发。"""

from __future__ import annotations

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.broadcast import hub
from app.config import get_settings
from app.core.notify.telegram import send_telegram
from app.db.models import Strategy, TriggerType
from app.db.session import async_session_factory
from app.services.strategy_runner import run_strategy_once

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def _cron_from_timeframe(tf: str) -> str | None:
    m = {
        "1m": "* * * * *",
        "5m": "*/5 * * * *",
        "15m": "*/15 * * * *",
        "1h": "0 * * * *",
        "4h": "0 */4 * * *",
        "1d": "0 0 * * *",
    }
    return m.get(tf)


async def _run_strategy_job(strategy_id: int) -> None:
    settings = get_settings()
    async with async_session_factory() as session:
        strat = await session.get(Strategy, strategy_id)
        if not strat or not strat.enabled:
            return
        try:
            result = await run_strategy_once(
                session,
                settings,
                strat,
                dry_run=False,
                trading_mode=settings.default_trading_mode,
            )
            await hub.publish({"type": "decision", "strategy_id": strategy_id, "result": result})
            action = (result.get("decision") or {}).get("action", "")
            await send_telegram(settings, f"策略 {strat.name} 执行完成: {action}")
        except Exception:
            logger.exception("策略执行失败 sid=%s", strategy_id)
            await send_telegram(settings, f"策略执行失败 id={strategy_id}")


async def reload_jobs(session: AsyncSession) -> None:
    """加载/刷新调度任务。"""
    for j in list(scheduler.get_jobs()):
        scheduler.remove_job(j.id)

    r = await session.execute(select(Strategy).where(Strategy.enabled == True))  # noqa: E712
    strategies = list(r.scalars().all())
    for s in strategies:
        job_id = f"strategy-{s.id}"
        cfg = s.trigger_config or {}
        try:
            if s.trigger_type == TriggerType.INTERVAL.value:
                cron = cfg.get("cron") or "*/30 * * * *"
                trigger = CronTrigger.from_crontab(cron)
            elif s.trigger_type == TriggerType.KLINE_CLOSE.value:
                cron = cfg.get("cron") or _cron_from_timeframe(s.timeframe) or "0 * * * *"
                trigger = CronTrigger.from_crontab(cron)
            elif s.trigger_type == TriggerType.EVENT.value:
                minutes = int(cfg.get("poll_minutes", 5))
                trigger = IntervalTrigger(minutes=minutes)
            else:
                trigger = IntervalTrigger(minutes=30)
        except Exception:
            trigger = IntervalTrigger(minutes=30)

        scheduler.add_job(
            _run_strategy_job,
            trigger,
            args=[s.id],
            id=job_id,
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )


def start_scheduler() -> None:
    if not scheduler.running:
        scheduler.start()


def shutdown_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
