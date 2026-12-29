# TechBank Global Mock Interview Module

Integration-ready Angular standalone feature and FastAPI backend using the 500-question PostgreSQL seed. **Not yet integrated with your existing application or tested against a live PostgreSQL/Angular environment.**

## Contents
- `database/seed.sql`: 12 categories and 500 questions; rerunnable SQL seed.
- `backend/app/main.py`: authenticated question bank, session management, answer persistence, optional AI feedback, results, and progress.
- `frontend/src/app/mock-interview`: Angular standalone candidate dashboard, filters, session UI, review and progress.

## Local setup
1. Create a PostgreSQL database named `techbank` and run `psql "$PGURL" -v ON_ERROR_STOP=1 -f database/seed.sql` (PGURL is a standard PostgreSQL connection URL).
2. From `backend`, install `pip install -r requirements.txt` in a virtual environment.
3. Set `DATABASE_URL=postgresql+psycopg://...`, `JWT_SECRET`, `JWT_ISSUER`, `JWT_AUDIENCE`, and `CORS_ORIGINS`. See `.env.example`; the application reads environment variables, not the `.env` file automatically.
4. Run `uvicorn app.main:app --reload`. Startup creates the two session tables after the question bank exists. API docs: `http://localhost:8000/docs`.
5. Copy the `frontend/src/app/mock-interview` folder into your existing Angular `src/app` directory. Add the lazy route shown in `mock-interview.routes.ts` under your authenticated candidate area. Ensure `HttpClient` and your bearer-token interceptor are configured.
6. Route `/api/interview` through your existing Nginx/Angular dev proxy to FastAPI on port 8000, or change the service base URL.

## Authentication
The sample validates HS256 JWTs with `sub`, `exp`, `iss`, `aud`, and `role=candidate`. If your existing FastAPI backend uses RS256/JWKS or a different claim format, **replace `principal()` with your existing verified auth dependency**; never use a hardcoded signing secret or trust a client-supplied candidate ID. All session and progress queries scope data to the verified `sub`.

## AI feedback
Set `AI_ENDPOINT` to a trusted OpenAI-compatible chat-completions URL, plus `AI_API_KEY` and `AI_MODEL`. Candidate answers and reference answers are sent to that provider. Obtain consent and apply your retention/data-transfer policies. If AI is not configured or errors, answers are saved **without a score**, not deceptively scored. Scores are coaching feedback, not verification decisions.

## API routes
- `GET /api/interview/categories`
- `GET /api/interview/questions?category_id=1&difficulty=Advanced&search=Java&limit=20&offset=0`
- `POST /api/interview/sessions` body `{"category_id":1,"difficulty":"Intermediate","question_count":5,"duration_minutes":20}`
- `GET /api/interview/sessions/{id}`
- `POST /api/interview/sessions/{id}/questions/{question_id}/answer` body `{"answer":"..."}`
- `POST /api/interview/sessions/{id}/complete`
- `GET /api/interview/sessions/{id}/results`
- `GET /api/interview/progress`

## Known integration work
- Add Alembic migrations rather than relying on startup DDL in production.
- Adapt existing JWT/role policy and your Angular route structure.
- Add PostgreSQL integration tests, Angular component tests, AI evaluation rubrics, rate limits and audit logging before production deployment.
- Session timer is enforced server-side on answer submission. An expired session can be reviewed; it is not automatically marked completed in the database.
- This package is the candidate workflow; recruiter assignment, voice interviews, live coding, subscriptions and badge approvals are not included.

## Phase 2 advanced AI experience
The candidate dashboard now offers a preparation profile (target role, job description, resume excerpt), AI-generated job/resume questions, contextual follow-up questions, strengths/weaknesses coaching, suggested answer improvements and a readiness report. All endpoints require the same verified candidate JWT and are scoped to the candidate's identity.

New endpoints:
- `POST /api/interview/advanced/profiles`
- `GET /api/interview/advanced/profiles`
- `POST /api/interview/advanced/questions`
- `POST /api/interview/advanced/follow-up`
- `POST /api/interview/advanced/coaching`
- `GET /api/interview/advanced/readiness`
- `GET /api/interview/advanced/coaching-history`

Phase 2 stores submitted resume excerpts and job descriptions in PostgreSQL and sends them to the configured AI provider. Obtain consent, implement deletion/retention policies and consider encryption at rest before production. The AI response is schema-checked only at a basic level; add stronger schema validation and human review before using results for hiring.

The readiness report aggregates actual recorded AI scores, if available. It deliberately does not invent a verified readiness score. Advanced generated questions are practice content, not automatically appended to timed question-bank sessions.

