"""Telegram Bot 通知（可选）。"""

from __future__ import annotations

import httpx

from app.config import Settings


async def send_telegram(settings: Settings, text: str) -> bool:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return False
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(
            url,
            json={"chat_id": settings.telegram_chat_id, "text": text[:4000]},
        )
        return r.is_success
