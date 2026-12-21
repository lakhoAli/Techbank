"""Application configuration.

Values are read from environment variables (optionally via a `.env` file in
the project root). The application is fully functional without any API keys -
all agents fall back to deterministic heuristic mode.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "tracker.db"
RESUME_PDF_PATH = BASE_DIR / "inayatalilakho.pdf"


class Settings:
    """Central settings for the Job Portal AI Agents application."""

    APP_NAME: str = "Job Portal AI Agents"
    APP_VERSION: str = "1.0.0"

    # --- LLM (any OpenAI-compatible endpoint). Empty key => heuristic mode. ---
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", os.getenv("OPENAI_API_KEY", ""))
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    # Optional fallback model used when the primary model fails.
    LLM_FALLBACK_MODEL: str = os.getenv("LLM_FALLBACK_MODEL", "")
    # Embedding model for semantic matching (used only in LLM mode).
    LLM_EMBEDDING_MODEL: str = os.getenv("LLM_EMBEDDING_MODEL", "text-embedding-3-small")

    # --- Adzuna job board (optional, free keys: https://developer.adzuna.com). ---
    ADZUNA_APP_ID: str = os.getenv("ADZUNA_APP_ID", "")
    ADZUNA_APP_KEY: str = os.getenv("ADZUNA_APP_KEY", "")
    ADZUNA_COUNTRY: str = os.getenv("ADZUNA_COUNTRY", "us")

    # --- Company career-page boards (comma-separated overrides). ---
    GREENHOUSE_BOARDS: str = os.getenv("GREENHOUSE_BOARDS", "")
    LEVER_COMPANIES: str = os.getenv("LEVER_COMPANIES", "")

    # --- Networking ---
    REQUEST_TIMEOUT: float = float(os.getenv("REQUEST_TIMEOUT", "25"))
    # Set to "false" only on locked-down networks where the corporate proxy
    # CA cannot be trusted even via the OS certificate store.
    VERIFY_SSL: str = os.getenv("VERIFY_SSL", "true")
    USER_AGENT: str = "JobPortalAIAgents/1.0 (personal job-search assistant)"

    # --- Scheduled auto-refresh & alerts (all optional) ---
    # REFRESH_HOURS=0 disables the background refresh loop.
    REFRESH_HOURS: float = float(os.getenv("REFRESH_HOURS", "0"))
    ALERT_SCORE_THRESHOLD: float = float(os.getenv("ALERT_SCORE_THRESHOLD", "8"))
    ALERT_EMAIL_TO: str = os.getenv("ALERT_EMAIL_TO", "")
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "")
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

    # --- Content limits ---
    MAX_DESCRIPTION_CHARS: int = 6000
    MAX_RESUME_CHARS: int = 9000

    @property
    def llm_enabled(self) -> bool:
        return bool(self.LLM_API_KEY.strip())

    @property
    def adzuna_enabled(self) -> bool:
        return bool(self.ADZUNA_APP_ID.strip() and self.ADZUNA_APP_KEY.strip())
