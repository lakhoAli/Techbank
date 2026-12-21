"""Shared agent infrastructure: LLM client, JSON parsing, profile helpers.

Every agent has two execution modes:
* ``llm``       - calls a configured OpenAI-compatible chat model.
* ``heuristic`` - deterministic offline logic used when no LLM is configured
  or an LLM call fails. The portal is fully functional without an API key.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Optional

from app.config import Settings
from app.models import CandidateProfile
from app.net import build_verify_setting
from app.services.safety import redact_pii

logger = logging.getLogger(__name__)


def profile_to_dict(profile: CandidateProfile) -> Dict[str, Any]:
    """Serialize the profile for LLM prompts.

    PII (emails, phone numbers) is redacted before anything leaves the
    machine towards an LLM provider. The candidate name is kept so letters
    and analyses remain personalized.
    """
    return {
        "name": profile.name,
        "current_title": profile.current_title,
        "headline": profile.headline,
        "location": profile.location,
        "years_experience": profile.years_experience,
        "experience_summary": redact_pii(profile.experience_summary or ""),
        "core_skills": profile.core_skills,
        "leadership_skills": profile.leadership_skills,
        "target_roles": profile.target_roles,
        "key_achievements": [redact_pii(item) for item in profile.key_achievements],
    }


class BaseAgent:
    """Base class for all agents."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = None
        if settings.llm_enabled:
            try:
                import httpx
                from openai import AsyncOpenAI

                self._client = AsyncOpenAI(
                    api_key=settings.LLM_API_KEY,
                    base_url=settings.LLM_BASE_URL,
                    timeout=settings.REQUEST_TIMEOUT + 55.0,
                    http_client=httpx.AsyncClient(
                        verify=build_verify_setting(settings.VERIFY_SSL),
                        timeout=settings.REQUEST_TIMEOUT + 55.0,
                    ),
                )
            except Exception as exc:
                logger.warning(
                    "LLM client unavailable (%s). Falling back to heuristic mode.", exc
                )

    @property
    def llm_enabled(self) -> bool:
        return self._client is not None

    @property
    def mode(self) -> str:
        return "llm" if self.llm_enabled else "heuristic"

    async def _llm_json(
        self, system_prompt: str, user_prompt: str, max_tokens: int = 3500
    ) -> Optional[Dict[str, Any]]:
        """Call the LLM and parse a JSON object from the response.

        Returns None when the LLM is disabled or the call/parse fails, so
        callers can fall back to heuristic mode.
        """
        if not self.llm_enabled:
            return None
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        attempts = [{"response_format": {"type": "json_object"}}, {}]
        # Fallback chain: primary model first, then LLM_FALLBACK_MODEL if set.
        models = [self.settings.LLM_MODEL]
        fallback = self.settings.LLM_FALLBACK_MODEL.strip()
        if fallback and fallback != self.settings.LLM_MODEL:
            models.append(fallback)
        for model in models:
            for kwargs in attempts:
                try:
                    response = await self._client.chat.completions.create(  # type: ignore[union-attr]
                        model=model,
                        messages=messages,
                        temperature=0.2,
                        max_tokens=max_tokens,
                        **kwargs,
                    )
                    content = response.choices[0].message.content or ""
                    parsed = self._extract_json(content)
                    if parsed is not None:
                        return parsed
                except Exception as exc:
                    logger.warning("LLM call failed (%s): %s", model, exc)
        return None

    @staticmethod
    def _extract_json(text: str) -> Optional[Dict[str, Any]]:
        """Parse JSON from an LLM response, tolerating markdown fences and prose."""
        if not text:
            return None
        text = text.strip()
        fenced = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        fenced = re.sub(r"\s*```$", "", fenced).strip()
        for candidate in (fenced, text):
            try:
                result = json.loads(candidate)
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                continue
        # Fall back to the first balanced {...} block.
        start = text.find("{")
        while start != -1:
            depth = 0
            for index in range(start, len(text)):
                char = text[index]
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        candidate = text[start : index + 1]
                        try:
                            result = json.loads(candidate)
                            if isinstance(result, dict):
                                return result
                        except json.JSONDecodeError:
                            break
            start = text.find("{", start + 1)
        return None
