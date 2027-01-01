-- ============================================================
-- TechBank Global - Java application PostgreSQL schema
-- Target database: techbank_global
-- Target schema: java_app
--
-- Source: Flyway migrations V1 through V5
-- This is a STRUCTURE-ONLY export. No application data included.
--
-- IMPORTANT:
-- Run against a fresh/empty java_app schema.
-- This script is not a Flyway migration.
-- ============================================================

BEGIN;

CREATE SCHEMA IF NOT EXISTS java_app;

SET search_path TO java_app, public;

-- Required by V1 for gen_random_uuid().
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================
-- V1: Initial application schema
-- ============================================================

CREATE TABLE job_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    base_url TEXT,
    enabled BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE job_postings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES job_sources(id),
    external_job_id VARCHAR(255),
    fingerprint VARCHAR(64) NOT NULL UNIQUE,
    job_title VARCHAR(500) NOT NULL,
    company_name VARCHAR(255),
    job_description TEXT,
    job_category VARCHAR(100),
    employment_type VARCHAR(100),
    experience_level VARCHAR(100),
    location VARCHAR(255),
    is_remote BOOLEAN NOT NULL DEFAULT FALSE,
    salary_min NUMERIC(15,2),
    salary_max NUMERIC(15,2),
    required_skills TEXT,
    application_url TEXT NOT NULL,
    source_url TEXT,
    published_at TIMESTAMP,
    expires_at TIMESTAMP,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_job_source_external UNIQUE(source_id, external_job_id)
);

CREATE TABLE candidates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(320) NOT NULL UNIQUE,
    skills TEXT,
    years_experience NUMERIC(4,1),
    preferred_location VARCHAR(255),
    remote_only BOOLEAN NOT NULL DEFAULT FALSE,
    preferred_category VARCHAR(100),
    preferred_employment VARCHAR(100),
    min_salary NUMERIC(15,2),
    notifications_opt_in BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE job_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidates(id),
    job_id UUID NOT NULL REFERENCES job_postings(id),
    score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100),
    calculated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(candidate_id, job_id)
);

CREATE TABLE job_notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES candidates(id),
    job_id UUID NOT NULL REFERENCES job_postings(id),
    channel VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(candidate_id, job_id, channel)
);

CREATE INDEX idx_job_status_category
    ON job_postings(status, job_category);

-- ============================================================
-- V2: Approval and WhatsApp fields
-- ============================================================

ALTER TABLE job_postings
    ADD COLUMN approved_by VARCHAR(255),
    ADD COLUMN approved_at TIMESTAMP,
    ADD COLUMN rejection_reason TEXT,
    ADD COLUMN version BIGINT NOT NULL DEFAULT 0;

ALTER TABLE candidates
    ADD COLUMN whatsapp_number VARCHAR(25),
    ADD COLUMN whatsapp_opt_in BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE job_notifications
    ADD COLUMN provider_message_id VARCHAR(255),
    ADD COLUMN failure_reason TEXT,
    ADD COLUMN sent_at TIMESTAMP;

CREATE TABLE job_approval_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES job_postings(id),
    actor VARCHAR(255) NOT NULL,
    action VARCHAR(30) NOT NULL,
    reason TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_job_notification_status
    ON job_notifications(status, created_at);

-- ============================================================
-- V3: WhatsApp delivery reliability
-- ============================================================

ALTER TABLE job_notifications
    ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN next_attempt_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ADD COLUMN locked_until TIMESTAMP,
    ADD COLUMN delivery_status VARCHAR(30),
    ADD COLUMN last_provider_status_at TIMESTAMP;

CREATE UNIQUE INDEX uq_whatsapp_provider_message
    ON job_notifications(provider_message_id)
    WHERE provider_message_id IS NOT NULL;

CREATE INDEX idx_notifications_due
    ON job_notifications(channel, status, next_attempt_at);

CREATE TABLE whatsapp_webhook_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_key VARCHAR(255) NOT NULL UNIQUE,
    provider_message_id VARCHAR(255) NOT NULL,
    status VARCHAR(30) NOT NULL,
    received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- V4: WhatsApp outbox and dead-letter handling
-- ============================================================

