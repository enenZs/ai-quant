"""应用配置（环境变量 + .env）。"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Quant"
    debug: bool = False
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/quant.db",
        description="SQLAlchemy 异步数据库 URL",
    )
    secret_key: str = Field(
        default="change-me-in-production-use-long-random-string",
        description="JWT / 加密派生用密钥",
    )
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"])
    static_dir: Path | None = Field(default=None, description="前端静态文件目录（可选）")

    # 交易所默认（CCXT id，如 binance）
    default_exchange_id: str = "binance"
    default_trading_mode: str = Field(default="paper", pattern="^(paper|real)$")

    # AI（可在 DB 覆盖）
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-5-sonnet-20241022"
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openai/gpt-4o-mini"

    # Telegram 通知（可选）
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
