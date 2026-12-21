# TechBank Global | International Recruitment & Remote Staffing Platform

**TechBank Global (Private) Limited**  
**Pakistan Talent to the World**  
*Connecting Global Businesses with Verified Pakistani Professionals*

TechBank Global connects international businesses with skilled Pakistani remote professionals. Its **verified talent service** is designed around internal technical evaluation, English communication assessment, and remote-work readiness screening before candidates are shortlisted for international opportunities.

The platform combines a public international recruitment website with candidate, recruiter and administrator portals, AI-assisted career preparation, screening, client CRM, staffing, onboarding, timesheets, billing and analytics.

> **Project status (December 2026):** Source code and incremental patches have been prepared through **Phase 8**, but a successful full Angular build, live FastAPI integration, production deployment, and end-to-end workflows have **not been demonstrated** in the information available. File presence does not establish that a feature works. The employer contact form in Phase 8 downloads an inquiry text file; it does **not** send an inquiry to FastAPI. Do not describe the platform as production-ready until the acceptance gates below pass.

## Contents

1. [Positioning and audiences](#positioning-and-audiences)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Quick start](#quick-start)
5. [Public website: Phases 7A–8](#public-website-phases-7a8)
6. [Candidate, recruiter and administration features](#candidate-recruiter-and-administration-features)
7. [Extended modules](#extended-modules)
8. [API integration](#api-integration)
9. [Project structure](#project-structure)
10. [Authentication and security](#authentication-and-security)
11. [Testing and verification](#testing-and-verification)
12. [Container deployment](#container-deployment)
13. [Production launch readiness](#production-launch-readiness)
14. [Known limitations](#known-limitations)
15. [Roadmap](#roadmap)

## Positioning and audiences

- **International employers:** Find and evaluate Pakistani professionals for remote and distributed teams; request recruitment or staffing support.
- **Pakistani professionals:** Discover opportunities, apply to vacancies, prepare resumes and interviews, and track career activity.
- **Recruiters:** Manage candidates, screening, clients, vacancies, pipelines and placements.
- **Administrators:** Manage accounts, approvals and access controls.

**Screening promise:** Technical, English communication and remote-work readiness evaluations should be evidenced by documented assessments and human review. Website wording describes the intended verified-talent service; it is not proof that every screening workflow is operational or that an external certification exists.

## Architecture

| Layer | Current implementation / intended direction | Responsibility |
|---|---|---|
| Frontend | Angular 18, TypeScript, CSS | Public pages and role-based portals |
| Backend | Python FastAPI | REST APIs, authorization, business rules and AI agents |
| Current persistence | SQLite | Accounts, vacancies, applications and business data |
| Target production persistence | PostgreSQL (planned; **not migrated**) | Managed transactional storage |
| Authentication | HMAC-SHA256 bearer tokens per supplied backend description | Sessions and role enforcement |
| AI | Existing FastAPI agents | Matching, resume tailoring and interview support |
| Local API routing | Angular CLI proxy | `/api` to FastAPI on port 8000 |
| Container starter | Nginx + Docker Compose | Serve Angular and proxy API calls |
| Production infrastructure | AWS / managed deployment (proposed, **not deployed**) | TLS, managed database, storage, monitoring and backups |

The public Angular patches do not intentionally replace the existing FastAPI backend. Some earlier extended business modules require separately installed backend extension routers.

> **Maintenance note:** Angular 18 is no longer supported. Plan a staged upgrade to a supported Angular version after establishing a working build baseline. Match Node.js and TypeScript to the chosen Angular release.

## Prerequisites

- Node.js/npm versions compatible with the installed Angular release (check `package.json` and Angular's compatibility table).
- Existing `JobPortalAIAgents` FastAPI backend and Python dependencies.
- Local ports **4200** (Angular) and **8000** (FastAPI).
- Disposable test accounts for `candidate`, `recruiter` and `admin` roles.
- `src/assets/techbank-team.png` for the Phase 7A homepage hero; `angular.json` must copy `src/assets`.

## Quick start

### 1. Run FastAPI

From the existing backend directory:

```powershell
python -m pip install -r requirements.txt
python run.py
```

API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 2. Run Angular

From `techbank-angular`:

```powershell
npm install
npm run build
npm start
```

Frontend: [http://localhost:4200](http://localhost:4200)

Ensure `angular.json` includes a dev-server `proxyConfig` pointing to `proxy.conf.json`, and that the proxy targets `http://127.0.0.1:8000`. The development proxy avoids a separate browser cross-origin call for relative `/api` requests; production proxy and origin settings must be configured separately.

### 3. Required public CSS imports

At the beginning of `src/styles.css`, before ordinary CSS rules:

```css
@import './app/public/public.css';
@import './app/public/jobs.css';
@import './app/public/apply.css';
@import './app/public/phase8.css';
```

The public layout should use `<main id="main-content" class="public-main">` to avoid inheriting authenticated-page padding. Verify this against the actual `public-layout.component.ts`.

## Public website: Phases 7A–8

| Phase | Route | Source / function | Verification |
|---|---|---|---|
| 7A | `/` | Branded homepage, responsive header/footer, company positioning | Build/browser pending |
| 7B | `/jobs` | Public vacancies, keyword/location/employment-type filters | Live API pending |
| 7B | `/jobs/:id` | Job details from public vacancy list | Live API pending |
| 7C | `/jobs/:id/apply` | Resume selection, cover letter, session check, submission UI | Request schema and end-to-end test pending |
| 8 | `/hire-talent` | Dedicated employer hiring and shortlisting page | Browser pending |
| 8 | `/about` | Company mission and approach | Browser pending |
| 8 | `/verified-talent` | Technical, English and remote-work screening explanation | Operational evidence required |
| 8 | `/staffing-solutions` | International staffing and workforce services | Browser pending |
| 8 | `/contact` | Inquiry form with **local text-file download** | **No server submission** |
| 7A | `/ai-career` | Public introduction to AI career services | Browser pending |
| Existing | `/login`, `/register` | Existing authentication pages | Login return flow pending |

**Branding:** TechBank Global (Private) Limited, *Pakistan Talent to the World*. Navy and teal are the approved public design direction.

**Application flow:** The Phase 7C UI checks `/api/auth/me`, validates a selected PDF/DOCX/TXT resume (client-side maximum 5 MiB), and attempts `POST /api/portal/apply`. The patch assumes multipart fields `vacancy_id`, `resume`, `cover_letter`; **verify these against the actual FastAPI OpenAPI schema**. The login page must safely handle the internal `returnUrl` parameter. HTTP 409 is treated as a duplicate response, but duplicate prevention must also be enforced transactionally by the backend.

**Contact flow:** Phase 8 currently downloads `techbank-inquiry.txt` for manual handling. Implement a real, authenticated or spam-protected inquiry API and CRM integration before advertising online inquiry submission.

## Candidate, recruiter and administration features

### Candidate portal

- Career dashboard, vacancy discovery, resume upload and profile display.
- Job matching, skill alignment, resume tailoring, cover letters and interview preparation through existing AI APIs.
- Mock interview chat and AI coaching; four-criterion **candidate self-assessment** totaling 20 points, not an automated verified score.
- Application tracking, `.ics` interview calendar export where dates are present, saved searches and career-gap visualization where supported.
- Backup/restore, notifications, browser-local offer comparisons and informational pricing pages.
- Some interview history and offer comparisons are browser-local rather than backend-persisted.

### Recruiter portal

- Overview metrics, candidates, clients, vacancies and AI-assisted evaluations.
- Seven-stage pipeline: **Sourced → Applied → Screening → Shortlisted → Interview → Offer → Hired**.
- CRM, staffing placements, onboarding, timesheets, leave/attendance, billing and analytics interfaces.
- Global staffing marketplace, screening dashboard and automation source folders are present in the shared project tree; route and runtime integration remain to be verified.
- AI evaluations are **advisory**; hiring and rejection decisions remain human decisions.

### Administration

- Staff account creation, approval, listing and disablement interfaces.
- Angular route guards for protected areas; FastAPI must independently authorize every protected operation.

## Extended modules

| Module | Angular folder | Backend extension / status |
|---|---|---|
| Client CRM | `src/app/crm/` | `crm_extension`; live verification pending |
| Staffing | `src/app/staffing/` | `staffing_extension`; live verification pending |
| Candidate onboarding | `src/app/onboarding/` | `onboarding_extension`; live verification pending |
| Timesheets & attendance | `src/app/timesheets/` | `timesheet_extension`; live verification pending |
| Billing & invoicing | `src/app/billing/` | `billing_extension`; live verification pending |
| Recruitment analytics | `src/app/analytics/` | `analytics_extension`; live verification pending |
| Global staffing marketplace | `src/app/global-staffing/marketplace/` | Backend contract/route verification pending |
| Screening | `src/app/global-staffing/screening/` | Evidence and assessment integration pending |
| Automation | `src/app/automation/` | Integration verification pending |

These modules were delivered incrementally. **Presence in the Angular tree does not confirm backend router registration or runtime correctness.**

## API integration

Representative documented endpoints:

| Capability | Method | Endpoint |
|---|---|---|
| Login | POST | `/api/auth/login` |
| Register | POST | `/api/auth/register` |
| Current user | GET | `/api/auth/me` |
| Recruiter overview | GET | `/api/recruitment/overview` |
| Candidates | GET, POST | `/api/recruitment/candidates` |
| Candidate evaluation | POST | `/api/recruitment/candidates/{candidate_id}/evaluate/{vacancy_id}` |
| Clients | GET, POST | `/api/recruitment/clients` |
| Vacancies | GET, POST | `/api/recruitment/vacancies` |
| Pipeline | GET, POST | `/api/recruitment/pipeline` |
| Public vacancies | GET | `/api/portal/vacancies` |
| Job application | POST | `/api/portal/apply` |
| Job search | POST | `/api/search` |
| Match analysis | POST | `/api/jobs/{job_id}/match` |
| Resume tailoring | POST | `/api/jobs/{job_id}/resume` |
| Interview preparation | POST | `/api/jobs/{job_id}/interview` |
| Interview chat | POST | `/api/jobs/{job_id}/chat` |
| Career gaps | GET | `/api/career-gaps` |
| Saved searches | GET, POST | `/api/saved-searches` |
| Tracker | GET, POST | `/api/tracker` |
| Backup | GET | `/api/backup` |
| Restore | POST | `/api/backup/restore` |
| New jobs | GET | `/api/new-jobs` |
| Refresh saved searches | POST | `/api/refresh` |
| Test alerts | POST | `/api/alerts/test` |

**API contract caveat:** Some response shapes and the application request body are not established by the supplied README. Compare actual `/openapi.json` responses to Angular services before enabling real submissions. Do not invent endpoints for contact inquiries or detailed vacancies.

## Project structure

```text
techbank-angular/
├── angular.json
├── package.json
├── proxy.conf.json
├── Dockerfile.frontend
├── docker-compose.frontend.yml
├── nginx.conf
├── SECURITY-CHECKLIST.md
├── PRODUCTION-VALIDATION.md
├── src/
│   ├── index.html
│   ├── main.ts
│   ├── styles.css
│   ├── assets/
│   │   └── techbank-team.png
│   └── app/
│       ├── app.component.ts
│       ├── app.routes.ts
│       ├── public/
│       │   ├── home.component.ts
│       │   ├── public-header.component.ts
│       │   ├── public-footer.component.ts
│       │   ├── public-layout.component.ts
│       │   ├── public.routes.ts
│       │   ├── public-vacancies.service.ts
│       │   ├── jobs.component.ts
│       │   ├── job-details.component.ts
│       │   ├── job-application.service.ts
│       │   ├── job-apply.component.ts
│       │   ├── info-page.component.ts
│       │   ├── hire-talent.component.ts       # Phase 8 patch
│       │   ├── about.component.ts             # Phase 8 patch
│       │   ├── verified-talent.component.ts   # Phase 8 patch
│       │   ├── staffing-solutions.component.ts# Phase 8 patch
│       │   ├── contact.component.ts           # Phase 8 patch
│       │   ├── public.css
│       │   ├── jobs.css
│       │   ├── apply.css
│       │   └── phase8.css                     # Phase 8 patch
│       ├── auth/
│       ├── core/
│       ├── portals/
│       │   ├── insights/
│       │   ├── interview-chat/
│       │   ├── career-tools/
│       │   └── experience/
│       ├── recruiter/
│       ├── crm/
│       ├── staffing/
│       ├── onboarding/
│       ├── timesheets/
│       ├── billing/
│       ├── analytics/
│       ├── global-staffing/
│       │   ├── marketplace/
│       │   └── screening/
│       └── automation/
├── scripts/
│   └── integration-smoke.mjs
└── tests/
    └── contracts.test.mjs
```

**Note:** The last shared `tree` predates Phase 8 integration. Phase 8 files above are marked as patch files and must be confirmed in the local repository.

## Authentication and security

- The supplied backend implementation describes HMAC-SHA256 signed bearer tokens with seven-day expiry and PBKDF2-HMAC-SHA256 password hashes with per-user salts.
- The Angular interceptor attaches `Authorization: Bearer <token>` to relative `/api/` calls.
- Candidate, recruiter and admin routes have role guards, but **FastAPI is the authorization authority**.
- The prototype uses `sessionStorage` for bearer tokens. Injected JavaScript can access this storage; evaluate secure HttpOnly cookies, CSRF defenses, short-lived sessions, revocation and MFA for privileged accounts.
- Protect resume and onboarding uploads with server-side type/size validation, malware scanning, private object storage, access controls and retention rules.
- Enforce candidate/vacancy uniqueness in the database and validate employer/client data ownership server-side.
- Publish a privacy notice and assess cross-border candidate data transfers and applicable recruitment laws before international launch.

See `SECURITY-CHECKLIST.md` for the existing security review items.

## Testing and verification

### Local build and static checks

```powershell
npm install
npm run build
npm run test:contracts
```

Earlier Phase 3 development reported five passing source-contract tests. Those tests do not prove runtime behavior, and no current full-build result has been supplied.

### Read-only FastAPI smoke tests

```powershell
$env:API_BASE_URL="http://127.0.0.1:8000"
npm run test:api
```

Optional disposable role tokens:

```powershell
$env:TEST_CANDIDATE_TOKEN="<candidate-test-token>"
$env:TEST_RECRUITER_TOKEN="<recruiter-test-token>"
$env:TEST_ADMIN_TOKEN="<admin-test-token>"
npm run test:api
```

Never commit credentials or run destructive tests against production data.

### Manual acceptance checklist

**Public website**

- [ ] `/`, `/jobs`, `/jobs/:id`, `/jobs/:id/apply` render correctly.
- [ ] `/hire-talent`, `/about`, `/verified-talent`, `/staffing-solutions`, `/contact` render correctly.
- [ ] Public header/footer and mobile navigation work with keyboard and touch.
- [ ] Hero image loads from `src/assets` in production build.
- [ ] Public pages have no unintended auth redirect or global CSS padding regression.
- [ ] Employer inquiry form clearly states local download behavior until API integration.

**Core workflows**

- [ ] Login and registration work; safe `returnUrl` navigation works after login.
- [ ] Candidate, recruiter and admin roles are restricted correctly (401/403 and object-level checks).
- [ ] Job application payload matches the real FastAPI schema.
- [ ] Resume uploads are validated and stored securely server-side.
- [ ] Duplicate applications are prevented by a database constraint and handled in UI.
- [ ] Candidate application appears in recruiter pipeline.
- [ ] Matching, resume tailoring, interview preparation and chat return usable data.
- [ ] CRM, staffing, onboarding, timesheets, billing, analytics, marketplace and screening routes work end-to-end.
- [ ] All required FastAPI extension routers appear in `/docs`.

**Release engineering**

- [ ] Angular production build passes on supported toolchain.
- [ ] Automated API, integration and browser tests pass.
- [ ] Security and accessibility review completed.
- [ ] Database backup and restore tested.
- [ ] Container reverse proxy, TLS, secrets, health checks and monitoring verified in staging.
- [ ] Rollback procedure rehearsed.

## Container deployment

The repository includes starter files:

- `Dockerfile.frontend`: Angular build and Nginx static serving.
- `nginx.conf`: Angular SPA routing and `/api/` reverse proxy to `fastapi`.
- `docker-compose.frontend.yml`: Assumes sibling Angular and `JobPortalAIAgents` directories.

```powershell
docker compose -f docker-compose.frontend.yml up --build
```

If backend build contexts, service names and volumes match, the intended frontend address is [http://localhost:8080](http://localhost:8080).

**Not production-tested.** Public deployment requires HTTPS, secret management, backups, persistence, health checks, secure headers, restricted database access and monitoring. See `PRODUCTION-VALIDATION.md`.

## Production launch readiness

A proposed **12-week controlled-launch plan** (not completed):

| Weeks | Focus | Exit evidence |
|---|---|---|
| 1–2 | Build baseline, Angular upgrade, route audit | Reproducible build and regression baseline |
| 3–4 | FastAPI contracts and PostgreSQL migration rehearsal | Passing API tests and reconciled data |
| 5–6 | Security and candidate/employer workflows | Verified submissions, access controls and inquiry handling |
| 7–8 | Documented screening, staging and CI/CD | Evidence-backed assessments and staging deployment |
| 9–10 | Staffing/billing validation, accessibility and load tests | Critical workflows pass |
| 11–12 | Pilot, monitoring and launch decision | Go/no-go sign-off and rollback readiness |

Suggested production direction: managed PostgreSQL, private resume storage, HTTPS reverse proxy, CI/CD, centralized logs, backups and monitoring. No migration or cloud deployment is implied by this README.

## Known limitations

1. Full Angular build, browser workflows and live FastAPI integration have not been verified.
2. Angular 18 is out of support; a controlled upgrade is required for long-term maintenance.
3. The Phase 8 Contact form **downloads a local inquiry**; it does not send to an API or CRM.
4. Phase 7C assumes a multipart application request schema that must be confirmed against FastAPI.
5. Phase 7C login return navigation requires integration with the existing login component.
6. Frontend duplicate handling alone cannot prevent duplicate applications.
7. Talent verification needs real assessment records, rubrics and human sign-off.
8. SQLite-to-PostgreSQL migration has not been performed.
9. Candidate subscription ($1/month) and Company subscription ($10/month) screens are informational only; no checkout or fulfillment is implemented.
10. Interview scores are candidate self-assessments; interview history is transient unless exported.
11. Offer comparisons are browser-local and do not normalize currencies, tax or benefits.
12. Some AI and dashboard response mappings require schema validation.
13. Notifications depend on backend email/Telegram and scheduler configuration.
14. Drag-and-drop touch behavior and accessibility require testing.
15. Billing is not tax-compliant by default, and profitability requires reliable cost data.
16. Production security, privacy, monitoring, backups and disaster recovery are not verified.

## Roadmap

**Next: Phase 9A — Production baseline and integration audit**

1. Reproduce a clean Angular build and document dependency versions.
2. Inventory root/public/protected routes, including Phase 8 additions.
3. Compare Angular services against actual FastAPI OpenAPI schemas.
4. Complete application submission and employer inquiry integration.
5. Add server-side idempotency and candidate/tenant authorization tests.
6. Document screening rubrics, evidence and human verification.
7. Rehearse PostgreSQL migration and restoration.
8. Harden security and deploy a monitored staging environment.
9. Pilot with disposable accounts and a limited set of verified business workflows.
10. Launch only after critical acceptance gates pass.

---

**TechBank Global (Private) Limited**  
**Pakistan Talent to the World**  
*Connecting Global Businesses with Verified Pakistani Professionals*
