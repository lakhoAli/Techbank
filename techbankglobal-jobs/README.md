# TechBank Global Jobs - modular monolith
Java 21, Spring Boot 3.3.5, PostgreSQL 16, Flyway, Spring Batch, Spring Security, SMTP, Testcontainers.

## Local start
1. Set `JOBS_ADMIN_PASSWORD` to a strong secret (minimum 16 characters).
2. `docker compose up -d`
3. `mvn test` (requires Docker for Testcontainers)
4. `mvn spring-boot:run`

## API
- Public: `GET /api/jobs`, `GET /api/jobs/{id}` (PUBLISHED only)
- Basic Auth ADMIN: `POST /api/admin/jobs`, `POST /api/candidates`, `GET /api/candidates/{id}/matches`, `POST /api/admin/notifications?candidateId=...&jobId=...`
- Example POST job: `{"jobTitle":"Java Backend Developer","companyName":"Example Ltd","location":"Remote","remote":true,"requiredSkills":"Java,Spring Boot","experienceLevel":"2-4 years","applicationUrl":"https://example.org/apply","jobCategory":"IT & Software","employmentType":"Full-time","status":"PENDING"}`

## Real job collection
Set `GREENHOUSE_BOARDS` to comma-separated public Greenhouse board tokens approved for use, e.g. a verified employer board token. Set `JOB_COLLECTION_ENABLED=true`. Every six hours the Spring Batch reader requests the official public Greenhouse Board API (`https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`), and inserts new jobs as PENDING. Curate/approve before publishing. Source failures fail the batch. No uncontrolled web scraping.

## Email delivery
Configure `spring.mail.host`, `spring.mail.port`, `spring.mail.username`, `spring.mail.password` through environment or external config, `MAIL_FROM`, and `MAIL_ENABLED=true`. Candidates must opt in. Queued messages are sent asynchronously by a scheduled poller; `FAILED` messages need manual intervention. WhatsApp is deliberately not enabled: configure an approved Meta WhatsApp Business Platform provider and templates before sending.

## Production gaps
Do not deploy publicly without replacing admin Basic Auth with proper identity and per-candidate authorization; protecting candidate PII; validating DTOs and application URLs; limiting payload sizes; adding pagination, rate limiting, audit logging, structured retries/outbox/locking for multi-instance email delivery, unsubscribe workflow, approval endpoint, API integration tests, and a real publication workflow. Fingerprint deduplication has a unique database constraint but concurrent collisions need handling. Current matching uses exact comma-delimited skill terms and is heuristic. Avoid claiming jobs are verified merely because they came from a public board.

## Job approval workflow
Imported jobs start `PENDING`. Admin-only endpoints:
- `GET /api/admin/jobs/review`
- `POST /api/admin/jobs/{id}/approve` (PENDING/REJECTED -> APPROVED)
- `POST /api/admin/jobs/{id}/publish` (APPROVED -> PUBLISHED)
- `POST /api/admin/jobs/{id}/reject` with `{ "reason": "..." }`
- `POST /api/admin/jobs/{id}/unpublish` (PUBLISHED -> APPROVED)
- `GET /api/admin/jobs/{id}/history`
Actions are audited in `job_approval_events`. Optimistic locking protects simultaneous state transitions. Only PUBLISHED jobs are publicly visible. The ingestion API forces PENDING, but still needs request DTOs and field-level validation before production.

