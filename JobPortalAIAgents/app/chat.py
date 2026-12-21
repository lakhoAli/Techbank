"""Interactive chat agents: mock interviewer and JD assistant.

LLM mode uses the configured model; heuristic mode provides a functional
fallback (curated question flow for interviews, keyword lookup for JD
questions). Sessions are kept in memory per job.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

from app.agents.base import BaseAgent, profile_to_dict
from app.agents.interview_agent import InterviewPrepAgent
from app.config import Settings
from app.models import CandidateProfile, JobPosting
from app.services.safety import UNTRUSTED_DATA_NOTICE, wrap_untrusted

logger = logging.getLogger(__name__)

MAX_SESSION_TURNS = 30


class JobChatAgent(BaseAgent):
    """Handles chat sessions for a job: interviewer or JD assistant."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.interview_agent = InterviewPrepAgent(settings)
        # job_id -> {"mode": ..., "messages": [...], "question_index": int}
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def _session(self, job_id: str, mode: str) -> Dict[str, Any]:
        session = self._sessions.get(job_id)
        if session is None or session.get("mode") != mode:
            session = {"mode": mode, "messages": [], "question_index": 0}
            self._sessions[job_id] = session
        return session

    def _questions_for(self, job: JobPosting) -> List[str]:
        prep = self.interview_agent.heuristic_prep()
        questions: List[str] = []
        for group in (
            prep.technical_questions,
            prep.system_design_questions,
            prep.behavioral_questions,
            prep.architecture_leadership_questions,
        ):
            questions.extend(item.question for item in group)
        return questions

    async def turn(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        message: str,
        mode: str = "interviewer",
    ) -> Dict[str, Any]:
        session = self._session(job.id, mode)
        message = (message or "").strip()
        if not message:
            return {"reply": "Please type a message.", "mode": mode}

        reply = await self._llm_turn(job, profile, session, message, mode)
        if reply is None:
            reply = self._heuristic_turn(job, session, message, mode)

        session["messages"].append({"role": "user", "content": message})
        session["messages"].append({"role": "assistant", "content": reply})
        if len(session["messages"]) > MAX_SESSION_TURNS * 2:
            session["messages"] = session["messages"][-MAX_SESSION_TURNS:]
        return {"reply": reply, "mode": mode}

    # ------------------------------------------------------------------ #
    # LLM mode
    # ------------------------------------------------------------------ #
    async def _llm_turn(
        self,
        job: JobPosting,
        profile: CandidateProfile,
        session: Dict[str, Any],
        message: str,
        mode: str,
    ) -> Optional[str]:
        if not self.llm_enabled:
            return None
        if mode == "interviewer":
            system_prompt = (
                "You are a technical interviewer for the "
                f"{job.title} position at {job.company}. Conduct a realistic interview: "
                "react briefly to the candidate's last answer (what was good, what to improve), "
                "then ask exactly ONE next question. Ground questions in the candidate's real "
                "profile and the job description. Never invent experience for the candidate. "
                "Keep replies under 150 words. "
                + UNTRUSTED_DATA_NOTICE
            )
        else:
            system_prompt = (
                "You are an assistant that answers questions about a specific job posting. "
                "Answer ONLY from the job description provided; if the answer is not in it, "
                "say so clearly. Keep replies under 150 words. "
                + UNTRUSTED_DATA_NOTICE
            )
        user_content = json.dumps(
            {
                "candidate_profile": profile_to_dict(profile),
                "job": {
                    "title": job.title,
                    "company": job.company,
                    "location": job.location,
                    "description": wrap_untrusted(job.description),
                },
                "conversation_so_far": session["messages"][-12:],
                "candidate_message": message,
            }
        )
        try:
            response = await self._client.chat.completions.create(  # type: ignore[union-attr]
                model=self.settings.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.4,
                max_tokens=500,
            )
            content = response.choices[0].message.content or ""
            return content.strip() or None
        except Exception as exc:
            logger.warning("Chat LLM call failed: %s", exc)
            return None

    # ------------------------------------------------------------------ #
    # Heuristic fallback
    # ------------------------------------------------------------------ #
    def _heuristic_turn(
        self,
        job: JobPosting,
        session: Dict[str, Any],
        message: str,
        mode: str,
    ) -> str:
        if mode == "interviewer":
            questions = self._questions_for(job)
            index = int(session.get("question_index", 0))
            feedback = ""
            if session["messages"]:
                word_count = len(message.split())
                if word_count < 15:
                    feedback = "Thanks - try structuring answers with STAR (situation, task, action, result) and add concrete metrics.\n\n"
                else:
                    feedback = "Good - remember to quantify impact (latency, cost, team size) where possible.\n\n"
            if index < len(questions):
                session["question_index"] = index + 1
                return f"{feedback}Question {index + 1}: {questions[index]}"
            session["question_index"] = 0
            return (
                f"{feedback}We have covered the full question bank. Starting over.\n\n"
                f"Question 1: {questions[0]}"
            )

        # JD assistant: keyword lookup in the description.
        tokens = [
            token
            for token in re.split(r"[^a-z0-9+#.]+", message.lower())
            if len(token) >= 3
        ]
        if not tokens:
            return "Please ask a question about the job description."
        sentences = re.split(r"(?<=[.!?])\s+", job.description or "")
        matches = [
            sentence for sentence in sentences if any(token in sentence.lower() for token in tokens)
        ]
        if not matches:
            return (
                "I could not find that in the job description. Try other keywords, "
                "or open the full description from the Job Analysis tab."
            )
        excerpt = " ".join(matches[:3])
        if len(excerpt) > 900:
            excerpt = excerpt[:900] + "…"
        return f"From the job description:\n\n\"{excerpt}\""
