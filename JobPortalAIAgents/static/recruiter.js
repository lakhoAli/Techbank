/* ============================================================
   TechBank Global PRIVATE LIMITED - Recruiter Dashboard
   Candidates, clients, vacancies, pipeline and AI evaluation.
   ============================================================ */

const recruiterState = {
  candidates: [],
  clients: [],
  vacancies: [],
  pipeline: [],
  stages: [
    "Sourced",
    "Applied",
    "Screening",
    "Shortlisted",
    "Interview",
    "Offer",
    "Hired",
    "Rejected",
  ],
  candidateStatuses: ["Active", "On Hold", "Placed", "Archived"],
  uploadCandidateId: null,
};

/* Lazy loader wired into the tab switcher (app.js). */
window.loadRecruiterData = async function (tabName) {
  try {
    if (tabName === "r-overview") await loadOverview();
    if (tabName === "r-candidates") await loadCandidates();
    if (tabName === "r-clients") await loadClients();
    if (tabName === "r-vacancies") await loadVacancies();
    if (tabName === "r-pipeline") await loadPipeline();
    if (tabName === "r-admin") await loadAdminUsers();
  } catch (error) {
    toast(`Couldn't load recruiter data: ${error.message}`, "error");
  }
};

/* ---------------- overview ---------------- */

async function loadOverview() {
  const data = await api("/api/recruitment/overview");
  const stats = data.stats;
  $("#r-stats").innerHTML = `
    <div class="stat"><div class="stat-value">${stats.candidates}</div><div class="stat-label">Candidates</div></div>
    <div class="stat"><div class="stat-value">${stats.open_vacancies}</div><div class="stat-label">Open roles</div></div>
    <div class="stat"><div class="stat-value">${stats.clients}</div><div class="stat-label">Clients</div></div>
    <div class="stat"><div class="stat-value">${stats.pipeline_total}</div><div class="stat-label">In pipeline</div></div>
    <div class="stat"><div class="stat-value">${stats.hired}</div><div class="stat-label">Hired</div></div>
    <div class="stat"><div class="stat-value">${stats.active_candidates}</div><div class="stat-label">Active candidates</div></div>`;

  const byStage = stats.by_stage || {};
  const max = Math.max(
    ...recruiterState.stages.map((stage) => byStage[stage] || 0),
    1
  );
  $("#r-stage-bars").innerHTML = recruiterState.stages
    .map(
      (stage) => `
      <div class="funnel-row"><span class="muted small">${escapeHtml(stage)}</span>
      <div class="funnel-bar"><div class="funnel-fill" style="width:${
        ((byStage[stage] || 0) / max) * 100
      }%"></div></div>
      <span class="small">${byStage[stage] || 0}</span></div>`
    )
    .join("");

  const recent = data.recent_pipeline || [];
  $("#r-recent").innerHTML = recent.length
    ? recent
        .map(
          (entry) => `
        <div class="status-line">
          <strong>${escapeHtml(entry.candidate_name)}</strong>
          <span class="muted">→</span> ${escapeHtml(entry.vacancy_title)} @ ${escapeHtml(entry.client_name)}
          <span class="badge muted">${escapeHtml(entry.stage)}</span>
          ${scoreBadge(entry.match_score)}
        </div>`
        )
        .join("")
    : '<div class="empty small-pad">No pipeline activity yet. Add candidates and vacancies to get started.</div>';
}

/* ---------------- candidates ---------------- */

async function loadCandidates() {
  const search = $("#cand-search").value.trim();
  const candidates = await api(
    `/api/recruitment/candidates${search ? `?search=${encodeURIComponent(search)}` : ""}`
  );
  recruiterState.candidates = candidates;
  renderCandidates();
  populateSelects();
}

