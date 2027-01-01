
"""
Unified database configuration for TechBank Global.

SQLAlchemy/Alembic manages the unified platform schema.
TrackerDatabase manages legacy tracker tables separately.

SQLAlchemy tables:
    sources, countries, locations, jobs, applications,
    ingestion_runs, hiring_signals, contacts,
    outreach_activities, candidate_profiles,
    company_snapshots, lead_assessments

Legacy SQLite tables:
    tracker_jobs, tracker_applications, analyses, feedback,
    saved_searches, settings, resume_versions, candidates,
    clients, vacancies, pipeline, users
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.config import settings


# =========================================================
# CENTRAL DATABASE CONFIGURATION
# =========================================================

app_settings = settings()
DATABASE_URL = app_settings.DATABASE_URL

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured")

database_url = make_url(DATABASE_URL)
IS_SQLITE = database_url.get_backend_name() == "sqlite"

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# LEGACY TRACKER DATABASE PATH
# =========================================================

if IS_SQLITE and database_url.database not in (None, "", ":memory:"):
    DEFAULT_DB_PATH = Path(database_url.database).expanduser()

    if not DEFAULT_DB_PATH.is_absolute():
        DEFAULT_DB_PATH = (Path.cwd() / DEFAULT_DB_PATH).resolve()
else:
    DEFAULT_DB_PATH = Path(
        os.getenv("DATABASE_PATH", str(DATA_DIR / "tracker.db"))
    ).expanduser().resolve()

DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


# =========================================================
# SQLALCHEMY ENGINE
# =========================================================

connect_args: dict[str, Any] = {}

if IS_SQLITE:
    connect_args = {
        "check_same_thread": False,
        "timeout": 30,
    }

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)


if IS_SQLITE:

    @event.listens_for(engine, "connect")
    def configure_sqlite(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("PRAGMA busy_timeout = 30000")
        finally:
            cursor.close()


# =========================================================
# SESSION FACTORY
# =========================================================

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db():
    """FastAPI dependency providing a SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =========================================================
# CONSTANTS AND HELPERS
# =========================================================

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


def _parse_ts(value: str | None) -> Optional[datetime]:
    for fmt in (
        "%Y-%m-%d %H:%M:%S UTC",
        "%Y-%m-%d %H:%M UTC",
    ):
        try:
            return datetime.strptime(value, fmt).replace(
                tzinfo=timezone.utc
            )
        except (ValueError, TypeError):
            continue
    return None


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _json_load(value: str | None, default: Any = None) -> Any:
    if value is None:
        return default
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return default


# =========================================================
# LEGACY TRACKER DATABASE
# =========================================================

