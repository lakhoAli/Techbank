"""Match Evaluation Agent.

Scores each job against the candidate profile (1-10), lists matching and
missing skills, extracts salary information and explains the recommendation.

Scoring tiers (all transparent via ``score_breakdown``):
* Must-have core skills (editable via the settings API) carry the largest
  weight, plus a nice-to-have bonus tier.
* Title alignment with target roles and seniority signals refine the score.
* Tracker feedback (thumbs up/down per company) applies a small adjustment.
* In LLM mode, an optional embedding-based semantic similarity is blended in.
"""

from __future__ import annotations

import json
import logging
import math
import re
from typing import Dict, List, Optional, Tuple

from app.agents.base import BaseAgent, profile_to_dict
from app.config import Settings
from app.models import CandidateProfile, JobPosting, MatchAnalysis
from app.services.safety import (
    UNTRUSTED_DATA_NOTICE,
    skills_in_profile,
    wrap_untrusted,
)

logger = logging.getLogger(__name__)

# Keyword patterns used by the heuristic matcher. Keys are canonical skill
# names; values are lowercase patterns matched with word boundaries.
SKILL_PATTERNS: Dict[str, List[str]] = {
    "Java": ["java", "j2ee", "core java", "java 17"],
    "Spring Boot": ["spring boot", "springboot", "spring framework", "spring mvc", "spring"],
    "Microservices": ["microservices", "microservice", "micro-services", "micro services"],
    "AWS": ["aws", "amazon web services", "ec2", "eks", "s3", "dynamodb", "cloudwatch"],
    "Apache Kafka": ["kafka"],
    "PostgreSQL": ["postgresql", "postgres"],
    "Docker": ["docker", "containerization", "containers"],
    "Kubernetes": ["kubernetes", "k8s"],
    "REST APIs": ["rest api", "rest apis", "restful", "api development", "api", "apis"],
    "CI/CD": ["ci/cd", "cicd", "jenkins", "github actions", "gitlab ci", "continuous integration"],
    "Redis": ["redis"],
    "Hibernate/JPA": ["hibernate", "jpa"],
    "Event-Driven Architecture": [
        "event-driven",
        "event driven",
        "saga",
        "outbox",
        "event sourcing",
    ],
    "Distributed Systems": [
        "distributed systems",
        "distributed",
        "scalability",
        "high availability",
    ],
    "Angular": ["angular"],
    "TypeScript": ["typescript"],
    "Cloud": ["cloud", "azure", "gcp", "google cloud"],
    "Security (OAuth2/JWT)": ["oauth", "oauth2", "jwt", "spring security"],
    "Observability": ["prometheus", "grafana", "observability", "elk", "monitoring"],
    "Agile/Scrum": ["agile", "scrum", "kanban"],
    "TOGAF": ["togaf"],
    "RAG/LLM/GenAI": [
        "rag",
        "llm",
        "generative ai",
        "genai",
        "gen ai",
        "prompt engineering",
        "vector database",
        "semantic search",
    ],
    "SQL Databases": ["sql", "mysql", "oracle", "database"],
    "Leadership": ["leadership", "lead engineer", "team lead", "tech lead", "mentoring", "mentor"],
    "Architecture": ["architect", "architecture", "solution design", "system design"],
}

CORE_SKILLS = ["Java", "Spring Boot", "Microservices", "AWS", "Apache Kafka", "PostgreSQL"]

NICE_TO_HAVE_SKILLS = [
    "Docker",
    "Kubernetes",
    "Redis",
    "CI/CD",
    "Observability",
    "Event-Driven Architecture",
    "RAG/LLM/GenAI",
    "Hibernate/JPA",
    "Security (OAuth2/JWT)",
    "Angular",
]


class SkillConfig:
    """Editable matching configuration (mutated via the settings API)."""

    def __init__(self) -> None:
        self.core: List[str] = list(CORE_SKILLS)
        self.nice: List[str] = list(NICE_TO_HAVE_SKILLS)

    def reset(self) -> None:
        self.core = list(CORE_SKILLS)
        self.nice = list(NICE_TO_HAVE_SKILLS)


