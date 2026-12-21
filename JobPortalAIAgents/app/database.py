"""SQLite storage: application tracker, persisted job results, analyses,
feedback, saved searches, settings and resume versions."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.models import (
    CANDIDATE_STATUSES,
    CLIENT_STATUSES,
    PIPELINE_STAGES,
    USER_STATUSES,
    VACANCY_STATUSES,
    User,
    UserCreate,
    UserStatusUpdate,
    Candidate,
    CandidateCreate,
    CandidateUpdate,
    Client,
    ClientCreate,
    ClientUpdate,
    JobPosting,
    PipelineCreate,
    PipelineEntry,
    PipelineUpdate,
    SavedSearch,
    TrackedApplication,
    TrackedApplicationCreate,
    TrackedApplicationUpdate,
    Vacancy,
    VacancyCreate,
    VacancyUpdate,
)

APPLICATION_STATUSES = [
    "Not Applied",
    "Applied",
    "Screening",
    "Interview Scheduled",
    "Interviewing",
    "Offer",
    "Rejected",
    "Withdrawn",
]

INTERVIEW_STATUSES = [
    "None",
    "Phone Screen",
    "Technical Interview",
    "System Design",
    "Hiring Manager",
    "Final Round",
    "Offer Discussion",
]


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _parse_ts(value: str) -> Optional[datetime]:
    for fmt in ("%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d %H:%M UTC"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            continue
    return None


class TrackerDatabase:
    """Thread-safe SQLite wrapper for all local persistence."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._init_schema()

    # ------------------------------------------------------------------ #
    # Connection helpers
    # ------------------------------------------------------------------ #
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS applications (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            company TEXT NOT NULL,
                            position TEXT NOT NULL,
                            location TEXT DEFAULT 'Not specified',
                            apply_url TEXT DEFAULT '',
                            match_score REAL,
                            ats_score REAL,
                            resume_version TEXT DEFAULT 'v1',
                            application_status TEXT DEFAULT 'Not Applied',
                            interview_status TEXT DEFAULT 'None',
                            interview_date TEXT,
                            notes TEXT DEFAULT '',
                            created_at TEXT,
                            updated_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS jobs (
                            id TEXT PRIMARY KEY,
                            title TEXT NOT NULL,
                            company TEXT NOT NULL,
                            location TEXT DEFAULT 'Not specified',
                            remote INTEGER DEFAULT 0,
                            url TEXT DEFAULT '',
                            apply_url TEXT DEFAULT '',
                            salary TEXT DEFAULT 'Not specified',
                            description TEXT DEFAULT '',
                            source TEXT DEFAULT '',
                            posted_date TEXT,
                            first_seen_at TEXT,
                            last_seen_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS analyses (
                            job_id TEXT NOT NULL,
                            kind TEXT NOT NULL,
                            payload TEXT NOT NULL,
                            created_at TEXT,
                            PRIMARY KEY (job_id, kind)
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS feedback (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            job_id TEXT,
                            company TEXT,
                            title TEXT,
                            direction TEXT,
                            created_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS saved_searches (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            keywords TEXT DEFAULT '',
                            location TEXT DEFAULT '',
                            country TEXT DEFAULT '',
                            remote_only INTEGER DEFAULT 1,
                            fan_out INTEGER DEFAULT 1,
                            sources TEXT DEFAULT '[]',
                            created_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS settings (
                            key TEXT PRIMARY KEY,
                            value TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS resume_versions (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            job_id TEXT NOT NULL,
                            label TEXT,
                            payload TEXT NOT NULL,
                            created_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS candidates (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            email TEXT DEFAULT '',
                            phone TEXT DEFAULT '',
                            location TEXT DEFAULT '',
                            current_title TEXT DEFAULT '',
                            years_experience INTEGER,
                            skills TEXT DEFAULT '[]',
                            resume_text TEXT DEFAULT '',
                            resume_filename TEXT DEFAULT '',
                            source TEXT DEFAULT 'Manual',
                            status TEXT DEFAULT 'Active',
                            notes TEXT DEFAULT '',
                            created_at TEXT,
                            updated_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS clients (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            industry TEXT DEFAULT '',
                            location TEXT DEFAULT '',
                            website TEXT DEFAULT '',
                            contact_name TEXT DEFAULT '',
                            contact_email TEXT DEFAULT '',
                            contact_phone TEXT DEFAULT '',
                            status TEXT DEFAULT 'Active',
                            notes TEXT DEFAULT '',
                            created_at TEXT,
                            updated_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS vacancies (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            client_id INTEGER NOT NULL,
                            title TEXT NOT NULL,
                            description TEXT DEFAULT '',
                            location TEXT DEFAULT '',
                            country TEXT DEFAULT '',
                            work_type TEXT DEFAULT 'onsite',
                            salary_min REAL,
                            salary_max REAL,
                            required_skills TEXT DEFAULT '[]',
                            nice_skills TEXT DEFAULT '[]',
                            status TEXT DEFAULT 'Open',
                            created_at TEXT,
                            updated_at TEXT
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS pipeline (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            candidate_id INTEGER NOT NULL,
                            vacancy_id INTEGER NOT NULL,
                            stage TEXT DEFAULT 'Sourced',
                            match_score REAL,
                            interview_date TEXT,
                            notes TEXT DEFAULT '',
                            created_at TEXT,
                            updated_at TEXT,
                            UNIQUE(candidate_id, vacancy_id)
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            email TEXT NOT NULL UNIQUE,
                            password_hash TEXT NOT NULL,
                            role TEXT DEFAULT 'candidate',
                            status TEXT DEFAULT 'Active',
                            candidate_id INTEGER,
                            created_at TEXT
                        )
                        """
                    )
                # Migration: older databases lack applications.interview_date.
                columns = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(applications)").fetchall()
                }
                if "interview_date" not in columns:
                    with conn:
                        conn.execute(
                            "ALTER TABLE applications ADD COLUMN interview_date TEXT"
                        )
                # Migration: older databases lack saved_searches.work_types.
                saved_columns = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(saved_searches)").fetchall()
                }
                if "work_types" not in saved_columns:
                    with conn:
                        conn.execute(
                            "ALTER TABLE saved_searches ADD COLUMN work_types TEXT DEFAULT '[]'"
                        )
                # Migration: older databases lack pipeline.interview_date.
                pipeline_columns = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(pipeline)").fetchall()
                }
                if "interview_date" not in pipeline_columns:
                    with conn:
                        conn.execute(
                            "ALTER TABLE pipeline ADD COLUMN interview_date TEXT"
                        )
            finally:
                conn.close()

    # ------------------------------------------------------------------ #
    # Application tracker CRUD
    # ------------------------------------------------------------------ #
    def add(self, payload: TrackedApplicationCreate) -> TrackedApplication:
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO applications
                            (company, position, location, apply_url, match_score,
                             ats_score, resume_version, application_status,
                             interview_status, interview_date, notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            payload.company,
                            payload.position,
                            payload.location,
                            payload.apply_url,
                            payload.match_score,
                            payload.ats_score,
                            payload.resume_version,
                            "Not Applied",
                            "None",
                            None,
                            payload.notes,
                            now,
                            now,
                        ),
                    )
                    new_id = cursor.lastrowid
            finally:
                conn.close()
        application = self.get(new_id)  # type: ignore[arg-type]
        return application  # type: ignore[return-value]

    def get(self, app_id: int) -> Optional[TrackedApplication]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM applications WHERE id = ?", (app_id,)
                ).fetchone()
            finally:
                conn.close()
        return self._to_model(row) if row else None

    def list(self) -> List[TrackedApplication]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM applications ORDER BY updated_at DESC, id DESC"
                ).fetchall()
            finally:
                conn.close()
        return [self._to_model(row) for row in rows]

    def find_duplicate(
        self, company: str, position: str
    ) -> Optional[TrackedApplication]:
        """Return an existing tracked application with the same company+position."""
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    """
                    SELECT * FROM applications
                    WHERE LOWER(company) = LOWER(?) AND LOWER(position) = LOWER(?)
                    LIMIT 1
                    """,
                    (company.strip(), position.strip()),
                ).fetchone()
            finally:
                conn.close()
        return self._to_model(row) if row else None

    def update(
        self, app_id: int, fields: TrackedApplicationUpdate
    ) -> Optional[TrackedApplication]:
        updates: Dict[str, object] = {}
        if fields.application_status is not None:
            if fields.application_status not in APPLICATION_STATUSES:
                raise ValueError(f"Invalid application status: {fields.application_status}")
            updates["application_status"] = fields.application_status
        if fields.interview_status is not None:
            if fields.interview_status not in INTERVIEW_STATUSES:
                raise ValueError(f"Invalid interview status: {fields.interview_status}")
            updates["interview_status"] = fields.interview_status
        if fields.resume_version is not None:
            updates["resume_version"] = fields.resume_version
        if fields.notes is not None:
            updates["notes"] = fields.notes
        if fields.match_score is not None:
            updates["match_score"] = fields.match_score
        if fields.ats_score is not None:
            updates["ats_score"] = fields.ats_score
        if fields.interview_date is not None:
            updates["interview_date"] = fields.interview_date
        if not updates:
            return self.get(app_id)

        updates["updated_at"] = _utcnow()
        set_clause = ", ".join(f"{column} = ?" for column in updates)
        values = list(updates.values()) + [app_id]
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        f"UPDATE applications SET {set_clause} WHERE id = ?", values
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        if not found:
            return None
        return self.get(app_id)

    def delete(self, app_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM applications WHERE id = ?", (app_id,)
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return found

    def stats(self) -> Dict[str, object]:
        applications = self.list()
        by_status: Dict[str, int] = {}
        for app in applications:
            by_status[app.application_status] = by_status.get(app.application_status, 0) + 1
        return {
            "total": len(applications),
            "by_status": by_status,
            "applied": sum(
                1 for a in applications if a.application_status != "Not Applied"
            ),
            "interviewing": sum(
                1 for a in applications if a.interview_status != "None"
            ),
            "offers": by_status.get("Offer", 0),
        }

    def followups(self, days: int = 7) -> List[Dict[str, object]]:
        """Applications in Applied/Screening with no update for >= N days."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, days))
        result: List[Dict[str, object]] = []
        for app in self.list():
            if app.application_status not in ("Applied", "Screening"):
                continue
            updated = _parse_ts(app.updated_at or "")
            if updated is None or updated >= cutoff:
                continue
            result.append(
                {
                    "id": app.id,
                    "company": app.company,
                    "position": app.position,
                    "application_status": app.application_status,
                    "days_waiting": (datetime.now(timezone.utc) - updated).days,
                    "apply_url": app.apply_url,
                }
            )
        result.sort(key=lambda item: item["days_waiting"], reverse=True)
        return result

    def funnel(self) -> Dict[str, object]:
        """Status counts plus weekly application activity (last 8 weeks)."""
        applications = self.list()
        by_status: Dict[str, int] = {}
        weekly: Dict[str, int] = {}
        for app in applications:
            by_status[app.application_status] = by_status.get(app.application_status, 0) + 1
            created = _parse_ts(app.created_at or "")
            if created is not None:
                iso = created.isocalendar()
                week_key = f"{iso[0]}-W{iso[1]:02d}"
                weekly[week_key] = weekly.get(week_key, 0) + 1
        ordered_weeks = sorted(weekly.items())[-8:]
        return {
            "by_status": by_status,
            "total": len(applications),
            "weekly": [{"week": key, "count": count} for key, count in ordered_weeks],
        }

    # ------------------------------------------------------------------ #
    # Persisted job results (survive restarts)
    # ------------------------------------------------------------------ #
    def upsert_jobs(self, jobs: List[JobPosting]) -> None:
        if not jobs:
            return
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.executemany(
                        """
                        INSERT INTO jobs
                            (id, title, company, location, remote, url, apply_url,
                             salary, description, source, posted_date,
                             first_seen_at, last_seen_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(id) DO UPDATE SET
                            title = excluded.title,
                            company = excluded.company,
                            location = excluded.location,
                            remote = excluded.remote,
                            url = excluded.url,
                            apply_url = excluded.apply_url,
                            salary = excluded.salary,
                            description = excluded.description,
                            source = excluded.source,
                            posted_date = excluded.posted_date,
                            last_seen_at = excluded.last_seen_at
                        """,
                        [
                            (
                                job.id,
                                job.title,
                                job.company,
                                job.location,
                                1 if job.remote else 0,
                                job.url,
                                job.apply_url,
                                job.salary,
                                job.description,
                                job.source,
                                job.posted_date,
                                now,
                                now,
                            )
                            for job in jobs
                        ],
                    )
            finally:
                conn.close()

    def get_job(self, job_id: str) -> Optional[JobPosting]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM jobs WHERE id = ?", (job_id,)
                ).fetchone()
            finally:
                conn.close()
        return self._job_from_row(row) if row else None

    def list_jobs(self, limit: int = 200) -> List[JobPosting]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM jobs ORDER BY last_seen_at DESC LIMIT ?",
                    (max(1, limit),),
                ).fetchall()
            finally:
                conn.close()
        return [self._job_from_row(row) for row in rows]

    def new_jobs_since(self, since: str) -> List[Dict[str, Any]]:
        """Jobs first seen after the given timestamp (UTC string)."""
        with self._lock:
            conn = self._connect()
            try:
                if since:
                    rows = conn.execute(
                        "SELECT * FROM jobs WHERE first_seen_at > ? "
                        "ORDER BY first_seen_at DESC LIMIT 100",
                        (since,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM jobs ORDER BY first_seen_at DESC LIMIT 50"
                    ).fetchall()
            finally:
                conn.close()
        result = []
        for row in rows:
            job = self._job_from_row(row)
            payload = job.model_dump()
            payload["first_seen_at"] = row["first_seen_at"]
            result.append(payload)
        return result

    # ------------------------------------------------------------------ #
    # Cached agent analyses (keyed by job id - avoids re-running LLM calls)
    # ------------------------------------------------------------------ #
    def save_analysis(self, job_id: str, kind: str, payload: Dict[str, Any]) -> None:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO analyses (job_id, kind, payload, created_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (job_id, kind, json.dumps(payload, default=str), _utcnow()),
                    )
            finally:
                conn.close()

    def get_analysis(self, job_id: str, kind: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT payload FROM analyses WHERE job_id = ? AND kind = ?",
                    (job_id, kind),
                ).fetchone()
            finally:
                conn.close()
        if not row:
            return None
        try:
            data = json.loads(row["payload"])
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None

    # ------------------------------------------------------------------ #
    # Feedback (thumbs up/down)
    # ------------------------------------------------------------------ #
    def add_feedback(
        self, job_id: str, company: str, title: str, direction: str
    ) -> None:
        if direction not in ("up", "down"):
            raise ValueError("direction must be 'up' or 'down'")
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO feedback (job_id, company, title, direction, created_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (job_id, company, title, direction, _utcnow()),
                    )
            finally:
                conn.close()

    def list_feedback(self, limit: int = 200) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM feedback ORDER BY id DESC LIMIT ?",
                    (max(1, limit),),
                ).fetchall()
            finally:
                conn.close()
        return [dict(row) for row in rows]

    def feedback_scores(self) -> Dict[str, float]:
        """Net feedback score per company: +1 per up, -1 per down."""
        scores: Dict[str, float] = {}
        for entry in self.list_feedback(1000):
            company = str(entry.get("company") or "").lower().strip()
            if not company:
                continue
            delta = 1.0 if entry.get("direction") == "up" else -1.0
            scores[company] = scores.get(company, 0.0) + delta
        return scores

    # ------------------------------------------------------------------ #
    # Saved searches
    # ------------------------------------------------------------------ #
    def save_search(
        self,
        name: str,
        keywords: str,
        location: str,
        country: str,
        fan_out: bool,
        sources: List[str],
        work_types: Optional[List[str]] = None,
    ) -> SavedSearch:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO saved_searches
                            (name, keywords, location, country, remote_only, fan_out,
                             sources, work_types, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            name,
                            keywords,
                            location,
                            country,
                            1 if (work_types or []) == ["remote"] else 0,
                            1 if fan_out else 0,
                            json.dumps(sources),
                            json.dumps(work_types or []),
                            _utcnow(),
                        ),
                    )
                    new_id = cursor.lastrowid
            finally:
                conn.close()
        entries = self.list_saved_searches()
        for entry in entries:
            if entry["id"] == new_id:
                return self._saved_from_dict(entry)  # type: ignore[arg-type]
        raise RuntimeError("Saved search could not be read back")

    def list_saved_searches(self) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM saved_searches ORDER BY id DESC"
                ).fetchall()
            finally:
                conn.close()
        result = []
        for row in rows:
            try:
                sources = json.loads(row["sources"] or "[]")
            except json.JSONDecodeError:
                sources = []
            try:
                work_types = json.loads(
                    row["work_types"] if "work_types" in row.keys() else "[]"
                )
            except json.JSONDecodeError:
                work_types = []
            if not work_types and row["remote_only"]:
                work_types = ["remote"]
            result.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "keywords": row["keywords"],
                    "location": row["location"],
                    "country": row["country"],
                    "remote_only": bool(row["remote_only"]),
                    "work_types": work_types,
                    "fan_out": bool(row["fan_out"]),
                    "sources": sources,
                    "created_at": row["created_at"],
                }
            )
        return result

    def delete_saved_search(self, search_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM saved_searches WHERE id = ?", (search_id,)
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return found

    @staticmethod
    def _saved_from_dict(entry: Dict[str, Any]) -> SavedSearch:
        return SavedSearch(
            id=entry["id"],
            name=entry["name"],
            keywords=entry["keywords"],
            location=entry["location"],
            country=entry["country"],
            work_types=entry.get("work_types") or [],
            remote_only=entry["remote_only"],
            fan_out=entry["fan_out"],
            sources=entry["sources"],
            created_at=entry["created_at"],
        )

    # ------------------------------------------------------------------ #
    # Settings (key/value)
    # ------------------------------------------------------------------ #
    def get_setting(self, key: str, default: str = "") -> str:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT value FROM settings WHERE key = ?", (key,)
                ).fetchone()
            finally:
                conn.close()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO settings (key, value) VALUES (?, ?)
                        ON CONFLICT(key) DO UPDATE SET value = excluded.value
                        """,
                        (key, value),
                    )
            finally:
                conn.close()

    # ------------------------------------------------------------------ #
    # Resume versions (snapshots per job)
    # ------------------------------------------------------------------ #
    def save_resume_version(self, job_id: str, label: str, payload: Dict[str, Any]) -> None:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO resume_versions (job_id, label, payload, created_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (job_id, label, json.dumps(payload, default=str), _utcnow()),
                    )
            finally:
                conn.close()

    def list_resume_versions(self, job_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM resume_versions WHERE job_id = ? ORDER BY id DESC",
                    (job_id,),
                ).fetchall()
            finally:
                conn.close()
        result = []
        for row in rows:
            try:
                payload = json.loads(row["payload"])
            except json.JSONDecodeError:
                payload = {}
            result.append(
                {
                    "id": row["id"],
                    "job_id": row["job_id"],
                    "label": row["label"],
                    "created_at": row["created_at"],
                    "report": payload,
                }
            )
        return result

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _to_model(row: sqlite3.Row) -> TrackedApplication:
        return TrackedApplication(
            id=row["id"],
            company=row["company"],
            position=row["position"],
            location=row["location"],
            apply_url=row["apply_url"],
            match_score=row["match_score"],
            ats_score=row["ats_score"],
            resume_version=row["resume_version"],
            application_status=row["application_status"],
            interview_status=row["interview_status"],
            interview_date=row["interview_date"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _job_from_row(row: sqlite3.Row) -> JobPosting:
        return JobPosting(
            id=row["id"],
            title=row["title"],
            company=row["company"],
            location=row["location"],
            remote=bool(row["remote"]),
            url=row["url"],
            apply_url=row["apply_url"],
            salary=row["salary"],
            description=row["description"],
            source=row["source"],
            posted_date=row["posted_date"],
        )

    # ------------------------------------------------------------------ #
    # Recruitment platform: candidates
    # ------------------------------------------------------------------ #
    def list_candidates(self, search: str = "") -> List[Candidate]:
        query = "SELECT * FROM candidates"
        params: List[Any] = []
        if search:
            query += (
                " WHERE LOWER(name) LIKE ? OR LOWER(email) LIKE ? "
                "OR LOWER(current_title) LIKE ?"
            )
            like = f"%{search.lower()}%"
            params = [like, like, like]
        query += " ORDER BY updated_at DESC"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(query, params).fetchall()
            finally:
                conn.close()
        return [self._candidate_from_row(row) for row in rows]

    def get_candidate(self, candidate_id: int) -> Optional[Candidate]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM candidates WHERE id = ?", (candidate_id,)
                ).fetchone()
            finally:
                conn.close()
        return self._candidate_from_row(row) if row else None

    def find_candidate_by_email(self, email: str) -> Optional[Candidate]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM candidates WHERE LOWER(email) = LOWER(?) LIMIT 1",
                    (email.strip(),),
                ).fetchone()
            finally:
                conn.close()
        return self._candidate_from_row(row) if row else None

    def add_candidate(self, payload: CandidateCreate) -> Candidate:
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO candidates
                            (name, email, phone, location, current_title,
                             years_experience, skills, source, status, notes,
                             created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?)
                        """,
                        (
                            payload.name,
                            payload.email,
                            payload.phone,
                            payload.location,
                            payload.current_title,
                            payload.years_experience,
                            json.dumps(payload.skills),
                            payload.source,
                            payload.notes,
                            now,
                            now,
                        ),
                    )
                    new_id = cursor.lastrowid
            finally:
                conn.close()
        return self.get_candidate(new_id)  # type: ignore[arg-type, return-value]

    def update_candidate(
        self, candidate_id: int, fields: CandidateUpdate
    ) -> Optional[Candidate]:
        updates: Dict[str, object] = {}
        if fields.email is not None:
            updates["email"] = fields.email
        if fields.phone is not None:
            updates["phone"] = fields.phone
        if fields.location is not None:
            updates["location"] = fields.location
        if fields.current_title is not None:
            updates["current_title"] = fields.current_title
        if fields.years_experience is not None:
            updates["years_experience"] = fields.years_experience
        if fields.skills is not None:
            updates["skills"] = json.dumps(fields.skills)
        if fields.status is not None:
            if fields.status not in CANDIDATE_STATUSES:
                raise ValueError(f"Invalid candidate status: {fields.status}")
            updates["status"] = fields.status
        if fields.notes is not None:
            updates["notes"] = fields.notes
        if not updates:
            return self.get_candidate(candidate_id)
        updates["updated_at"] = _utcnow()
        set_clause = ", ".join(f"{column} = ?" for column in updates)
        values = list(updates.values()) + [candidate_id]
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        f"UPDATE candidates SET {set_clause} WHERE id = ?", values
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return self.get_candidate(candidate_id) if found else None

    def update_candidate_resume(
        self,
        candidate_id: int,
        resume_text: str,
        resume_filename: str,
        skills: List[str],
        current_title: Optional[str] = None,
        years_experience: Optional[int] = None,
        location: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> Optional[Candidate]:
        updates: Dict[str, object] = {
            "resume_text": resume_text,
            "resume_filename": resume_filename,
            "skills": json.dumps(skills),
            "updated_at": _utcnow(),
        }
        if current_title:
            updates["current_title"] = current_title
        if years_experience is not None:
            updates["years_experience"] = years_experience
        if location:
            updates["location"] = location
        if phone:
            updates["phone"] = phone
        set_clause = ", ".join(f"{column} = ?" for column in updates)
        values = list(updates.values()) + [candidate_id]
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        f"UPDATE candidates SET {set_clause} WHERE id = ?", values
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return self.get_candidate(candidate_id) if found else None

    def delete_candidate(self, candidate_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM candidates WHERE id = ?", (candidate_id,)
                    )
                    found = cursor.rowcount > 0
                    if found:
                        conn.execute(
                            "DELETE FROM pipeline WHERE candidate_id = ?", (candidate_id,)
                        )
            finally:
                conn.close()
        return found

    @staticmethod
    def _candidate_from_row(row: sqlite3.Row) -> Candidate:
        try:
            skills = json.loads(row["skills"] or "[]")
        except json.JSONDecodeError:
            skills = []
        return Candidate(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            phone=row["phone"],
            location=row["location"],
            current_title=row["current_title"],
            years_experience=row["years_experience"],
            skills=skills,
            resume_text=row["resume_text"],
            resume_filename=row["resume_filename"],
            source=row["source"],
            status=row["status"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ------------------------------------------------------------------ #
    # Recruitment platform: clients
    # ------------------------------------------------------------------ #
    def list_clients(self, search: str = "") -> List[Client]:
        query = "SELECT * FROM clients"
        params: List[Any] = []
        if search:
            query += " WHERE LOWER(name) LIKE ? OR LOWER(industry) LIKE ?"
            like = f"%{search.lower()}%"
            params = [like, like]
        query += " ORDER BY updated_at DESC"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(query, params).fetchall()
            finally:
                conn.close()
        return [self._client_from_row(row) for row in rows]

    def get_client(self, client_id: int) -> Optional[Client]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM clients WHERE id = ?", (client_id,)
                ).fetchone()
            finally:
                conn.close()
        return self._client_from_row(row) if row else None

    def add_client(self, payload: ClientCreate) -> Client:
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO clients
                            (name, industry, location, website, contact_name,
                             contact_email, contact_phone, status, notes,
                             created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?)
                        """,
                        (
                            payload.name,
                            payload.industry,
                            payload.location,
                            payload.website,
                            payload.contact_name,
                            payload.contact_email,
                            payload.contact_phone,
                            payload.notes,
                            now,
                            now,
                        ),
                    )
                    new_id = cursor.lastrowid
            finally:
                conn.close()
        return self.get_client(new_id)  # type: ignore[arg-type, return-value]

    def update_client(self, client_id: int, fields: ClientUpdate) -> Optional[Client]:
        updates: Dict[str, object] = {}
        for column in (
            "industry",
            "location",
            "website",
            "contact_name",
            "contact_email",
            "contact_phone",
            "notes",
        ):
            value = getattr(fields, column)
            if value is not None:
                updates[column] = value
        if fields.status is not None:
            if fields.status not in CLIENT_STATUSES:
                raise ValueError(f"Invalid client status: {fields.status}")
            updates["status"] = fields.status
        if not updates:
            return self.get_client(client_id)
        updates["updated_at"] = _utcnow()
        set_clause = ", ".join(f"{column} = ?" for column in updates)
        values = list(updates.values()) + [client_id]
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        f"UPDATE clients SET {set_clause} WHERE id = ?", values
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return self.get_client(client_id) if found else None

    def delete_client(self, client_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM clients WHERE id = ?", (client_id,)
                    )
                    found = cursor.rowcount > 0
                    if found:
                        conn.execute(
                            "DELETE FROM pipeline WHERE vacancy_id IN "
                            "(SELECT id FROM vacancies WHERE client_id = ?)",
                            (client_id,),
                        )
                        conn.execute(
                            "DELETE FROM vacancies WHERE client_id = ?", (client_id,)
                        )
            finally:
                conn.close()
        return found

    @staticmethod
    def _client_from_row(row: sqlite3.Row) -> Client:
        return Client(
            id=row["id"],
            name=row["name"],
            industry=row["industry"],
            location=row["location"],
            website=row["website"],
            contact_name=row["contact_name"],
            contact_email=row["contact_email"],
            contact_phone=row["contact_phone"],
            status=row["status"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ------------------------------------------------------------------ #
    # Recruitment platform: vacancies
    # ------------------------------------------------------------------ #
    def list_vacancies(self, status: str = "", client_id: Optional[int] = None) -> List[Vacancy]:
        query = (
            "SELECT v.*, c.name AS client_name FROM vacancies v "
            "LEFT JOIN clients c ON v.client_id = c.id"
        )
        conditions = []
        params: List[Any] = []
        if status:
            conditions.append("v.status = ?")
            params.append(status)
        if client_id is not None:
            conditions.append("v.client_id = ?")
            params.append(client_id)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY v.updated_at DESC"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(query, params).fetchall()
            finally:
                conn.close()
        return [self._vacancy_from_row(row) for row in rows]

    def get_vacancy(self, vacancy_id: int) -> Optional[Vacancy]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT v.*, c.name AS client_name FROM vacancies v "
                    "LEFT JOIN clients c ON v.client_id = c.id WHERE v.id = ?",
                    (vacancy_id,),
                ).fetchone()
            finally:
                conn.close()
        return self._vacancy_from_row(row) if row else None

    def add_vacancy(self, payload: VacancyCreate) -> Vacancy:
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO vacancies
                            (client_id, title, description, location, country,
                             work_type, salary_min, salary_max, required_skills,
                             nice_skills, status, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?, ?)
                        """,
                        (
                            payload.client_id,
                            payload.title,
                            payload.description,
                            payload.location,
                            payload.country,
                            payload.work_type,
                            payload.salary_min,
                            payload.salary_max,
                            json.dumps(payload.required_skills),
                            json.dumps(payload.nice_skills),
                            now,
                            now,
                        ),
                    )
                    new_id = cursor.lastrowid
            finally:
                conn.close()
        return self.get_vacancy(new_id)  # type: ignore[arg-type, return-value]

    def update_vacancy(self, vacancy_id: int, fields: VacancyUpdate) -> Optional[Vacancy]:
        updates: Dict[str, object] = {}
        for column in ("title", "description", "location", "work_type"):
            value = getattr(fields, column)
            if value is not None:
                updates[column] = value
        if fields.salary_min is not None:
            updates["salary_min"] = fields.salary_min
        if fields.salary_max is not None:
            updates["salary_max"] = fields.salary_max
        if fields.required_skills is not None:
            updates["required_skills"] = json.dumps(fields.required_skills)
        if fields.nice_skills is not None:
            updates["nice_skills"] = json.dumps(fields.nice_skills)
        if fields.status is not None:
            if fields.status not in VACANCY_STATUSES:
                raise ValueError(f"Invalid vacancy status: {fields.status}")
            updates["status"] = fields.status
        if not updates:
            return self.get_vacancy(vacancy_id)
        updates["updated_at"] = _utcnow()
        set_clause = ", ".join(f"{column} = ?" for column in updates)
        values = list(updates.values()) + [vacancy_id]
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        f"UPDATE vacancies SET {set_clause} WHERE id = ?", values
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return self.get_vacancy(vacancy_id) if found else None

    def delete_vacancy(self, vacancy_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM vacancies WHERE id = ?", (vacancy_id,)
                    )
                    found = cursor.rowcount > 0
                    if found:
                        conn.execute(
                            "DELETE FROM pipeline WHERE vacancy_id = ?", (vacancy_id,)
                        )
            finally:
                conn.close()
        return found

    @staticmethod
    def _vacancy_from_row(row: sqlite3.Row) -> Vacancy:
        try:
            required = json.loads(row["required_skills"] or "[]")
        except json.JSONDecodeError:
            required = []
        try:
            nice = json.loads(row["nice_skills"] or "[]")
        except json.JSONDecodeError:
            nice = []
        return Vacancy(
            id=row["id"],
            client_id=row["client_id"],
            client_name=row["client_name"] if "client_name" in row.keys() else "",
            title=row["title"],
            description=row["description"],
            location=row["location"],
            country=row["country"],
            work_type=row["work_type"],
            salary_min=row["salary_min"],
            salary_max=row["salary_max"],
            required_skills=required,
            nice_skills=nice,
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ------------------------------------------------------------------ #
    # Recruitment platform: pipeline
    # ------------------------------------------------------------------ #
    def list_pipeline(self, stage: str = "") -> List[PipelineEntry]:
        query = (
            "SELECT p.*, ca.name AS candidate_name, ca.current_title AS candidate_title, "
            "v.title AS vacancy_title, cl.name AS client_name "
            "FROM pipeline p "
            "JOIN candidates ca ON p.candidate_id = ca.id "
            "JOIN vacancies v ON p.vacancy_id = v.id "
            "LEFT JOIN clients cl ON v.client_id = cl.id"
        )
        params: List[Any] = []
        if stage:
            query += " WHERE p.stage = ?"
            params.append(stage)
        query += " ORDER BY p.updated_at DESC"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(query, params).fetchall()
            finally:
                conn.close()
        return [self._pipeline_from_row(row) for row in rows]

    def add_pipeline(self, payload: PipelineCreate) -> PipelineEntry:
        if payload.stage not in PIPELINE_STAGES:
            raise ValueError(f"Invalid pipeline stage: {payload.stage}")
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO pipeline
                            (candidate_id, vacancy_id, stage, notes, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            payload.candidate_id,
                            payload.vacancy_id,
                            payload.stage,
                            payload.notes,
                            now,
                            now,
                        ),
                    )
                    new_id = cursor.lastrowid
            except sqlite3.IntegrityError as exc:
                raise ValueError(
                    "This candidate is already in the pipeline for this vacancy."
                ) from exc
            finally:
                conn.close()
        entries = self.list_pipeline()
        for entry in entries:
            if entry.id == new_id:
                return entry
        raise RuntimeError("Pipeline entry could not be read back")

    def update_pipeline(
        self, entry_id: int, fields: PipelineUpdate
    ) -> Optional[PipelineEntry]:
        updates: Dict[str, object] = {}
        if fields.stage is not None:
            if fields.stage not in PIPELINE_STAGES:
                raise ValueError(f"Invalid pipeline stage: {fields.stage}")
            updates["stage"] = fields.stage
        if fields.notes is not None:
            updates["notes"] = fields.notes
        if fields.match_score is not None:
            updates["match_score"] = fields.match_score
        if fields.interview_date is not None:
            updates["interview_date"] = fields.interview_date
        if not updates:
            return None if self.get_pipeline_entry(entry_id) is None else self.get_pipeline_entry(entry_id)
        updates["updated_at"] = _utcnow()
        set_clause = ", ".join(f"{column} = ?" for column in updates)
        values = list(updates.values()) + [entry_id]
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        f"UPDATE pipeline SET {set_clause} WHERE id = ?", values
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return self.get_pipeline_entry(entry_id) if found else None

    def get_pipeline_entry(self, entry_id: int) -> Optional[PipelineEntry]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT p.*, ca.name AS candidate_name, "
                    "ca.current_title AS candidate_title, "
                    "v.title AS vacancy_title, cl.name AS client_name "
                    "FROM pipeline p "
                    "JOIN candidates ca ON p.candidate_id = ca.id "
                    "JOIN vacancies v ON p.vacancy_id = v.id "
                    "LEFT JOIN clients cl ON v.client_id = cl.id "
                    "WHERE p.id = ?",
                    (entry_id,),
                ).fetchone()
            finally:
                conn.close()
        return self._pipeline_from_row(row) if row else None

    def delete_pipeline_entry(self, entry_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM pipeline WHERE id = ?", (entry_id,)
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return found

    def recruitment_stats(self) -> Dict[str, object]:
        with self._lock:
            conn = self._connect()
            try:
                candidates = conn.execute(
                    "SELECT COUNT(*) FROM candidates"
                ).fetchone()[0]
                active_candidates = conn.execute(
                    "SELECT COUNT(*) FROM candidates WHERE status = 'Active'"
                ).fetchone()[0]
                clients = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
                open_vacancies = conn.execute(
                    "SELECT COUNT(*) FROM vacancies WHERE status = 'Open'"
                ).fetchone()[0]
                pipeline_total = conn.execute(
                    "SELECT COUNT(*) FROM pipeline"
                ).fetchone()[0]
                hired = conn.execute(
                    "SELECT COUNT(*) FROM pipeline WHERE stage = 'Hired'"
                ).fetchone()[0]
                by_stage = {
                    row["stage"]: row["n"]
                    for row in conn.execute(
                        "SELECT stage, COUNT(*) AS n FROM pipeline GROUP BY stage"
                    ).fetchall()
                }
            finally:
                conn.close()
        return {
            "candidates": candidates,
            "active_candidates": active_candidates,
            "clients": clients,
            "open_vacancies": open_vacancies,
            "pipeline_total": pipeline_total,
            "hired": hired,
            "by_stage": by_stage,
        }

    @staticmethod
    def _pipeline_from_row(row: sqlite3.Row) -> PipelineEntry:
        return PipelineEntry(
            id=row["id"],
            candidate_id=row["candidate_id"],
            vacancy_id=row["vacancy_id"],
            candidate_name=row["candidate_name"],
            candidate_title=row["candidate_title"],
            vacancy_title=row["vacancy_title"],
            client_name=row["client_name"],
            stage=row["stage"],
            match_score=row["match_score"],
            interview_date=row["interview_date"] if "interview_date" in row.keys() else None,
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ------------------------------------------------------------------ #
    # Users (authentication & RBAC)
    # ------------------------------------------------------------------ #
    def count_users(self) -> int:
        with self._lock:
            conn = self._connect()
            try:
                return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            finally:
                conn.close()

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        role: str,
        status: str,
        candidate_id: Optional[int] = None,
    ) -> User:
        now = _utcnow()
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        """
                        INSERT INTO users
                            (name, email, password_hash, role, status, candidate_id, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (name, email, password_hash, role, status, candidate_id, now),
                    )
                    new_id = cursor.lastrowid
            except sqlite3.IntegrityError as exc:
                raise ValueError("An account with this email already exists.") from exc
            finally:
                conn.close()
        return self.get_user(new_id)  # type: ignore[return-value]

    def get_user(self, user_id: int) -> Optional[User]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM users WHERE id = ?", (user_id,)
                ).fetchone()
            finally:
                conn.close()
        return self._user_from_row(row) if row else None

    def get_password_hash(self, user_id: int) -> str:
        """Return the stored password hash for a user (for verification)."""
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT password_hash FROM users WHERE id = ?", (user_id,)
                ).fetchone()
            finally:
                conn.close()
        return row["password_hash"] if row else ""

    def get_user_by_email(self, email: str) -> Optional[User]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM users WHERE LOWER(email) = LOWER(?) LIMIT 1",
                    (email.strip(),),
                ).fetchone()
            finally:
                conn.close()
        return self._user_from_row(row) if row else None

    def list_users(self) -> List[User]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
            finally:
                conn.close()
        return [self._user_from_row(row) for row in rows]

    def update_user_status(self, user_id: int, status: str) -> Optional[User]:
        if status not in USER_STATUSES:
            raise ValueError(f"Invalid user status: {status}")
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "UPDATE users SET status = ? WHERE id = ?", (status, user_id)
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return self.get_user(user_id) if found else None

    def delete_user(self, user_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cursor = conn.execute(
                        "DELETE FROM users WHERE id = ?", (user_id,)
                    )
                    found = cursor.rowcount > 0
            finally:
                conn.close()
        return found

    @staticmethod
    def _user_from_row(row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=row["role"],
            status=row["status"],
            candidate_id=row["candidate_id"],
            created_at=row["created_at"] or "",
        )
