"""命令行：一次性执行策略、初始化数据库。"""

from __future__ import annotations

import asyncio
import json

import typer

from app.config import get_settings
from app.db.session import async_session_factory, init_db
from app.db.models import Strategy
from app.services.strategy_runner import ensure_sample_strategy, run_strategy_once

typer_app = typer.Typer(no_args_is_help=True)


@typer_app.command("run-once")
def run_once(
    strategy_id: int = typer.Option(1, help="策略 ID"),
    dry_run: bool = typer.Option(True, help="True 则只生成决策不下单"),
) -> None:
    """执行一次策略（拉 K 线 -> AI -> 风控 -> 可选下单）。"""

    async def _main() -> None:
        await init_db()
        settings = get_settings()
        async with async_session_factory() as session:
            await ensure_sample_strategy(session)
            strat = await session.get(Strategy, strategy_id)
            if not strat:
                typer.echo(typer.style("策略不存在", fg=typer.colors.RED))
                raise typer.Exit(1)
            result = await run_strategy_once(
                session,
                settings,
                strat,
                dry_run=dry_run,
                trading_mode=settings.default_trading_mode,
            )
        typer.echo(json.dumps(result, ensure_ascii=False, indent=2))

    asyncio.run(_main())


@typer_app.command("init-db")
def init_db_cmd() -> None:
    """仅创建数据库表。"""

    async def _main() -> None:
        await init_db()
        async with async_session_factory() as session:
            await ensure_sample_strategy(session)

    asyncio.run(_main())
    typer.echo("数据库已初始化")


# typer 入口名需为 app，供 pyproject scripts 引用
app = typer_app
