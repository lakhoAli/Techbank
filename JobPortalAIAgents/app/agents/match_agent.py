"""Backward-compatible exports for the AI matching module."""

from app.ai_matching.agents.match_agent import (
    CORE_SKILLS,
    NICE_TO_HAVE_SKILLS,
    SENIORITY_PATTERNS,
    SENIORITY_SCORES,
    SKILL_CONFIG,
    SKILL_PATTERNS,
    TARGET_ROLE_PATTERNS,
    TRACKER_COMPANY_BOOST,
    MatchAgent,
    SkillConfig,
    contains_any,
)

__all__ = [
    "CORE_SKILLS",
    "NICE_TO_HAVE_SKILLS",
    "SENIORITY_PATTERNS",
    "SENIORITY_SCORES",
    "SKILL_CONFIG",
    "SKILL_PATTERNS",
    "TARGET_ROLE_PATTERNS",
    "TRACKER_COMPANY_BOOST",
    "MatchAgent",
    "SkillConfig",
    "contains_any",
]
