"""Candidate profile.

The default profile is derived from the owner's stated profile and resume
(inayatalilakho.pdf). The PDF is parsed at startup so agents always work with
the latest resume text. Nothing here is fabricated: skills, achievements and
project highlights come directly from the resume.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from app.config import DATA_DIR, RESUME_PDF_PATH
from app.models import CandidateProfile

logger = logging.getLogger(__name__)

DEFAULT_PROFILE = CandidateProfile(
    name="Inayat Ali Lakho",
    headline="Principal Consultant - App Development | Java | Spring Boot | Microservices | AWS",
    current_title="Principal Consultant App Development",
    location="Karachi, Pakistan",
    contact="lakho.110@gmail.com",
    experience_summary=(
        "Principal Consultant in App Development with 13+ years of experience designing and "
        "delivering enterprise-scale solutions. Currently leading backend development of crypto "
        "trading microservices (Java 17, Spring Boot) at Systems Limited. Previously led "
        "development of an enterprise AI RAG platform in Riyadh and delivered a government AML "
        "platform built on 10+ Spring Boot microservices with Kafka, Saga and Transactional "
        "Outbox patterns. Proven record of team leadership, solution design and measurable "
        "performance improvements (API response time reduced from ~2.4s to under 900ms)."
    ),
    years_experience=13,
    core_skills=[
        "Java", "Java 17", "Spring Boot", "Spring Framework", "Spring Security",
        "Spring Data JPA", "Hibernate", "JPA", "Microservices", "REST APIs",
        "Apache Kafka", "AWS", "Docker", "Kubernetes", "PostgreSQL", "MySQL",
        "Oracle", "DB2", "Redis", "CI/CD", "Jenkins", "Maven", "Git",
        "Prometheus", "Grafana", "ELK Stack", "JUnit", "Mockito", "OAuth2",
        "JWT", "Event-Driven Architecture", "Saga Pattern", "Transactional Outbox",
        "Clean Architecture", "SOLID Principles", "Design Patterns", "TOGAF",
        "RAG", "LLM Integration", "Prompt Engineering", "Vector Databases",
        "Semantic Search", "Angular", "TypeScript", "Python", "FastAPI",
        "Agile", "Scrum",
    ],
    leadership_skills=[
        "Team Leadership", "Solution Design", "Enterprise Application Architecture",
        "Architecture Design", "Code Reviews", "Mentoring", "Production Support",
        "Stakeholder Collaboration", "Impact Analysis", "Agile Delivery",
    ],
    target_roles=[
        "Principal Engineer",
        "Solution Architect",
        "Technical Architect",
        "Engineering Manager",
        "Lead Java Developer",
        "Senior Backend Engineer",
    ],
    key_achievements=[
        "Reduced API response time from ~2.4s to under 900ms through Redis caching, SQL optimisation and Hibernate tuning",
        "Reduced issue investigation time by ~35% by introducing centralized monitoring with Spring Boot Actuator, Prometheus and Grafana",
        "Delivered 10+ Spring Boot microservices for a government AML platform using Kafka, Saga and Transactional Outbox patterns",
        "Built an end-to-end enterprise RAG pipeline: document ingestion, chunking, vector indexing, semantic retrieval and Groq LLM integration",
        "Optimized Oracle queries, reducing report generation time from ~15 minutes to under 5 minutes",
    ],
)

# Real project highlights taken from the resume. Used by the Resume Agent
# fallback so generated content never fabricates experience.
PROJECT_HIGHLIGHTS = [
    (
        "Wealth Crypto Gold Money - Systems Limited (Principal Consultant): "
        "Backend development of crypto buy/sell workflows (landing, summary, buy, sell, "
        "refund, credit) as Java 17 / Spring Boot microservices, with Fuze price-feed, "
        "CPS customer-profile/KYC and decision-service integrations."
    ),
    (
        "Enterprise AI RAG Platform - Technology Control Company, Riyadh (Senior Software "
        "Developer): Led backend development of an AI-powered knowledge management platform "
        "using Java 17, Spring Boot, Angular and Python; built an end-to-end RAG pipeline "
        "(ingestion, chunking, vector indexing, semantic retrieval, Groq LLM integration) "
        "plus authentication, AI chat, administration and audit modules following Clean "
        "Architecture and SOLID principles."
    ),
    (
        "Financial Investigation Unit (AML) - Saudi Business Machines (IBM), Riyadh (Senior "
        "Java Consultant): Developed and maintained 10+ Spring Boot microservices for "
        "customer due diligence, transaction monitoring, investigations and case management; "
        "implemented Kafka, Saga and Transactional Outbox patterns with Spring Security, JWT "
        "and OAuth2; cut API response times from ~2.4s to <900ms and hardened reliability "
        "with circuit breakers, retries and ELK/Prometheus/Grafana monitoring."
    ),
    (
        "Customer Incentive Program (CIP): Impact analysis, feature development and "
        "production support for enterprise incentive modules using Java and Spring Boot, "
        "delivering new functionality with minimal production downtime."
    ),
    (
        "Hospital Management Information System (HMIS): Enterprise healthcare modules "
        "(patient registration, appointment scheduling, reporting, clinical workflows) with "
        "Java EE, JSF, EJB and Oracle; optimized Oracle queries reducing report generation "
        "time from ~15 minutes to under 5 minutes."
    ),
]


def load_resume_text(pdf_path: Path = RESUME_PDF_PATH) -> str:
    """Extract text from the resume PDF if present. Returns '' on any failure."""
    if not pdf_path.exists():
        logger.info("Resume PDF not found at %s - using built-in profile only.", pdf_path)
        return ""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        pages = [(page.extract_text() or "") for page in reader.pages]
        text = "\n".join(pages)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        logger.info("Loaded %d characters of resume text from %s", len(text), pdf_path.name)
        return text
    except Exception as exc:  # defensive: the portal must still start
        logger.warning("Could not parse resume PDF (%s): %s", pdf_path.name, exc)
        return ""


def get_profile() -> CandidateProfile:
    """Return the candidate profile, enriched with resume text when available."""
    profile = DEFAULT_PROFILE.model_copy()
    resume_text = load_resume_text()
    if resume_text:
        profile.resume_text = resume_text
        profile.resume_loaded = True
    return profile


def load_startup_profile() -> CandidateProfile:
    """Return the profile to use at startup.

    Priority: a previously uploaded resume (data/uploads/resume.*) if
    present, otherwise the built-in profile + default resume PDF.
    """
    from app.resume_parser import build_profile_from_resume, extract_text

    upload_dir = DATA_DIR / "uploads"
    if upload_dir.exists():
        for extension in (".pdf", ".docx", ".txt"):
            candidate = upload_dir / f"resume{extension}"
            if candidate.exists():
                try:
                    text = extract_text(candidate.name, candidate.read_bytes())
                    profile, _ = build_profile_from_resume(text, DEFAULT_PROFILE)
                    logger.info("Loaded uploaded resume: %s", candidate.name)
                    return profile
                except Exception as exc:
                    logger.warning(
                        "Could not load uploaded resume %s: %s", candidate.name, exc
                    )
    return get_profile()
