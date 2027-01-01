ALTER TABLE job_postings ADD COLUMN approved_by VARCHAR(255), ADD COLUMN approved_at TIMESTAMP, ADD COLUMN rejection_reason TEXT, ADD COLUMN version BIGINT NOT NULL DEFAULT 0;
ALTER TABLE candidates ADD COLUMN whatsapp_number VARCHAR(25), ADD COLUMN whatsapp_opt_in BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE job_notifications ADD COLUMN provider_message_id VARCHAR(255), ADD COLUMN failure_reason TEXT, ADD COLUMN sent_at TIMESTAMP;
CREATE TABLE job_approval_events(id UUID PRIMARY KEY DEFAULT gen_random_uuid(), job_id UUID NOT NULL REFERENCES job_postings(id), actor VARCHAR(255) NOT NULL, action VARCHAR(30) NOT NULL, reason TEXT, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX idx_job_notification_status ON job_notifications(status,created_at);