## WhatsApp Business Platform
Configure `WHATSAPP_ENABLED=true`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_GRAPH_VERSION` (supported version for your Meta app), `WHATSAPP_TEMPLATE`, `WHATSAPP_TEMPLATE_LANGUAGE`. Register and approve a template with **three body parameters in order: job title, employer, application URL**. Candidate `whatsappNumber` is E.164 digits without `+`; `whatsappOptIn=true` must reflect documented consent.
- `POST /api/admin/whatsapp/queue?candidateId=...&jobId=...`
- `POST /api/admin/whatsapp/send/{notificationId}`
The provider response ID is stored. This integration sends on explicit admin invocation only. Delivery/read status webhooks, verified webhook signatures, automatic retries, queue locking, and opt-out management are **not implemented**. Do not enable bulk sends without these safeguards. Meta template approval and production credentials are external prerequisites.

## Webhooks, delivery status and retries (V3)
- Public `GET /api/webhooks/whatsapp` validates Meta verification token and echoes challenge.
- Public `POST /api/webhooks/whatsapp` validates `X-Hub-Signature-256` HMAC-SHA256 over the **raw request body**, using `WHATSAPP_APP_SECRET`. Invalid signatures return 403.
- Provider `sent`, `delivered`, `read`, `failed` statuses are stored, with deduplication in `whatsapp_webhook_events` by message ID/status/timestamp. Delivery/read status cannot regress.
- `POST /api/admin/whatsapp/retry/{notificationId}` permits at most 3 explicit retries, with 2/4/8 minute backoff. Use `POST /api/admin/whatsapp/send/{notificationId}` after the due time.
- Configure `WHATSAPP_VERIFY_TOKEN` and `WHATSAPP_APP_SECRET` separately from the access token.

**Operational safety:** Network timeouts are ambiguous: Meta may have accepted the message even if the HTTP request failed. Failed sends are not automatically retried. Review provider logs before manual retry. A complete production dispatcher still needs atomic leasing, durable outbox, provider idempotency reconciliation, automatic backoff with jitter, and dead-letter handling. The `locked_until` column and `SKIP LOCKED` repository query are foundations, not an active dispatcher. Tests require Docker and are not executed in this environment.

## V4 PostgreSQL WhatsApp dispatcher
- Transactional queue creation writes `job_notifications` and `whatsapp_outbox` together.
- `WhatsAppOutbox.claim()` atomically claims a due row using `FOR UPDATE SKIP LOCKED` and a 2-minute lease with a random fencing token. Claim and provider HTTP call are **separate transactions**.
- Scheduled `WhatsAppDispatcher` polls every 5 seconds (max 20 messages per tick), with `WHATSAPP_ENABLED=true`.
- HTTP 429 receives bounded 60/120/240-second-ish exponential retry with jitter; 4 total attempts. Permanent HTTP 4xx goes to dead letter. Ambiguous network/server failures go to `DEAD` with `RECONCILE` prefix to avoid blind duplicate sends.
- `GET /api/admin/whatsapp/outbox/metrics` exposes counts; `whatsapp_dead_letters` holds terminal failures.
- The previous direct-send and manual retry endpoints were removed. Queue via `POST /api/admin/whatsapp/queue`.
- `MetaWhatsAppClientTest` uses MockWebServer. `WhatsAppOutboxIntegrationTest` uses PostgreSQL Testcontainers.

**Production caveat:** Meta's Cloud API does not provide a universal client-side idempotency key for template sends. A process may crash after Meta accepts a message but before the database marks SENT. Expired LEASED rows are intentionally **not** reclaimed automatically. They require provider reconciliation or manual review before a resend; otherwise a duplicate message is possible. Also add proper alerting, webhook status reconciliation, consent auditing, and load tests. This package is an implementation candidate, not a verified production release.

## Final consolidated package: reconciliation and atomic completion
- `WhatsAppOutbox.complete()` updates outbox and notification state in one database transaction, with lease-token fencing.
- `GET /api/admin/whatsapp/outbox/reconciliation` lists dead and expired leased records.
- `POST /api/admin/whatsapp/outbox/{id}/confirmed-sent?providerMessageId=wamid...` records verified acceptance and closes the outbox record.
- `POST /api/admin/whatsapp/outbox/{id}/confirmed-not-sent` explicitly requeues only after an operator has verified no message was accepted.
- `WhatsAppConcurrencyIntegrationTest` verifies competing claims and no automatic lease re-delivery.

**Operator warning:** Do not use `confirmed-not-sent` unless the provider outcome is known. Meta may not offer enough information to establish non-delivery for every timeout; in that case leave the record for manual investigation. These endpoints currently rely on administrator Basic Auth and require stronger role separation, immutable audit logs, and operator confirmation before public production use.
