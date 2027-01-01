"""AI-powered candidate ↔ vacancy evaluation for TechBank Global recruiters.

Scores a candidate against a vacancy (0-10) using skill coverage, title
alignment and bonus skills - grounded strictly in the candidate's real
resume and profile (no fabrication).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


def _tokenize(text: str) -> set:
    import re

    return {
        token
        for token in re.split(r"[^a-z0-9+#.]+", (text or "").lower())
        if len(token) >= 3
    }


def evaluate_candidate_for_vacancy(
    candidate: Dict[str, Any], vacancy: Dict[str, Any]
) -> Dict[str, Any]:
    """Evaluate how well a candidate fits a vacancy.

    Returns a dict with match_score (0-10), matched/missing skills,
    title alignment and a recommendation.
    """
    skills = candidate.get("skills") or []
    haystack = " ".join(
        [
            " ".join(str(skill) for skill in skills),
            str(candidate.get("current_title") or ""),
            str(candidate.get("resume_text") or "")[:4000],
        ]
    ).lower()
    haystack_tokens = _tokenize(haystack)

    required: List[str] = vacancy.get("required_skills") or []
    nice: List[str] = vacancy.get("nice_skills") or []

    def skill_present(skill: str) -> bool:
        lowered = skill.lower().strip()
        if not lowered:
            return False
        if lowered in haystack:
            return True
        tokens = _tokenize(lowered)
        return bool(tokens) and tokens.issubset(haystack_tokens)

    matched_required = [skill for skill in required if skill_present(skill)]
    matched_nice = [skill for skill in nice if skill_present(skill)]
    missing = [skill for skill in required if skill not in matched_required]

    coverage = len(matched_required) / len(required) if required else 0.5
    nice_bonus = min(len(matched_nice) / 3.0, 1.0) if nice else 0.0

    # Title alignment: word overlap between candidate title and vacancy title.
    candidate_title = str(candidate.get("current_title") or "")
    vacancy_title = str(vacancy.get("title") or "")
    title_alignment = 0.0
    if candidate_title and vacancy_title:
        overlap = _tokenize(candidate_title) & _tokenize(vacancy_title)
        title_alignment = min(len(overlap) / 2.0, 1.0)

    score = 1.0 + coverage * 6.0 + title_alignment * 2.0 + nice_bonus
    score = round(min(score, 10.0), 1)

    if score >= 8:
        verdict = "SHORTLIST"
        recommendation = "Strong match - shortlist for interview."
    elif score >= 6:
        verdict = "REVIEW"
        recommendation = "Good match - worth screening."
    elif score >= 4:
        verdict = "CONSIDER"
        recommendation = "Partial match - review missing skills before shortlisting."
    else:
        verdict = "NOT RECOMMENDED"
        recommendation = "Weak match - likely not suitable for this vacancy."

    # Resume score: share of the vacancy's keywords found in the resume.
    all_skills = required + nice
    resume_text = str(candidate.get("resume_text") or "")
    if all_skills:
        if resume_text:
            resume_lower = resume_text.lower()
            resume_hits = sum(
                1
                for skill in all_skills
                if skill.lower() in resume_lower
                or _tokenize(skill.lower()).issubset(_tokenize(resume_lower))
            )
            resume_score = round(resume_hits / len(all_skills) * 100, 1)
        else:
            # No resume on file - fall back to declared-skill coverage.
            resume_score = round(coverage * 100, 1)
    else:
        resume_score = 50.0

    # Interview readiness: match score (50%) + resume score (30%) + experience (20%).
    years = candidate.get("years_experience") or 0
    experience_factor = min(float(years) / 10.0, 1.0)
    readiness = 0.5 * (score * 10.0) + 0.3 * resume_score + 0.2 * (experience_factor * 100.0)
    interview_readiness = round(min(readiness, 100.0), 1)

    return {
        "match_score": score,
        "matched_skills": matched_required + matched_nice,
        "missing_skills": missing,
        "title_alignment": round(title_alignment, 2),
        "recommendation": recommendation,
        "verdict": verdict,
        "resume_score": resume_score,
        "interview_readiness": interview_readiness,
    }
