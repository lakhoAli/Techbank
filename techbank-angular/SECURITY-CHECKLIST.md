# TechBank Global security acceptance checklist

- [ ] Candidate token receives 403 from `/api/recruitment/candidates` and `/api/admin/users`.
- [ ] Recruiter token receives 403 from `/api/admin/users`.
- [ ] Admin token can access admin and recruitment endpoints.
- [ ] Unauthenticated requests to protected endpoints receive 401.
- [ ] Pending and Disabled users cannot access protected endpoints.
- [ ] A forged or expired HMAC token is rejected by FastAPI.
- [ ] Browser session is cleared on 401; verify token is not sent to non-`/api/` URLs.
- [ ] Check file upload type/size, server-side validation and stored filename sanitization.
- [ ] Check XSS protections; sessionStorage token remains at risk from injected JavaScript.
- [ ] Restrict `data/secret.key`, `.env`, SQLite database and uploaded resumes.
- [ ] Use HTTPS, restrict reverse-proxy origins, and set appropriate CSP after auditing scripts.
- [ ] Add server-side token revocation/session management before claiming secure logout.
- [ ] Verify audit logging, rate limits, backups, and restore permissions on production-like environment.

All checks require a running FastAPI instance with dedicated test accounts and data. Do not run destructive tests on production.
