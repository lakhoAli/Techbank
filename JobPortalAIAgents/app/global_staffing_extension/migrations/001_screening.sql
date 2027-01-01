-- Additive SQLite migration; run against a backed-up database.
CREATE TABLE IF NOT EXISTS screening_cases (
 id TEXT PRIMARY KEY, candidate_id TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'REGISTERED',
 created_by TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 0, consent_to_share INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_screening_candidate ON screening_cases(candidate_id);
CREATE TABLE IF NOT EXISTS screening_interviews (
 id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES screening_cases(id), kind TEXT NOT NULL,
 assessor_id TEXT NOT NULL, scheduled_at TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS screening_assessments (
 id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES screening_cases(id), kind TEXT NOT NULL,
 interview_id TEXT NOT NULL UNIQUE REFERENCES screening_interviews(id), assessor_id TEXT NOT NULL,
 scores_json TEXT NOT NULL, total INTEGER NOT NULL, feedback TEXT NOT NULL, submitted_at TEXT NOT NULL,
 UNIQUE(case_id,kind)
);
CREATE TABLE IF NOT EXISTS screening_readiness (
 case_id TEXT PRIMARY KEY REFERENCES screening_cases(id), reviewer_id TEXT NOT NULL,
 passed INTEGER NOT NULL, notes TEXT NOT NULL, submitted_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS screening_decisions (
 id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES screening_cases(id), decision TEXT NOT NULL,
 reviewer_id TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS screening_audit (
 id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES screening_cases(id), actor_id TEXT NOT NULL,
 action TEXT NOT NULL, details TEXT NOT NULL, created_at TEXT NOT NULL
);