function renderCandidates() {
  const rows = recruiterState.candidates;
  const container = $("#candidates-table");
  if (!rows.length) {
    container.innerHTML =
      '<div class="empty">No candidates yet. Add one above — or add them by uploading their resume after creation.</div>';
    return;
  }
  container.innerHTML = `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr><th>Name</th><th>Title</th><th>Skills</th><th>Exp.</th><th>Status</th><th>Actions</th></tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) => `
          <tr data-id="${row.id}">
            <td>
              <strong>${escapeHtml(row.name)}</strong>
              <div class="muted small">${escapeHtml(row.email || "")}${row.source === "Portal" ? ' · <span class="badge blue">Portal</span>' : ""}</div>
            </td>
            <td class="small">${escapeHtml(row.current_title || "—")}</td>
            <td><div class="chips">${chips(row.skills.slice(0, 5))}</div></td>
            <td class="small">${row.years_experience ? `${row.years_experience}y` : "—"}</td>
            <td>
              <select class="input small cand-status">
                ${recruiterState.candidateStatuses
                  .map(
                    (status) =>
                      `<option ${status === row.status ? "selected" : ""}>${status}</option>`
                  )
                  .join("")}
              </select>
            </td>
            <td class="actions">
              <button class="btn small" data-cand-upload="${row.id}" title="Upload resume">📄</button>
              <button class="btn small" data-cand-evaluate="${row.id}" data-cand-name="${escapeHtml(row.name)}" title="AI evaluation">🧠</button>
              <button class="btn small danger" data-cand-delete="${row.id}" title="Remove">✕</button>
            </td>
          </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>
    <p class="muted small" style="margin-top:8px">📄 upload resume · 🧠 AI evaluation · changes save automatically.</p>`;
}

$("#cand-add-btn").addEventListener("click", async () => {
  const payload = {
    name: $("#cand-name").value.trim(),
    email: $("#cand-email").value.trim(),
    current_title: $("#cand-title").value.trim(),
    location: $("#cand-location").value.trim(),
  };
  if (!payload.name) {
    toast("Please enter the candidate's name.", "warn");
    return;
  }
  try {
    await api("/api/recruitment/candidates", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    ["cand-name", "cand-email", "cand-title", "cand-location"].forEach(
      (id) => ($(`#${id}`).value = "")
    );
    toast("Candidate added.");
    await loadCandidates();
  } catch (error) {
    toast(error.message, "error");
  }
});

let candSearchTimer = null;
$("#cand-search").addEventListener("input", () => {
  clearTimeout(candSearchTimer);
  candSearchTimer = setTimeout(loadCandidates, 350);
});

