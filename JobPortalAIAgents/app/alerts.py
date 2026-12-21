"""Alert delivery: email (SMTP) and/or Telegram.

Alerts are *recommendations only* - they notify you about strong new matches;
they never act on any job board. All credentials come from .env.
"""

from __future__ import annotations

import asyncio
import logging
import smtplib
from email.mime.text import MIMEText
from typing import Optional

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class AlertSender:
    """Sends alert messages via configured channels (best effort)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def email_configured(self) -> bool:
        s = self.settings
        return bool(s.ALERT_EMAIL_TO and s.SMTP_HOST and s.SMTP_FROM)

    @property
    def telegram_configured(self) -> bool:
        s = self.settings
        return bool(s.TELEGRAM_BOT_TOKEN and s.TELEGRAM_CHAT_ID)

    @property
    def configured(self) -> bool:
        return self.email_configured or self.telegram_configured

    async def send(self, subject: str, body: str) -> dict:
        """Send via every configured channel. Returns a per-channel report."""
        results: dict = {"email": None, "telegram": None}
        if self.email_configured:
            results["email"] = await self._send_email(subject, body)
        if self.telegram_configured:
            results["telegram"] = await self._send_telegram(f"*{subject}*\n\n{body}")
        if not self.configured:
            logger.info("No alert channel configured; alert logged only: %s", subject)
        return results

    async def _send_email(self, subject: str, body: str) -> Optional[str]:
        s = self.settings

        def _deliver() -> None:
            message = MIMEText(body, "plain", "utf-8")
            message["Subject"] = subject
            message["From"] = s.SMTP_FROM
            message["To"] = s.ALERT_EMAIL_TO
            if s.SMTP_PORT == 465:
                server = smtplib.SMTP_SSL(s.SMTP_HOST, s.SMTP_PORT, timeout=20)
            else:
                server = smtplib.SMTP(s.SMTP_HOST, s.SMTP_PORT, timeout=20)
                server.starttls()
            try:
                if s.SMTP_USER:
                    server.login(s.SMTP_USER, s.SMTP_PASSWORD)
                server.sendmail(s.SMTP_FROM, [s.ALERT_EMAIL_TO], message.as_string())
            finally:
                server.quit()

        try:
            await asyncio.to_thread(_deliver)
            logger.info("Alert email sent to %s", s.ALERT_EMAIL_TO)
            return "sent"
        except Exception as exc:
            logger.warning("Alert email failed: %s", exc)
            return f"failed: {exc}"

    async def _send_telegram(self, text: str) -> Optional[str]:
        s = self.settings
        url = f"https://api.telegram.org/bot{s.TELEGRAM_BOT_TOKEN}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(
                    url,
                    json={
                        "chat_id": s.TELEGRAM_CHAT_ID,
                        "text": text[:4000],
                        "parse_mode": "Markdown",
                    },
                )
                response.raise_for_status()
            logger.info("Telegram alert sent to chat %s", s.TELEGRAM_CHAT_ID)
            return "sent"
        except Exception as exc:
            logger.warning("Telegram alert failed: %s", exc)
            return f"failed: {exc}"