class TrackerDatabase:
    """
    Legacy SQLite tracker storage.

    The new ORM jobs and applications tables are managed
    exclusively by SQLAlchemy and Alembic.
    """

    def __init__(
        self,
        db_path: Path | str = DEFAULT_DB_PATH,
    ) -> None:
        self.db_path = str(Path(db_path).expanduser().resolve())
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self._init_schema()

    # -----------------------------------------------------
    # CONNECTION
    # -----------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.db_path,
            check_same_thread=False,
            timeout=30,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 30000")
        return conn

    # -----------------------------------------------------
    # SCHEMA INITIALIZATION
    # -----------------------------------------------------

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript("""
                    CREATE TABLE IF NOT EXISTS tracker_jobs (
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
                    );

                    CREATE TABLE IF NOT EXISTS tracker_applications (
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
                    );

                    CREATE TABLE IF NOT EXISTS analyses (
                        job_id TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        payload TEXT NOT NULL,
                        created_at TEXT,
                        PRIMARY KEY (job_id, kind)
                    );

                    CREATE TABLE IF NOT EXISTS feedback (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_id TEXT,
                        company TEXT,
                        title TEXT,
                        direction TEXT,
                        created_at TEXT
                    );

                    CREATE TABLE IF NOT EXISTS saved_searches (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        keywords TEXT DEFAULT '',
                        location TEXT DEFAULT '',
                        country TEXT DEFAULT '',
                        remote_only INTEGER DEFAULT 1,
                        fan_out INTEGER DEFAULT 1,
                        sources TEXT DEFAULT '[]',
                        work_types TEXT DEFAULT '[]',
                        created_at TEXT
                    );

                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT
                    );

                    CREATE TABLE IF NOT EXISTS resume_versions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_id TEXT NOT NULL,
                        label TEXT,
                        payload TEXT NOT NULL,
                        created_at TEXT
                    );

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
                    );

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
                    );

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
                    );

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
                    );

                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL,
                        role TEXT DEFAULT 'candidate',
                        status TEXT DEFAULT 'Active',
                        candidate_id INTEGER,
                        created_at TEXT
                    );

                    CREATE INDEX IF NOT EXISTS ix_tracker_jobs_company
                        ON tracker_jobs(company);

                    CREATE INDEX IF NOT EXISTS ix_tracker_jobs_title
                        ON tracker_jobs(title);

                    CREATE INDEX IF NOT EXISTS ix_tracker_applications_status
                        ON tracker_applications(application_status);

                    CREATE INDEX IF NOT EXISTS ix_analyses_job_id
                        ON analyses(job_id);

                    CREATE INDEX IF NOT EXISTS ix_feedback_job_id
                        ON feedback(job_id);

                    CREATE INDEX IF NOT EXISTS ix_resume_versions_job_id
                        ON resume_versions(job_id);
                """)

                self._ensure_column(
                    conn, "tracker_applications", "interview_date", "TEXT"
                )
                self._ensure_column(
                    conn, "saved_searches", "work_types", "TEXT DEFAULT '[]'"
                )
                self._ensure_column(
                    conn, "pipeline", "interview_date", "TEXT"
                )

                conn.commit()
            finally:
                conn.close()

    @staticmethod
    def _ensure_column(
        conn: sqlite3.Connection,
        table: str,
        column: str,
        definition: str,
    ) -> None:
        # Table and column names are internal constants, not user input.
        columns = {
            row["name"]
            for row in conn.execute(
                f"PRAGMA table_info({table})"
            ).fetchall()
        }

        if column not in columns:
            conn.execute(
                f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
            )

    # -----------------------------------------------------
    # GENERIC QUERY HELPERS
    # -----------------------------------------------------

    def _fetchone(self, query: str, params: tuple = ()) -> Optional[dict]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(query, params).fetchone()
                return dict(row) if row else None
            finally:
                conn.close()

    def _fetchall(self, query: str, params: tuple = ()) -> list[dict]:
        with self._lock:
            conn = self._connect()
            try:
                return [dict(row) for row in conn.execute(query, params).fetchall()]
            finally:
                conn.close()

    def _execute(self, query: str, params: tuple = ()) -> int:
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(query, params)
                conn.commit()
                return cursor.lastrowid or cursor.rowcount
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    # -----------------------------------------------------
    # TRACKER JOBS
    # -----------------------------------------------------

    def save_job(self, job: dict[str, Any]) -> None:
        now = _utcnow()
        job_id = str(job.get("id") or job.get("job_id") or "")

        if not job_id:
            raise ValueError("Job id is required")

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("""
                    INSERT INTO tracker_jobs (
                        id, title, company, location, remote, url,
                        apply_url, salary, description, source,
                        posted_date, first_seen_at, last_seen_at
                    )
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
                """, (
                    job_id,
                    job.get("title", ""),
                    job.get("company", job.get("company_name", "")),
                    job.get("location", "Not specified"),
                    int(bool(job.get("remote", job.get("is_remote", False)))),
                    job.get("url", job.get("job_url", "")),
                    job.get("apply_url", ""),
                    job.get("salary", "Not specified"),
                    job.get("description", ""),
                    job.get("source", ""),
                    job.get("posted_date"),
                    job.get("first_seen_at") or now,
                    now,
                ))
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def get_job(self, job_id: str) -> Optional[dict]:
        return self._fetchone(
            "SELECT * FROM tracker_jobs WHERE id = ?",
            (str(job_id),),
        )

    def get_jobs(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        return self._fetchall("""
            SELECT * FROM tracker_jobs
            ORDER BY last_seen_at DESC
            LIMIT ? OFFSET ?
        """, (limit, offset))

    def delete_job(self, job_id: str) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    "DELETE FROM tracker_jobs WHERE id = ?",
                    (str(job_id),),
                )
                conn.commit()
                return cursor.rowcount > 0
            finally:
                conn.close()

    # -----------------------------------------------------
    # TRACKER APPLICATIONS
    # -----------------------------------------------------

    def create_application(self, application: dict[str, Any]) -> int:
        now = _utcnow()
        return self._execute("""
            INSERT INTO tracker_applications (
                company, position, location, apply_url,
                match_score, ats_score, resume_version,
                application_status, interview_status,
                interview_date, notes, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            application.get("company", ""),
            application.get("position", application.get("title", "")),
            application.get("location", "Not specified"),
            application.get("apply_url", ""),
            application.get("match_score"),
            application.get("ats_score"),
            application.get("resume_version", "v1"),
            application.get("application_status", "Not Applied"),
            application.get("interview_status", "None"),
            application.get("interview_date"),
            application.get("notes", ""),
            now,
            now,
        ))

    def get_application(self, application_id: int) -> Optional[dict]:
        return self._fetchone(
            "SELECT * FROM tracker_applications WHERE id = ?",
            (application_id,),
        )

    def get_applications(
        self,
        status: Optional[str] = None,
    ) -> list[dict]:
        if status:
            return self._fetchall("""
                SELECT * FROM tracker_applications
                WHERE application_status = ?
                ORDER BY created_at DESC
            """, (status,))

        return self._fetchall("""
            SELECT * FROM tracker_applications
            ORDER BY created_at DESC
        """)

    def update_application(
        self,
        application_id: int,
        updates: dict[str, Any],
    ) -> bool:
        allowed = {
            "company", "position", "location", "apply_url",
            "match_score", "ats_score", "resume_version",
            "application_status", "interview_status",
            "interview_date", "notes",
        }

        fields = {
            key: value for key, value in updates.items()
            if key in allowed
        }

        if not fields:
            return False

        fields["updated_at"] = _utcnow()
        assignments = ", ".join(f"{key} = ?" for key in fields)
        params = tuple(fields.values()) + (application_id,)

        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    f"UPDATE tracker_applications SET {assignments} WHERE id = ?",
                    params,
                )
                conn.commit()
                return cursor.rowcount > 0
            finally:
                conn.close()

    def delete_application(self, application_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    "DELETE FROM tracker_applications WHERE id = ?",
                    (application_id,),
                )
                conn.commit()
                return cursor.rowcount > 0
            finally:
                conn.close()

    # -----------------------------------------------------
    # ANALYSES
    # -----------------------------------------------------

    def save_analysis(
        self,
        job_id: str,
        kind: str,
        payload: Any,
    ) -> None:
        self._execute("""
            INSERT INTO analyses (job_id, kind, payload, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(job_id, kind) DO UPDATE SET
                payload = excluded.payload,
                created_at = excluded.created_at
        """, (str(job_id), kind, _json_dump(payload), _utcnow()))

    def get_analysis(
        self,
        job_id: str,
        kind: str,
    ) -> Any:
        row = self._fetchone("""
            SELECT payload FROM analyses
            WHERE job_id = ? AND kind = ?
        """, (str(job_id), kind))

        return _json_load(row["payload"]) if row else None

    # -----------------------------------------------------
    # FEEDBACK
    # -----------------------------------------------------

    def save_feedback(
        self,
        job_id: Optional[str],
        company: Optional[str],
        title: Optional[str],
        direction: str,
    ) -> int:
        return self._execute("""
            INSERT INTO feedback (
                job_id, company, title, direction, created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (job_id, company, title, direction, _utcnow()))

    def get_feedback(self, limit: int = 100) -> list[dict]:
        return self._fetchall("""
            SELECT * FROM feedback
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))

    # -----------------------------------------------------
    # SAVED SEARCHES
    # -----------------------------------------------------

    def save_search(self, search: dict[str, Any]) -> int:
        return self._execute("""
            INSERT INTO saved_searches (
                name, keywords, location, country, remote_only,
                fan_out, sources, work_types, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            search.get("name", "Saved search"),
            search.get("keywords", ""),
            search.get("location", ""),
            search.get("country", ""),
            int(bool(search.get("remote_only", True))),
            int(bool(search.get("fan_out", True))),
            _json_dump(search.get("sources", [])),
            _json_dump(search.get("work_types", [])),
            _utcnow(),
        ))

    def get_saved_searches(self) -> list[dict]:
        results = self._fetchall("""
            SELECT * FROM saved_searches
            ORDER BY created_at DESC
        """)

        for row in results:
            row["sources"] = _json_load(row.get("sources"), [])
            row["work_types"] = _json_load(row.get("work_types"), [])

        return results

    def delete_saved_search(self, search_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    "DELETE FROM saved_searches WHERE id = ?",
                    (search_id,),
                )
                conn.commit()
                return cursor.rowcount > 0
            finally:
                conn.close()

    # -----------------------------------------------------
    # SETTINGS
    # -----------------------------------------------------

    def set_setting(self, key: str, value: Any) -> None:
        self._execute("""
            INSERT INTO settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key, _json_dump(value)))

    def get_setting(self, key: str, default: Any = None) -> Any:
        row = self._fetchone(
            "SELECT value FROM settings WHERE key = ?",
            (key,),
        )
        return _json_load(row["value"], default) if row else default

    # -----------------------------------------------------
    # RESUME VERSIONS
    # -----------------------------------------------------

    def save_resume_version(
        self,
        job_id: str,
        payload: Any,
        label: Optional[str] = None,
    ) -> int:
        return self._execute("""
            INSERT INTO resume_versions (
                job_id, label, payload, created_at
            )
            VALUES (?, ?, ?, ?)
        """, (str(job_id), label, _json_dump(payload), _utcnow()))

    def get_resume_versions(self, job_id: str) -> list[dict]:
        results = self._fetchall("""
            SELECT * FROM resume_versions
            WHERE job_id = ?
            ORDER BY created_at DESC
        """, (str(job_id),))

        for row in results:
            row["payload"] = _json_load(row.get("payload"), {})

        return results


    # -----------------------------------------------------
    # AUTHENTICATION AND USER PERSISTENCE
    # -----------------------------------------------------

    @staticmethod
    def _user_from_row(row: Optional[dict]):
        """Convert a database row into a safe public User model."""
        if row is None:
            return None

        from app.models import User

        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=row["role"],
            status=row["status"],
            candidate_id=row.get("candidate_id"),
            created_at=row.get("created_at") or "",
        )

    def get_user(self, user_id: int):
        row = self._fetchone(
            "SELECT * FROM users WHERE id = ?",
            (int(user_id),),
        )
        return self._user_from_row(row)

    def get_user_by_email(self, email: str):
        normalized_email = (email or "").strip().lower()
        row = self._fetchone(
            "SELECT * FROM users WHERE email = ?",
            (normalized_email,),
        )
        return self._user_from_row(row)

    def get_password_hash(self, user_id: int) -> str:
        row = self._fetchone(
            "SELECT password_hash FROM users WHERE id = ?",
            (int(user_id),),
        )
        return row["password_hash"] if row else ""

    def count_users(self) -> int:
        row = self._fetchone("SELECT COUNT(*) AS total FROM users")
        return int(row["total"]) if row else 0

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        role: str = "candidate",
        status: str = "Active",
        candidate_id: Optional[int] = None,
        bootstrap: bool = False,
    ):
        """Create a user; bootstrap creation is serialized and guarded."""
        normalized_email = (email or "").strip().lower()
        clean_name = (name or "").strip()

        if not clean_name or not normalized_email or not password_hash:
            raise ValueError("Name, email and password hash are required.")

        if role not in ("candidate", "recruiter", "admin"):
            raise ValueError("Invalid user role.")

        if status not in ("Active", "Pending", "Disabled"):
            raise ValueError("Invalid user status.")

        from app.models import User

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                if bootstrap:
                    existing_count = conn.execute(
                        "SELECT COUNT(*) FROM users"
                    ).fetchone()[0]

                    if existing_count != 0:
                        raise ValueError(
                            "Administrator bootstrap has already been completed."
                        )

                    role = "admin"
                    status = "Active"

                cursor = conn.execute("""
                    INSERT INTO users (
                        name, email, password_hash, role,
                        status, candidate_id, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    clean_name,
                    normalized_email,
                    password_hash,
                    role,
                    status,
                    candidate_id,
                    _utcnow(),
                ))

                user_id = cursor.lastrowid

                row = conn.execute(
                    "SELECT * FROM users WHERE id = ?",
                    (user_id,),
                ).fetchone()

                conn.commit()
                return User(
                    id=row["id"],
                    name=row["name"],
                    email=row["email"],
                    role=row["role"],
                    status=row["status"],
                    candidate_id=row["candidate_id"],
                    created_at=row["created_at"] or "",
                )

            except sqlite3.IntegrityError as exc:
                conn.rollback()
                message = str(exc).lower()
                if "unique" in message:
                    raise ValueError(
                        "An account with this email already exists."
                    ) from exc
                raise
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def register_candidate_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        bootstrap: bool = False,
    ):
        """Atomically create a candidate record and its portal account."""
        clean_name = (name or "").strip()
        normalized_email = (email or "").strip().lower()

        if not clean_name or not normalized_email or not password_hash:
            raise ValueError("Name, email and password hash are required.")

        from app.models import User

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                if bootstrap:
                    existing_count = conn.execute(
                        "SELECT COUNT(*) FROM users"
                    ).fetchone()[0]

                    if existing_count != 0:
                        raise ValueError(
                            "Administrator bootstrap has already been completed."
                        )

                    raise ValueError(
                        "The first account must use administrator registration."
                    )

                existing_user = conn.execute(
                    "SELECT id FROM users WHERE LOWER(TRIM(email)) = ?",
                    (normalized_email,),
                ).fetchone()

                if existing_user:
                    raise ValueError(
                        "An account with this email already exists."
                    )

                existing_candidate = conn.execute(
                    """
                    SELECT id FROM candidates
                    WHERE LOWER(TRIM(email)) = ?
                    LIMIT 1
                    """,
                    (normalized_email,),
                ).fetchone()

                if existing_candidate:
                    raise ValueError(
                        "A candidate with this email already exists."
                    )

                now = _utcnow()

                candidate_cursor = conn.execute(
                    """
                    INSERT INTO candidates (
                        name, email, phone, location, current_title,
                        years_experience, skills, source, notes,
                        status, created_at, updated_at
                    )
                    VALUES (?, ?, '', '', '', NULL, ?, ?, ?, 'Active', ?, ?)
                    """,
                    (
                        clean_name,
                        normalized_email,
                        _json_dump([]),
                        "Portal Account",
                        "Auto-created from candidate registration.",
                        now,
                        now,
                    ),
                )

                candidate_id = candidate_cursor.lastrowid

                user_cursor = conn.execute(
                    """
                    INSERT INTO users (
                        name, email, password_hash, role,
                        status, candidate_id, created_at
                    )
                    VALUES (?, ?, ?, 'candidate', 'Active', ?, ?)
                    """,
                    (
                        clean_name,
                        normalized_email,
                        password_hash,
                        candidate_id,
                        now,
                    ),
                )

                row = conn.execute(
                    "SELECT * FROM users WHERE id = ?",
                    (user_cursor.lastrowid,),
                ).fetchone()

                conn.commit()

                return User(
                    id=row["id"],
                    name=row["name"],
                    email=row["email"],
                    role=row["role"],
                    status=row["status"],
                    candidate_id=row["candidate_id"],
                    created_at=row["created_at"] or "",
                )

            except sqlite3.IntegrityError as exc:
                conn.rollback()
                message = str(exc).lower()
                if "unique" in message:
                    raise ValueError(
                        "An account or candidate with this email already exists."
                    ) from exc
                raise
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    def list_users(self) -> list:
        rows = self._fetchall(
            "SELECT * FROM users ORDER BY created_at DESC, id DESC"
        )
        return [
            self._user_from_row(row)
            for row in rows
        ]

    def update_user_status(self, user_id: int, status: str):
        if status not in ("Active", "Pending", "Disabled"):
            raise ValueError(
                "Status must be Active, Pending or Disabled."
            )

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                target = conn.execute(
                    "SELECT role, status FROM users WHERE id = ?",
                    (int(user_id),),
                ).fetchone()

                if target is None:
                    conn.rollback()
                    return None

                if (
                    target["role"] == "admin"
                    and target["status"] == "Active"
                    and status != "Active"
                ):
                    active_admins = conn.execute(
                        """
                        SELECT COUNT(*) FROM users
                        WHERE role = 'admin' AND status = 'Active'
                        """
                    ).fetchone()[0]

                    if active_admins <= 1:
                        raise ValueError(
                            "The last active administrator cannot be disabled."
                        )

                conn.execute(
                    "UPDATE users SET status = ? WHERE id = ?",
                    (status, int(user_id)),
                )

                row = conn.execute(
                    "SELECT * FROM users WHERE id = ?",
                    (int(user_id),),
                ).fetchone()

                conn.commit()
                return self._user_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def delete_user(self, user_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                target = conn.execute(
                    "SELECT role, status FROM users WHERE id = ?",
                    (int(user_id),),
                ).fetchone()

                if target is None:
                    conn.rollback()
                    return False

                if (
                    target["role"] == "admin"
                    and target["status"] == "Active"
                ):
                    active_admins = conn.execute(
                        """
                        SELECT COUNT(*) FROM users
                        WHERE role = 'admin' AND status = 'Active'
                        """
                    ).fetchone()[0]

                    if active_admins <= 1:
                        raise ValueError(
                            "The last active administrator cannot be deleted."
                        )

                cursor = conn.execute(
                    "DELETE FROM users WHERE id = ?",
                    (int(user_id),),
                )
                conn.commit()
                return cursor.rowcount > 0

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    # RECRUITMENT CANDIDATE PERSISTENCE
    # -----------------------------------------------------

    @staticmethod
    def _candidate_from_row(row: Optional[dict]):
        """Convert a candidate database row into its public model."""
        if row is None:
            return None

        from app.models import Candidate

        return Candidate(
            id=row["id"],
            name=row.get("name") or "",
            email=row.get("email") or "",
            phone=row.get("phone") or "",
            location=row.get("location") or "",
            current_title=row.get("current_title") or "",
            years_experience=row.get("years_experience"),
            skills=_json_load(row.get("skills"), []),
            resume_text=row.get("resume_text") or "",
            resume_filename=row.get("resume_filename") or "",
            source=row.get("source") or "",
            status=row.get("status") or "Active",
            notes=row.get("notes") or "",
            created_at=row.get("created_at") or "",
            updated_at=row.get("updated_at") or "",
        )

    def get_candidate(self, candidate_id: int):
        row = self._fetchone(
            "SELECT * FROM candidates WHERE id = ?",
            (int(candidate_id),),
        )
        return self._candidate_from_row(row)

    def find_candidate_by_email(self, email: str):
        normalized_email = (email or "").strip().lower()
        if not normalized_email:
            return None

        row = self._fetchone(
            """
            SELECT * FROM candidates
            WHERE LOWER(TRIM(email)) = ?
            ORDER BY id ASC
            LIMIT 1
            """,
            (normalized_email,),
        )
        return self._candidate_from_row(row)

    def add_candidate(self, payload):
        values = payload.model_dump()
        name = (values.get("name") or "").strip()
        email = (values.get("email") or "").strip().lower()

        if not name:
            raise ValueError("Candidate name is required.")

        now = _utcnow()

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                if email:
                    existing = conn.execute(
                        """
                        SELECT id FROM candidates
                        WHERE LOWER(TRIM(email)) = ?
                        LIMIT 1
                        """,
                        (email,),
                    ).fetchone()

                    if existing:
                        raise ValueError(
                            "A candidate with this email already exists."
                        )

                cursor = conn.execute(
                    """
                    INSERT INTO candidates (
                        name, email, phone, location, current_title,
                        years_experience, skills, source, notes,
                        status, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?)
                    """,
                    (
                        name,
                        email,
                        values.get("phone") or "",
                        values.get("location") or "",
                        values.get("current_title") or "",
                        values.get("years_experience"),
                        _json_dump(values.get("skills") or []),
                        values.get("source") or "Manual",
                        values.get("notes") or "",
                        now,
                        now,
                    ),
                )

                candidate_id = cursor.lastrowid
                row = conn.execute(
                    "SELECT * FROM candidates WHERE id = ?",
                    (candidate_id,),
                ).fetchone()

                conn.commit()
                return self._candidate_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    def update_candidate(self, candidate_id: int, fields):
        updates = fields.model_dump(exclude_unset=True)

        allowed_columns = {
            "email",
            "phone",
            "location",
            "current_title",
            "years_experience",
            "skills",
            "status",
            "notes",
        }

        assignments = []
        params = []

        for column, value in updates.items():
            if column not in allowed_columns:
                continue

            if column == "email" and value is not None:
                value = value.strip().lower()

            if column == "skills" and value is not None:
                value = _json_dump(value)

            assignments.append(f"{column} = ?")
            params.append(value)

        if not assignments:
            return self.get_candidate(candidate_id)

        assignments.append("updated_at = ?")
        params.append(_utcnow())
        params.append(int(candidate_id))

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                if "email" in updates and updates["email"] is not None:
                    normalized_email = updates["email"].strip().lower()

                    if normalized_email:
                        duplicate = conn.execute(
                            """
                            SELECT id FROM candidates
                            WHERE LOWER(TRIM(email)) = ?
                              AND id != ?
                            LIMIT 1
                            """,
                            (normalized_email, int(candidate_id)),
                        ).fetchone()

                        if duplicate:
                            raise ValueError(
                                "Another candidate already uses this email."
                            )

                cursor = conn.execute(
                    f"""
                    UPDATE candidates
                    SET {", ".join(assignments)}
                    WHERE id = ?
                    """,
                    tuple(params),
                )

                if cursor.rowcount == 0:
                    conn.rollback()
                    return None

                row = conn.execute(
                    "SELECT * FROM candidates WHERE id = ?",
                    (int(candidate_id),),
                ).fetchone()

                conn.commit()
                return self._candidate_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    def update_candidate_resume(
        self,
        candidate_id: int,
        resume_text: str,
        resume_filename: str,
        skills: Optional[list] = None,
        current_title: Optional[str] = None,
        years_experience: Optional[int] = None,
        location: Optional[str] = None,
        phone: Optional[str] = None,
    ):
        updates = {
            "resume_text": resume_text,
            "resume_filename": resume_filename,
        }

        if skills is not None:
            updates["skills"] = _json_dump(skills)

        if current_title is not None:
            updates["current_title"] = current_title

        if years_experience is not None:
            updates["years_experience"] = years_experience

        if location is not None:
            updates["location"] = location

        if phone is not None:
            updates["phone"] = phone

        assignments = [f"{column} = ?" for column in updates]
        params = list(updates.values())
        assignments.append("updated_at = ?")
        params.append(_utcnow())
        params.append(int(candidate_id))

        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    f"""
                    UPDATE candidates
                    SET {", ".join(assignments)}
                    WHERE id = ?
                    """,
                    tuple(params),
                )

                if cursor.rowcount == 0:
                    conn.rollback()
                    return None

                row = conn.execute(
                    "SELECT * FROM candidates WHERE id = ?",
                    (int(candidate_id),),
                ).fetchone()

                conn.commit()
                return self._candidate_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def delete_candidate(self, candidate_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                candidate_id = int(candidate_id)

                candidate = conn.execute(
                    "SELECT id FROM candidates WHERE id = ?",
                    (candidate_id,),
                ).fetchone()

                if candidate is None:
                    conn.rollback()
                    return False

                linked_pipeline = conn.execute(
                    """
                    SELECT 1 FROM pipeline
                    WHERE candidate_id = ?
                    LIMIT 1
                    """,
                    (candidate_id,),
                ).fetchone()

                if linked_pipeline:
                    raise ValueError(
                        "This candidate has pipeline history and cannot be deleted."
                    )

                linked_user = conn.execute(
                    """
                    SELECT 1 FROM users
                    WHERE candidate_id = ?
                    LIMIT 1
                    """,
                    (candidate_id,),
                ).fetchone()

                if linked_user:
                    raise ValueError(
                        "This candidate is linked to a user account and cannot be deleted."
                    )

                conn.execute(
                    "DELETE FROM candidates WHERE id = ?",
                    (candidate_id,),
                )
                conn.commit()
                return True

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    def list_candidates(self, search: str = "") -> list:
        normalized_search = (search or "").strip()

        if normalized_search:
            pattern = f"%{normalized_search}%"
            rows = self._fetchall(
                """
                SELECT * FROM candidates
                WHERE name LIKE ?
                   OR email LIKE ?
                   OR current_title LIKE ?
                   OR location LIKE ?
                ORDER BY created_at DESC, id DESC
                """,
                (pattern, pattern, pattern, pattern),
            )
        else:
            rows = self._fetchall(
                "SELECT * FROM candidates ORDER BY created_at DESC, id DESC"
            )

        return [
            self._candidate_from_row(row)
            for row in rows
        ]

    def create_portal_candidate(
        self,
        user_id: int,
        name: str,
        email: str,
        notes: str = "",
    ):
        """Create and link a candidate to its authenticated portal account."""
        normalized_name = (name or "").strip()
        normalized_email = (email or "").strip().lower()

        if not normalized_name or not normalized_email:
            raise ValueError("Candidate name and email are required.")

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                user = conn.execute(
                    """
                    SELECT id, role, status, candidate_id
                    FROM users
                    WHERE id = ?
                    """,
                    (int(user_id),),
                ).fetchone()

                if (
                    user is None
                    or user["role"] != "candidate"
                    or user["status"] != "Active"
                ):
                    raise ValueError("An active candidate account is required.")

                if user["candidate_id"] is not None:
                    linked = conn.execute(
                        """
                        SELECT * FROM candidates
                        WHERE id = ?
                        """,
                        (user["candidate_id"],),
                    ).fetchone()

                    if linked:
                        other_user = conn.execute(
                            """
                            SELECT 1 FROM users
                            WHERE candidate_id = ?
                              AND id != ?
                            LIMIT 1
                            """,
                            (user["candidate_id"], int(user_id)),
                        ).fetchone()

                        if other_user:
                            raise ValueError(
                                "This candidate profile is linked to another account. "
                                "Please contact the recruitment team."
                            )

                        conn.commit()
                        return self._candidate_from_row(dict(linked))

                duplicate = conn.execute(
                    """
                    SELECT id FROM candidates
                    WHERE LOWER(TRIM(email)) = ?
                    LIMIT 1
                    """,
                    (normalized_email,),
                ).fetchone()

                if duplicate:
                    raise ValueError(
                        "A candidate with this email already exists. "
                        "Please contact the recruitment team to resolve the account link."
                    )

                now = _utcnow()

                cursor = conn.execute(
                    """
                    INSERT INTO candidates (
                        name, email, phone, location, current_title,
                        years_experience, skills, resume_text,
                        resume_filename, source, status, notes,
                        created_at, updated_at
                    )
                    VALUES (?, ?, '', '', '', NULL, '[]', '', '',
                            'Portal Account', 'Active', ?, ?, ?)
                    """,
                    (
                        normalized_name,
                        normalized_email,
                        notes or "",
                        now,
                        now,
                    ),
                )

                candidate_id = cursor.lastrowid

                linked_cursor = conn.execute(
                    """
                    UPDATE users
                    SET candidate_id = ?
                    WHERE id = ?
                      AND role = 'candidate'
                      AND (
                          candidate_id IS NULL
                          OR candidate_id = ?
                      )
                    """,
                    (
                        candidate_id,
                        int(user_id),
                        user["candidate_id"],
                    ),
                )

                if linked_cursor.rowcount != 1:
                    raise ValueError(
                        "The candidate account could not be linked safely."
                    )

                row = conn.execute(
                    "SELECT * FROM candidates WHERE id = ?",
                    (candidate_id,),
                ).fetchone()

                conn.commit()
                return self._candidate_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    def link_user_candidate(
        self,
        user_id: int,
        candidate_id: int,
    ) -> bool:
        """Link a candidate only when neither record belongs to another account."""
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                user_id = int(user_id)
                candidate_id = int(candidate_id)

                candidate = conn.execute(
                    "SELECT id FROM candidates WHERE id = ?",
                    (candidate_id,),
                ).fetchone()

                if candidate is None:
                    conn.rollback()
                    return False

                other_user = conn.execute(
                    """
                    SELECT 1 FROM users
                    WHERE candidate_id = ?
                      AND id != ?
                    LIMIT 1
                    """,
                    (candidate_id, user_id),
                ).fetchone()

                if other_user:
                    conn.rollback()
                    return False

                cursor = conn.execute(
                    """
                    UPDATE users
                    SET candidate_id = ?
                    WHERE id = ?
                      AND (candidate_id IS NULL OR candidate_id = ?)
                    """,
                    (candidate_id, user_id, candidate_id),
                )

                conn.commit()
                return cursor.rowcount > 0

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    # -----------------------------------------------------
    # RECRUITMENT CLIENT PERSISTENCE
    # -----------------------------------------------------

    @staticmethod
    def _client_from_row(row: Optional[dict]):
        """Convert a client database row into its public model."""
        if row is None:
            return None

        from app.models import Client

        return Client(
            id=row["id"],
            name=row.get("name") or "",
            industry=row.get("industry") or "",
            location=row.get("location") or "",
            website=row.get("website") or "",
            contact_name=row.get("contact_name") or "",
            contact_email=row.get("contact_email") or "",
            contact_phone=row.get("contact_phone") or "",
            status=row.get("status") or "Active",
            notes=row.get("notes") or "",
            created_at=row.get("created_at") or "",
            updated_at=row.get("updated_at") or "",
        )

    def get_client(self, client_id: int):
        row = self._fetchone(
            "SELECT * FROM clients WHERE id = ?",
            (int(client_id),),
        )
        return self._client_from_row(row)

    def list_clients(self, search: str = ""):
        search = (search or "").strip()

        if search:
            pattern = "%" + search + "%"
            rows = self._fetchall(
                """
                SELECT * FROM clients
                WHERE name LIKE ?
                   OR industry LIKE ?
                   OR location LIKE ?
                   OR contact_name LIKE ?
                   OR contact_email LIKE ?
                ORDER BY created_at DESC, id DESC
                """,
                (pattern, pattern, pattern, pattern, pattern),
            )
        else:
            rows = self._fetchall(
                "SELECT * FROM clients ORDER BY created_at DESC, id DESC"
            )

        return [self._client_from_row(row) for row in rows]

    def add_client(self, payload):
        values = payload.model_dump()
        name = (values.get("name") or "").strip()

        if not name:
            raise ValueError("Client name is required.")

        now = _utcnow()

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                cursor = conn.execute(
                    """
                    INSERT INTO clients (
                        name, industry, location, website,
                        contact_name, contact_email, contact_phone,
                        notes, status, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?)
                    """,
                    (
                        name,
                        values.get("industry") or "",
                        values.get("location") or "",
                        values.get("website") or "",
                        values.get("contact_name") or "",
                        values.get("contact_email") or "",
                        values.get("contact_phone") or "",
                        values.get("notes") or "",
                        now,
                        now,
                    ),
                )

                row = conn.execute(
                    "SELECT * FROM clients WHERE id = ?",
                    (cursor.lastrowid,),
                ).fetchone()

                conn.commit()
                return self._client_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def update_client(self, client_id: int, fields):
        updates = fields.model_dump(exclude_unset=True)

        allowed_columns = {
            "industry",
            "location",
            "website",
            "contact_name",
            "contact_email",
            "contact_phone",
            "status",
            "notes",
        }

        assignments = []
        params = []

        for column, value in updates.items():
            if column not in allowed_columns:
                continue

            assignments.append(f"{column} = ?")
            params.append(value)

        if not assignments:
            return self.get_client(client_id)

        assignments.append("updated_at = ?")
        params.append(_utcnow())
        params.append(int(client_id))

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                existing = conn.execute(
                    "SELECT id FROM clients WHERE id = ?",
                    (int(client_id),),
                ).fetchone()

                if not existing:
                    conn.rollback()
                    return None

                conn.execute(
                    f"UPDATE clients SET {', '.join(assignments)} WHERE id = ?",
                    tuple(params),
                )

                row = conn.execute(
                    "SELECT * FROM clients WHERE id = ?",
                    (int(client_id),),
                ).fetchone()

                conn.commit()
                return self._client_from_row(dict(row)) if row else None

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def delete_client(self, client_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                existing = conn.execute(
                    "SELECT id FROM clients WHERE id = ?",
                    (int(client_id),),
                ).fetchone()

                if not existing:
                    conn.commit()
                    return False

                linked = conn.execute(
                    """
                    SELECT id FROM vacancies
                    WHERE client_id = ?
                    LIMIT 1
                    """,
                    (int(client_id),),
                ).fetchone()

                if linked:
                    raise ValueError(
                        "This client cannot be deleted because vacancies are linked to it."
                    )

                conn.execute(
                    "DELETE FROM clients WHERE id = ?",
                    (int(client_id),),
                )

                conn.commit()
                return True

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
    # -----------------------------------------------------
    # VACANCY PERSISTENCE
    # -----------------------------------------------------

    def _vacancy_from_row(self, row: Optional[dict]):
        if row is None:
            return None

        from app.models import Vacancy

        return Vacancy(
            id=row["id"],
            client_id=row["client_id"],
            client_name=row.get("client_name") or "",
            title=row["title"],
            description=row.get("description") or "",
            location=row.get("location") or "",
            country=row.get("country") or "",
            work_type=row.get("work_type") or "onsite",
            salary_min=row.get("salary_min"),
            salary_max=row.get("salary_max"),
            required_skills=_json_load(row.get("required_skills"), []),
            nice_skills=_json_load(row.get("nice_skills"), []),
            status=row.get("status") or "Open",
            created_at=row.get("created_at") or "",
            updated_at=row.get("updated_at") or "",
        )

    def get_vacancy(self, vacancy_id: int):
        row = self._fetchone(
            """
            SELECT v.*, c.name AS client_name
            FROM vacancies v
            LEFT JOIN clients c ON c.id = v.client_id
            WHERE v.id = ?
            """,
            (int(vacancy_id),),
        )
        return self._vacancy_from_row(row)

    def list_vacancies(
        self,
        status: str = "",
        client_id: Optional[int] = None,
    ):
        query = """
            SELECT v.*, c.name AS client_name
            FROM vacancies v
            LEFT JOIN clients c ON c.id = v.client_id
        """
        conditions = []
        params = []

        if status:
            conditions.append("v.status = ?")
            params.append(status)

        if client_id is not None:
            conditions.append("v.client_id = ?")
            params.append(int(client_id))

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY v.created_at DESC, v.id DESC"

        rows = self._fetchall(query, tuple(params))
        return [self._vacancy_from_row(row) for row in rows]

    def add_vacancy(self, payload):
        from app.models import VacancyCreate

        data = (
            payload.model_dump()
            if hasattr(payload, "model_dump")
            else VacancyCreate(**payload).model_dump()
        )

        title = str(data.get("title") or "").strip()
        if not title:
            raise ValueError("Vacancy title is required.")

        now = _utcnow()
        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            client = conn.execute(
                "SELECT id FROM clients WHERE id = ?",
                (int(data["client_id"]),),
            ).fetchone()

            if client is None:
                raise ValueError(
                    f"Client {data['client_id']} not found."
                )

            cursor = conn.execute(
                """
                INSERT INTO vacancies (
                    client_id, title, description, location, country,
                    work_type, salary_min, salary_max, required_skills,
                    nice_skills, status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(data["client_id"]),
                    title,
                    data.get("description") or "",
                    data.get("location") or "",
                    data.get("country") or "",
                    data.get("work_type") or "onsite",
                    data.get("salary_min"),
                    data.get("salary_max"),
                    _json_dump(data.get("required_skills") or []),
                    _json_dump(data.get("nice_skills") or []),
                    "Open",
                    now,
                    now,
                ),
            )

            vacancy_id = cursor.lastrowid

            row = conn.execute(
                """
                SELECT v.*, c.name AS client_name
                FROM vacancies v
                LEFT JOIN clients c ON c.id = v.client_id
                WHERE v.id = ?
                """,
                (vacancy_id,),
            ).fetchone()

            conn.commit()
            return self._vacancy_from_row(dict(row) if row else None)

        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def update_vacancy(self, vacancy_id: int, fields):
        data = (
            fields.model_dump(exclude_unset=True)
            if hasattr(fields, "model_dump")
            else dict(fields)
        )

        allowed = {
            "title",
            "description",
            "location",
            "work_type",
            "salary_min",
            "salary_max",
            "required_skills",
            "nice_skills",
            "status",
        }

        assignments = []
        values = []

        for key, value in data.items():
            if key not in allowed:
                continue

            if key == "title":
                value = str(value or "").strip()
                if not value:
                    raise ValueError("Vacancy title cannot be empty.")

            if key in ("required_skills", "nice_skills"):
                value = _json_dump(value or [])

            assignments.append(f"{key} = ?")
            values.append(value)

        if not assignments:
            return self.get_vacancy(vacancy_id)

        assignments.append("updated_at = ?")
        values.append(_utcnow())
        values.append(int(vacancy_id))

        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            existing = conn.execute(
                "SELECT id FROM vacancies WHERE id = ?",
                (int(vacancy_id),),
            ).fetchone()

            if existing is None:
                conn.commit()
                return None

            conn.execute(
                "UPDATE vacancies SET "
                + ", ".join(assignments)
                + " WHERE id = ?",
                tuple(values),
            )

            row = conn.execute(
                """
                SELECT v.*, c.name AS client_name
                FROM vacancies v
                LEFT JOIN clients c ON c.id = v.client_id
                WHERE v.id = ?
                """,
                (int(vacancy_id),),
            ).fetchone()

            conn.commit()
            return self._vacancy_from_row(dict(row) if row else None)

        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_vacancy(self, vacancy_id: int) -> bool:
        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            existing = conn.execute(
                "SELECT id FROM vacancies WHERE id = ?",
                (int(vacancy_id),),
            ).fetchone()

            if existing is None:
                conn.commit()
                return False

            linked = conn.execute(
                """
                SELECT id
                FROM pipeline
                WHERE vacancy_id = ?
                LIMIT 1
                """,
                (int(vacancy_id),),
            ).fetchone()

            if linked is not None:
                raise ValueError(
                    "This vacancy has pipeline history and cannot be deleted."
                )

            conn.execute(
                "DELETE FROM vacancies WHERE id = ?",
                (int(vacancy_id),),
            )

            conn.commit()
            return True

        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


    # -----------------------------------------------------
    # RECRUITMENT PIPELINE PERSISTENCE
    # -----------------------------------------------------

    def _pipeline_from_row(self, row):
        from app.models import PipelineEntry

        if row is None:
            return None

        return PipelineEntry(
            id=int(row["id"]),
            candidate_id=int(row["candidate_id"]),
            vacancy_id=int(row["vacancy_id"]),
            candidate_name=row.get("candidate_name") or "",
            candidate_title=row.get("candidate_title") or "",
            vacancy_title=row.get("vacancy_title") or "",
            client_name=row.get("client_name") or "",
            stage=row.get("stage") or "Sourced",
            match_score=row.get("match_score"),
            interview_date=row.get("interview_date"),
            notes=row.get("notes") or "",
            created_at=row.get("created_at") or "",
            updated_at=row.get("updated_at") or "",
        )

    def _pipeline_select_sql(self):
        return """
            SELECT
                p.*,
                c.name AS candidate_name,
                c.current_title AS candidate_title,
                v.title AS vacancy_title,
                cl.name AS client_name
            FROM pipeline p
            LEFT JOIN candidates c ON c.id = p.candidate_id
            LEFT JOIN vacancies v ON v.id = p.vacancy_id
            LEFT JOIN clients cl ON cl.id = v.client_id
        """

    def list_pipeline(self, stage=""):
        from app.models import PIPELINE_STAGES

        stage = str(stage or "").strip()

        if stage and stage not in PIPELINE_STAGES:
            raise ValueError("Invalid pipeline stage.")

        query = self._pipeline_select_sql()
        params = ()

        if stage:
            query += " WHERE p.stage = ?"
            params = (stage,)

        query += " ORDER BY p.created_at DESC, p.id DESC"

        return [
            self._pipeline_from_row(row)
            for row in self._fetchall(query, params)
        ]

    def add_pipeline(self, payload):
        from app.models import PipelineCreate, PIPELINE_STAGES

        data = (
            payload.model_dump()
            if hasattr(payload, "model_dump")
            else PipelineCreate(**payload).model_dump()
        )

        candidate_id = int(data["candidate_id"])
        vacancy_id = int(data["vacancy_id"])
        stage = str(data.get("stage") or "Sourced").strip()

        if stage not in PIPELINE_STAGES:
            raise ValueError("Invalid pipeline stage.")

        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            candidate = conn.execute(
                "SELECT id FROM candidates WHERE id = ?",
                (candidate_id,),
            ).fetchone()

            if candidate is None:
                raise ValueError(
                    f"Candidate {candidate_id} not found."
                )

            vacancy = conn.execute(
                "SELECT id FROM vacancies WHERE id = ?",
                (vacancy_id,),
            ).fetchone()

            if vacancy is None:
                raise ValueError(
                    f"Vacancy {vacancy_id} not found."
                )

            existing = conn.execute(
                """
                SELECT id FROM pipeline
                WHERE candidate_id = ? AND vacancy_id = ?
                """,
                (candidate_id, vacancy_id),
            ).fetchone()

            if existing is not None:
                raise ValueError(
                    "This candidate is already in the pipeline for this vacancy."
                )

            now = self._utcnow()

            cursor = conn.execute(
                """
                INSERT INTO pipeline (
                    candidate_id,
                    vacancy_id,
                    stage,
                    notes,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    candidate_id,
                    vacancy_id,
                    stage,
                    str(data.get("notes") or ""),
                    now,
                    now,
                ),
            )

            entry_id = cursor.lastrowid

            row = conn.execute(
                self._pipeline_select_sql()
                + " WHERE p.id = ?",
                (entry_id,),
            ).fetchone()

            if row is None:
                raise RuntimeError(
                    "Pipeline entry could not be retrieved after insertion."
                )

            result = self._pipeline_from_row(dict(row))
            conn.commit()
            return result

        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise ValueError(
                "This candidate is already in the pipeline for this vacancy."
            ) from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def update_pipeline(self, entry_id, payload):
        from app.models import PipelineUpdate, PIPELINE_STAGES

        fields = (
            payload.model_dump(exclude_unset=True)
            if hasattr(payload, "model_dump")
            else dict(payload)
        )

        allowed = {
            "stage",
            "notes",
            "match_score",
            "interview_date",
        }

        fields = {
            key: value
            for key, value in fields.items()
            if key in allowed
        }

        if "stage" in fields:
            stage = str(fields["stage"] or "").strip()

            if stage not in PIPELINE_STAGES:
                raise ValueError("Invalid pipeline stage.")

            fields["stage"] = stage

        if not fields:
            row = self._fetchone(
                self._pipeline_select_sql() + " WHERE p.id = ?",
                (int(entry_id),),
            )
            return self._pipeline_from_row(row)

        assignments = [f"{key} = ?" for key in fields]
        values = list(fields.values())

        assignments.append("updated_at = ?")
        values.append(self._utcnow())
        values.append(int(entry_id))

        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            cursor = conn.execute(
                "UPDATE pipeline SET "
                + ", ".join(assignments)
                + " WHERE id = ?",
                tuple(values),
            )

            if cursor.rowcount == 0:
                conn.commit()
                return None

            row = conn.execute(
                self._pipeline_select_sql() + " WHERE p.id = ?",
                (int(entry_id),),
            ).fetchone()

            if row is None:
                conn.commit()
                return None

            result = self._pipeline_from_row(dict(row))
            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_pipeline_entry(self, entry_id):
        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            cursor = conn.execute(
                "DELETE FROM pipeline WHERE id = ?",
                (int(entry_id),),
            )

            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted

        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def recruitment_stats(self):
        conn = self._connect()

        try:
            counts = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM candidates) AS total_candidates,
                    (SELECT COUNT(*) FROM candidates
                        WHERE status = 'Active') AS active_candidates,
                    (SELECT COUNT(*) FROM clients) AS total_clients,
                    (SELECT COUNT(*) FROM clients
                        WHERE status = 'Active') AS active_clients,
                    (SELECT COUNT(*) FROM vacancies) AS total_vacancies,
                    (SELECT COUNT(*) FROM vacancies
                        WHERE status = 'Open') AS open_vacancies,
                    (SELECT COUNT(*) FROM pipeline) AS total_pipeline
                """
            ).fetchone()

            stage_rows = conn.execute(
                """
                SELECT stage, COUNT(*) AS total
                FROM pipeline
                GROUP BY stage
                """
            ).fetchall()

            stats = dict(counts) if counts else {}

            stats["pipeline_by_stage"] = {
                row["stage"]: int(row["total"])
                for row in stage_rows
            }

            return stats

        finally:
            conn.close()
    # GENERIC LEGACY TABLE READ HELPERS
    # -----------------------------------------------------

    def get_candidates(self) -> list[dict]:
        return self._fetchall(
            "SELECT * FROM candidates ORDER BY created_at DESC"
        )

    def get_clients(self) -> list[dict]:
        return self._fetchall(
            "SELECT * FROM clients ORDER BY created_at DESC"
        )

    def get_vacancies(self) -> list[dict]:
        return self._fetchall(
            "SELECT * FROM vacancies ORDER BY created_at DESC"
        )

    def get_pipeline(self) -> list[dict]:
        return self._fetchall(
            "SELECT * FROM pipeline ORDER BY created_at DESC"
        )

    # -----------------------------------------------------
    # DATABASE HEALTH
    # -----------------------------------------------------

    def health_check(self) -> bool:
        try:
            row = self._fetchone("SELECT 1 AS healthy")
            return bool(row and row["healthy"] == 1)
        except sqlite3.Error:
            return False


# =========================================================
# LEGACY DATABASE INSTANCE
# =========================================================

tracker_db = TrackerDatabase()
