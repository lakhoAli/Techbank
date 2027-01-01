-- Phase 9C additive migration for Phase 9A SQLite. Backup database before applying.
CREATE TABLE IF NOT EXISTS marketplace_profiles (
 case_id TEXT PRIMARY KEY REFERENCES screening_cases(id), title TEXT NOT NULL,
 skills_json TEXT NOT NULL, experience_years INTEGER NOT NULL CHECK(experience_years BETWEEN 0 AND 60),
 timezone TEXT NOT NULL, availability TEXT NOT NULL, summary TEXT NOT NULL,
 updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS marketplace_employers (
 employer_id TEXT PRIMARY KEY, company_name TEXT NOT NULL, verified INTEGER NOT NULL DEFAULT 0,
 verified_by TEXT, verified_at TEXT
);
CREATE TABLE IF NOT EXISTS marketplace_shortlists (
 id TEXT PRIMARY KEY, employer_id TEXT NOT NULL REFERENCES marketplace_employers(employer_id),
 case_id TEXT NOT NULL REFERENCES screening_cases(id), status TEXT NOT NULL DEFAULT 'SHORTLISTED',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(employer_id,case_id)
);
CREATE INDEX IF NOT EXISTS idx_shortlists_employer ON marketplace_shortlists(employer_id,status);
