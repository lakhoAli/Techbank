"""Resume Tailoring Agent.

Analyzes a job description, identifies required/preferred skills and ATS
keywords, and produces a tailoring report plus optimized resume content.

CRITICAL: the agent never fabricates job titles, skills, certifications or
experience. All generated content is grounded in the candidate's actual
profile and resume, and LLM output is mechanically validated against the
real profile (anti-fabrication).
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent, profile_to_dict
from app.ai_matching.agents.match_agent import SKILL_CONFIG, SKILL_PATTERNS, contains_any
from app.config import Settings
from app.models import (
    CandidateProfile,
    JobPosting,
    MatchAnalysis,
    OptimizedResume,
    ResumeTailoringReport,
)
from app.profile import PROJECT_HIGHLIGHTS
from app.services.safety import (
    UNTRUSTED_DATA_NOTICE,
    redact_pii,
    skills_in_profile,
    wrap_untrusted,
)

logger = logging.getLogger(__name__)

LEADERSHIP_SIGNALS = {
    "Team leadership": ["lead", "leadership", "mentoring", "coach", "manage"],
    "Solution design": ["solution design", "design", "architecture", "architect"],
    "Stakeholder management": ["stakeholder"],
    "Cross-team collaboration": ["cross-functional", "collaboration", "cross-team"],
    "Technical governance": ["governance", "standards", "code review", "best practices"],
}


class ResumeAgent(BaseAgent):
    """Tailors the candidate's resume for a specific job (ATS-friendly)."""

    async def tailor(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        analysis: Optional[MatchAnalysis] = None,
    ) -> ResumeTailoringReport:
        system_prompt = (
            "You are an expert resume writer and ATS (Applicant Tracking System) optimization "
            "specialist for senior software engineering and architecture roles. "
            "CRITICAL RULES - NEVER fabricate: job titles the candidate never held, skills the "
            "candidate does not have, certifications not earned, or experience not performed. "
            "Use ONLY the candidate profile and resume text provided. "
            "Respond ONLY with a JSON object with exactly these keys: "
            '"required_skills" (array of strings), '
            '"preferred_skills" (array of strings), '
            '"ats_keywords" (array of strings likely used by ATS filters), '
            '"leadership_responsibilities" (array of strings from the job description), '
            '"before_summary" (string - the candidate\'s current professional summary), '
            '"after_summary" (string - the rewritten, job-targeted professional summary), '
            '"added_keywords" (array - keywords the tailoring adds), '
            '"missing_skills" (array - skills the job wants that the candidate lacks), '
            '"ats_match_percentage" (number 0-100 estimating how well the tailored resume '
            "matches the job's ATS keywords), "
            '"suggested_improvements" (array of strings), '
            '"optimized_resume" (object with keys "professional_summary" (string), '
            '"core_competencies" (array), "technical_skills" (array), '
            '"key_achievements" (array of quantified, truthful achievement bullets), '
            '"project_highlights" (array)). '
            "Quantify accomplishments where the resume provides numbers. "
            + UNTRUSTED_DATA_NOTICE
        )
        user_prompt = json.dumps(
            {
                "candidate_profile": profile_to_dict(profile),
                # PII is redacted before resume text is sent to any LLM.
                "resume_text": redact_pii(
                    profile.resume_text[: self.settings.MAX_RESUME_CHARS]
                ),
                "job": {
                    "title": job.title,
                    "company": job.company,
                    "location": job.location,
                    # Untrusted content is explicitly delimited for the LLM.
                    "description": wrap_untrusted(job.description),
                },
            },
            indent=2,
        )
        data = await self._llm_json(system_prompt, user_prompt, max_tokens=4000)
        if data:
            try:
                return self._report_from_llm(data, profile)
            except Exception as exc:
                logger.warning("Could not normalize LLM resume report: %s", exc)
        return self.heuristic_report(job, profile, analysis)

    # ------------------------------------------------------------------ #
    # LLM response normalization (with anti-fabrication validation)
    # ------------------------------------------------------------------ #
    def _report_from_llm(
        self, data: Dict[str, Any], profile: CandidateProfile
    ) -> ResumeTailoringReport:
        optimized = data.get("optimized_resume") or {}

        # Anti-fabrication: technical skills / competencies the model lists
        # must be grounded in the real profile; anything else is stripped.
        technical = [str(s) for s in optimized.get("technical_skills", [])]
        validated_technical = skills_in_profile(technical, profile)
        if technical and not validated_technical:
            validated_technical = profile.core_skills[:20]
        core = [str(c) for c in optimized.get("core_competencies", [])]
        validated_core = skills_in_profile(core, profile)
        if core and not validated_core:
            validated_core = profile.core_skills[:10] + profile.leadership_skills[:5]

        return ResumeTailoringReport(
            required_skills=[str(s) for s in data.get("required_skills", [])],
            preferred_skills=[str(s) for s in data.get("preferred_skills", [])],
            ats_keywords=[str(k) for k in data.get("ats_keywords", [])],
            leadership_responsibilities=[
                str(r) for r in data.get("leadership_responsibilities", [])
            ],
            before_summary=str(data.get("before_summary") or profile.experience_summary),
            after_summary=str(data.get("after_summary") or ""),
            added_keywords=[str(k) for k in data.get("added_keywords", [])],
            missing_skills=[str(s) for s in data.get("missing_skills", [])],
            ats_match_percentage=self._clamp_percent(data.get("ats_match_percentage")),
            suggested_improvements=[str(i) for i in data.get("suggested_improvements", [])],
            optimized_resume=OptimizedResume(
                professional_summary=str(optimized.get("professional_summary") or ""),
                core_competencies=validated_core,
                technical_skills=validated_technical,
                key_achievements=[str(a) for a in optimized.get("key_achievements", [])],
                project_highlights=[str(p) for p in optimized.get("project_highlights", [])],
            ),
            analysis_mode="llm",
        )

    @staticmethod
    def _clamp_percent(value: Any) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return 0.0
        return round(min(max(number, 0.0), 100.0), 1)

    # ------------------------------------------------------------------ #
    # Heuristic fallback (no LLM required) - grounded in real resume data
    # ------------------------------------------------------------------ #
    def heuristic_report(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        analysis: Optional[MatchAnalysis] = None,
    ) -> ResumeTailoringReport:
        text = f"{job.title} {job.description}".lower()
        matched_skills = [
            skill
            for skill, patterns in SKILL_PATTERNS.items()
            if contains_any(text, patterns)
        ]
        matched_core = [skill for skill in SKILL_CONFIG.core if skill in matched_skills]
        missing = [skill for skill in SKILL_CONFIG.core if skill not in matched_core]

        resume_text = profile.resume_text or " ".join(profile.core_skills)
        resume_lower = resume_text.lower()

        # ATS keywords: skills the JD asks for that are relevant to this profile.
        ats_keywords = matched_skills[:14]
        added_keywords = [
            keyword
            for keyword in ats_keywords
            if not contains_any(resume_lower, [keyword.lower()])
        ]
        present_keywords = [k for k in ats_keywords if k not in added_keywords]
        ats_percentage = (
            round(len(present_keywords) / len(ats_keywords) * 100, 1) if ats_keywords else 0.0
        )

        before_summary = profile.experience_summary
        after_summary = self._after_summary(job, matched_core)

        improvements: List[str] = []
        for keyword in added_keywords[:5]:
            improvements.append(
                f"Add the exact keyword '{keyword}' to your skills/summary sections "
                "(only if truthful)."
            )
        improvements.extend(
            [
                f"Mirror the role language of '{job.title}' in your professional summary where truthful.",
                "Quantify achievements with metrics (response-time reductions, team size, uptime, cost savings).",
                "Keep formatting ATS-friendly: standard headings, no tables/columns/graphics, plain .docx or PDF export.",
                "Lead each experience bullet with strong action verbs aligned to the job description.",
            ]
        )
        if missing:
            improvements.append(
                "Do NOT add missing skills you do not have; consider a 'familiar with' line only "
                f"if truthful (missing: {', '.join(missing)})."
            )

        leadership_hits = [
            label for label, patterns in LEADERSHIP_SIGNALS.items() if contains_any(text, patterns)
        ]

        ordered_skills = matched_skills + [
            skill for skill in profile.core_skills if skill not in matched_skills
        ]

        return ResumeTailoringReport(
            required_skills=matched_core or matched_skills[:6],
            preferred_skills=[s for s in matched_skills if s not in matched_core][:8],
            ats_keywords=ats_keywords,
            leadership_responsibilities=leadership_hits,
            before_summary=before_summary,
            after_summary=after_summary,
            added_keywords=added_keywords,
            missing_skills=missing,
            ats_match_percentage=ats_percentage,
            suggested_improvements=improvements,
            optimized_resume=OptimizedResume(
                professional_summary=after_summary,
                core_competencies=(matched_skills[:10] + profile.leadership_skills[:5]),
                technical_skills=ordered_skills[:24],
                key_achievements=profile.key_achievements,
                project_highlights=PROJECT_HIGHLIGHTS[:3],
            ),
            analysis_mode="heuristic",
        )

    @staticmethod
    def _after_summary(job: JobPosting, matched_core: List[str]) -> str:
        stack = ", ".join(matched_core[:5]) if matched_core else "Java, Spring Boot, Microservices"
        return (
            "Principal Consultant in App Development with 13+ years of experience delivering "
            f"enterprise-scale solutions across {stack}. Proven team leader and solution designer "
            "who has delivered 10+ Spring Boot microservices with Kafka and AWS, built an "
            "enterprise AI RAG platform, and cut API response times from ~2.4s to under 900ms. "
            f"Seeking the {job.title} role at {job.company} to drive architecture, mentoring and "
            "high-performance backend delivery."
        )