# Module-level shared instance used by MatchAgent and ResumeAgent.
SKILL_CONFIG = SkillConfig()

TARGET_ROLE_PATTERNS: List[Tuple[str, List[str]]] = [
    (
        "Principal Engineer",
        [
            "principal engineer",
            "principal software engineer",
            "principal consultant",
            "principal developer",
            "principal backend engineer",
            "principal java",
        ],
    ),
    (
        "Solution Architect",
        ["solution architect", "solutions architect", "software architect", "application architect"],
    ),
    (
        "Technical Architect",
        [
            "technical architect",
            "enterprise architect",
            "integration architect",
            "data architect",
            "java architect",
        ],
    ),
    (
        "Engineering Manager",
        [
            "engineering manager",
            "development manager",
            "software development manager",
            "manager software development",
        ],
    ),
    (
        "Lead Java Developer",
        [
            "lead java",
            "java lead",
            "java tech lead",
            "lead developer",
            "lead engineer",
            "tech lead",
            "team lead",
        ],
    ),
    (
        "Senior Backend Engineer",
        [
            "senior backend",
            "backend engineer",
            "back-end engineer",
            "backend developer",
            "senior software engineer",
            "senior developer",
            "senior full stack",
            "full stack engineer",
            "full-stack engineer",
            "java developer",
        ],
    ),
]

SENIORITY_PATTERNS: Dict[str, List[str]] = {
    "principal": ["principal", "staff engineer", "distinguished", "architect"],
    "lead": ["lead", "tech lead", "team lead", "head of"],
    "manager": ["manager", "director"],
    "senior": ["senior", "sr."],
}

SENIORITY_SCORES = {"principal": 1.0, "lead": 0.8, "manager": 0.8, "senior": 0.6}

# Small ranking boost for companies you are actively pursuing (feedback loop
# driven by the application tracker and thumbs up/down).
TRACKER_COMPANY_BOOST = 0.3


def contains_any(text: str, patterns: List[str]) -> bool:
    """Word-boundary-aware, case-insensitive match for any pattern."""
    for pattern in patterns:
        if re.search(
            rf"(?<![a-z0-9]){re.escape(pattern)}(?![a-z0-9])",
            text,
            flags=re.IGNORECASE,
        ):
            return True
    return False