$("#candidates-table").addEventListener("change", async (event) => {
  const row = event.target.closest("tr[data-id]");
  if (!row || !event.target.classList.contains("cand-status")) return;
  try {
    await api(`/api/recruitment/candidates/${row.dataset.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: event.target.value }),
    });
    toast("Candidate status saved. ✓");
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#candidates-table").addEventListener("click", async (event) => {
  const uploadBtn = event.target.closest("[data-cand-upload]");
  const evalBtn = event.target.closest("[data-cand-evaluate]");
  const deleteBtn = event.target.closest("[data-cand-delete]");
  if (uploadBtn) {
    recruiterState.uploadCandidateId = uploadBtn.dataset.candUpload;
    $("#cand-resume-file").click();
  } else if (evalBtn) {
    $("#eval-candidate-name").textContent = evalBtn.dataset.candName;
    $("#eval-modal").dataset.candidateId = evalBtn.dataset.candEvaluate;
    $("#eval-result").innerHTML = "";
    if (!recruiterState.vacancies.length) await loadVacancies();
    $("#eval-modal").classList.remove("hidden");
  } else if (deleteBtn) {
    if (!confirm("Remove this candidate and their pipeline entries?")) return;
    try {
      await api(`/api/recruitment/candidates/${deleteBtn.dataset.candDelete}`, {
        method: "DELETE",
      });
      toast("Candidate removed.");
      await loadCandidates();
    } catch (error) {
      toast(error.message, "error");
    }
  }
});

$("#cand-resume-file").addEventListener("change", async (event) => {
  const file = event.target.files && event.target.files[0];
  const candidateId = recruiterState.uploadCandidateId;
  if (!file || !candidateId) return;
  const formData = new FormData();
  formData.append("file", file);
  try {
    const response = await fetch(
      `/api/recruitment/candidates/${candidateId}/resume`,
      { method: "POST", body: formData }
    );
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(body.detail || `Upload failed (${response.status})`);
    }
    toast(`Resume analyzed — ${body.analysis.detected_skills.length} skills detected.`);
    await loadCandidates();
  } catch (error) {
    toast(error.message, "error");
  } finally {
    event.target.value = "";
    recruiterState.uploadCandidateId = null;
  }
});

/* ---------------- AI evaluation modal ---------------- */

$("#eval-close").addEventListener("click", () => $("#eval-modal").classList.add("hidden"));
$("#eval-modal").addEventListener("click", (event) => {
  if (event.target.id === "eval-modal") $("#eval-modal").classList.add("hidden");
});

$("#eval-run").addEventListener("click", async () => {
  const candidateId = $("#eval-modal").dataset.candidateId;
  const vacancyId = $("#eval-vacancy").value;
  if (!candidateId || !vacancyId) {
    toast("Choose a vacancy to evaluate against.", "warn");
    return;
  }
  $("#eval-result").innerHTML = '<div class="loading">Evaluating…</div>';
  try {
    const result = await api(
      `/api/recruitment/candidates/${candidateId}/evaluate/${vacancyId}`,
      { method: "POST" }
    );
    const verdictClass =
      {
        SHORTLIST: "green",
        REVIEW: "blue",
        CONSIDER: "amber",
        "NOT RECOMMENDED": "muted",
      }[result.verdict] || "muted";
    $("#eval-result").innerHTML = `
      <div class="eval-hero">
        <div class="score-dial ${scoreClass(result.match_score)}">${result.match_score.toFixed(1)}</div>
        <div class="eval-hero-side">
          <div class="muted small">Match Score: ${result.match_score.toFixed(1)}/10</div>
          <div class="verdict-badge ${verdictClass}">${escapeHtml(result.verdict || "REVIEW")}</div>
          <div class="muted small" style="margin-top:6px">${escapeHtml(result.recommendation)}</div>
        </div>
      </div>
      ${
        result.missing_skills.length
          ? `<div class="eval-missing">
              <div class="muted small">⚠ Missing:</div>
              <ul>${result.missing_skills.map((skill) => `<li>${escapeHtml(skill)}</li>`).join("")}</ul>
            </div>`
          : '<div class="status-line ok">✅ No missing skills — full coverage!</div>'
      }
      <div class="eval-stats">
        <div class="eval-stat">
          <div class="eval-stat-value">${Math.round(result.resume_score)}%</div>
          <div class="eval-stat-label">Resume Score</div>
        </div>
        <div class="eval-stat">
          <div class="eval-stat-value">${result.matching_jobs}</div>
          <div class="eval-stat-label">Matching Jobs</div>
        </div>
        <div class="eval-stat">
          <div class="eval-stat-value">${Math.round(result.interview_readiness)}%</div>
          <div class="eval-stat-label">Interview Readiness</div>
        </div>
      </div>
      <h4>Matching skills</h4>
      <div class="chips">${chips(result.matched_skills) || '<span class="muted small">None</span>'}</div>
      <p class="muted small" style="margin-top:8px">Title alignment: ${Math.round(result.title_alignment * 100)}% · The AI recommends only — every decision stays with you.</p>`;
  } catch (error) {
    $("#eval-result").innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`;
  }
});

/* ---------------- clients ---------------- */

async function loadClients() {
  const clients = await api("/api/recruitment/clients");
  recruiterState.clients = clients;
  renderClients();
  populateSelects();
}

function renderClients() {
  const rows = recruiterState.clients;
  const container = $("#clients-table");
  if (!rows.length) {
    container.innerHTML = '<div class="empty">No clients yet. Add the companies you recruit for.</div>';
    return;
  }
  container.innerHTML = `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr><th>Company</th><th>Industry</th><th>Location</th><th>Contact</th><th>Status</th><th></th></tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) => `
          <tr data-id="${row.id}">
            <td><strong>${escapeHtml(row.name)}</strong></td>
            <td class="small">${escapeHtml(row.industry || "—")}</td>
            <td class="small">${escapeHtml(row.location || "—")}</td>
            <td class="small">${escapeHtml(row.contact_name || "")}<div class="muted small">${escapeHtml(row.contact_email || "")}</div></td>
            <td>
              <select class="input small client-status">
                <option ${row.status === "Active" ? "selected" : ""}>Active</option>
                <option ${row.status === "Inactive" ? "selected" : ""}>Inactive</option>
              </select>
            </td>
            <td class="actions"><button class="btn small danger" data-client-delete="${row.id}" title="Remove">✕</button></td>
          </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
}

$("#client-add-btn").addEventListener("click", async () => {
  const payload = {
    name: $("#client-name").value.trim(),
    industry: $("#client-industry").value.trim(),
    location: $("#client-location").value.trim(),
    contact_name: $("#client-contact").value.trim(),
    contact_email: $("#client-email").value.trim(),
  };
  if (!payload.name) {
    toast("Please enter the company name.", "warn");
    return;
  }
  try {
    await api("/api/recruitment/clients", { method: "POST", body: JSON.stringify(payload) });
    ["client-name", "client-industry", "client-location", "client-contact", "client-email"].forEach(
      (id) => ($(`#${id}`).value = "")
    );
    toast("Client added.");
    await loadClients();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#clients-table").addEventListener("change", async (event) => {
  const row = event.target.closest("tr[data-id]");
  if (!row || !event.target.classList.contains("client-status")) return;
  try {
    await api(`/api/recruitment/clients/${row.dataset.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: event.target.value }),
    });
    toast("Client status saved. ✓");
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#clients-table").addEventListener("click", async (event) => {
  const deleteBtn = event.target.closest("[data-client-delete]");
  if (!deleteBtn) return;
  if (!confirm("Remove this client, their vacancies and related pipeline entries?")) return;
  try {
    await api(`/api/recruitment/clients/${deleteBtn.dataset.clientDelete}`, {
      method: "DELETE",
    });
    toast("Client removed.");
    await loadClients();
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- vacancies ---------------- */

async function loadVacancies() {
  const [vacancies, clients] = await Promise.all([
    api("/api/recruitment/vacancies"),
    api("/api/recruitment/clients"),
  ]);
  recruiterState.vacancies = vacancies;
  recruiterState.clients = clients;
  renderVacancies();
  populateSelects();
}

function renderVacancies() {
  const rows = recruiterState.vacancies;
  const container = $("#vacancies-table");
  if (!rows.length) {
    container.innerHTML =
      '<div class="empty">No vacancies yet. Add open positions — they appear on the public candidate portal automatically.</div>';
    return;
  }
  container.innerHTML = `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr><th>Job title</th><th>Client</th><th>Where</th><th>Type</th><th>Salary</th><th>Skills</th><th>Status</th><th></th></tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) => `
          <tr data-id="${row.id}">
            <td><strong>${escapeHtml(row.title)}</strong></td>
            <td class="small">${escapeHtml(row.client_name || "—")}</td>
            <td class="small">${escapeHtml(row.location || "—")}</td>
            <td class="small">${escapeHtml(row.work_type)}</td>
            <td class="small">${
              row.salary_min || row.salary_max
                ? `${row.salary_min || "?"} - ${row.salary_max || "?"}`
                : "—"
            }</td>
            <td><div class="chips">${chips(row.required_skills.slice(0, 4))}</div></td>
            <td>
              <select class="input small vac-status">
                ${["Open", "On Hold", "Filled", "Closed"]
                  .map(
                    (status) =>
                      `<option ${status === row.status ? "selected" : ""}>${status}</option>`
                  )
                  .join("")}
              </select>
            </td>
            <td class="actions"><button class="btn small danger" data-vac-delete="${row.id}" title="Remove">✕</button></td>
          </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
}

$("#vac-add-btn").addEventListener("click", async () => {
  const salaryRaw = $("#vac-salary").value.trim();
  let salaryMin = null;
  let salaryMax = null;
  if (salaryRaw) {
    const parts = salaryRaw.split(/[-–to]+/).map((part) => parseFloat(part.replace(/[^0-9.]/g, "")));
    if (parts.length >= 2) {
      salaryMin = parts[0];
      salaryMax = parts[1];
    } else if (parts.length === 1 && !Number.isNaN(parts[0])) {
      salaryMax = parts[0];
    }
  }
  const payload = {
    client_id: Number($("#vac-client").value),
    title: $("#vac-title").value.trim(),
    description: $("#vac-desc").value.trim(),
    location: $("#vac-location").value.trim(),
    work_type: $("#vac-work-type").value,
    salary_min: salaryMin,
    salary_max: salaryMax,
    required_skills: $("#vac-skills").value.split(",").map((s) => s.trim()).filter(Boolean),
    nice_skills: $("#vac-nice").value.split(",").map((s) => s.trim()).filter(Boolean),
  };
  if (!payload.client_id) {
    toast("Please choose the client for this vacancy.", "warn");
    return;
  }
  if (!payload.title) {
    toast("Please enter the job title.", "warn");
    return;
  }
  try {
    await api("/api/recruitment/vacancies", { method: "POST", body: JSON.stringify(payload) });
    ["vac-title", "vac-location", "vac-salary", "vac-skills", "vac-nice", "vac-desc"].forEach(
      (id) => ($(`#${id}`).value = "")
    );
    toast("Vacancy added — it's now live on the candidate portal.");
    await loadVacancies();
    loadPortalVacancies();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#vacancies-table").addEventListener("change", async (event) => {
  const row = event.target.closest("tr[data-id]");
  if (!row || !event.target.classList.contains("vac-status")) return;
  try {
    await api(`/api/recruitment/vacancies/${row.dataset.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: event.target.value }),
    });
    toast("Vacancy status saved. ✓");
    loadPortalVacancies();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#vacancies-table").addEventListener("click", async (event) => {
  const deleteBtn = event.target.closest("[data-vac-delete]");
  if (!deleteBtn) return;
  if (!confirm("Remove this vacancy and its pipeline entries?")) return;
  try {
    await api(`/api/recruitment/vacancies/${deleteBtn.dataset.vacDelete}`, {
      method: "DELETE",
    });
    toast("Vacancy removed.");
    await loadVacancies();
    loadPortalVacancies();
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- pipeline ---------------- */

async function loadPipeline() {
  const [pipeline, candidates, vacancies] = await Promise.all([
    api("/api/recruitment/pipeline"),
    api("/api/recruitment/candidates"),
    api("/api/recruitment/vacancies"),
  ]);
  recruiterState.pipeline = pipeline;
  recruiterState.candidates = candidates;
  recruiterState.vacancies = vacancies;
  renderPipelineBoard();
  populateSelects();
}

function renderPipelineBoard() {
  const board = $("#pipeline-board");
  const entries = recruiterState.pipeline;
  board.innerHTML = recruiterState.stages
    .map((stage) => {
      const cards = entries.filter((entry) => entry.stage === stage);
      return `
        <div class="kanban-column">
          <div class="kanban-column-head">${escapeHtml(stage)} <span class="badge muted">${cards.length}</span></div>
          <div class="kanban-cards" data-stage="${escapeHtml(stage)}">
            ${cards
              .map(
                (card) => `
            <div class="kanban-card" draggable="true" data-id="${card.id}">
              <div class="kanban-card-title">${escapeHtml(card.candidate_name)}</div>
              <div class="muted small">${escapeHtml(card.vacancy_title)}</div>
              <div class="muted small">${escapeHtml(card.client_name)}</div>
              <div style="margin-top:4px">${scoreBadge(card.match_score)}
                <button class="btn small danger" data-pipe-delete="${card.id}" title="Remove" style="margin-left:auto">✕</button>
              </div>
              <input class="input small pipe-interview-date" type="date" data-entry="${card.id}"
                     value="${escapeHtml((card.interview_date || "").slice(0, 10))}"
                     title="Schedule interview date" />
            </div>`
              )
              .join("")}
          </div>
        </div>`;
    })
    .join("");
}

$("#pipe-add-btn").addEventListener("click", async () => {
  const candidateId = Number($("#pipe-candidate").value);
  const vacancyId = Number($("#pipe-vacancy").value);
  if (!candidateId || !vacancyId) {
    toast("Choose both a candidate and a vacancy.", "warn");
    return;
  }
  try {
    const entry = await api("/api/recruitment/pipeline", {
      method: "POST",
      body: JSON.stringify({ candidate_id: candidateId, vacancy_id: vacancyId, stage: "Sourced" }),
    });
    toast(`Added to pipeline — AI match score ${entry.match_score}/10.`);
    await loadPipeline();
  } catch (error) {
    toast(error.message, "error");
  }
});

let draggedPipelineId = null;

$("#pipeline-board").addEventListener("dragstart", (event) => {
  const card = event.target.closest(".kanban-card");
  if (!card) return;
  draggedPipelineId = card.dataset.id;
  event.dataTransfer.effectAllowed = "move";
});

$("#pipeline-board").addEventListener("dragover", (event) => {
  const column = event.target.closest(".kanban-cards");
  if (column) event.preventDefault();
});

$("#pipeline-board").addEventListener("drop", async (event) => {
  const column = event.target.closest(".kanban-cards");
  if (!column || !draggedPipelineId) return;
  const stage = column.dataset.stage;
  event.preventDefault();
  try {
    await api(`/api/recruitment/pipeline/${draggedPipelineId}`, {
      method: "PATCH",
      body: JSON.stringify({ stage }),
    });
    toast(`Moved to "${stage}". Saved automatically. ✓`);
    await loadPipeline();
  } catch (error) {
    toast(error.message, "error");
  } finally {
    draggedPipelineId = null;
  }
});

$("#pipeline-board").addEventListener("change", async (event) => {
  const input = event.target.closest(".pipe-interview-date");
  if (!input) return;
  try {
    await api(`/api/recruitment/pipeline/${input.dataset.entry}`, {
      method: "PATCH",
      body: JSON.stringify({ interview_date: input.value || null }),
    });
    toast("Interview date saved. The candidate can see it in their portal. ✓");
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#pipeline-board").addEventListener("click", async (event) => {
  const deleteBtn = event.target.closest("[data-pipe-delete]");
  if (!deleteBtn) return;
  if (!confirm("Remove this entry from the pipeline?")) return;
  try {
    await api(`/api/recruitment/pipeline/${deleteBtn.dataset.pipeDelete}`, {
      method: "DELETE",
    });
    toast("Pipeline entry removed.");
    await loadPipeline();
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- shared select population ---------------- */

function populateSelects() {
  const clientOptions = recruiterState.clients
    .map((client) => `<option value="${client.id}">${escapeHtml(client.name)}</option>`)
    .join("");
  const vacancySelect = $("#vac-client");
  if (vacancySelect) {
    vacancySelect.innerHTML = `<option value="">Client *</option>` + clientOptions;
  }

  const candidateOptions = recruiterState.candidates
    .map((candidate) => `<option value="${candidate.id}">${escapeHtml(candidate.name)}</option>`)
    .join("");
  const pipeCandidate = $("#pipe-candidate");
  if (pipeCandidate) {
    pipeCandidate.innerHTML = `<option value="">Candidate *</option>` + candidateOptions;
  }

  const vacancyOptions = recruiterState.vacancies
    .map(
      (vacancy) =>
        `<option value="${vacancy.id}">${escapeHtml(vacancy.title)} @ ${escapeHtml(vacancy.client_name)}</option>`
    )
    .join("");
  const pipeVacancy = $("#pipe-vacancy");
  if (pipeVacancy) {
    pipeVacancy.innerHTML = `<option value="">Vacancy *</option>` + vacancyOptions;
  }
  const evalVacancy = $("#eval-vacancy");
  if (evalVacancy) {
    evalVacancy.innerHTML = `<option value="">Choose a vacancy *</option>` + vacancyOptions;
  }
}


/* ---------------- admin: user management ---------------- */

async function loadAdminUsers() {
  const data = await api("/api/admin/users");
  renderUsers(data.users || []);
}

function renderUsers(users) {
  const container = $("#users-table");
  if (!users.length) {
    container.innerHTML = '<div class="empty">No user accounts yet.</div>';
    return;
  }
  container.innerHTML = `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr>
        </thead>
        <tbody>
          ${users
            .map(
              (user) => `
          <tr data-id="${user.id}">
            <td><strong>${escapeHtml(user.name)}</strong></td>
            <td class="small">${escapeHtml(user.email)}</td>
            <td><span class="badge ${
              user.role === "admin" ? "amber" : user.role === "recruiter" ? "blue" : "green"
            }">${escapeHtml(user.role)}</span></td>
            <td><span class="badge ${
              user.status === "Active" ? "green" : user.status === "Pending" ? "amber" : "muted"
            }">${escapeHtml(user.status)}</span></td>
            <td class="actions">
              ${
                user.status === "Pending"
                  ? `<button class="btn small success" data-user-approve="${user.id}" title="Approve access">Approve</button>`
                  : ""
              }
              ${
                user.status === "Active"
                  ? `<button class="btn small" data-user-disable="${user.id}" title="Disable access">Disable</button>`
                  : ""
              }
              ${
                user.status === "Disabled"
                  ? `<button class="btn small" data-user-enable="${user.id}" title="Re-enable">Enable</button>`
                  : ""
              }
              <button class="btn small danger" data-user-delete="${user.id}" title="Delete account">✕</button>
            </td>
          </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>
    <p class="muted small" style="margin-top:8px">Recruiter registrations arrive as <strong>Pending</strong> and must be approved here before they can sign in.</p>`;
}

$("#newuser-add-btn").addEventListener("click", async () => {
  const payload = {
    name: $("#newuser-name").value.trim(),
    email: $("#newuser-email").value.trim(),
    password: $("#newuser-password").value,
    role: $("#newuser-role").value,
  };
  if (!payload.name || !payload.email || payload.password.length < 8) {
    toast("Please fill in name, email and a password of at least 8 characters.", "warn");
    return;
  }
  try {
    await api("/api/admin/users", { method: "POST", body: JSON.stringify(payload) });
    ["newuser-name", "newuser-email", "newuser-password"].forEach(
      (id) => ($(`#${id}`).value = "")
    );
    toast("Account created and activated.");
    await loadAdminUsers();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#users-table").addEventListener("click", async (event) => {
  const approveBtn = event.target.closest("[data-user-approve]");
  const disableBtn = event.target.closest("[data-user-disable]");
  const enableBtn = event.target.closest("[data-user-enable]");
  const deleteBtn = event.target.closest("[data-user-delete]");
  try {
    if (approveBtn) {
      await api(`/api/admin/users/${approveBtn.dataset.userApprove}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "Active" }),
      });
      toast("Account approved — they can sign in now.");
      await loadAdminUsers();
    } else if (disableBtn) {
      await api(`/api/admin/users/${disableBtn.dataset.userDisable}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "Disabled" }),
      });
      toast("Account disabled.");
      await loadAdminUsers();
    } else if (enableBtn) {
      await api(`/api/admin/users/${enableBtn.dataset.userEnable}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "Active" }),
      });
      toast("Account re-enabled.");
      await loadAdminUsers();
    } else if (deleteBtn) {
      if (!confirm("Permanently delete this account?")) return;
      await api(`/api/admin/users/${deleteBtn.dataset.userDelete}`, { method: "DELETE" });
      toast("Account deleted.");
      await loadAdminUsers();
    }
  } catch (error) {
    toast(error.message, "error");
  }
});
