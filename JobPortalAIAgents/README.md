# TechBank Global | AI Recruitment, Staffing & Workforce Platform

**TechBank Global PRIVATE LIMITED**  
*Smarter Recruitment. Better Careers.*

TechBank Global connects candidates, recruiters and client companies through a FastAPI-powered recruitment platform. Alongside job search and AI career tools, the backend includes extension modules for client relationships, staffing placements, onboarding, timesheets, billing and management analytics.

> **Development status:** The original recruitment application and six extension directories are present in the backend project. The directory listing alone does not prove that extension routers are registered, that database schemas match, or that live integrations pass. Validate these before production use.

## Contents

1. [Platform overview](#platform-overview)
2. [Architecture and repository](#architecture-and-repository)
3. [Candidate experience](#candidate-experience)
4. [Recruiter and staffing operations](#recruiter-and-staffing-operations)
5. [AI capabilities](#ai-capabilities)
6. [API modules](#api-modules)
7. [Local setup](#local-setup)
8. [Extension registration](#extension-registration)
9. [Authentication and security](#authentication-and-security)
10. [Testing and validation](#testing-and-validation)
11. [Deployment](#deployment)
12. [Pricing and limitations](#pricing-and-limitations)
13. [Roadmap](#roadmap)

## Platform overview

TechBank Global supports three user groups:

- **Candidates:** Discover jobs, upload resumes, receive AI-assisted recommendations, prepare for interviews and apply to TechBank Global vacancies.
- **Recruiters:** Manage clients, vacancies, candidates, evaluations and recruitment pipelines.
- **Administrators:** Approve or disable staff accounts and manage access.

A candidate application submitted to a TechBank Global vacancy is designed to enter the recruiter pipeline. AI recommendations support review; **people make hiring and rejection decisions**.

The original backend also serves a vanilla JavaScript interface under `static/`. A separate **Angular 18 frontend** has been developed for expanded candidate, recruiter and staffing workflows. These are distinct frontends using the same FastAPI service.

## Architecture and repository

| Layer | Technology | Purpose |
|---|---|---|
| API and business logic | Python 3.10+, FastAPI | Recruitment, staffing and AI workflows |
| Database | SQLite | Accounts, applications and operational records |
| Validation | Pydantic | Request and response contracts |
| Authentication | PBKDF2-HMAC-SHA256; HMAC-signed bearer tokens | Password protection and signed sessions |
| AI agents | Python agents, optional OpenAI-compatible LLM | Job matching, resume, cover letter and interview tools |
| Original web UI | HTML, CSS, vanilla JavaScript | Served from `static/` |
| New web UI | Angular 18 | Separate frontend project |
| Deployment assets | Docker, Compose, Render Blueprint | Local and hosted deployment configuration |

### Backend structure

```text
JobPortalAIAgents/
├── app/
│   ├── agents/                    # Job search, match, resume, cover letter, interview
│   ├── api/                       # Original auth, recruitment and candidate routes
│   ├── services/job_boards/       # Public job-source adapters
│   ├── crm_extension/             # Client contacts, opportunities, contracts, activities
│   ├── staffing_extension/        # Placements, assignments, extensions, history
│   ├── onboarding_extension/      # Offers, checklists, documents, verification workflow
│   ├── timesheet_extension/       # Hours, overtime, leave and approvals
│   ├── billing_extension/         # Invoices, rates, payments and PDF export
│   ├── analytics_extension/       # Recruitment and workforce reporting
│   ├── auth.py
│   ├── database.py
│   ├── main.py
│   └── models.py
├── static/                        # Original browser UI
├── data/                          # Local database and protected files
├── tests/
├── run.py
├── requirements.txt
├── test_api.py
├── Dockerfile
├── docker-compose.yml
└── render.yaml
```

**Sensitive files:** Never commit or distribute `data/secret.key`, production `data/tracker.db`, uploaded resumes, `.env`, or audit logs containing personal information.

## Candidate experience

| Area | Capabilities |
|---|---|
| Dashboard | Career profile, job recommendations and application activity |
| Resume | PDF, DOCX or TXT upload and resume analysis |
| Jobs | Search public sources; browse and apply to TechBank Global vacancies |
| AI Insights | Match analysis, skill gaps, resume tailoring, cover letters and interview preparation |
| Mock Interview | Job-specific chat and job-description questions |
| Tracker | Application status, follow-ups, interview calendar export and data backup |
| Saved Searches | Store search criteria and run scheduled or manual refreshes |

The Angular frontend additionally contains interview self-assessment, offer comparison, pricing presentation and notification screens. Some of these are frontend-only or rely on existing general-purpose endpoints rather than dedicated persistent backend models.

## Recruiter and staffing operations

### Core recruitment

- Candidate creation, search, updates, resume parsing and vacancy-specific AI evaluation.
- Client records and job vacancy management.
- Recruitment pipeline stages: **Sourced → Applied → Screening → Shortlisted → Interview → Offer → Hired**.
- Interview dates, pipeline status and recruiter overview metrics.
- Staff account approval and administration.

### Phase 1: Client CRM

**Directory:** `app/crm_extension/`

Client contacts, opportunities, contracts/service agreements, activity records and account-level summary counts. The extension uses additional SQLite tables and recruiter/admin-protected endpoints.

### Phase 2: Staffing and placements

**Directory:** `app/staffing_extension/`

Permanent, contract, temporary and staff-augmentation placements; consultant assignments; extension dates; status tracking; and placement history.

### Phase 3: Candidate onboarding

**Directory:** `app/onboarding_extension/`

Offer acceptance, candidate-owned onboarding views, document upload/review, manual background-verification statuses, joining checklists and joining confirmation statuses.

**Verification is a workflow status, not an external background-check service.** Identity documents require stronger security controls before production handling.

### Phase 4: Timesheets and attendance

**Directory:** `app/timesheet_extension/`

Monday-based weekly timesheets, daily regular and overtime hours, billable hours, leave requests, approval/rejection and approved attendance reports.

Current approval endpoints use recruiter/admin access. A true client-approval or consultant self-service workflow requires identity-linked permissions.

### Phase 5: Billing and invoicing

**Directory:** `app/billing_extension/`

Billing rates, invoice drafts and line items, placement-fee calculations, approved-hours contract billing, payment recording, PDF export and revenue summaries.

**Not ready for real customer invoicing:** tax compliance, finance-specific authorization, reconciliation, invoice identity details and financial audit controls require additional work.

### Phase 6: Recruitment analytics

**Directory:** `app/analytics_extension/`

Recruitment overview, pipeline funnel, provisional time-to-hire, approved workforce hours, client revenue and currency-separated invoice reporting.

The backend deliberately marks recruiter performance, true utilization and profitability as unavailable when attribution, working capacity or cost data is missing.

## AI capabilities

The original `app/agents/` package contains:

- **Job Search Agent:** Normalizes jobs from supported sources.
- **Match Agent:** Evaluates candidate-to-job fit and identifies matching/missing skills.
- **Resume Agent:** Produces job-specific resume analysis and improvements without fabricating skills.
- **Cover Letter Agent:** Generates tailored drafts.
- **Interview Agent:** Generates practice questions and suggested answers.

The optional OpenAI-compatible LLM can enhance agent responses when configured. The application may otherwise use heuristic/basic behavior, depending on the endpoint and runtime configuration.

**Responsible use:** AI scores are recommendations, not automatic hiring decisions. Review results for factual accuracy, fairness and relevance to job requirements.

## API modules

| Domain | Representative API paths |
|---|---|
| Authentication | `/api/auth/register`, `/api/auth/login`, `/api/auth/me` |
| Candidate search and insights | `/api/search`, `/api/jobs`, `/api/jobs/{job_id}/match`, `/api/jobs/{job_id}/pack` |
| Resume and interview | `/api/resume/upload`, `/api/jobs/{job_id}/resume`, `/api/jobs/{job_id}/interview`, `/api/jobs/{job_id}/chat` |
| Tracker | `/api/tracker`, `/api/tracker/funnel`, `/api/tracker/{app_id}/ics` |
| Recruitment | `/api/recruitment/candidates`, `/api/recruitment/clients`, `/api/recruitment/vacancies`, `/api/recruitment/pipeline` |
| Candidate applications | `/api/portal/vacancies`, `/api/portal/apply`, `/api/portal/my-applications` |
| Administration | `/api/admin/users` |
| Client CRM | `/api/recruitment/clients/{client_id}/contacts` and related CRM subresources |
| Staffing | `/api/staffing/placements`, `/api/staffing/assignments`, `/api/staffing/overview` |
| Onboarding | `/api/onboarding/records`, `/api/onboarding/my` |
| Workforce | `/api/workforce/timesheets`, `/api/workforce/leave`, `/api/workforce/reports/attendance` |
| Billing | `/api/billing/invoices`, `/api/billing/rates`, `/api/billing/reports/revenue` |
| Analytics | `/api/analytics/overview`, `/api/analytics/funnel`, `/api/analytics/revenue` |

**Interactive API documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

> Extension routes are available only if their routers have been imported and registered in `app/main.py`. A folder appearing in the project tree does not prove its endpoints are active.

## Local setup

### Requirements

- Python 3.10+ and pip.
- A working installation of the existing backend dependencies.
- Optional LLM, job-board and alert credentials configured through `.env`.

### Start the backend

```powershell
cd "D:\OneDrive - Systems Limited\Documents\JobPortalAIAgents"
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

Only populate `.env` with credentials you intend to use. Never commit it.

Open the original backend interface at [http://127.0.0.1:8000](http://127.0.0.1:8000).

To stop, press **Ctrl+C** or use the supplied `stop.bat` workflow.

### Run the Angular frontend separately

```powershell
cd "D:\OneDrive - Systems Limited\Documents\techbank-angular"
npm install
npm run build
npm start
```

Open [http://localhost:4200](http://localhost:4200). The Angular development proxy forwards `/api` requests to the backend on port 8000.

## Extension registration

Your supplied project tree shows all six extension directories **inside `app/`**. Imports must therefore match that layout, for example:

```python
from app.crm_extension.router import router as crm_router, init_crm
from app.staffing_extension.router import router as staffing_router, init_staffing
from app.onboarding_extension.router import router as onboarding_router, init_onboarding
from app.timesheet_extension.router import router as workforce_router, init_workforce
from app.billing_extension.router import router as billing_router, init_billing
from app.analytics_extension.router import router as analytics_router
```

After confirming the real SQLite table names and backup, initialize and register each extension **once**, in the appropriate application startup lifecycle. Avoid running duplicate registration or schema initialization.

To inspect current registrations:

```powershell
Select-String -Path app/main.py -Pattern "include_router|extension|init_crm|init_staffing|init_onboarding|init_workforce|init_billing"
```

To inspect the actual routes:

```powershell
python -c "from app.main import app; [print(','.join(sorted(r.methods)), r.path) for r in app.routes if hasattr(r, 'methods')]"
```

Check for `/api/recruitment/clients/`, `/api/staffing/`, `/api/onboarding/`, `/api/workforce/`, `/api/billing/` and `/api/analytics/`.

**Schema compatibility warning:** The extension prototypes assume specific SQLite tables and fields. Compare those assumptions against the live database before initializing or using them. Use migrations and staging backups for any production rollout.

## Authentication and security

The supplied backend authentication implementation uses:

- PBKDF2-HMAC-SHA256 password hashing with per-user salts and 240,000 iterations.
- HMAC-SHA256 signed session tokens, valid for seven days.
- Bearer tokens sent through `Authorization: Bearer <token>`.
- Candidate, recruiter and administrator role dependencies.
- Pending and Disabled account checks on protected endpoints.

Security priorities before launch:

1. Enforce RBAC on **every** new extension endpoint, including document downloads and financial actions.
2. Add authenticated actor IDs to CRM, onboarding, staffing, workforce and financial audit records.
3. Protect uploaded documents with malware scanning, strict access checks, encryption and retention rules.
4. Add server-side session revocation and review token storage practices.
5. Protect SQLite backups, `data/secret.key`, `.env` and personal candidate information.
6. Validate finance-specific permissions, payment idempotency and auditability.
7. Use HTTPS and appropriate rate limits, security headers and monitoring.

## Testing and validation

### Existing backend checks

```powershell
python -m compileall -q app
python -m pytest -v
```

The repository also contains `test_api.py` for workflow testing against a running server:

```powershell
python test_api.py
```

### Extension verification

The Phase 1–6 patches were accompanied by isolated pytest tests using temporary SQLite databases and simulated authorization. Those tests **do not replace** testing the installed modules against real application models, schema and user roles.

| Verification | Status based on information shared |
|---|---|
| Six extension folders present | Confirmed by directory listing |
| Extension router registration | Not yet confirmed |
| Python compilation in local backend | Not yet confirmed |
| Live database compatibility | Not yet confirmed |
| Existing backend test suite | Not yet confirmed |
| Angular production build | Not yet confirmed |
| End-to-end frontend/backend workflows | Not yet confirmed |
| Production deployment | Not yet confirmed |

### Minimum acceptance workflow

- [ ] Confirm every extension router is registered and visible in Swagger.
- [ ] Verify Candidate, Recruiter and Admin access with separate test accounts.
- [ ] Create a client, vacancy and candidate; move an application through the pipeline.
- [ ] Create a staffing placement and consultant assignment.
- [ ] Complete onboarding tasks and verify document ownership restrictions.
- [ ] Enter, submit and approve a weekly timesheet.
- [ ] Generate a draft invoice, add approved billable hours, issue it and record a test payment.
- [ ] Compare analytics totals against underlying SQLite records, separated by currency.
- [ ] Run Angular build and test all related screens.
- [ ] Verify backups and recovery in a non-production environment.

## Deployment

The backend repository includes:

- `Dockerfile` and `docker-compose.yml`.
- `render.yaml` for Render deployment configuration.
- `start.bat` and `stop.bat` for local Windows workflows.
- `.github/workflows/ci.yml` for CI configuration.

The Angular project has its own Nginx/Docker deployment assets. Validate network routing, backend service names, SQLite persistence, TLS and secret injection before deploying both applications together.

Do not assume free hosting, durable storage or always-on availability without checking the chosen provider's current terms and persistence model.

## Pricing and limitations

The advertised plans are:

| Plan | Displayed price | Audience |
|---|---:|---|
| Candidate | $1/month | Resume, matching, interview and tracker tools |
| Company | $10/month | Recruitment, candidate evaluation, pipeline and client management |

These prices are **product-plan descriptions**, not evidence that checkout, recurring billing, subscription activation or payment-provider integration has been implemented. The staffing billing extension is for client invoices, not necessarily SaaS subscriptions.

Other current limitations:

- Automatic interview scoring and persistent practice history are not established as backend features.
- Background verification is a manually managed status, not an external check.
- Recruiter performance requires authenticated ownership and activity attribution.
- Profitability requires payroll and operational cost data.
- True utilization requires available working capacity, not only approved billable hours.
- Financial reporting must keep currencies separate and satisfy applicable tax and invoicing requirements.

## Roadmap

1. Verify all extension registrations and database contracts.
2. Complete Angular compilation and live API integration testing.
3. Add versioned database migrations and actor-aware audit trails.
4. Harden candidate document storage and finance permissions.
5. Introduce consultant/client self-service with assignment-specific RBAC.
6. Add reliable staffing costs, capacity and event timestamps for accurate analytics.
7. Complete staging deployment, backup/restore drills and release acceptance testing.

---

**TechBank Global PRIVATE LIMITED**  
*Smarter Recruitment. Better Careers.*