class MatchAgent(BaseAgent):
    """Evaluates jobs against the candidate profile."""

    # ------------------------------------------------------------------ #
    # Heuristic scoring (also used to rank search results)
    # ------------------------------------------------------------------ #
    def _analyze_text(self, job: JobPosting) -> Dict[str, object]:
        title_text = job.title.lower()
        full_text = f"{job.title} {job.description}".lower()

        matched_skills = [
            skill
            for skill, patterns in SKILL_PATTERNS.items()
            if contains_any(full_text, patterns)
        ]
        core = SKILL_CONFIG.core
        nice = SKILL_CONFIG.nice
        core_matched = [skill for skill in core if skill in matched_skills]
        coverage = len(core_matched) / len(core) if core else 0.0

        # Nice-to-have tier: up to +1.0 bonus (4+ supporting skills = full bonus).
        nice_matched = [skill for skill in nice if skill in matched_skills]
        nice_bonus = min(len(nice_matched) / 4.0, 1.0)

        title_alignment = 0.0
        target_role = None
        for role, patterns in TARGET_ROLE_PATTERNS:
            if contains_any(title_text, patterns):
                title_alignment = 1.0
                target_role = role
                break
        if title_alignment == 0.0 and any(
            contains_any(full_text, patterns) for _, patterns in TARGET_ROLE_PATTERNS
        ):
            title_alignment = 0.5

        seniority = 0.2
        for level, patterns in SENIORITY_PATTERNS.items():
            if contains_any(title_text, patterns):
                seniority = SENIORITY_SCORES[level]
                break

        # Work-arrangement bonus: remote roles suit this profile best,
        # hybrid roles still add flexibility value, onsite adds none.
        work_bonus = {"remote": 0.5, "hybrid": 0.3}.get(job.work_type or "", 0.0)
        if not work_bonus and job.remote:
            work_bonus = 0.5
        breakdown = {
            "base": 1.0,
            "core_coverage": round(coverage * 4.0, 2),
            "title_alignment": round(title_alignment * 3.0, 2),
            "seniority": round(seniority * 1.5, 2),
            "remote": work_bonus,
            "nice_bonus": round(nice_bonus, 2),
        }
        score = sum(breakdown.values())
        return {
            "score": round(min(score, 10.0), 1),
            "matched_skills": matched_skills,
            "core_matched": core_matched,
            "nice_matched": nice_matched,
            "target_role": target_role,
            "seniority": seniority,
            "breakdown": breakdown,
        }

    def quick_score(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        boost: bool = False,
        feedback_adjustment: float = 0.0,
    ) -> float:
        """Fast deterministic score used to rank search results.

        ``boost`` adds a small preference for companies you are already
        actively pursuing; ``feedback_adjustment`` applies thumbs up/down
        feedback for the company.
        """
        score = float(self._analyze_text(job)["score"])
        if boost:
            score += TRACKER_COMPANY_BOOST
        score += feedback_adjustment
        return round(min(max(score, 1.0), 10.0), 1)

    def heuristic_analysis(self, job: JobPosting, profile: CandidateProfile) -> MatchAnalysis:
        info = self._analyze_text(job)
        score = float(info["score"])
        matched = list(info["matched_skills"])  # type: ignore[arg-type]
        core_matched = list(info["core_matched"])  # type: ignore[arg-type]
        nice_matched = list(info["nice_matched"])  # type: ignore[arg-type]
        missing = [skill for skill in SKILL_CONFIG.core if skill not in core_matched]

        reasons: List[str] = []
        if core_matched:
            reasons.append("Strong overlap with your core stack: " + ", ".join(core_matched) + ".")
        if nice_matched:
            reasons.append(
                "Supporting skills also align: " + ", ".join(nice_matched[:5]) + "."
            )
        if info["target_role"]:
            reasons.append(f"Title aligns with your target role '{info['target_role']}'.")
        if job.work_type == "remote" or job.remote:
            reasons.append(
                "Remote-friendly opportunity - well suited to an experienced "
                "Java/Spring Boot/AWS professional."
            )
        elif job.work_type == "hybrid":
            reasons.append(
                "Hybrid arrangement - combines onsite collaboration with remote flexibility."
            )
        if score >= 6.0:
            years = profile.years_experience or 13
            reasons.append(
                f"Seniority expectations match your {years}+ years of enterprise delivery and "
                "team leadership."
            )
        if not reasons:
            reasons.append("Partial skill overlap; review the description before deciding.")

        return MatchAnalysis(
            match_score=score,
            matching_skills=matched,
            missing_skills=missing,
            salary_information=job.salary,
            reasons_for_recommendation=reasons,
            remote_suitable=job.remote,
            recommendation=self._recommendation(score),
            score_breakdown=dict(info["breakdown"]),  # type: ignore[arg-type]
            analysis_mode="heuristic",
        )

    @staticmethod
    def _recommendation(score: float) -> str:
        if score >= 8.0:
            return "Highly recommended - strong fit, prioritize this role."
        if score >= 6.0:
            return "Recommended - good fit, worth applying."
        if score >= 4.0:
            return "Consider - moderate fit, review missing skills first."
        return "Low priority - limited overlap with your profile."

    # ------------------------------------------------------------------ #
    # Optional semantic similarity (embedding model, LLM mode only)
    # ------------------------------------------------------------------ #
    async def _semantic_similarity(
        self, profile: CandidateProfile, job: JobPosting
    ) -> Optional[float]:
        if not self.llm_enabled:
            return None
        try:
            text_a = (
                f"{profile.headline} {profile.experience_summary} "
                f"{' '.join(profile.core_skills)}"
            )[:3000]
            text_b = f"{job.title} {job.company} {job.description}"[:3000]
            response = await self._client.embeddings.create(  # type: ignore[union-attr]
                model=self.settings.LLM_EMBEDDING_MODEL,
                input=[text_a, text_b],
            )
            vector_a = response.data[0].embedding
            vector_b = response.data[1].embedding
            dot = sum(a * b for a, b in zip(vector_a, vector_b))
            norm_a = math.sqrt(sum(a * a for a in vector_a))
            norm_b = math.sqrt(sum(b * b for b in vector_b))
            if not norm_a or not norm_b:
                return None
            return dot / (norm_a * norm_b)
        except Exception as exc:
            logger.debug("Embedding similarity unavailable: %s", exc)
            return None

    # ------------------------------------------------------------------ #
    # Full analysis (LLM with heuristic fallback)
    # ------------------------------------------------------------------ #
    async def analyze(self, job: JobPosting, profile: CandidateProfile) -> MatchAnalysis:
        system_prompt = (
            "You are a job-match evaluation agent for a senior software professional. "
            "Evaluate the job against the candidate profile. Respond ONLY with a JSON object "
            "with exactly these keys: "
            '"match_score" (number 1-10), '
            '"matching_skills" (array of strings), '
            '"missing_skills" (array of strings), '
            '"salary_information" (string, use "Not specified" if unknown), '
            '"reasons_for_recommendation" (array of strings), '
            '"remote_suitable" (boolean), '
            '"recommendation" (short string). '
            "Be strict and honest: only list a skill as matching when the job description "
            "actually requires or values it AND the candidate genuinely has it. "
            + UNTRUSTED_DATA_NOTICE
        )
        user_prompt = json.dumps(
            {
                "candidate_profile": profile_to_dict(profile),
                "job": {
                    "title": job.title,
                    "company": job.company,
                    "location": job.location,
                    "remote": job.remote,
                    "salary": job.salary,
                    "source": job.source,
                    # Untrusted content is explicitly delimited for the LLM.
                    "description": wrap_untrusted(job.description),
                },
            },
            indent=2,
        )
        data = await self._llm_json(system_prompt, user_prompt)
        if data:
            try:
                score = float(data.get("match_score") or 0)
                matching = [str(s) for s in data.get("matching_skills", [])]
                # Anti-fabrication: strip any "matching skill" the model
                # invented that is not grounded in the real profile.
                if matching:
                    validated = skills_in_profile(matching, profile)
                    matching = (
                        validated
                        if validated
                        else self.heuristic_analysis(job, profile).matching_skills
                    )
                analysis = MatchAnalysis(
                    match_score=round(min(max(score, 1.0), 10.0), 1),
                    matching_skills=matching,
                    missing_skills=[str(s) for s in data.get("missing_skills", [])],
                    salary_information=str(data.get("salary_information") or job.salary),
                    reasons_for_recommendation=[
                        str(r) for r in data.get("reasons_for_recommendation", [])
                    ],
                    remote_suitable=bool(data.get("remote_suitable", job.remote)),
                    recommendation=str(data.get("recommendation") or ""),
                    score_breakdown=self.heuristic_analysis(job, profile).score_breakdown,
                    analysis_mode="llm",
                )
                # Blend in semantic similarity when an embedding model is
                # available (silently skipped otherwise).
                similarity = await self._semantic_similarity(profile, job)
                if similarity is not None:
                    analysis.semantic_similarity = round(similarity, 3)
                    blended = 0.85 * analysis.match_score + 0.15 * (similarity * 10.0)
                    analysis.match_score = round(min(max(blended, 1.0), 10.0), 1)
                    analysis.reasons_for_recommendation.append(
                        f"Semantic similarity between your profile and this role: "
                        f"{int(similarity * 100)}%."
                    )
                return analysis
            except Exception as exc:
                logger.warning("Could not normalize LLM match analysis: %s", exc)
        return self.heuristic_analysis(job, profile)
