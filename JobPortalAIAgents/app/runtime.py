"""Runtime container wired at application startup."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

from app.agents.cover_letter_agent import CoverLetterAgent
from app.agents.interview_agent import InterviewPrepAgent
from app.ai_matching.agents.job_search_agent import JobSearchAgent
from app.ai_matching.agents.match_agent import MatchAgent
from app.ai_matching.services.matching_orchestrator import MatchingOrchestrator
from app.agents.resume_agent import ResumeAgent
from app.alerts import AlertSender
from app.audit import AuditLogger
from app.chat import JobChatAgent
from app.config import Settings
from app.database import TrackerDatabase
from app.models import CandidateProfile
from app.services.safety import SafetyGuardrail


@dataclass
class Runtime:
    """Holds initialized singletons shared by all API routes."""

    settings: Settings
    db: TrackerDatabase
    audit: AuditLogger
    profile: CandidateProfile
    search_agent: JobSearchAgent
    match_agent: MatchAgent
    matching_orchestrator: MatchingOrchestrator
    resume_agent: ResumeAgent
    cover_letter_agent: CoverLetterAgent
    interview_agent: InterviewPrepAgent
    chat_agent: JobChatAgent
    safety: SafetyGuardrail
    alerts: AlertSender
    # Background refresh task handle (None when disabled).
    refresh_task: object = None


