-- TechBank Global SQLite schema export
-- Schema only. No application records included.

-- INDEX: ix_analyses_job_id
CREATE INDEX ix_analyses_job_id
                        ON analyses(job_id);

-- INDEX: ix_feedback_job_id
CREATE INDEX ix_feedback_job_id
                        ON feedback(job_id);

-- INDEX: ix_resume_versions_job_id
CREATE INDEX ix_resume_versions_job_id
                        ON resume_versions(job_id);

-- INDEX: ix_tracker_applications_status
CREATE INDEX ix_tracker_applications_status
                        ON tracker_applications(application_status);

-- INDEX: ix_tracker_jobs_company
CREATE INDEX ix_tracker_jobs_company
                        ON tracker_jobs(company);

-- INDEX: ix_tracker_jobs_title
CREATE INDEX ix_tracker_jobs_title
                        ON tracker_jobs(title);

-- TABLE: analyses
CREATE TABLE analyses (
                            job_id TEXT NOT NULL,
                            kind TEXT NOT NULL,
                            payload TEXT NOT NULL,
                            created_at TEXT,
                            PRIMARY KEY (job_id, kind)
                        );

-- TABLE: applications
CREATE TABLE applications (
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
                            notes TEXT DEFAULT '',
                            created_at TEXT,
                            updated_at TEXT
                        , interview_date TEXT);

-- TABLE: candidates
CREATE TABLE candidates (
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

-- TABLE: clients
CREATE TABLE clients (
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

-- TABLE: feedback
CREATE TABLE feedback (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            job_id TEXT,
                            company TEXT,
                            title TEXT,
                            direction TEXT,
                            created_at TEXT
                        );

-- TABLE: jobs
CREATE TABLE jobs (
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

-- TABLE: pipeline
CREATE TABLE pipeline (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            candidate_id INTEGER NOT NULL,
                            vacancy_id INTEGER NOT NULL,
                            stage TEXT DEFAULT 'Sourced',
                            match_score REAL,
                            notes TEXT DEFAULT '',
                            created_at TEXT,
                            updated_at TEXT, interview_date TEXT,
                            UNIQUE(candidate_id, vacancy_id)
                        );

-- TABLE: resume_versions
CREATE TABLE resume_versions (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            job_id TEXT NOT NULL,
                            label TEXT,
                            payload TEXT NOT NULL,
                            created_at TEXT
                        );

-- TABLE: saved_searches
CREATE TABLE saved_searches (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            keywords TEXT DEFAULT '',
                            location TEXT DEFAULT '',
                            country TEXT DEFAULT '',
                            remote_only INTEGER DEFAULT 1,
                            fan_out INTEGER DEFAULT 1,
                            sources TEXT DEFAULT '[]',
                            created_at TEXT
                        , work_types TEXT DEFAULT '[]');

-- TABLE: settings
CREATE TABLE settings (
                            key TEXT PRIMARY KEY,
                            value TEXT
                        );

-- TABLE: tracker_applications
CREATE TABLE tracker_applications (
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

-- TABLE: tracker_jobs
CREATE TABLE tracker_jobs (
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

-- TABLE: users
CREATE TABLE users (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            email TEXT NOT NULL UNIQUE,
                            password_hash TEXT NOT NULL,
                            role TEXT DEFAULT 'candidate',
                            status TEXT DEFAULT 'Active',
                            candidate_id INTEGER,
                            created_at TEXT
                        );

-- TABLE: vacancies
CREATE TABLE vacancies (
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