CREATE TABLE whatsapp_outbox (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    notification_id UUID NOT NULL UNIQUE REFERENCES job_notifications(id),
    state VARCHAR(24) NOT NULL DEFAULT 'READY',
    attempt_count INTEGER NOT NULL DEFAULT 0,
    due_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    lease_until TIMESTAMPTZ,
    lease_token UUID,
    provider_message_id VARCHAR(255),
    last_error VARCHAR(500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_whatsapp_outbox_due
    ON whatsapp_outbox(state, due_at, lease_until);

CREATE TABLE whatsapp_dead_letters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    outbox_id UUID NOT NULL UNIQUE REFERENCES whatsapp_outbox(id),
    notification_id UUID NOT NULL REFERENCES job_notifications(id),
    reason VARCHAR(500) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- V5: Spring Batch metadata
-- ============================================================

CREATE TABLE BATCH_JOB_INSTANCE (
    JOB_INSTANCE_ID BIGINT NOT NULL PRIMARY KEY,
    VERSION BIGINT,
    JOB_NAME VARCHAR(100) NOT NULL,
    JOB_KEY VARCHAR(32) NOT NULL,
    CONSTRAINT JOB_INST_UN UNIQUE (JOB_NAME, JOB_KEY)
);

CREATE TABLE BATCH_JOB_EXECUTION (
    JOB_EXECUTION_ID BIGINT NOT NULL PRIMARY KEY,
    VERSION BIGINT,
    JOB_INSTANCE_ID BIGINT NOT NULL,
    CREATE_TIME TIMESTAMP NOT NULL,
    START_TIME TIMESTAMP DEFAULT NULL,
    END_TIME TIMESTAMP DEFAULT NULL,
    STATUS VARCHAR(10),
    EXIT_CODE VARCHAR(2500),
    EXIT_MESSAGE VARCHAR(2500),
    LAST_UPDATED TIMESTAMP,
    CONSTRAINT JOB_INST_EXEC_FK
        FOREIGN KEY (JOB_INSTANCE_ID)
        REFERENCES BATCH_JOB_INSTANCE(JOB_INSTANCE_ID)
);

CREATE TABLE BATCH_JOB_EXECUTION_PARAMS (
    JOB_EXECUTION_ID BIGINT NOT NULL,
    PARAMETER_NAME VARCHAR(100) NOT NULL,
    PARAMETER_TYPE VARCHAR(100) NOT NULL,
    PARAMETER_VALUE VARCHAR(2500),
    IDENTIFYING CHAR(1) NOT NULL,
    CONSTRAINT JOB_EXEC_PARAMS_FK
        FOREIGN KEY (JOB_EXECUTION_ID)
        REFERENCES BATCH_JOB_EXECUTION(JOB_EXECUTION_ID)
);

CREATE TABLE BATCH_STEP_EXECUTION (
    STEP_EXECUTION_ID BIGINT NOT NULL PRIMARY KEY,
    VERSION BIGINT NOT NULL,
    STEP_NAME VARCHAR(100) NOT NULL,
    JOB_EXECUTION_ID BIGINT NOT NULL,
    CREATE_TIME TIMESTAMP NOT NULL,
    START_TIME TIMESTAMP DEFAULT NULL,
    END_TIME TIMESTAMP DEFAULT NULL,
    STATUS VARCHAR(10),
    COMMIT_COUNT BIGINT,
    READ_COUNT BIGINT,
    FILTER_COUNT BIGINT,
    WRITE_COUNT BIGINT,
    READ_SKIP_COUNT BIGINT,
    WRITE_SKIP_COUNT BIGINT,
    PROCESS_SKIP_COUNT BIGINT,
    ROLLBACK_COUNT BIGINT,
    EXIT_CODE VARCHAR(2500),
    EXIT_MESSAGE VARCHAR(2500),
    LAST_UPDATED TIMESTAMP,
    CONSTRAINT JOB_EXEC_STEP_FK
        FOREIGN KEY (JOB_EXECUTION_ID)
        REFERENCES BATCH_JOB_EXECUTION(JOB_EXECUTION_ID)
);

CREATE TABLE BATCH_STEP_EXECUTION_CONTEXT (
    STEP_EXECUTION_ID BIGINT NOT NULL PRIMARY KEY,
    SHORT_CONTEXT VARCHAR(2500) NOT NULL,
    SERIALIZED_CONTEXT TEXT,
    CONSTRAINT STEP_EXEC_CTX_FK
        FOREIGN KEY (STEP_EXECUTION_ID)
        REFERENCES BATCH_STEP_EXECUTION(STEP_EXECUTION_ID)
);

CREATE TABLE BATCH_JOB_EXECUTION_CONTEXT (
    JOB_EXECUTION_ID BIGINT NOT NULL PRIMARY KEY,
    SHORT_CONTEXT VARCHAR(2500) NOT NULL,
    SERIALIZED_CONTEXT TEXT,
    CONSTRAINT JOB_EXEC_CTX_FK
        FOREIGN KEY (JOB_EXECUTION_ID)
        REFERENCES BATCH_JOB_EXECUTION(JOB_EXECUTION_ID)
);

CREATE SEQUENCE BATCH_STEP_EXECUTION_SEQ
    MAXVALUE 9223372036854775807 NO CYCLE;

CREATE SEQUENCE BATCH_JOB_EXECUTION_SEQ
    MAXVALUE 9223372036854775807 NO CYCLE;

CREATE SEQUENCE BATCH_JOB_SEQ
    MAXVALUE 9223372036854775807 NO CYCLE;

COMMIT;

-- Note:
-- Flyway creates flyway_schema_history when it runs.
-- It is intentionally not included in this migration-derived export.
