/* ============================================================
   Job Portal AI Agents - frontend logic
   Five simple sections: Dashboard, Resume, Jobs, Insights, Tracker
   ============================================================ */

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

const state = {
  status: null,
  profile: null,
  jobs: [],
  tracker: [],
  currentJobId: null,
  applicationStatuses: [],
  interviewStatuses: [],
  lastResumeReport: null,
  trackerView: "table",
};

/* ---------------- helpers ---------------- */

async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = localStorage.getItem("jp-token");
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const response = await fetch(path, { ...options, headers });
  if (!response.ok) {
    let detail = friendlyError(response.status);
    try {
      const body = await response.json();
      if (body && body.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch (_) {
      /* ignore non-JSON error bodies */
    }
    throw new Error(detail);
  }
  if (response.status === 204) return null;
  return response.json();
}

function friendlyError(status) {
  if (status === 429) return "You're going too fast — please wait a moment and try again.";
  if (status === 404) return "We couldn't find that. Try searching for jobs first.";
  if (status === 409) return "This job is already in your tracker.";
  if (status === 413) return "That file is too large (max 10 MB).";
  if (status === 422) return "Some information was missing or invalid. Please check and try again.";
  if (status >= 500) return "Something went wrong on our side. Please try again.";
  return `Request failed (${status})`;
}

function toast(message, type = "info") {
  const el = $("#toast");
  el.textContent = message;
  el.className = `toast ${type}`;
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.add("hidden"), 4000);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&#38;")
    .replace(/</g, "&#60;")
    .replace(/>/g, "&#62;")
    .replace(/"/g, "&#34;")
    .replace(/'/g, "'");
}

function scoreClass(score) {
  if (score == null) return "muted";
  return score >= 8 ? "green" : score >= 6 ? "blue" : score >= 4 ? "amber" : "muted";
}

function scoreBadge(score) {
  if (score == null) return '<span class="badge muted">—</span>';
  return `<span class="badge ${scoreClass(score)}" title="Match score">${Number(score).toFixed(1)}/10</span>`;
}

function chips(items, limit = 60) {
  if (!items || !items.length) return "";
  return items
    .slice(0, limit)
    .map((item) => `<span class="chip">${escapeHtml(item)}</span>`)
    .join("");
}

function listItems(items) {
  return (items || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

function modeTag(mode) {
  const label = mode === "llm" ? "AI" : "Basic";
  return `<span class="mode-tag ${mode}">${label}</span>`;
}

function linesToArray(value) {
  return String(value || "")
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function selectedWorkTypes() {
  return $$('input[name="worktype"]:checked').map((input) => input.value);
}

function setWorkTypes(types) {
  const selected = types && types.length ? types : ["remote", "hybrid", "onsite"];
  $$('input[name="worktype"]').forEach((input) => {
    input.checked = selected.includes(input.value);
  });
}

function workTypeBadge(workType, remote) {
  const type = workType || (remote ? "remote" : "unknown");
  if (type === "remote") return '<span class="badge green-outline">Remote</span>';
  if (type === "hybrid") return '<span class="badge blue-outline">Hybrid</span>';
  if (type === "onsite") return '<span class="badge muted-outline">Onsite</span>';
  return "";
}

/* ---------------- theme ---------------- */

function initTheme() {
  const saved = localStorage.getItem("jp-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  $("#theme-toggle").textContent = saved === "dark" ? "☀" : "🌙";
}

$("#theme-toggle").addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
  const next = current === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("jp-theme", next);
  $("#theme-toggle").textContent = next === "dark" ? "☀" : "🌙";
});

/* ---------------- authentication ---------------- */

const auth = { user: null };

function roleBadgeClass(role) {
  if (role === "admin") return "amber";
  if (role === "recruiter") return "blue";
  return "green";
}

function renderUserChip() {
  const chip = $("#user-chip");
  const signin = $("#signin-btn");
  if (auth.user) {
    chip.classList.remove("hidden");
    signin.classList.add("hidden");
    chip.innerHTML = `
      <span class="user-name">${escapeHtml(auth.user.name)}</span>
      <span class="badge ${roleBadgeClass(auth.user.role)}">${escapeHtml(auth.user.role)}</span>
      <button class="btn small" id="logout-btn">Sign Out</button>`;
  } else {
    chip.classList.add("hidden");
    signin.classList.remove("hidden");
    chip.innerHTML = "";
  }
}

async function initAuth() {
  const token = localStorage.getItem("jp-token");
  if (!token) {
    renderUserChip();
    return;
  }
  try {
    auth.user = await api("/api/auth/me");
  } catch (_) {
    localStorage.removeItem("jp-token");
    auth.user = null;
  }
  renderUserChip();
}

function openAuthModal(tab = "login", message) {
  if (message) toast(message, "warn");
  switchAuthTab(tab);
  $("#auth-modal").classList.remove("hidden");
}

function switchAuthTab(tab) {
  $("#auth-tab-login").classList.toggle("active", tab === "login");
  $("#auth-tab-register").classList.toggle("active", tab === "register");
  $("#auth-login-form").classList.toggle("hidden", tab !== "login");
  $("#auth-register-form").classList.toggle("hidden", tab !== "register");
}

$("#signin-btn").addEventListener("click", () => openAuthModal("login"));
$("#auth-close").addEventListener("click", () => $("#auth-modal").classList.add("hidden"));
$("#auth-modal").addEventListener("click", (event) => {
  if (event.target.id === "auth-modal") $("#auth-modal").classList.add("hidden");
});
$("#auth-tab-login").addEventListener("click", () => switchAuthTab("login"));
$("#auth-tab-register").addEventListener("click", () => switchAuthTab("register"));

$("#login-btn").addEventListener("click", async () => {
  const payload = {
    email: $("#login-email").value.trim(),
    password: $("#login-password").value,
  };
  if (!payload.email || !payload.password) {
    toast("Please enter your email and password.", "warn");
    return;
  }
  try {
    const result = await api("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    localStorage.setItem("jp-token", result.token);
    auth.user = result.user;
    renderUserChip();
    $("#auth-modal").classList.add("hidden");
    $("#login-email").value = "";
    $("#login-password").value = "";
    toast(`Welcome back, ${result.user.name}!`);
    afterAuthChange();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#register-btn").addEventListener("click", async () => {
  const payload = {
    name: $("#reg-name").value.trim(),
    email: $("#reg-email").value.trim(),
    password: $("#reg-password").value,
    role: $("#reg-role").value,
  };
  if (!payload.name || !payload.email || payload.password.length < 8) {
    toast("Please fill in your name, email and a password of at least 8 characters.", "warn");
    return;
  }
  try {
    const result = await api("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    if (result.status === "Pending") {
      toast(result.message, "info");
      $("#auth-modal").classList.add("hidden");
      switchAuthTab("login");
      return;
    }
    localStorage.setItem("jp-token", result.token);
    auth.user = result.user;
    renderUserChip();
    $("#auth-modal").classList.add("hidden");
    ["reg-name", "reg-email", "reg-password"].forEach((id) => ($(`#${id}`).value = ""));
    toast(`Welcome, ${result.user.name}! Your account is ready.`);
    afterAuthChange();
  } catch (error) {
    toast(error.message, "error");
  }
});

function logout() {
  localStorage.removeItem("jp-token");
  auth.user = null;
  renderUserChip();
  setRole("candidate");
  loadMyApplications();
  toast("Signed out.");
}

$("#user-chip").addEventListener("click", (event) => {
  if (event.target.closest("#logout-btn")) logout();
});

function afterAuthChange() {
  loadMyApplications();
  if (state.role === "recruiter") {
    renderTabs("recruiter");
    switchTab("r-overview");
  }
}

/* ---------------- pricing ---------------- */

document.addEventListener("click", (event) => {
  const planBtn = event.target.closest("[data-plan]");
  if (!planBtn) return;
  const plan = planBtn.dataset.plan;
  openAuthModal("register");
  $("#reg-role").value = plan === "recruiter" ? "recruiter" : "candidate";
  toast(
    plan === "recruiter"
      ? "Create your staff account — an administrator will activate it."
      : "Create your free candidate account to unlock these features."
  );
});

/* ---------------- tabs & roles ---------------- */

const TABS = {
  candidate: [
    { id: "dashboard", label: "🏠 Dashboard" },
    { id: "resume", label: "📄 Resume" },
    { id: "jobs", label: "🔍 Jobs" },
    { id: "insights", label: "💡 Insights" },
    { id: "tracker", label: "📋 Tracker" },
    { id: "pricing", label: "💳 Pricing" },
  ],
  recruiter: [
    { id: "r-overview", label: "🏠 Overview" },
    { id: "r-candidates", label: "👥 Candidates" },
    { id: "r-clients", label: "🏢 Clients" },
    { id: "r-vacancies", label: "📋 Vacancies" },
    { id: "r-pipeline", label: "🔁 Pipeline" },
    { id: "pricing", label: "💳 Pricing" },
  ],
};

function renderTabs(role) {
  let tabs = TABS[role];
  if (role === "recruiter" && auth.user && auth.user.role === "admin") {
    tabs = [...TABS.recruiter, { id: "r-admin", label: "🛡️ Admin" }];
  }
  $("#tabs").innerHTML = tabs
    .map((tab) => `<button class="tab" data-tab="${tab.id}">${tab.label}</button>`)
    .join("");
}

function switchTab(name) {
  $$(".tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === name));
  $$(".tab-panel").forEach((panel) =>
    panel.classList.toggle("active", panel.id === `tab-${name}`)
  );
  window.scrollTo({ top: 0, behavior: "smooth" });
  if (name.startsWith("r-") && window.loadRecruiterData) {
    window.loadRecruiterData(name);
  }
}

function setRole(role) {
  state.role = role;
  localStorage.setItem("jp-role", role);
  $$("#role-switch button").forEach((btn) =>
    btn.classList.toggle("active", btn.dataset.role === role)
  );
  renderTabs(role);
  // Show only the sections belonging to the active role
  // (the pricing section is shared by both roles).
  $$(".tab-panel").forEach((panel) => {
    const isRecruiterSection = panel.id.startsWith("tab-r-");
    const isShared = panel.id === "tab-pricing";
    const visible =
      isShared || (role === "recruiter" ? isRecruiterSection : !isRecruiterSection);
    panel.classList.toggle("hidden", !visible);
  });
  const first = TABS[role][0].id;
  switchTab(first);
}

$("#tabs").addEventListener("click", (event) => {
  const tab = event.target.closest(".tab");
  if (tab) switchTab(tab.dataset.tab);
});

$("#role-switch").addEventListener("click", (event) => {
  const btn = event.target.closest("[data-role]");
  if (!btn) return;
  if (
    btn.dataset.role === "recruiter" &&
    !(auth.user && (auth.user.role === "recruiter" || auth.user.role === "admin"))
  ) {
    openAuthModal(
      "login",
      "Sign in with your TechBank Global staff account to open the Recruiter Dashboard."
    );
    return;
  }
  setRole(btn.dataset.role);
});

document.addEventListener("click", (event) => {
  const goto = event.target.closest("[data-goto]");
  if (goto) {
    event.preventDefault();
    switchTab(goto.dataset.goto);
  }
});

/* ---------------- initialization ---------------- */

async function init() {
  initTheme();
  try {
    const [status, profile, statuses, countries] = await Promise.all([
      api("/api/status"),
      api("/api/profile"),
      api("/api/statuses"),
      api("/api/countries"),
    ]);
    state.status = status;
    state.profile = profile;
    state.applicationStatuses = statuses.application;
    state.interviewStatuses = statuses.interview;
    renderModeBadge();
    renderSources();
    renderCountries(countries.countries);
    renderProfile();
    renderWelcome();
    await initAuth();
    await Promise.all([
      refreshTracker(),
      loadDashboardData(),
      loadSettings(),
      loadSavedSearches(),
      loadRecommendedJobs(),
      loadPortalVacancies(),
      loadMyApplications(),
    ]);
    setRole(localStorage.getItem("jp-role") || "candidate");
  } catch (error) {
    toast(`We couldn't load the app: ${error.message}`, "error");
  }
}

function renderModeBadge() {
  const badge = $("#mode-badge");
  if (state.status.llm_enabled) {
    badge.textContent = "AI mode";
    badge.className = "mode-badge llm";
    badge.title = "Smart AI analysis is on.";
  } else {
    badge.textContent = "Basic mode";
    badge.className = "mode-badge heuristic";
    badge.title =
      "Running without an AI key - built-in smart matching is used. " +
      "Add LLM_API_KEY in .env for full AI analysis.";
  }
}

function renderWelcome() {
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  const first = (state.profile.name || "").split(" ")[0] || "there";
  $("#welcome-title").textContent = `${greeting}, ${first}! 👋`;
}

function renderSources() {
  $("#sources").innerHTML = state.status.sources
    .map((source) => {
      const disabled = source.requires_credentials && !source.credentials_configured;
      const checked = !disabled && source.default;
      const title = disabled ? "Needs a free API key (see README)" : "";
      return `
        <label class="checkbox source ${disabled ? "disabled" : ""}" title="${escapeHtml(title)}">
          <input type="checkbox" name="source" value="${escapeHtml(source.name)}"
                 ${checked ? "checked" : ""} ${disabled ? "disabled" : ""} />
          ${escapeHtml(source.display_name)}
        </label>`;
    })
    .join("");
}

function renderCountries(countries) {
  $("#country").innerHTML = countries
    .map(
      (country) =>
        `<option value="${escapeHtml(country.code)}">${escapeHtml(country.name)}</option>`
    )
    .join("");
}

function renderProfile() {
  const p = state.profile;
  const initials = p.name
    .split(" ")
    .map((word) => word[0])
    .slice(0, 2)
    .join("");
  $("#profile-container").innerHTML = `
    <div class="profile-head">
      <div class="avatar">${escapeHtml(initials)}</div>
      <div>
        <div class="profile-name">${escapeHtml(p.name)}</div>
        <div class="profile-title">${escapeHtml(p.current_title)}</div>
        <div class="muted small">${escapeHtml(p.location)} · ${escapeHtml(p.years_experience)}+ years experience</div>
      </div>
    </div>
    <p class="profile-summary">${escapeHtml(p.experience_summary)}</p>
    <h3>Job Titles I Want</h3>
    <div class="chips">${chips(p.target_roles)}</div>
    <h3>My Skills</h3>
    <div class="chips">${chips(p.core_skills.slice(0, 26))}</div>
    <h3>Leadership Experience</h3>
    <div class="chips">${chips(p.leadership_skills)}</div>`;
}

/* ---------------- dashboard ---------------- */

async function loadDashboardData() {
  const [followups, gaps, newJobs, funnel, audit] = await Promise.all([
    api("/api/tracker/followups?days=7").catch(() => ({ followups: [] })),
    api("/api/career-gaps").catch(() => ({ analyzed_jobs: 0, gaps: [] })),
    api("/api/new-jobs").catch(() => ({ since: null, jobs: [] })),
    api("/api/tracker/funnel").catch(() => ({ weekly: [], by_status: {} })),
    api("/api/audit").catch(() => ({ entries: [] })),
  ]);

  // Resume status box.
  const p = state.profile;
  $("#resume-status-box").innerHTML = `
    <div class="status-line ${p.resume_loaded ? "ok" : ""}">
      ${p.resume_loaded ? "✅" : "⚠️"}
      ${p.resume_loaded
        ? `Resume ready — <strong>${escapeHtml(p.name)}</strong>, ${p.core_skills.length} skills detected.`
        : "No resume loaded yet. Upload one to personalize everything."}
    </div>
    <button class="btn small" data-goto="resume" style="margin-top:8px">
      ${p.resume_loaded ? "View / replace resume" : "Upload resume"}
    </button>`;

  // Preferences box.
  $("#preferences-box").innerHTML = `
    <h4>Job titles</h4>
    <div class="chips">${chips(p.target_roles) || '<span class="muted small">Not set</span>'}</div>
    <h4>Must-have skills</h4>
    <div class="chips">${chips(p.core_skills.slice(0, 8))}</div>`;

  // Attention box: follow-ups, new jobs, offers.
  const attention = [];
  if (newJobs.jobs.length) {
    attention.push(
      `<div class="status-line">🆕 <strong>${newJobs.jobs.length} new jobs</strong> since you last looked. ` +
      `<button class="btn small" data-goto="jobs">Review</button></div>`
    );
  }
  if (followups.followups.length) {
    attention.push(
      `<div class="status-line">⏰ <strong>${followups.followups.length} follow-up(s) due</strong> — ` +
      `you applied but haven't heard back in 7+ days.</div>`
    );
  }
  const offers = (state.tracker || []).filter(
    (row) => row.application_status === "Offer"
  ).length;
  if (offers) {
    attention.push(
      `<div class="status-line">🎉 <strong>${offers} offer(s)</strong> to review — ` +
      `<button class="btn small" data-goto="tracker">Compare</button></div>`
    );
  }
  if (gaps.gaps.length) {
    const top = gaps.gaps[0];
    attention.push(
      `<div class="status-line">📚 Most requested skill you're missing: <strong>${escapeHtml(top.skill)}</strong> ` +
      `(${top.percent}% of your top matches).</div>`
    );
  }
  $("#attention-box").innerHTML = attention.length
    ? attention.join("")
    : '<div class="empty small-pad">All caught up! 🎉 New items appear here automatically.</div>';

  // Weekly activity.
  const funnelEl = $("#funnel-container");
  if (!funnel.weekly.length) {
    funnelEl.innerHTML = '<div class="muted small">No activity yet — save your first job to get started.</div>';
  } else {
    const max = Math.max(...funnel.weekly.map((week) => week.count), 1);
    funnelEl.innerHTML = funnel.weekly
      .map(
        (week) =>
          `<div class="funnel-row"><span class="muted small">${escapeHtml(week.week)}</span>` +
          `<div class="funnel-bar"><div class="funnel-fill" style="width:${(week.count / max) * 100}%"></div></div>` +
          `<span class="small">${week.count}</span></div>`
      )
      .join("");
  }
}

async function loadRecommendedJobs() {
  try {
    const jobs = await api("/api/jobs");
    const top = (jobs || [])
      .filter((job) => job.quick_score != null)
      .sort((a, b) => b.quick_score - a.quick_score)
      .slice(0, 5);
    if (!top.length) {
      $("#recommended-box").innerHTML =
        '<div class="empty small-pad">No recommendations yet. Click <strong>Find Matching Jobs</strong> above!</div>';
      return;
    }
    $("#recommended-box").innerHTML = top
      .map(
        (job) => `
      <div class="recommended-row">
        <div>
          <div class="recommended-title">${escapeHtml(job.title)}</div>
          <div class="muted small">${escapeHtml(job.company)} · ${escapeHtml(job.location)}</div>
        </div>
        <div class="recommended-side">
          ${scoreBadge(job.quick_score)}
          ${workTypeBadge(job.work_type, job.remote)}
        </div>
      </div>`
      )
      .join("");
  } catch (error) {
    $("#recommended-box").innerHTML = `<div class="empty small-pad">${escapeHtml(error.message)}</div>`;
  }
}

/* One-click: Find Matching Jobs from the dashboard. */
$("#find-jobs-btn").addEventListener("click", async () => {
  const button = $("#find-jobs-btn");
  button.disabled = true;
  button.textContent = "🔍 Searching…";
  try {
    const skills = (state.profile.core_skills || []).slice(0, 3).join(" ");
    const payload = {
      keywords: skills || "Java Spring Boot",
      country: $("#country").value || "any",
      work_types: ["remote", "hybrid", "onsite"],
      fan_out: true,
      limit: 40,
      sources: $$('input[name="source"]:checked').map((input) => input.value),
    };
    state.jobs = await api("/api/search", { method: "POST", body: JSON.stringify(payload) });
    renderResults();
    renderJobSelect();
    await loadRecommendedJobs();
    switchTab("jobs");
    toast(`Found ${state.jobs.length} jobs for you — best matches first!`);
  } catch (error) {
    toast(error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "🔍 Find Matching Jobs";
  }
});

/* ---------------- matching settings ---------------- */

async function loadSettings() {
  try {
    const settings = await api("/api/profile/settings");
    $("#settings-roles").value = (settings.target_roles || []).join("\n");
    $("#settings-must").value = (settings.must_have_skills || []).join("\n");
    $("#settings-nice").value = (settings.nice_to_have_skills || []).join("\n");
  } catch (error) {
    toast(error.message, "error");
  }
}

$("#settings-save").addEventListener("click", async () => {
  const payload = {
    target_roles: linesToArray($("#settings-roles").value),
    must_have_skills: linesToArray($("#settings-must").value),
    nice_to_have_skills: linesToArray($("#settings-nice").value),
  };
  if (!payload.target_roles.length || !payload.must_have_skills.length) {
    toast("Please add at least one job title and one skill.", "warn");
    return;
  }
  try {
    await api("/api/profile/settings", { method: "PUT", body: JSON.stringify(payload) });
    state.profile.target_roles = payload.target_roles;
    state.profile.core_skills = payload.must_have_skills.concat(
      state.profile.core_skills.filter((skill) => !payload.must_have_skills.includes(skill))
    );
    renderProfile();
    toast("Preferences saved — your match scores updated instantly.");
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- resume upload ---------------- */

$("#upload-resume-btn").addEventListener("click", uploadResume);
$("#reset-resume-btn").addEventListener("click", resetResume);

async function uploadResume() {
  const input = $("#resume-file");
  if (!input.files || !input.files[0]) {
    toast("Please choose a resume file first (PDF, Word or text).", "warn");
    return;
  }
  const button = $("#upload-resume-btn");
  button.disabled = true;
  button.textContent = "Reading your resume…";
  try {
    const formData = new FormData();
    formData.append("file", input.files[0]);
    const response = await fetch("/api/resume/upload", { method: "POST", body: formData });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(body.detail || friendlyError(response.status));
    }
    state.profile = body.profile;
    renderProfile();
    renderResumeAnalysis(body.analysis);
    await loadDashboardData();
    toast(`Resume analyzed! We found ${body.analysis.detected_skills.length} skills.`);
  } catch (error) {
    toast(error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Upload & Analyze";
  }
}

function renderResumeAnalysis(info) {
  $("#resume-analysis").innerHTML = `
    <h4>What we found in your resume</h4>
    <div class="analysis-meta">
      <div><strong>Name:</strong> ${escapeHtml(info.name || "not detected")}</div>
      <div><strong>Job title:</strong> ${escapeHtml(info.title || "not detected")}</div>
      <div><strong>Experience:</strong> ${info.years ? `${info.years}+ years` : "not detected"}</div>
      <div><strong>Contact:</strong> ${escapeHtml(info.email || "not detected")}</div>
    </div>
    <h4>Skills we found (${info.detected_skills.length})</h4>
    <div class="chips">${chips(info.detected_skills) || '<span class="muted small">None detected</span>'}</div>
    ${info.leadership_skills.length ? `<h4>Leadership experience</h4><div class="chips">${chips(info.leadership_skills)}</div>` : ""}
    ${info.achievements.length ? `<h4>Standout achievements</h4><ul class="styled-list">${listItems(info.achievements)}</ul>` : ""}`;
}

async function resetResume() {
  try {
    state.profile = await api("/api/resume/reset", { method: "POST" });
    renderProfile();
    $("#resume-analysis").innerHTML = "";
    $("#resume-file").value = "";
    await loadDashboardData();
    toast("Switched back to the default resume.");
  } catch (error) {
    toast(error.message, "error");
  }
}

/* ---------------- job search ---------------- */

$("#search-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const sources = $$('input[name="source"]:checked').map((input) => input.value);
  const workTypes = selectedWorkTypes();
  if (!workTypes.length) {
    toast("Please choose at least one work type (remote, hybrid or onsite).", "warn");
    return;
  }
  const payload = {
    keywords: $("#keywords").value.trim(),
    location: $("#location").value.trim(),
    country: $("#country").value,
    work_types: workTypes,
    fan_out: $("#fan-out").checked,
    limit: Number($("#limit").value),
    posted_within_days: Number($("#posted-within").value),
    exclude_keywords: $("#exclude").value.trim(),
    sources,
  };
  const button = $("#search-btn");
  button.disabled = true;
  button.textContent = "🔍 Searching…";
  $("#results-container").innerHTML = '<div class="loading">Searching job boards for you…</div>';
  try {
    state.jobs = await api("/api/search", { method: "POST", body: JSON.stringify(payload) });
    renderResults();
    renderJobSelect();
    await loadRecommendedJobs();
    toast(`Found ${state.jobs.length} jobs — best matches first!`);
  } catch (error) {
    $("#results-container").innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`;
    toast(error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "🔍 Search Jobs";
  }
});

$("#top-filter").addEventListener("change", renderResults);
$("#client-filter").addEventListener("input", renderResults);

function visibleJobs() {
  const topN = Number($("#top-filter").value);
  let jobs = topN > 0 ? state.jobs.slice(0, topN) : state.jobs.slice();
  const filter = $("#client-filter").value.trim().toLowerCase();
  if (filter) {
    jobs = jobs.filter((job) =>
      `${job.title} ${job.company} ${job.location} ${job.source}`.toLowerCase().includes(filter)
    );
  }
  return jobs;
}

function renderResults() {
  const container = $("#results-container");
  const jobs = visibleJobs();
  $("#search-summary").textContent =
    state.jobs.length ? `${jobs.length} of ${state.jobs.length} jobs shown` : "";
  if (!state.jobs.length) {
    container.innerHTML =
      '<div class="empty">No jobs yet. Click <strong>Search Jobs</strong> above to begin.</div>';
    return;
  }
  if (!jobs.length) {
    container.innerHTML = '<div class="empty">No jobs match your filter. Try clearing it.</div>';
    return;
  }
  container.innerHTML = `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>#</th><th>Job</th><th>Company</th><th>Where</th>
            <th>Salary</th><th>Match</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          ${jobs
            .map(
              (job, index) => `
            <tr>
              <td>${index + 1}</td>
              <td>
                <a class="job-title" href="${escapeHtml(job.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(job.title)}</a>
                ${workTypeBadge(job.work_type, job.remote)}
                ${job.posted_date ? `<div class="muted small">Posted ${escapeHtml(job.posted_date)}</div>` : ""}
              </td>
              <td>
                ${escapeHtml(job.company)}
                <div class="insight-links">
                  <a href="https://www.linkedin.com/search/results/companies/?keywords=${encodeURIComponent(job.company)}" target="_blank" rel="noopener noreferrer" title="Find company on LinkedIn">in</a>
                  <a href="https://www.glassdoor.com/Search/results.htm?keyword=${encodeURIComponent(job.company)}" target="_blank" rel="noopener noreferrer" title="Company reviews on Glassdoor">gd</a>
                </div>
              </td>
              <td class="small">${escapeHtml(job.location)}</td>
              <td class="small">${escapeHtml(job.salary)}</td>
              <td>${scoreBadge(job.quick_score)}</td>
              <td class="actions">
                <button class="btn small" data-analyze="${escapeHtml(job.id)}">Insights</button>
                <button class="btn small success" data-track="${escapeHtml(job.id)}">Save</button>
                <button class="btn small feedback-btn" data-feedback="up" data-job="${escapeHtml(job.id)}" title="More jobs like this">👍</button>
                <button class="btn small feedback-btn" data-feedback="down" data-job="${escapeHtml(job.id)}" title="Fewer jobs like this">👎</button>
              </td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>
    <p class="muted small" style="margin-top:10px">
      👍 / 👎 teach us your taste. <strong>Insights</strong> gives you match, resume, letter and interview prep.
      You always apply yourself.
    </p>`;
}

$("#results-container").addEventListener("click", async (event) => {
  const analyzeBtn = event.target.closest("[data-analyze]");
  const trackBtn = event.target.closest("[data-track]");
  const feedbackBtn = event.target.closest("[data-feedback]");
  if (analyzeBtn) {
    selectJob(analyzeBtn.dataset.analyze);
    switchTab("insights");
    runAnalysis("match");
  } else if (trackBtn) {
    await trackJob(trackBtn.dataset.track);
  } else if (feedbackBtn) {
    const job = state.jobs.find((item) => item.id === feedbackBtn.dataset.job);
    if (!job) return;
    try {
      await api("/api/feedback", {
        method: "POST",
        body: JSON.stringify({
          job_id: job.id,
          company: job.company,
          title: job.title,
          direction: feedbackBtn.dataset.feedback,
        }),
      });
      toast(
        feedbackBtn.dataset.feedback === "up"
          ? "Thanks! Similar companies will rank higher."
          : "Noted — similar companies will rank lower."
      );
    } catch (error) {
      toast(error.message, "error");
    }
  }
});

/* ---------------- saved searches ---------------- */

async function loadSavedSearches() {
  try {
    const data = await api("/api/saved-searches");
    renderSavedSearches(data.saved_searches || []);
  } catch (error) {
    toast(error.message, "error");
  }
}

function renderSavedSearches(searches) {
  const el = $("#saved-list");
  if (!searches.length) {
    el.innerHTML = '<span class="muted small">No saved searches yet.</span>';
    return;
  }
  el.innerHTML = searches
    .map(
      (search) =>
        `<span class="saved-chip">${escapeHtml(search.name)}
          <button class="btn small" data-run-search="${search.id}" title="Run this search">▶</button>
          <button class="btn small danger" data-delete-search="${search.id}" title="Delete">✕</button>
        </span>`
    )
    .join("");
}

$("#save-search-btn").addEventListener("click", async () => {
  const name = $("#saved-name").value.trim();
  if (!name) {
    toast("Give your search a name first.", "warn");
    return;
  }
  const payload = {
    name,
    keywords: $("#keywords").value.trim(),
    location: $("#location").value.trim(),
    country: $("#country").value,
    work_types: selectedWorkTypes(),
    fan_out: $("#fan-out").checked,
    sources: $$('input[name="source"]:checked').map((input) => input.value),
  };
  try {
    await api("/api/saved-searches", { method: "POST", body: JSON.stringify(payload) });
    $("#saved-name").value = "";
    toast("Search saved — run it anytime with one click.");
    await loadSavedSearches();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#saved-list").addEventListener("click", async (event) => {
  const runBtn = event.target.closest("[data-run-search]");
  const deleteBtn = event.target.closest("[data-delete-search]");
  if (runBtn) {
    const data = await api("/api/saved-searches");
    const search = (data.saved_searches || []).find(
      (item) => item.id === Number(runBtn.dataset.runSearch)
    );
    if (!search) return;
    $("#keywords").value = search.keywords || "";
    $("#location").value = search.location || "";
    $("#country").value = search.country || "any";
    setWorkTypes(
      search.work_types && search.work_types.length
        ? search.work_types
        : ["remote", "hybrid", "onsite"]
    );
    $("#fan-out").checked = search.fan_out;
    if (search.sources && search.sources.length) {
      $$('input[name="source"]').forEach((input) => {
        input.checked = search.sources.includes(input.value) && !input.disabled;
      });
    }
    $("#search-form").requestSubmit();
  } else if (deleteBtn) {
    try {
      await api(`/api/saved-searches/${deleteBtn.dataset.deleteSearch}`, { method: "DELETE" });
      toast("Saved search removed.");
      await loadSavedSearches();
    } catch (error) {
      toast(error.message, "error");
    }
  }
});

/* ---------------- insights ---------------- */

function renderJobSelect() {
  const select = $("#job-select");
  select.innerHTML = state.jobs.length
    ? state.jobs
        .map(
          (job) =>
            `<option value="${escapeHtml(job.id)}">${escapeHtml(job.title)} — ${escapeHtml(
              job.company
            )} (${job.quick_score ?? "?"}/10)</option>`
        )
        .join("")
    : '<option value="">Search for jobs first</option>';
  if (state.jobs.length) {
    state.currentJobId = state.jobs[0].id;
    renderJobHeader();
  }
}

function selectJob(jobId) {
  state.currentJobId = jobId;
  $("#job-select").value = jobId;
  renderJobHeader();
  $("#analysis-results").innerHTML = "";
  $("#chat-log").innerHTML =
    '<div class="chat-empty">Practice answering interview questions, or ask anything about the job description.</div>';
}

$("#job-select").addEventListener("change", (event) => {
  selectJob(event.target.value);
});

function renderJobHeader() {
  const job = state.jobs.find((j) => j.id === state.currentJobId);
  const header = $("#job-header");
  if (!job) {
    header.classList.add("hidden");
    return;
  }
  header.classList.remove("hidden");
  const workLabel =
    job.work_type === "remote" || job.remote
      ? "Remote-friendly"
      : job.work_type === "hybrid"
        ? "Hybrid"
        : job.work_type === "onsite"
          ? "Onsite"
          : "Work type unspecified";
  header.innerHTML = `
    <div class="job-header-title">${escapeHtml(job.title)}</div>
    <div class="muted">${escapeHtml(job.company)} · ${escapeHtml(job.location)} · ${workLabel}</div>
    <div class="muted small">Salary: ${escapeHtml(job.salary)}</div>
    <a class="btn small" href="${escapeHtml(job.apply_url || job.url)}" target="_blank" rel="noopener noreferrer">
      View job posting (opens in new tab)
    </a>
    <details class="jd-viewer">
      <summary>Read the job description</summary>
      <div class="jd-content">${escapeHtml(job.description || "No description provided.")}</div>
    </details>`;
}

$("#analysis-actions").addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (button) runAnalysis(button.dataset.action);
});

async function runAnalysis(action) {
  if (!state.currentJobId) {
    toast("Search for jobs first, then pick one here.", "warn");
    return;
  }
  const jobId = state.currentJobId;
  const panelId = `panel-${action}`;
  let panel = document.getElementById(panelId);
  if (!panel) {
    panel = document.createElement("div");
    panel.id = panelId;
    panel.className = "card analysis-card";
    $("#analysis-results").appendChild(panel);
  }
  panel.innerHTML = '<div class="loading">Working on it…</div>';
  panel.scrollIntoView({ behavior: "smooth", block: "nearest" });

  const endpoint = {
    match: "match",
    resume: "resume",
    cover: "cover-letter",
    interview: "interview",
    pack: "pack",
  }[action];

  try {
    if (action === "track") {
      await trackJob(jobId);
      panel.innerHTML =
        '<div class="empty">Saved to your applications! Open the Tracker to manage it.</div>';
      return;
    }
    if (action === "cover") {
      const tone = $("#cover-tone").value;
      const result = await api(`/api/jobs/${encodeURIComponent(jobId)}/${endpoint}`, {
        method: "POST",
        body: JSON.stringify({ tone }),
      });
      panel.innerHTML = renderCover(result);
      return;
    }
    if (action === "pack") {
      const pack = await api(`/api/jobs/${encodeURIComponent(jobId)}/${endpoint}`, {
        method: "POST",
      });
      panel.innerHTML =
        renderMatch(pack.match) +
        renderCover(pack.cover_letter) +
        renderResume(pack.resume) +
        renderInterview(pack.interview);
      state.lastResumeReport = pack.resume;
      toast("Everything is ready — scroll through your full application kit below.");
      return;
    }
    const result = await api(`/api/jobs/${encodeURIComponent(jobId)}/${endpoint}`, {
      method: "POST",
    });
    if (action === "match") panel.innerHTML = renderMatch(result);
    if (action === "resume") {
      state.lastResumeReport = result;
      panel.innerHTML = renderResume(result);
    }
    if (action === "interview") panel.innerHTML = renderInterview(result);
  } catch (error) {
    panel.innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`;
    toast(error.message, "error");
  }
}

function renderBreakdown(breakdown) {
  if (!breakdown || !Object.keys(breakdown).length) return "";
  const labels = {
    base: "Starting point",
    core_coverage: "Key skills",
    title_alignment: "Job title fit",
    seniority: "Seniority",
    remote: "Work arrangement",
    nice_bonus: "Extra skills",
  };
  const rows = Object.entries(breakdown)
    .map(
      ([key, value]) =>
        `<div class="breakdown-row"><span class="muted small">${labels[key] || key}</span>` +
        `<div class="funnel-bar"><div class="funnel-fill" style="width:${Math.min(
          (Number(value) / 4) * 100,
          100
        )}%"></div></div><span class="small">${Number(value).toFixed(1)}</span></div>`
    )
    .join("");
  return `<h4>How this score was calculated</h4><div class="breakdown">${rows}</div>`;
}

function renderMatch(analysis) {
  const similarity = analysis.semantic_similarity;
  return `
    <h3>Your Match ${modeTag(analysis.analysis_mode)}</h3>
    <div class="match-score-row">
      <div class="score-dial ${scoreClass(analysis.match_score)}">${analysis.match_score.toFixed(1)}</div>
      <div>
        <div class="recommendation">${escapeHtml(analysis.recommendation)}</div>
        <div class="muted small">
          Salary: ${escapeHtml(analysis.salary_information)} ·
          Remote-friendly: ${analysis.remote_suitable ? "Yes" : "No"}
          ${similarity != null ? ` · Overall similarity: ${Math.round(similarity * 100)}%` : ""}
        </div>
      </div>
    </div>
    ${renderBreakdown(analysis.score_breakdown)}
    <div class="grid-2">
      <div>
        <h4>Skills you have that they want</h4>
        <div class="chips">${chips(analysis.matching_skills) || '<span class="muted small">None detected</span>'}</div>
      </div>
      <div>
        <h4>Skills they want that you're missing</h4>
        <div class="chips">${chips(analysis.missing_skills) || '<span class="muted small">None — great coverage!</span>'}</div>
      </div>
    </div>
    <h4>Why we recommend this</h4>
    <ul class="styled-list">${listItems(analysis.reasons_for_recommendation)}</ul>`;
}

function renderResume(report) {
  const r = report.optimized_resume;
  return `
    <h3>Resume Improvements ${modeTag(report.analysis_mode)}</h3>
    <div class="ats-row">
      <div class="ats-score">${escapeHtml(report.ats_match_percentage)}%</div>
      <div class="muted small">How well the improved resume matches this job's keywords</div>
    </div>
    <div class="grid-2">
      <div>
        <h4>Skills this job requires</h4><div class="chips">${chips(report.required_skills)}</div>
        <h4>Nice-to-have skills</h4><div class="chips">${chips(report.preferred_skills)}</div>
        <h4>Keywords to include</h4><div class="chips">${chips(report.ats_keywords)}</div>
      </div>
      <div>
        <h4>Your summary — current</h4><p class="quote">${escapeHtml(report.before_summary)}</p>
        <h4>Your summary — improved for this job</h4><p class="quote highlight">${escapeHtml(report.after_summary)}</p>
        <h4>New keywords added</h4><div class="chips">${chips(report.added_keywords) || '<span class="muted small">None needed</span>'}</div>
      </div>
    </div>
    <h4>Our suggestions</h4>
    <ul class="styled-list">${listItems(report.suggested_improvements)}</ul>
    <h4>Your improved resume</h4>
    <div class="resume-block" id="resume-copy">
      <h5>Professional Summary</h5><p>${escapeHtml(r.professional_summary)}</p>
      <h5>Core Strengths</h5><div class="chips">${chips(r.core_competencies)}</div>
      <h5>Technical Skills</h5><div class="chips">${chips(r.technical_skills)}</div>
      <h5>Key Achievements</h5><ul class="styled-list">${listItems(r.key_achievements)}</ul>
      <h5>Project Highlights</h5><ul class="styled-list">${listItems(r.project_highlights)}</ul>
    </div>
    <div class="resume-actions">
      <button class="btn small copy-btn" data-copy="resume-copy">Copy resume text</button>
      <button class="btn small" data-download-resume="docx">Download Word file</button>
      <button class="btn small" data-download-resume="pdf">Download PDF</button>
      <button class="btn small" data-save-version>Save as version</button>
    </div>
    <div class="versions" data-versions></div>`;
}

async function loadVersions(container) {
  if (!state.currentJobId) return;
  try {
    const data = await api(`/api/jobs/${encodeURIComponent(state.currentJobId)}/resume/versions`);
    const versions = data.versions || [];
    container.innerHTML = versions.length
      ? `<h4>Saved versions</h4><ul class="styled-list">${versions
          .map(
            (version) =>
              `<li><strong>${escapeHtml(version.label)}</strong> — ${escapeHtml(
                (version.created_at || "").slice(0, 16)
              )}</li>`
          )
          .join("")}</ul>`
      : "";
  } catch (_) {
    container.innerHTML = "";
  }
}

function renderCover(letter) {
  return `
    <h3>Your Cover Letter ${modeTag(analysis_mode_of(letter))} <span class="mode-tag heuristic">${escapeHtml(letter.tone || "formal")}</span></h3>
    <div class="letter-block" id="cover-copy">${escapeHtml(letter.content)}</div>
    <button class="btn small copy-btn" data-copy="cover-copy">Copy letter</button>`;
}

function analysis_mode_of(letter) {
  return letter.analysis_mode || "heuristic";
}

function renderInterview(prep) {
  const section = (title, questions) => `
    <h4>${escapeHtml(title)}</h4>
    <div class="qa-list">
      ${(questions || [])
        .map(
          (q) => `
        <details class="qa">
          <summary>${escapeHtml(q.question)}</summary>
          <p>${escapeHtml(q.suggested_answer)}</p>
        </details>`
        )
        .join("")}
    </div>`;
  return `
    <h3>Interview Practice ${modeTag(prep.analysis_mode)}</h3>
    <p class="muted small">Tap a question to see a suggested answer based on your real experience.</p>
    ${section("Technical Questions", prep.technical_questions)}
    ${section("System Design Questions", prep.system_design_questions)}
    ${section("About You (Behavioral)", prep.behavioral_questions)}
    ${section("Architecture & Leadership", prep.architecture_leadership_questions)}`;
}

document.addEventListener("click", async (event) => {
  const copyBtn = event.target.closest("[data-copy]");
  if (copyBtn) {
    const node = document.getElementById(copyBtn.dataset.copy);
    if (!node) return;
    try {
      await navigator.clipboard.writeText(node.innerText);
      toast("Copied to your clipboard!");
    } catch (_) {
      toast("Couldn't access the clipboard — please select the text manually.", "error");
    }
    return;
  }

  const downloadBtn = event.target.closest("[data-download-resume]");
  if (downloadBtn) {
    if (!state.currentJobId) return;
    const format = downloadBtn.dataset.downloadResume;
    try {
      const response = await fetch(
        `/api/jobs/${encodeURIComponent(state.currentJobId)}/resume/export?format=${format}`,
        { method: "POST" }
      );
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || friendlyError(response.status));
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `my_resume.${format}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      toast(`Your resume downloaded (${format.toUpperCase()}).`);
    } catch (error) {
      toast(error.message, "error");
    }
    return;
  }

  const versionBtn = event.target.closest("[data-save-version]");
  if (versionBtn) {
    if (!state.currentJobId) return;
    const label = prompt("Name this version (e.g. v2):", "v1");
    if (label === null) return;
    try {
      await api(`/api/jobs/${encodeURIComponent(state.currentJobId)}/resume/versions`, {
        method: "POST",
        body: JSON.stringify({ label: label || "v1" }),
      });
      toast("Resume version saved.");
      const container = versionBtn.closest(".analysis-card").querySelector("[data-versions]");
      if (container) await loadVersions(container);
    } catch (error) {
      toast(error.message, "error");
    }
  }
});

/* ---------------- chat ---------------- */

async function sendChat() {
  const input = $("#chat-input");
  const message = input.value.trim();
  if (!message) return;
  if (!state.currentJobId) {
    toast("Pick a job first, then practice or ask questions.", "warn");
    return;
  }
  const mode = $("#chat-mode").value;
  const log = $("#chat-log");
  if (log.querySelector(".chat-empty")) log.innerHTML = "";
  log.insertAdjacentHTML(
    "beforeend",
    `<div class="chat-msg user"><strong>You:</strong> ${escapeHtml(message)}</div>`
  );
  input.value = "";
  log.insertAdjacentHTML("beforeend", '<div class="chat-msg bot loading-msg">Thinking…</div>');
  log.scrollTop = log.scrollHeight;
  try {
    const result = await api(`/api/jobs/${encodeURIComponent(state.currentJobId)}/chat`, {
      method: "POST",
      body: JSON.stringify({ message, mode }),
    });
    log.querySelector(".loading-msg").remove();
    log.insertAdjacentHTML(
      "beforeend",
      `<div class="chat-msg bot"><strong>${
        mode === "interviewer" ? "Interviewer" : "Assistant"
      }:</strong> ${escapeHtml(result.reply)}</div>`
    );
  } catch (error) {
    const loading = log.querySelector(".loading-msg");
    if (loading) loading.remove();
    log.insertAdjacentHTML(
      "beforeend",
      `<div class="chat-msg bot"><strong>Sorry:</strong> ${escapeHtml(error.message)}</div>`
    );
  }
  log.scrollTop = log.scrollHeight;
}

$("#chat-send").addEventListener("click", sendChat);
$("#chat-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") sendChat();
});

/* ---------------- tracker ---------------- */

async function trackJob(jobId) {
  const job = state.jobs.find((j) => j.id === jobId);
  if (!job) {
    toast("Couldn't find that job in your results.", "error");
    return;
  }
  const atsScore =
    state.lastResumeReport && state.currentJobId === jobId
      ? state.lastResumeReport.ats_match_percentage
      : null;
  try {
    await api("/api/tracker", {
      method: "POST",
      body: JSON.stringify({
        company: job.company,
        position: job.title,
        location: job.location,
        apply_url: job.apply_url || job.url,
        match_score: job.quick_score,
        ats_score: atsScore,
        resume_version: "v1",
        notes: `Found via ${job.source}`,
      }),
    });
    toast(`"${job.title}" at ${job.company} saved to your applications.`);
    await refreshTracker();
  } catch (error) {
    if (String(error.message).toLowerCase().includes("already")) {
      toast("Already in your tracker — no duplicate saved.", "warn");
    } else {
      toast(error.message, "error");
    }
  }
}

async function refreshTracker() {
  const [rows, stats] = await Promise.all([
    api("/api/tracker"),
    api("/api/tracker/stats"),
  ]);
  state.tracker = rows;
  renderStats(stats);
  renderTracker();
  renderKanban();
  if ($("#tab-dashboard")) await loadDashboardData();
}

function renderStats(stats) {
  $("#stats-container").innerHTML = `
    <div class="stat"><div class="stat-value">${stats.total}</div><div class="stat-label">Saved</div></div>
    <div class="stat"><div class="stat-value">${stats.applied}</div><div class="stat-label">Applied</div></div>
    <div class="stat"><div class="stat-value">${stats.interviewing}</div><div class="stat-label">Interviews</div></div>
    <div class="stat"><div class="stat-value">${stats.offers}</div><div class="stat-label">Offers</div></div>`;
}

function renderTracker() {
  const container = $("#tracker-container");
  const rows = state.tracker;
  if (state.trackerView === "kanban") {
    container.classList.add("hidden");
    $("#kanban-container").classList.remove("hidden");
    return;
  }
  container.classList.remove("hidden");
  $("#kanban-container").classList.add("hidden");
  if (!rows.length) {
    container.innerHTML =
      '<div class="empty">No applications yet. Find jobs, then click <strong>Save</strong> to track them here.</div>';
    return;
  }
  const options = (list, selected) =>
    list
      .map(
        (item) =>
          `<option value="${escapeHtml(item)}" ${item === selected ? "selected" : ""}>${escapeHtml(item)}</option>`
      )
      .join("");
  container.innerHTML = `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>Company</th><th>Job</th><th>Where</th><th>Link</th>
            <th>Match</th><th>Status</th><th>Interview Stage</th><th>Interview Date</th><th>Notes</th><th></th>
          </tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) => `
            <tr data-id="${row.id}">
              <td>${escapeHtml(row.company)}</td>
              <td>${escapeHtml(row.position)}</td>
              <td class="small">${escapeHtml(row.location)}</td>
              <td class="small">${
                row.apply_url
                  ? `<a href="${escapeHtml(row.apply_url)}" target="_blank" rel="noopener noreferrer">open</a>`
                  : "—"
              }</td>
              <td>${scoreBadge(row.match_score)}</td>
              <td><select class="input app-status">${options(state.applicationStatuses, row.application_status)}</select></td>
              <td><select class="input int-status">${options(state.interviewStatuses, row.interview_status)}</select></td>
              <td><input class="input small interview-date" type="date" value="${escapeHtml((row.interview_date || "").slice(0, 10))}" /></td>
              <td><input class="input small notes" value="${escapeHtml(row.notes)}" placeholder="Add a note…" /></td>
              <td class="actions">
                ${row.interview_date ? `<a class="btn small" href="/api/tracker/${row.id}/ics" title="Add to calendar">📅</a>` : ""}
                <button class="btn small danger delete-btn" data-id="${row.id}" title="Remove">✕</button>
              </td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
}

$("#tracker-container").addEventListener("change", async (event) => {
  const row = event.target.closest("tr[data-id]");
  if (!row) return;
  const payload = {
    application_status: row.querySelector(".app-status").value,
    interview_status: row.querySelector(".int-status").value,
    interview_date: row.querySelector(".interview-date").value || null,
    notes: row.querySelector(".notes").value,
  };
  try {
    await api(`/api/tracker/${row.dataset.id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    toast("Saved automatically. ✓");
    await refreshTracker();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#tracker-container").addEventListener("click", async (event) => {
  const deleteBtn = event.target.closest(".delete-btn");
  if (!deleteBtn) return;
  if (!confirm("Remove this application from your list?")) return;
  try {
    await api(`/api/tracker/${deleteBtn.dataset.id}`, { method: "DELETE" });
    toast("Removed from your applications.");
    await refreshTracker();
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- board view ---------------- */

$("#view-table").addEventListener("click", () => setTrackerView("table"));
$("#view-kanban").addEventListener("click", () => setTrackerView("kanban"));

function setTrackerView(view) {
  state.trackerView = view;
  $("#view-table").classList.toggle("active", view === "table");
  $("#view-kanban").classList.toggle("active", view === "kanban");
  renderTracker();
  renderKanban();
}

function renderKanban() {
  const container = $("#kanban-container");
  if (state.trackerView !== "kanban") return;
  const columns = state.applicationStatuses;
  container.innerHTML = columns
    .map((status) => {
      const cards = state.tracker.filter((row) => row.application_status === status);
      return `
        <div class="kanban-column" data-status="${escapeHtml(status)}">
          <div class="kanban-column-head">${escapeHtml(status)} <span class="badge muted">${cards.length}</span></div>
          <div class="kanban-cards" data-status="${escapeHtml(status)}">
            ${cards
              .map(
                (card) => `
              <div class="kanban-card" draggable="true" data-id="${card.id}">
                <div class="kanban-card-title">${escapeHtml(card.position)}</div>
                <div class="muted small">${escapeHtml(card.company)}</div>
                <div>${scoreBadge(card.match_score)}</div>
              </div>`
              )
              .join("")}
          </div>
        </div>`;
    })
    .join("");
}

let draggedId = null;

$("#kanban-container").addEventListener("dragstart", (event) => {
  const card = event.target.closest(".kanban-card");
  if (!card) return;
  draggedId = card.dataset.id;
  event.dataTransfer.effectAllowed = "move";
});

$("#kanban-container").addEventListener("dragover", (event) => {
  const column = event.target.closest(".kanban-cards");
  if (column) event.preventDefault();
});

$("#kanban-container").addEventListener("drop", async (event) => {
  const column = event.target.closest(".kanban-cards");
  if (!column || !draggedId) return;
  const status = column.dataset.status;
  event.preventDefault();
  try {
    await api(`/api/tracker/${draggedId}`, {
      method: "PATCH",
      body: JSON.stringify({ application_status: status }),
    });
    toast(`Moved to "${status}". Saved automatically. ✓`);
    await refreshTracker();
  } catch (error) {
    toast(error.message, "error");
  } finally {
    draggedId = null;
  }
});

/* ---------------- offers comparison ---------------- */

$("#compare-offers-btn").addEventListener("click", () => {
  const offers = state.tracker.filter(
    (row) => row.application_status === "Offer" || row.interview_status === "Offer Discussion"
  );
  const body = $("#offers-body");
  if (!offers.length) {
    body.innerHTML =
      '<div class="empty">No offers yet. When you mark an application as "Offer", it appears here for easy comparison.</div>';
  } else {
    body.innerHTML = `
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Company</th><th>Job</th><th>Where</th><th>Match</th><th>Resume Fit</th><th>Notes</th></tr>
          </thead>
          <tbody>
            ${offers
              .map(
                (offer) => `
              <tr>
                <td>${escapeHtml(offer.company)}</td>
                <td>${escapeHtml(offer.position)}</td>
                <td class="small">${escapeHtml(offer.location)}</td>
                <td>${scoreBadge(offer.match_score)}</td>
                <td>${offer.ats_score != null ? `${escapeHtml(offer.ats_score)}%` : "—"}</td>
                <td class="small">${escapeHtml(offer.notes)}</td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;
  }
  $("#offers-modal").classList.remove("hidden");
});

$("#offers-close").addEventListener("click", () => {
  $("#offers-modal").classList.add("hidden");
});

$("#offers-modal").addEventListener("click", (event) => {
  if (event.target.id === "offers-modal") {
    $("#offers-modal").classList.add("hidden");
  }
});

/* ---------------- backup / restore ---------------- */

$("#backup-btn").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/backup");
    if (!response.ok) throw new Error(friendlyError(response.status));
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "my_job_search_backup.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    toast("Backup downloaded — keep it somewhere safe.");
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#restore-file").addEventListener("change", async (event) => {
  const file = event.target.files && event.target.files[0];
  if (!file) return;
  try {
    const text = await file.text();
    const payload = JSON.parse(text);
    const result = await api("/api/backup/restore", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    toast(`Restored ${result.restored} application(s). Duplicates were skipped.`);
    await refreshTracker();
  } catch (error) {
    toast(`Restore failed: ${error.message}`, "error");
  } finally {
    event.target.value = "";
  }
});

$("#export-btn").addEventListener("click", () => {
  window.open("/api/tracker/export", "_blank");
});

/* ---------------- TechBank Global open positions (public portal) ---------------- */

async function loadPortalVacancies() {
  try {
    const vacancies = await api("/api/portal/vacancies");
    const box = $("#portal-vacancies");
    if (!vacancies.length) {
      box.innerHTML =
        '<div class="empty small-pad">No open TechBank Global positions right now — check back soon, or search public job boards below.</div>';
      return;
    }
    box.innerHTML = vacancies
      .map(
        (vacancy) => `
      <div class="portal-vacancy">
        <div class="portal-vacancy-main">
          <div class="recommended-title">${escapeHtml(vacancy.title)}</div>
          <div class="muted small">${escapeHtml(vacancy.client_name)} · ${escapeHtml(
            vacancy.location || "Flexible"
          )} · ${escapeHtml(vacancy.work_type)}</div>
          ${
            vacancy.required_skills.length
              ? `<div class="chips" style="margin-top:6px">${chips(vacancy.required_skills.slice(0, 8))}</div>`
              : ""
          }
        </div>
        <div class="portal-vacancy-side">
          ${salaryText(vacancy) ? `<div class="small muted">${escapeHtml(salaryText(vacancy))}</div>` : ""}
          <button class="btn primary small" data-apply-vacancy="${vacancy.id}" data-apply-title="${escapeHtml(vacancy.title)}">Apply Now</button>
        </div>
      </div>`
      )
      .join("");
  } catch (error) {
    $("#portal-vacancies").innerHTML = `<div class="empty small-pad">${escapeHtml(error.message)}</div>`;
  }
}

function salaryText(vacancy) {
  if (vacancy.salary_min && vacancy.salary_max) {
    return `${vacancy.salary_min} - ${vacancy.salary_max}`;
  }
  if (vacancy.salary_min) return `From ${vacancy.salary_min}`;
  if (vacancy.salary_max) return `Up to ${vacancy.salary_max}`;
  return "";
}

let applyVacancyId = null;

document.addEventListener("click", (event) => {
  const applyBtn = event.target.closest("[data-apply-vacancy]");
  if (applyBtn) {
    if (!(auth.user && auth.user.role === "candidate")) {
      openAuthModal(
        "register",
        "Create a free candidate account (or sign in) to apply for this position."
      );
      return;
    }
    applyVacancyId = Number(applyBtn.dataset.applyVacancy);
    $("#apply-vacancy-title").textContent = applyBtn.dataset.applyTitle || "";
    $("#apply-as").textContent = `Applying as ${auth.user.name} (${auth.user.email})`;
    $("#apply-message").value = "";
    $("#apply-modal").classList.remove("hidden");
  }
});

$("#apply-close").addEventListener("click", () => $("#apply-modal").classList.add("hidden"));

$("#apply-modal").addEventListener("click", (event) => {
  if (event.target.id === "apply-modal") $("#apply-modal").classList.add("hidden");
});

$("#apply-submit").addEventListener("click", async () => {
  if (!applyVacancyId || !auth.user) return;
  const payload = {
    vacancy_id: applyVacancyId,
    name: auth.user.name,
    email: auth.user.email,
    message: $("#apply-message").value.trim(),
  };
  const button = $("#apply-submit");
  button.disabled = true;
  button.textContent = "Submitting…";
  try {
    const result = await api("/api/portal/apply", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    $("#apply-modal").classList.add("hidden");
    $("#apply-message").value = "";
    toast(result.message || "Application submitted! Our recruitment team will review it.");
    loadMyApplications();
  } catch (error) {
    toast(error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Submit Application";
  }
});

/* ---------------- my TechBank applications (candidate) ---------------- */

function stageClass(stage) {
  if (stage === "Hired") return "green";
  if (stage === "Rejected") return "muted";
  if (["Interview", "Offer", "Shortlisted"].includes(stage)) return "blue";
  return "amber";
}

async function loadMyApplications() {
  const box = $("#my-applications");
  if (!box) return;
  if (!(auth.user && auth.user.role === "candidate")) {
    box.innerHTML =
      "Sign in with your candidate account to see the live status of your TechBank Global applications.";
    return;
  }
  try {
    const data = await api("/api/portal/my-applications");
    const apps = data.applications || [];
    if (!apps.length) {
      box.innerHTML =
        '<div class="empty small-pad">You have not applied to any TechBank Global positions yet — apply above!</div>';
      return;
    }
    box.innerHTML = apps
      .map(
        (app) => `
      <div class="status-line">
        <div>
          <strong>${escapeHtml(app.vacancy_title)}</strong> @ ${escapeHtml(app.client_name)}
          ${
            app.interview_date
              ? `<div class="muted small">Interview scheduled: ${escapeHtml(app.interview_date)}</div>`
              : ""
          }
        </div>
        <div>
          <span class="badge ${stageClass(app.stage)}">${escapeHtml(app.stage)}</span>
          ${scoreBadge(app.match_score)}
        </div>
      </div>`
      )
      .join("");
  } catch (error) {
    box.innerHTML = `<div class="empty small-pad">${escapeHtml(error.message)}</div>`;
  }
}


/* ---------------- boot ---------------- */

init();
