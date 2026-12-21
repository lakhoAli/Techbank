"""Smoke test for the Job Portal AI Agents API (run with the server up).

Covers: safety guard, countries, resume upload/reset, settings, fan-out
search with country + freshness + exclude filters, feedback, saved searches,
cached analyses, cover letter tones, application pack, chat, career gaps,
new-jobs, followups, funnel, resume versions, DOCX/PDF export, ICS, tracker
CRUD + duplicate guard, backup/restore, alerts test, audit log and the UI.
"""

import json
import sqlite3
import sys
import urllib.error
import urllib.request

# Windows consoles often default to cp1252; job titles contain Unicode.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "http://127.0.0.1:8000"

SAMPLE_RESUME = """Jane Doe
Senior Java Developer

Email: jane.doe@example.com
Phone: +1 555 123 4567

Senior Java Developer with 10+ years of experience in Java, Spring Boot,
Microservices, AWS and PostgreSQL. Built 15+ REST APIs and reduced API
latency by 40% while leading a team of 5 engineers.

SKILLS
Java, Spring Boot, Microservices, AWS, PostgreSQL, Docker, Kubernetes,
Kafka, Redis, Jenkins, Hibernate
""".encode("utf-8")


def call(method, path, payload=None, token=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers=headers,
    )
    try:
        with urllib.request.urlopen(request) as response:
            body = response.read().decode()
            return response.status, (json.loads(body) if body else None)
    except urllib.error.HTTPError as error:
        body = error.read().decode()
        try:
            return error.code, json.loads(body)
        except json.JSONDecodeError:
            return error.code, body


def fetch_bytes(path):
    request = urllib.request.Request(BASE + path, method="POST")
    with urllib.request.urlopen(request) as response:
        return response.status, response.read()


