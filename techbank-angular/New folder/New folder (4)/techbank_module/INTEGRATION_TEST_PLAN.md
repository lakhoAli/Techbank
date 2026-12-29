# Integration checklist for TechBank Global

## Environment
1. Set `POSTGRES_PASSWORD` and `JWT_SECRET` as environment variables. Do not commit secrets.
2. `docker compose -f docker-compose.integration.yml up --build -d`.
3. `docker compose -f docker-compose.integration.yml exec postgres psql -U techbank -d techbank -c 'SELECT count(*) FROM interview_questions;'` must return 500.
4. Existing Angular app: add the feature route under candidate guard, attach its auth interceptor, and run `ng serve --proxy-config frontend/proxy.conf.json` (adjust path if running from your Angular repository).
5. Configure a trusted AI provider through `AI_ENDPOINT`, `AI_API_KEY`, `AI_MODEL` and obtain candidate consent before sending CV/job data.

## Test cases
- **Authentication:** no bearer -> 401; expired bearer -> 401; non-candidate role -> 403; valid candidate -> 200.
- **Question bank:** 500 total, category and difficulty filters, pagination limits, SQL injection attempts treated as search text.
- **Sessions:** create, answer, finish, read results; expired sessions reject answers; results hidden before completion.
- **Isolation:** candidate B cannot read candidate A's sessions, profile or coaching events (404).
- **Advanced AI:** profile -> personalized questions -> follow-up -> coaching; simulate AI 502/timeout and verify clear error.
- **Readiness:** zero AI scores yields null average; nonempty scores use recorded values only.
- **Angular:** candidate dashboard loads; saved answer persists after refresh; mobile layout and keyboard navigation work.
- **Privacy:** candidate CV excerpts are not logged; deletion and retention policy must be implemented before launch.

## Production gates
- Use Alembic migrations, not startup DDL.
- Add real PostgreSQL and HTTP integration tests, Angular build/tests, AI schema validation, quotas/rate limiting and consent tracking.
- Confirm your existing auth signing algorithm and claim names; replace sample HS256 verification when needed.
- Test restore from backups, concurrent session submissions, and deployment rollback.

**Limitations:** This repository is a generated module, not your existing TechBank application. The sandbox does not have the live application repository, PostgreSQL service, or configured AI provider. This checklist does not constitute completed end-to-end validation.
