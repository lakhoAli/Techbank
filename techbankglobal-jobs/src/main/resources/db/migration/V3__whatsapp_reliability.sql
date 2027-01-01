ALTER TABLE job_notifications ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0, ADD COLUMN next_attempt_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, ADD COLUMN locked_until TIMESTAMP, ADD COLUMN delivery_status VARCHAR(30), ADD COLUMN last_provider_status_at TIMESTAMP;
CREATE UNIQUE INDEX uq_whatsapp_provider_message ON job_notifications(provider_message_id) WHERE provider_message_id IS NOT NULL;
CREATE INDEX idx_notifications_due ON job_notifications(channel,status,next_attempt_at);
CREATE TABLE whatsapp_webhook_events(id UUID PRIMARY KEY DEFAULT gen_random_uuid(), event_key VARCHAR(255) NOT NULL UNIQUE, provider_message_id VARCHAR(255) NOT NULL, status VARCHAR(30) NOT NULL, received_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP);
