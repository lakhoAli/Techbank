CREATE TABLE whatsapp_outbox (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(), notification_id UUID NOT NULL UNIQUE REFERENCES job_notifications(id),
 state VARCHAR(24) NOT NULL DEFAULT 'READY', attempt_count INTEGER NOT NULL DEFAULT 0,
 due_at TIMESTAMPTZ NOT NULL DEFAULT now(), lease_until TIMESTAMPTZ,
 lease_token UUID, provider_message_id VARCHAR(255), last_error VARCHAR(500),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX idx_whatsapp_outbox_due ON whatsapp_outbox(state,due_at,lease_until);
CREATE TABLE whatsapp_dead_letters(id UUID PRIMARY KEY DEFAULT gen_random_uuid(), outbox_id UUID NOT NULL UNIQUE REFERENCES whatsapp_outbox(id), notification_id UUID NOT NULL REFERENCES job_notifications(id), reason VARCHAR(500) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