## Phases 3 and 4: Voice practice and recruiter assessment

**Voice candidate UI:** `frontend/src/app/voice-interview/voice-interview.component.ts`. Candidate first creates a regular mock session, then enters its UUID in the voice page. Browser `MediaRecorder` captures microphone audio with consent; a configured STT provider transcribes it. Raw audio is not persisted. The AI agent creates questions and transcript-based communication feedback. A transcript history is available per session.

**Recruiter UI:** `frontend/src/app/recruiter-assessments/recruiter-assessments.component.ts`. Recruiter can assign a candidate/vacancy assessment, link a candidate-owned session, review answers, add notes, get a JSON report, and compare recorded practice scores by vacancy.

**New environment:** `STT_ENDPOINT`, `STT_API_KEY`, `STT_MODEL`. The STT endpoint must accept OpenAI-compatible multipart `file` and `model` and return `{ "text": "..." }`. AI questions/feedback require Phase 2 `AI_ENDPOINT` settings. Add STT environment variables to your Docker deployment.

**Important integration gates:** Map recruiter and candidate IDs to your existing CRM/vacancy records and enforce tenant/client authorization before production. The sample verifies JWT roles and recruiter ownership of assignments, but it does not know your existing recruiter-to-client permissions. Require informed recording/transcription consent, add rate limits and retention/deletion policy, and review STT/AI cross-border processing. Reports are JSON, not PDF. No automatic hiring or badge decision is made.

## Phase 5: TechBank Verified Professional Badge

The verification workflow adds four independently documented stages: technical, English communication, remote-work readiness, and mock interview. A recruiter records evidence and submits a review; a separate administrator approves or rejects. Only approval issues a 365-day badge. Revocation is supported and badge status can be verified by ID without exposing candidate personal details.

- Staff UI: `frontend/src/app/talent-verification/verification.component.ts`
- Candidate badge: `frontend/src/app/talent-verification/verified-badge.component.ts`
- API: `backend/app/verification.py`
- Tables: `talent_verifications`, `talent_verification_evidence`, `talent_badges`, `talent_verification_audit` (created on API startup after seed).
- Endpoints: `POST /api/verification/cases`, `POST /cases/{id}/evidence`, `POST /cases/{id}/recruiter-review`, `POST /cases/{id}/approve`, `POST /cases/{id}/reject`, `POST /badges/{id}/revoke`, `GET /cases`, `GET /cases/{id}`, `GET /my-badge`, `GET /badges/{id}/verify` (all prefixed with `/api/verification`).

**Mandatory before production:** Replace standalone staff JWT dependency with existing identity provider, restrict staff access to authorized client/candidate relationships (this sample currently allows any authenticated staff to access cases), validate evidence references against actual assessment records, add audit immutability controls, use Alembic migrations, and implement a badge renewal process. Badge decisions must be human-reviewed. No fixed score threshold is assumed.

## Local faster-whisper voice interview workflow

This version **replaces external STT API calls** in `/api/interview/voice/transcribe` with local `faster-whisper` inference. Angular creates a mock interview session, requests an AI question, records audio with MediaRecorder, uploads it, receives the transcript and automatically requests AI evaluation. Transcripts and AI feedback are stored in PostgreSQL `mock_voice_turns`; temporary audio is deleted. The candidate can review the full transcript history.

Requirements: `faster-whisper` (included in `backend/requirements.txt`), Python 3.10+, CPU or compatible GPU, model weights downloaded on first use. CPU defaults: `WHISPER_MODEL=small`, `WHISPER_DEVICE=cpu`, `WHISPER_COMPUTE_TYPE=int8`. For offline servers, pre-download weights into the model cache. Docker Compose persists Hugging Face model cache in `whisper_models` volume. The first request can be slow.

**AI evaluation** still requires `AI_ENDPOINT`, `AI_API_KEY`, `AI_MODEL`. If unavailable, transcription succeeds but the feedback request returns a clear 503. The local model only performs STT, not text-to-speech. For TTS, integrate a separate speech synthesis engine.

**Production gates:** run one transcription worker per configured model resource, enforce upload and duration limits, validate actual audio encoding, add candidate recording consent, ensure microphone use over HTTPS, restrict request concurrency and add job queues for longer audio. Audio is never stored by this module, but transcripts and feedback are retained in PostgreSQL. Connect candidate identity and retention/deletion policies to the actual TechBank Global repository. Generated AI interviewer questions are separate from the fixed 500-question bank; this module does not claim that the AI conversation is automatically scored against bank questions.