def upload_file(path, field, filename, content, content_type="text/plain"):
    boundary = "----JobPortalBoundary123456"
    parts = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(
        BASE + path,
        data=parts,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        body = error.read().decode()
        try:
            return error.code, json.loads(body)
        except json.JSONDecodeError:
            return error.code, body


def main():
    # 0. Safety path guard.
    status, _ = call("POST", "/api/apply")
    assert status == 403, f"expected 403 from safety guard, got {status}"
    print("[safety] POST /api/apply -> 403 blocked")

    # 1. Countries + statuses.
    status, countries = call("GET", "/api/countries")
    assert status == 200 and len(countries["countries"]) >= 10
    print(f"[countries] {len(countries['countries'])} countries")

    # 2. Resume upload & reset.
    status, result = upload_file(
        "/api/resume/upload", "file", "jane_doe_resume.txt", SAMPLE_RESUME
    )
    assert status == 200 and result["analysis"]["name"] == "Jane Doe"
    print(f"[resume] upload analyzed: {len(result['analysis']['detected_skills'])} skills")
    status, reset = call("POST", "/api/resume/reset")
    assert status == 200 and reset["name"] != "Jane Doe"
    print(f"[resume] reset -> {reset['name']}")

    # 3. Matching settings (read, update, verify persistence).
    status, settings = call("GET", "/api/profile/settings")
    assert status == 200 and settings["target_roles"]
    status, updated = call(
        "PUT",
        "/api/profile/settings",
        {
            "target_roles": settings["target_roles"],
            "must_have_skills": ["Java", "Spring Boot", "Microservices", "AWS", "Apache Kafka", "PostgreSQL"],
            "nice_to_have_skills": ["Docker", "Kubernetes", "Redis"],
        },
    )
    assert status == 200
    status, reread = call("GET", "/api/profile/settings")
    assert reread["nice_to_have_skills"] == ["Docker", "Kubernetes", "Redis"]
    print("[settings] matching settings saved & persisted")

    # 4. Search with country + freshness + exclude filters.
    status, jobs = call(
        "POST",
        "/api/search",
        {
            "keywords": "Java Spring Boot Microservices",
            "work_types": ["remote", "hybrid", "onsite"],
            "fan_out": True,
            "country": "us",
            "posted_within_days": 0,
            "exclude_keywords": "rails wordpress",
            "limit": 20,
            "sources": ["remotive", "arbeitnow", "remoteok", "jobicy"],
        },
    )
    assert status == 200 and jobs, f"search failed: {status}"
    for job in jobs:
        blob = f"{job['title']} {job['description']}".lower()
        assert "rails" not in blob and "wordpress" not in blob, "exclude filter leaked"
        assert job["work_type"] in ("remote", "hybrid", "onsite", "unknown")
    job = jobs[0]
    job_id = job["id"]
    print(
        f"[search] {len(jobs)} jobs; top: {job['title']} @ {job['company']} "
        f"({job['quick_score']}, {job['work_type']})"
    )

    # 4b. Work-type filter: onsite-only search returns only onsite jobs.
    status, onsite_jobs = call(
        "POST",
        "/api/search",
        {
            "keywords": "Java developer",
            "work_types": ["onsite"],
            "fan_out": False,
            "limit": 20,
            "sources": ["remotive", "arbeitnow", "remoteok", "jobicy"],
        },
    )
    assert status == 200
    assert all(item["work_type"] == "onsite" for item in onsite_jobs), "work-type filter leaked"
    print(f"[search] onsite-only filter returned {len(onsite_jobs)} onsite jobs")

    # 5. Feedback.
    status, _ = call(
        "POST",
        "/api/feedback",
        {"job_id": job_id, "company": job["company"], "title": job["title"], "direction": "up"},
    )
    assert status == 200
    status, feedback = call("GET", "/api/feedback")
    assert status == 200 and feedback["feedback"]
    print("[feedback] thumbs up recorded")

    # 6. Saved searches.
    status, saved = call(
        "POST",
        "/api/saved-searches",
        {
            "name": "Smoke test search",
            "keywords": "Java",
            "country": "us",
            "work_types": ["remote", "hybrid"],
            "sources": ["remotive"],
        },
    )
    assert status == 201 and saved["id"]
    status, searches = call("GET", "/api/saved-searches")
    assert any(item["id"] == saved["id"] for item in searches["saved_searches"])
    status, _ = call("DELETE", f"/api/saved-searches/{saved['id']}")
    assert status == 204
    print("[saved-searches] create / list / delete OK")

    # 7. Match analysis + cache.
    status, analysis = call("POST", f"/api/jobs/{job_id}/match")
    assert status == 200 and analysis["match_score"] >= 1
    assert analysis["score_breakdown"], "score breakdown missing"
    status, cached = call("POST", f"/api/jobs/{job_id}/match")
    assert cached == analysis
    print(f"[match] score={analysis['match_score']} breakdown={analysis['score_breakdown']}")

    # 8. Cover letter tones.
    tones = {}
    for tone in ("formal", "enthusiastic", "concise"):
        status, letter = call(
            "POST", f"/api/jobs/{job_id}/cover-letter", {"tone": tone}
        )
        assert status == 200 and letter["tone"] == tone and letter["content"]
        tones[tone] = letter["content"]
    assert len(set(tones.values())) == 3, "tones should produce different letters"
    print(f"[cover] 3 tones OK (concise: {len(tones['concise'])} chars)")

    # 9. Resume report + versions + DOCX/PDF export.
    status, report = call("POST", f"/api/jobs/{job_id}/resume")
    assert status == 200
    status, versions = call(
        "POST", f"/api/jobs/{job_id}/resume/versions", {"label": "v1-smoke"}
    )
    assert status == 201 and versions["saved"]
    status, listed = call("GET", f"/api/jobs/{job_id}/resume/versions")
    assert any(v["label"] == "v1-smoke" for v in listed["versions"])
    status, docx = fetch_bytes(f"/api/jobs/{job_id}/resume/export?format=docx")
    assert status == 200 and docx[:2] == b"PK"
    status, pdf = fetch_bytes(f"/api/jobs/{job_id}/resume/export?format=pdf")
    assert status == 200 and pdf[:4] == b"%PDF"
    print(f"[resume] report + version + DOCX ({len(docx)}B) + PDF ({len(pdf)}B)")

    # 10. Interview prep + application pack.
    status, prep = call("POST", f"/api/jobs/{job_id}/interview")
    assert status == 200 and prep["technical_questions"]
    status, pack = call("POST", f"/api/jobs/{job_id}/pack")
    assert status == 200 and pack["match"] and pack["resume"] and pack["cover_letter"] and pack["interview"]
    print("[pack] full application pack generated")

    # 11. Chat (heuristic fallback: interviewer + JD assistant).
    status, chat = call(
        "POST", f"/api/jobs/{job_id}/chat", {"message": "Hello, let's begin.", "mode": "interviewer"}
    )
    assert status == 200 and "Question" in chat["reply"]
    status, chat2 = call(
        "POST", f"/api/jobs/{job_id}/chat", {"message": "java spring boot", "mode": "jd_assistant"}
    )
    assert status == 200 and chat2["reply"]
    print("[chat] interviewer + JD assistant OK")

    # 12. Career gaps + new jobs.
    status, gaps = call("GET", "/api/career-gaps")
    assert status == 200 and "gaps" in gaps
    status, new_jobs = call("GET", "/api/new-jobs")
    assert status == 200
    status, seen = call("POST", "/api/new-jobs/seen")
    assert status == 200 and seen["last_seen_at"]
    print(f"[insights] gaps={len(gaps['gaps'])} new_jobs={len(new_jobs['jobs'])}")

    # 13. Tracker CRUD + duplicate guard + interview date + ICS + funnel.
    payload = {
        "company": job["company"],
        "position": job["title"],
        "location": job["location"],
        "apply_url": job["apply_url"] or job["url"],
        "match_score": job["quick_score"],
        "notes": "smoke test",
    }
    status, created = call("POST", "/api/tracker", payload)
    assert status == 201, (status, created)
    app_id = created["id"]
    status, duplicate = call("POST", "/api/tracker", payload)
    assert status == 409
    status, updated = call(
        "PATCH",
        f"/api/tracker/{app_id}",
        {"application_status": "Interview Scheduled", "interview_date": "2026-12-20"},
    )
    assert status == 200 and updated["interview_date"] == "2026-12-20"
    ics_request = urllib.request.Request(f"{BASE}/api/tracker/{app_id}/ics")
    with urllib.request.urlopen(ics_request) as response:
        ics = response.read().decode()
        assert response.status == 200 and "BEGIN:VCALENDAR" in ics
    status, funnel = call("GET", "/api/tracker/funnel")
    assert status == 200 and funnel["total"] >= 1
    status, followups = call("GET", "/api/tracker/followups?days=7")
    assert status == 200
    print(f"[tracker] CRUD + 409 + ICS + funnel (total={funnel['total']})")

    # 14. Backup / restore.
    status, backup = call("GET", "/api/backup")
    assert status == 200 and backup["applications"]
    status, restored = call("POST", "/api/backup/restore", backup)
    assert status == 200 and restored["skipped"] >= 1  # duplicates skipped
    print(f"[backup] export OK; restore skipped {restored['skipped']} duplicate(s)")

    # 15. Alerts test (no channels configured -> graceful).
    status, alerts = call("POST", "/api/alerts/test")
    assert status == 200 and "configured" in alerts
    print(f"[alerts] configured={alerts['configured']}")

    # 16. Cleanup tracker.
    status, _ = call("DELETE", f"/api/tracker/{app_id}")
    assert status == 204
    print("[tracker] cleaned")

    # 16b. Authentication, RBAC & the recruitment workflow.
    # Pre-cleanup: reset the users table so the test is idempotent.
    conn = sqlite3.connect("data/tracker.db")
    with conn:
        conn.execute("DELETE FROM users")
    conn.close()

    # Unauthenticated access to recruiter APIs is rejected.
    status, _ = call("GET", "/api/recruitment/candidates")
    assert status == 401, f"expected 401 unauthenticated, got {status}"
    print("[auth] unauthenticated recruiter access -> 401")

    # First registered account bootstraps as the administrator.
    status, admin = call(
        "POST",
        "/api/auth/register",
        {"name": "TechBank Admin", "email": "admin@techbank.test", "password": "adminpass123"},
    )
    assert status == 201 and admin["user"]["role"] == "admin", (status, admin)
    admin_token = admin["token"]
    print("[auth] first account bootstrapped as admin")

    # Candidate registers instantly with a linked candidate profile.
    status, cand = call(
        "POST",
        "/api/auth/register",
        {"name": "Test Candidate", "email": "candidate@techbank.test", "password": "candidate123"},
    )
    assert status == 201 and cand["user"]["role"] == "candidate" and cand["user"]["candidate_id"]
    cand_token = cand["token"]
    candidate_profile_id = cand["user"]["candidate_id"]
    print("[auth] candidate registered with linked profile")

    # Recruiter self-registration is pending administrator approval.
    status, pending = call(
        "POST",
        "/api/auth/register",
        {
            "name": "Pending Recruiter",
            "email": "recruiter@techbank.test",
            "password": "recruiter123",
            "role": "recruiter",
        },
    )
    assert status == 201 and pending.get("status") == "Pending", (status, pending)
    status, blocked_login = call(
        "POST",
        "/api/auth/login",
        {"email": "recruiter@techbank.test", "password": "recruiter123"},
    )
    assert status == 403, "pending recruiter must not be able to sign in"
    print("[auth] recruiter registration pending; login blocked -> 403")

    # Candidates cannot access recruiter APIs (RBAC).
    status, _ = call("GET", "/api/recruitment/candidates", token=cand_token)
    assert status == 403, f"candidate must not access recruiter APIs, got {status}"
    status, _ = call("GET", "/api/admin/users", token=cand_token)
    assert status == 403, "candidate must not access admin APIs"
    print("[auth] candidate blocked from recruiter + admin APIs -> 403")

    # Admin approves the recruiter; recruiter can now sign in.
    status, users = call("GET", "/api/admin/users", token=admin_token)
    assert status == 200
    pending_user = next(u for u in users["users"] if u["email"] == "recruiter@techbank.test")
    status, _ = call(
        "PATCH", f"/api/admin/users/{pending_user['id']}", {"status": "Active"}, token=admin_token
    )
    assert status == 200
    status, rec = call(
        "POST",
        "/api/auth/login",
        {"email": "recruiter@techbank.test", "password": "recruiter123"},
    )
    assert status == 200 and rec["user"]["role"] == "recruiter"
    rec_token = rec["token"]
    print("[auth] admin approved recruiter; recruiter signed in")

    # Recruiter manages clients and vacancies.
    status, client = call(
        "POST",
        "/api/recruitment/clients",
        {"name": "TechBank Test Client", "industry": "Fintech", "location": "Karachi"},
        token=rec_token,
    )
    assert status == 201, (status, client)
    client_id = client["id"]
    status, vacancy = call(
        "POST",
        "/api/recruitment/vacancies",
        {
            "client_id": client_id,
            "title": "Senior Java Engineer",
            "location": "Karachi",
            "work_type": "hybrid",
            "salary_min": 80000,
            "salary_max": 120000,
            "required_skills": ["Java", "Spring Boot", "AWS"],
            "nice_skills": ["Kafka"],
        },
        token=rec_token,
    )
    assert status == 201, (status, vacancy)
    vacancy_id = vacancy["id"]
    status, portal = call("GET", "/api/portal/vacancies")
    assert status == 200 and any(item["id"] == vacancy_id for item in portal)
    print("[recruitment] client + vacancy created; visible on public portal")

    # Candidate applies with their account and tracks the application.
    status, applied = call(
        "POST",
        "/api/portal/apply",
        {
            "vacancy_id": vacancy_id,
            "name": "Test Candidate",
            "email": "candidate@techbank.test",
            "message": "Very interested!",
        },
        token=cand_token,
    )
    assert status == 201 and applied["applied"] and applied["match_score"] >= 1, (status, applied)
    status, mine = call("GET", "/api/portal/my-applications", token=cand_token)
    assert status == 200 and any(a["vacancy_id"] == vacancy_id for a in mine["applications"])
    print(f"[portal] candidate applied (AI score {applied['match_score']}) and tracks status")

    # Unauthenticated apply is rejected.
    status, _ = call(
        "POST",
        "/api/portal/apply",
        {"vacancy_id": vacancy_id, "name": "X", "email": "x@x.test"},
    )
    assert status == 401, "unauthenticated apply must be rejected"
    print("[portal] unauthenticated apply -> 401")

    # Recruiter shortlists, schedules an interview; candidate sees it.
    status, pipeline = call("GET", "/api/recruitment/pipeline", token=rec_token)
    entry = next(
        e for e in pipeline if e["vacancy_id"] == vacancy_id and e["candidate_id"] == candidate_profile_id
    )
    status, moved = call(
        "PATCH",
        f"/api/recruitment/pipeline/{entry['id']}",
        {"stage": "Shortlisted", "interview_date": "2026-12-20"},
        token=rec_token,
    )
    assert status == 200 and moved["stage"] == "Shortlisted" and moved["interview_date"] == "2026-12-20"
    status, mine = call("GET", "/api/portal/my-applications", token=cand_token)
    updated = next(a for a in mine["applications"] if a["vacancy_id"] == vacancy_id)
    assert updated["stage"] == "Shortlisted" and updated["interview_date"] == "2026-12-20"
    print("[pipeline] shortlisted + interview scheduled; candidate sees it in portal")

    # Recruiter adds the candidate's skills, then runs the AI evaluation.
    status, _ = call(
        "PATCH",
        f"/api/recruitment/candidates/{candidate_profile_id}",
        {"skills": ["Java", "Spring Boot", "AWS"]},
        token=rec_token,
    )
    assert status == 200

    # AI evaluation (recommendation only - never auto-rejects).
    status, evaluation = call(
        "POST",
        f"/api/recruitment/candidates/{candidate_profile_id}/evaluate/{vacancy_id}",
        token=rec_token,
    )
    assert status == 200 and evaluation["match_score"] >= 1 and evaluation["recommendation"]
    assert "Java" in evaluation["matched_skills"]
    assert evaluation["verdict"] in ("SHORTLIST", "REVIEW", "CONSIDER", "NOT RECOMMENDED")
    assert 0 <= evaluation["resume_score"] <= 100
    assert evaluation["matching_jobs"] >= 0
    assert 0 <= evaluation["interview_readiness"] <= 100
    print(
        f"[ai] evaluation: {evaluation['match_score']}/10, verdict {evaluation['verdict']}, "
        f"resume {evaluation['resume_score']}%, matching jobs {evaluation['matching_jobs']}, "
        f"readiness {evaluation['interview_readiness']}%"
    )

    # Duplicate application is rejected.
    status, _ = call(
        "POST",
        "/api/portal/apply",
        {"vacancy_id": vacancy_id, "name": "Test Candidate", "email": "candidate@techbank.test"},
        token=cand_token,
    )
    assert status == 409
    print("[portal] duplicate application -> 409")

    # Overview stats.
    status, overview = call("GET", "/api/recruitment/overview", token=rec_token)
    assert status == 200 and overview["stats"]["candidates"] >= 1
    print("[recruitment] overview stats OK")

    # Cleanup: business data via API, then users directly (admin cannot delete itself).
    call("DELETE", f"/api/recruitment/pipeline/{entry['id']}", token=rec_token)
    call("DELETE", f"/api/recruitment/candidates/{candidate_profile_id}", token=rec_token)
    call("DELETE", f"/api/recruitment/vacancies/{vacancy_id}", token=rec_token)
    call("DELETE", f"/api/recruitment/clients/{client_id}", token=rec_token)
    call("DELETE", f"/api/admin/users/{cand['user']['id']}", token=admin_token)
    call("DELETE", f"/api/admin/users/{pending_user['id']}", token=admin_token)
    conn = sqlite3.connect("data/tracker.db")
    with conn:
        conn.execute("DELETE FROM users")
    conn.close()
    print("[cleanup] recruitment test data and users removed")

    # 17. Audit log.
    status, audit = call("GET", "/api/audit")
    assert status == 200 and audit["entries"]
    actions = sorted({entry["action"] for entry in audit["entries"]})
    print(f"[audit] {len(audit['entries'])} entries: {actions[:12]}")

    # 18. Static UI.
    for path in ("/", "/styles.css", "/app.js"):
        with urllib.request.urlopen(BASE + path) as response:
            content = response.read().decode()
            assert response.status == 200 and content, path
            print(f"[static] GET {path} -> 200 ({len(content)} chars)")

    print("\nALL SMOKE TESTS PASSED")


if __name__ == "__main__":
    main()
