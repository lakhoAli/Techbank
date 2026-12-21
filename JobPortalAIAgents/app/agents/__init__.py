"""AI agents: job search, match evaluation, resume tailoring, cover letter
drafting and interview preparation.

Every agent runs in one of two modes:
* ``llm``       - uses a configured OpenAI-compatible chat model.
* ``heuristic`` - deterministic offline logic (no API key required).
"""

from app.agents.base import BaseAgent
from app.agents.cover_letter_agent import CoverLetterAgent
from app.agents.interview_agent import InterviewPrepAgent
from app.agents.job_search_agent import JobSearchAgent, JobStore
from app.agents.match_agent import MatchAgent
from app.agents.resume_agent import ResumeAgent

__all__ = [
    "BaseAgent",
    "JobSearchAgent",
    "JobStore",
    "MatchAgent",
    "ResumeAgent",
    "CoverLetterAgent",
    "InterviewPrepAgent",
]
