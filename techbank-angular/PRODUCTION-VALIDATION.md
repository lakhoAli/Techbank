# Phase 3 validation and deployment

## Status
- **Angular build: BLOCKED / NOT VERIFIED.** `npm install` timed out in the execution environment. Run the commands below on a network-connected machine.
- **Static contract tests:** `npm run test:contracts` (source assertions, not browser tests).
- **FastAPI integration and role-based security:** smoke script provided, **not executed** against your backend.
- **Deployment:** Docker/Nginx configuration provided, **not deployment-tested**.

## Windows build
```powershell
cd "D:\OneDrive - Systems Limited\Documents\techbank-angular"
npm install
npm run build
npm run test:contracts
```

## Backend integration and RBAC smoke test
Start FastAPI using `python run.py` and in a separate terminal run:
```powershell
$env:API_BASE_URL="http://127.0.0.1:8000"
node scripts/integration-smoke.mjs
```
Optional role tests require separate disposable accounts. Set `TEST_CANDIDATE_TOKEN`, `TEST_RECRUITER_TOKEN`, and `TEST_ADMIN_TOKEN` in the local terminal. Never commit or share the tokens. The script only makes GET requests.

## Local development
Start backend on port 8000 and Angular with `npm start` on port 4200. The Angular proxy forwards `/api` to FastAPI.

## Container deployment
`Dockerfile.frontend` builds Angular and serves the compiled files with Nginx on port 8080. `nginx.conf` proxies `/api` to the FastAPI service named `fastapi`. The compose example assumes `techbank-angular` and `JobPortalAIAgents` are sibling folders. Check your backend Dockerfile's working directory and SQLite data mount before deploying.

```powershell
docker compose -f docker-compose.frontend.yml up --build
```
Open http://localhost:8080. This compose configuration is a starting point for a private test environment, **not** an internet-facing production deployment. Put HTTPS/TLS and a secure ingress in front, protect secrets, configure backups and add health checks. Do not expose your SQLite volume or data directory publicly.

## Release gates
1. Angular production build succeeds.
2. Static contract checks succeed.
3. Candidate/recruiter/admin API smoke tests pass using disposable accounts.
4. Manually verify login, role guards, CRUD, resume uploads, job matching, interview chat, and report downloads.
5. Review `SECURITY-CHECKLIST.md`, including XSS and bearer token risks.
6. Test Docker startup, reverse proxy, TLS, persistence and restore in staging.
