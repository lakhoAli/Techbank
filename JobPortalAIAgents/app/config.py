
"""
Central application configuration.

Values are loaded from environment variables and optionally
from a .env file in the project root.

The application supports:
- LLM and AI agents
- Job-board integrations
- SQLite and PostgreSQL database configuration
- Authentication and OIDC
- Redis and Celery
- Scheduled ingestion and saved-search refresh
- Email and Telegram alerts
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


# ---------------------------------------------------------
# Environment and application paths
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

# Existing SQLite database path.
DB_PATH = Path(
    os.getenv(
        "DATABASE_PATH",
        str(DATA_DIR / "tracker.db"),
    )
)

RESUME_PDF_PATH = BASE_DIR / "inayatalilakho.pdf"


# ---------------------------------------------------------
# Application settings
# ---------------------------------------------------------

class Settings(BaseSettings):
    """Central settings for the Job Portal application."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # -----------------------------------------------------
    # Application
    # -----------------------------------------------------

    APP_NAME: str = "Job Portal AI Agents"
    APP_VERSION: str = "1.0.0"

    # -----------------------------------------------------
    # Database
    # -----------------------------------------------------

    DATABASE_URL: str = (
        f"sqlite:///{DB_PATH.as_posix()}"
    )

    # -----------------------------------------------------
    # LLM / AI configuration
    # -----------------------------------------------------

    LLM_API_KEY: str = os.getenv(
        "LLM_API_KEY",
        os.getenv("OPENAI_API_KEY", ""),
    )

    LLM_BASE_URL: str = "https://api.openai.com/v1"

    LLM_MODEL: str = "gpt-4o-mini"

    LLM_FALLBACK_MODEL: str = ""

    LLM_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # -----------------------------------------------------
    # Job board APIs
    # -----------------------------------------------------

    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""
    ADZUNA_COUNTRY: str = "us"

    JOOBLE_API_KEY: str = ""

    USAJOBS_API_KEY: str = ""
    USAJOBS_USER_AGENT: str = ""

    REED_API_KEY: str = ""

    HIMALAYAS_API_KEY: str = ""

    # -----------------------------------------------------
    # Company career-page integrations
    # -----------------------------------------------------

    GREENHOUSE_BOARDS: str = ""
    GREENHOUSE_BOARD_TOKENS: str = ""

    LEVER_COMPANIES: str = ""
    LEVER_SITE_TOKENS: str = ""
    LEVER_EU: bool = False

    ALLOW_REMOTIVE: bool = False

    # -----------------------------------------------------
    # Networking
    # -----------------------------------------------------

    REQUEST_TIMEOUT: float = 25.0

    VERIFY_SSL: bool = True

    USER_AGENT: str = (
        "JobPortalAIAgents/1.0 "
        "(personal job-search assistant)"
    )

    # -----------------------------------------------------
    # Authentication / OIDC
    # -----------------------------------------------------

    OIDC_ISSUER: str = ""

    OIDC_AUDIENCE: str = "global-job-tracker"

    OIDC_JWKS_URL: str = ""

    OIDC_ALGORITHMS: str = "RS256"

    # -----------------------------------------------------
    # CORS
    # -----------------------------------------------------

    CORS_ORIGINS: str = "http://localhost:4200"

    # -----------------------------------------------------
    # Redis / Celery
    # -----------------------------------------------------

    REDIS_URL: str = "redis://localhost:6379/0"

    INGESTION_RETRY_MAX: int = 3

    # -----------------------------------------------------
    # External job ingestion
    # -----------------------------------------------------

    SCHEDULER_ENABLED: bool = False

    INGESTION_INTERVAL_MINUTES: int = 360

    INGESTION_MAX_PAGES: int = 2

    INGESTION_KEYWORD: str = "developer"

    INGESTION_COUNTRY_CODE: str = ""

    INGESTION_MAX_RESULTS: int = 100

    JOB_STALE_DAYS: int = 30

    # -----------------------------------------------------
    # Saved-search refresh and alerts
    # -----------------------------------------------------

    REFRESH_HOURS: float = 0.0

    ALERT_SCORE_THRESHOLD: float = 8.0

    ALERT_EMAIL_TO: str = ""

    # -----------------------------------------------------
    # SMTP email
    # -----------------------------------------------------

    SMTP_HOST: str = ""

    SMTP_PORT: int = 587

    SMTP_USER: str = ""

    SMTP_PASSWORD: str = ""

    SMTP_FROM: str = ""

    # -----------------------------------------------------
    # Telegram notifications
    # -----------------------------------------------------

    TELEGRAM_BOT_TOKEN: str = ""

    TELEGRAM_CHAT_ID: str = ""

    # -----------------------------------------------------
    # Content limits
    # -----------------------------------------------------

    MAX_DESCRIPTION_CHARS: int = 6000

    MAX_RESUME_CHARS: int = 9000

    # -----------------------------------------------------
    # Computed properties
    # -----------------------------------------------------

    @property
    def llm_enabled(self) -> bool:
        return bool(self.LLM_API_KEY.strip())

    @property
    def adzuna_enabled(self) -> bool:
        return bool(
            self.ADZUNA_APP_ID.strip()
            and self.ADZUNA_APP_KEY.strip()
        )


# ---------------------------------------------------------
# Cached settings instance
# ---------------------------------------------------------

@lru_cache(maxsize=1)
def settings() -> Settings:
    """Return the cached application settings."""
    return Settings()
