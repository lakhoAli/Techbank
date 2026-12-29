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
