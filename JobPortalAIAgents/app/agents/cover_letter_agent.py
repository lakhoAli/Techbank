"""Cover Letter Agent: drafts a concise, personalized cover letter per job.

Supports three tones: formal (default), enthusiastic and concise.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from app.agents.base import BaseAgent, profile_to_dict
from app.config import Settings
from app.models import CandidateProfile, CoverLetter, JobPosting, MatchAnalysis
from app.services.safety import UNTRUSTED_DATA_NOTICE, wrap_untrusted

logger = logging.getLogger(__name__)

TONES = {
    "formal": "Use a professional, measured tone.",
    "enthusiastic": (
        "Use an energetic, enthusiastic tone - show genuine excitement about the "
        "company's mission and product."
    ),
    "concise": (
        "Be very brief and high-signal: 120-180 words, no filler, every sentence "
        "must earn its place."
    ),
}


class CoverLetterAgent(BaseAgent):
    """Generates a customized cover letter for a shortlisted job."""

    async def generate(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        analysis: Optional[MatchAnalysis] = None,
        tone: str = "formal",
    ) -> CoverLetter:
        tone = tone if tone in TONES else "formal"
        system_prompt = (
            "You are an expert cover letter writer for senior software engineering and "
            "architecture roles. Write a concise (250-350 words), personalized cover letter. "
            "Highlight matching leadership, architecture and technical experience. Align the "
            "language with the company's requirements. NEVER fabricate skills, titles, "
            "certifications or experience - use only the candidate profile provided. "
            f"{TONES[tone]} "
            "Respond ONLY with a JSON object with exactly these keys: "
            '"content" (string, the full cover letter text). '
            + UNTRUSTED_DATA_NOTICE
        )
        user_prompt = json.dumps(
            {
                "candidate_profile": profile_to_dict(profile),
                "job": {
                    "title": job.title,
                    "company": job.company,
                    "location": job.location,
                    # Untrusted content is explicitly delimited for the LLM.
                    "description": wrap_untrusted(job.description),
                },
                "match_analysis": (
                    {
                        "match_score": analysis.match_score,
                        "matching_skills": analysis.matching_skills,
                    }
                    if analysis
                    else None
                ),
            },
            indent=2,
        )
        data = await self._llm_json(system_prompt, user_prompt, max_tokens=1500)
        if data and data.get("content"):
            return CoverLetter(
                content=str(data["content"]).strip(),
                tone=tone,
                analysis_mode="llm",
            )
        return CoverLetter(
            content=self.heuristic_letter(job, profile, analysis, tone),
            tone=tone,
            analysis_mode="heuristic",
        )

    def heuristic_letter(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        analysis: Optional[MatchAnalysis],
        tone: str = "formal",
    ) -> str:
        """Template letters grounded in real experience - no fabrication."""
        matched = analysis.matching_skills[:6] if analysis else profile.core_skills[:6]
        matched_text = ", ".join(matched)
        name = profile.name
        company = job.company
        title = job.title

        if tone == "concise":
            return f"""Dear Hiring Manager,

I am applying for the {title} role at {company}. I am a {profile.current_title} with {profile.years_experience or 13}+ years delivering enterprise Java/Spring Boot microservices on AWS, Kafka and PostgreSQL - including a government AML platform of 10+ services where I cut API response times from ~2.4s to under 900ms, and an enterprise AI RAG platform.

Your requirements align closely with my experience: {matched_text}. I would welcome a conversation.

Sincerely,
{name}"""

        if tone == "enthusiastic":
            return f"""Dear Hiring Manager,

I was genuinely excited to see the {title} opening at {company} - it reads like a description of the work I love doing. As a {profile.current_title} with {profile.years_experience or 13}+ years building enterprise-scale systems, I combine deep hands-on architecture with team leadership, and {company}'s mission is exactly the kind of environment where that combination creates impact.

What I would bring from day one:
- Direct alignment with your requirements: {matched_text}.
- Hard-won production experience: 10+ Spring Boot microservices with Kafka, Saga and Transactional Outbox patterns on a government AML platform; API response times cut from ~2.4s to under 900ms.
- Recent AI platform work: an end-to-end enterprise RAG pipeline (vector search, Groq LLM integration) delivered as the backend lead.

I would love to talk about how I can help {company} ship reliable, scalable systems. Thank you for your consideration!

Sincerely,
{name}
{profile.contact} | {profile.location}"""

        return f"""Dear Hiring Manager,

I am writing to express my strong interest in the {title} position at {company}. As a Principal Consultant in App Development with {profile.years_experience or 13}+ years of experience delivering enterprise-scale solutions, I bring a combination of deep hands-on architecture and proven team leadership that aligns closely with this role.

My recent work maps directly to your requirements. At Systems Limited I lead backend development of crypto trading microservices built on Java 17 and Spring Boot. Previously, I led development of an enterprise AI RAG platform (Java 17, Spring Boot, Angular, Python, vector search and Groq LLM integration) and delivered a government AML platform of 10+ Spring Boot microservices using Apache Kafka, Saga and Transactional Outbox patterns - reducing API response times from ~2.4s to under 900ms through Redis caching, SQL optimisation and Hibernate tuning.

What I would bring to {company}:
- Strong alignment with your requirements: {matched_text}.
- Enterprise application architecture and solution design for distributed, event-driven systems.
- Team leadership, mentoring and Agile delivery in cross-functional environments.

I would welcome the opportunity to discuss how my experience can contribute to {company}'s goals. Thank you for your consideration.

Sincerely,
{name}
{profile.contact} | {profile.location}"""
