"""交易所 / AI 配置、模式。"""

from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.config import Settings, get_settings
from app.core.security.crypto import encrypt_text
from app.db.models import AIProviderRow, ExchangeAccount

from fastapi import APIRouter, Depends


router = APIRouter(prefix="/api/settings", tags=["settings"])


class ExchangeIn(BaseModel):
    name: str
    exchange_id: str
    api_key: str
    secret: str
    password: str | None = None
    sandbox: bool = False
    default_type: str = "swap"


class AIIn(BaseModel):
    name: str
    provider: str
    api_key: str
    model: str


@router.get("/summary")
async def summary(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "default_trading_mode": settings.default_trading_mode,
        "default_exchange_id": settings.default_exchange_id,
        "has_openai": bool(settings.openai_api_key),
        "has_anthropic": bool(settings.anthropic_api_key),
        "has_openrouter": bool(settings.openrouter_api_key),
    }


@router.post("/exchange")
async def add_exchange(body: ExchangeIn, session: AsyncSession = Depends(get_db)) -> dict:
    settings = get_settings()
    row = ExchangeAccount(
        name=body.name,
        exchange_id=body.exchange_id,
        api_key_enc=encrypt_text(body.api_key, settings.secret_key),
        secret_enc=encrypt_text(body.secret, settings.secret_key),
        password_enc=encrypt_text(body.password, settings.secret_key) if body.password else None,
        sandbox=body.sandbox,
        default_type=body.default_type,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return {"id": row.id, "name": row.name}


@router.post("/ai")
async def add_ai(body: AIIn, session: AsyncSession = Depends(get_db)) -> dict:
    settings = get_settings()
    row = AIProviderRow(
        name=body.name,
        provider=body.provider,
        api_key_enc=encrypt_text(body.api_key, settings.secret_key),
        model=body.model,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return {"id": row.id, "name": row.name}


@router.get("/exchanges")
async def list_exchanges(session: AsyncSession = Depends(get_db)) -> list[dict]:
    r = await session.execute(select(ExchangeAccount))
    rows = r.scalars().all()
    return [{"id": x.id, "name": x.name, "exchange_id": x.exchange_id} for x in rows]


@router.get("/ai-providers")
async def list_ai(session: AsyncSession = Depends(get_db)) -> list[dict]:
    r = await session.execute(select(AIProviderRow))
    rows = r.scalars().all()
    return [{"id": x.id, "name": x.name, "provider": x.provider, "model": x.model} for x in rows]
