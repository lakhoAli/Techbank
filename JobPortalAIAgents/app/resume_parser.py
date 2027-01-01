"""Resume upload parsing and profile analysis.

Supports PDF, DOCX and TXT uploads. Extracts text, detects skills, years of
experience, contact details, title, leadership signals and quantified
achievements - and builds a CandidateProfile from the uploaded resume so all
agents work from the document you provide. Nothing is fabricated: every
profile field comes from the uploaded text or falls back to the built-in
profile.
"""

from __future__ import annotations

import io
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.models import CandidateProfile

logger = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MIN_TEXT_CHARS = 50

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"\+?\d[\d\s().-]{8,}\d")

_TITLE_KEYWORDS = [
    "engineer",
    "developer",
    "architect",
    "consultant",
    "manager",
    "lead",
    "analyst",
    "scientist",
    "specialist",
    "designer",
]

_LEADERSHIP_SIGNALS = {
    "Team Leadership": ["team lead", "tech lead", "led ", "leadership", "supervis"],
    "Mentoring": ["mentor", "coach", "onboard"],
    "Solution Design": ["solution design", "designed", "architecture", "architect"],
    "Stakeholder Management": ["stakeholder", "client-facing", "cross-functional"],
    "Code Reviews": ["code review", "reviewed code", "pull request"],
}

_ACHIEVEMENT_VERBS = (
    "reduced",
    "increased",
    "improved",
    "achieved",
    "delivered",
    "built",
    "led",
    "optimized",
    "optimised",
    "decreased",
    "grew",
    "saved",
    "migrated",
    "automated",
    "scaled",
)


# ---------------------------------------------------------------------- #
# Text extraction
# ---------------------------------------------------------------------- #
def extract_text(filename: str, data: bytes) -> str:
    """Extract plain text from a PDF, DOCX or TXT upload."""
    extension = Path(filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{extension or 'unknown'}'. Upload a PDF, DOCX or TXT file."
        )
    if extension == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    elif extension == ".docx":
        from docx import Document

        document = Document(io.BytesIO(data))
        parts = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    else:  # .txt
        text = data.decode("utf-8", errors="replace")

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < MIN_TEXT_CHARS:
        raise ValueError(
            "Could not extract enough text from the file. "
            "If it is a scanned/image PDF, upload a text-based version."
        )
    return text


# ---------------------------------------------------------------------- #
# Analysis
# ---------------------------------------------------------------------- #
def _detect_name(text: str) -> Optional[str]:
    """Heuristic: the first short, alphabetic, non-title line is usually the name."""
    lines = [line.strip() for line in text.splitlines() if line.strip()][:8]
    for line in lines:
        words = line.split()
        if not (1 < len(words) <= 5):
            continue
        if any(char.isdigit() for char in line):
            continue
        if any(keyword in line.lower() for keyword in _TITLE_KEYWORDS):
            continue
        if all(re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*", word) for word in words):
            return line
    return None


def _detect_title(text: str) -> Optional[str]:
    """Heuristic: the first short line containing a job-title keyword."""
    for line in [line.strip() for line in text.splitlines() if line.strip()][:15]:
        if "@" in line or any(char.isdigit() for char in line):
            continue
        lowered = line.lower()
        if any(keyword in lowered for keyword in _TITLE_KEYWORDS) and len(line) < 90:
            return line
    return None


def _detect_years(text: str) -> Optional[int]:
    match = re.search(r"(\d{1,2})\s*\+?\s*years", text.lower())
    if match:
        return min(int(match.group(1)), 45)
    return None


def _detect_skills(text: str) -> List[str]:
    """Detect skills using the same pattern dictionary as the Match Agent."""
    from app.ai_matching.agents.match_agent import SKILL_PATTERNS, contains_any

    lowered = text.lower()
    return [
        skill
        for skill, patterns in SKILL_PATTERNS.items()
        if contains_any(lowered, patterns)
    ]


def _detect_leadership(text: str) -> List[str]:
    from app.ai_matching.agents.match_agent import contains_any

    lowered = text.lower()
    return [
        label
        for label, patterns in _LEADERSHIP_SIGNALS.items()
        if contains_any(lowered, patterns)
    ]


def _detect_achievements(text: str) -> List[str]:
    """Extract quantified achievement bullets from the resume text."""
    achievements: List[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip("â—â€¢*-Â·| ").strip()
        if not (25 < len(line) < 220):
            continue
        if not re.search(r"\d", line):
            continue
        lowered = line.lower()
        if any(verb in lowered for verb in _ACHIEVEMENT_VERBS):
            achievements.append(line)
        if len(achievements) >= 6:
            break
    return achievements


def analyze_resume_text(text: str) -> Dict[str, object]:
    """Analyze extracted resume text and return structured findings."""
    email_match = _EMAIL_RE.search(text)
    phone_match = _PHONE_RE.search(text)
    return {
        "name": _detect_name(text),
        "title": _detect_title(text),
        "years": _detect_years(text),
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "detected_skills": _detect_skills(text),
        "leadership_skills": _detect_leadership(text),
        "achievements": _detect_achievements(text),
        "char_count": len(text),
        "word_count": len(text.split()),
    }


# ---------------------------------------------------------------------- #
# Profile building
# ---------------------------------------------------------------------- #
def build_profile_from_resume(
    text: str, fallback: CandidateProfile
) -> Tuple[CandidateProfile, Dict[str, object]]:
    """Build a CandidateProfile from uploaded resume text.

    Every field comes from the uploaded document or falls back to the
    built-in profile - nothing is invented. Target roles stay as configured
    (they are the candidate's stated objectives, not resume facts).
    """
    info = analyze_resume_text(text)
    profile = fallback.model_copy()

    profile.name = str(info["name"] or fallback.name)
    title = str(info["title"] or fallback.current_title)
    profile.current_title = title
    profile.headline = title
    if info["email"]:
        profile.contact = str(info["email"])
    if info["years"]:
        profile.years_experience = int(info["years"])  # type: ignore[arg-type]

    detected_skills = list(info["detected_skills"])  # type: ignore[arg-type]
    if detected_skills:
        profile.core_skills = detected_skills
    profile.leadership_skills = list(info["leadership_skills"])  # type: ignore[arg-type]

    achievements = list(info["achievements"])  # type: ignore[arg-type]
    if achievements:
        profile.key_achievements = achievements

    summary_parts = [title]
    if info["years"]:
        summary_parts.append(f"with {info['years']}+ years of experience")
    if detected_skills:
        summary_parts.append(f"skilled in {', '.join(detected_skills[:8])}")
    profile.experience_summary = ". ".join(summary_parts) + "."

    profile.resume_text = text
    profile.resume_loaded = True
    return profile, info

