// AI Resume Screening — frontend application logic
(function () {
  "use strict";

  const MAX_RESUMES = window.APP_CONFIG.maxResumes;
  let selectedFiles = []; // { file, id }
  let lastResults = null;
  let charts = {};
  let activeFilter = "all";

  // -------------------------------------------------------------------
  // Elements
  // -------------------------------------------------------------------
  const jdInput = document.getElementById("jobDescription");
  const charCount = document.getElementById("charCount");
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const fileListEl = document.getElementById("fileList");
  const counterBadge = document.getElementById("counterBadge");
  const maxWarning = document.getElementById("maxWarning");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const errorAlert = document.getElementById("errorAlert");
  const warningAlert = document.getElementById("warningAlert");
  const progressOverlay = document.getElementById("progressOverlay");
  const resultsSection = document.getElementById("resultsSection");
  const searchInput = document.getElementById("searchInput");
  const sortSelect = document.getElementById("sortSelect");
  const missingOnlyChk = document.getElementById("missingOnlyChk");

  // -------------------------------------------------------------------
  // JD input
  // -------------------------------------------------------------------
  jdInput.addEventListener("input", () => {
    charCount.textContent = `${jdInput.value.length} characters`;
    updateAnalyzeButton();
  });

  // -------------------------------------------------------------------
  // File selection (dropzone + input), supports multiple selections
  // -------------------------------------------------------------------
  dropzone.addEventListener("click", () => {
    if (selectedFiles.length < MAX_RESUMES) fileInput.click();
  });

  ["dragover", "dragenter"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      if (selectedFiles.length < MAX_RESUMES) dropzone.classList.add("dragover");
    })
  );
  ["dragleave", "drop"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    })
  );
  dropzone.addEventListener("drop", (e) => {
    if (selectedFiles.length >= MAX_RESUMES) return;
    handleNewFiles(Array.from(e.dataTransfer.files));
  });

  fileInput.addEventListener("change", (e) => {
    handleNewFiles(Array.from(e.target.files));
    fileInput.value = ""; // allow re-selecting the same file name later
  });

  function handleNewFiles(files) {
    const allowedExt = ["pdf", "docx", "doc", "txt"];
    let rejectedType = false;
    let rejectedDup = false;

    for (const file of files) {
      if (selectedFiles.length >= MAX_RESUMES) break;

      const ext = file.name.split(".").pop().toLowerCase();
      if (!allowedExt.includes(ext)) {
        rejectedType = true;
        continue;
      }
      const isDup = selectedFiles.some(
        (sf) => sf.file.name === file.name && sf.file.size === file.size
      );
      if (isDup) {
        rejectedDup = true;
        continue;
      }
      selectedFiles.push({ file, id: cryptoRandomId(), ext });
    }

    if (rejectedType) showError('Unsupported file type. Only PDF, DOCX, DOC, and TXT are accepted.');
    else if (rejectedDup) showError('Duplicate resume detected.');
    else hideError();

    renderFileList();
    updateAnalyzeButton();
  }

  function cryptoRandomId() {
    return Math.random().toString(36).slice(2, 10);
  }

  function removeFile(id) {
    selectedFiles = selectedFiles.filter((f) => f.id !== id);
    renderFileList();
    updateAnalyzeButton();
  }
  window.__removeFile = removeFile;

  function renderFileList() {
    const count = selectedFiles.length;
    counterBadge.textContent = `Selected Resumes: ${count} / ${MAX_RESUMES}`;
    counterBadge.classList.toggle("full", count >= MAX_RESUMES);
    maxWarning.classList.toggle("show", count >= MAX_RESUMES);
    dropzone.classList.toggle("disabled", count >= MAX_RESUMES);

    if (count === 0) {
      fileListEl.innerHTML = "";
      return;
    }

    fileListEl.innerHTML = selectedFiles
      .map(
        (sf) => `
      <div class="file-item">
        <div class="fi-left">
          <span class="file-badge ${sf.ext}">${sf.ext.toUpperCase()}</span>
          <span class="fi-name" title="${escapeHtml(sf.file.name)}">${escapeHtml(sf.file.name)}</span>
          <span class="fi-meta">${formatSize(sf.file.size)}</span>
        </div>
        <div class="fi-left">
          <span class="fi-status">Ready ✓</span>
          <button class="fi-remove" onclick="__removeFile('${sf.id}')" title="Remove">&times;</button>
        </div>
      </div>`
      )
      .join("");
  }

  function formatSize(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  // -------------------------------------------------------------------
  // Analyze button state + label
  // -------------------------------------------------------------------
  function updateAnalyzeButton() {
    const jdOk = jdInput.value.trim().length >= 30;
    const filesOk = selectedFiles.length > 0 && selectedFiles.length <= MAX_RESUMES;
    analyzeBtn.disabled = !(jdOk && filesOk);

    const n = selectedFiles.length;
    analyzeBtn.textContent = n === 0
      ? "Analyze Candidates"
      : `Analyze ${n} Candidate${n === 1 ? "" : "s"}`;
  }

  // -------------------------------------------------------------------
  // Alerts
  // -------------------------------------------------------------------
  function showError(msg) {
    errorAlert.textContent = msg;
    errorAlert.classList.add("show");
    setTimeout(() => errorAlert.classList.remove("show"), 6000);
  }
  function hideError() {
    errorAlert.classList.remove("show");
  }
  function showWarnings(list) {
    if (!list || list.length === 0) {
      warningAlert.classList.remove("show");
      return;
    }
    warningAlert.innerHTML = "<strong>Some files had issues:</strong><br>" + list.map(escapeHtml).join("<br>");
    warningAlert.classList.add("show");
  }

  // -------------------------------------------------------------------
  // Progress steps
  // -------------------------------------------------------------------
  const STEP_LABELS = [
    "Extracting resume text",
    "Analyzing Job Description",
    "Matching Skills",
    "Calculating AI Similarity",
    "Ranking Candidates",
  ];

  function renderProgressSteps() {
    const el = document.getElementById("progressSteps");
    el.innerHTML = STEP_LABELS.map(
      (label, i) => `<div class="progress-step" id="step-${i}"><span class="step-dot"></span>${label}</div>`
    ).join("");
  }

  function animateProgress() {
    renderProgressSteps();
    progressOverlay.classList.add("show");
    let i = 0;
    const interval = setInterval(() => {
      if (i > 0) document.getElementById(`step-${i - 1}`)?.classList.replace("active", "done");
      if (i < STEP_LABELS.length) {
        document.getElementById(`step-${i}`)?.classList.add("active");
        i++;
      } else {
        clearInterval(interval);
      }
    }, 500);
    return () => {
      clearInterval(interval);
      for (let j = 0; j < STEP_LABELS.length; j++) {
        document.getElementById(`step-${j}`)?.classList.remove("active");
        document.getElementById(`step-${j}`)?.classList.add("done");
      }
    };
  }

  // -------------------------------------------------------------------
  // Analyze submission
  // -------------------------------------------------------------------
  analyzeBtn.addEventListener("click", async () => {
    hideError();
    showWarnings(null);
    analyzeBtn.disabled = true;
    resultsSection.style.display = "none";
    const stopProgress = animateProgress();

    const formData = new FormData();
    formData.append("job_description", jdInput.value);
    selectedFiles.forEach((sf) => formData.append("resumes", sf.file));

    try {
      const resp = await fetch("/analyze", { method: "POST", body: formData });
      const payload = await resp.json();

      if (!resp.ok || !payload.success) {
        showError(payload.error || "Analysis failed. Please try again.");
        if (payload.warnings) showWarnings(payload.warnings);
        return;
      }

      lastResults = payload.data;
      showWarnings(payload.data.warnings);
      renderResults(payload.data);
    } catch (err) {
      showError("Could not reach the server. Please check your connection and try again.");
    } finally {
      stopProgress();
      setTimeout(() => progressOverlay.classList.remove("show"), 500);
      updateAnalyzeButton();
    }
  });

  // -------------------------------------------------------------------
  // Results rendering
  // -------------------------------------------------------------------
  function recBadgeClass(rec) {
    if (rec === "Strongly Recommend") return "strong";
    if (rec === "Recommend") return "recommend";
    if (rec === "Consider") return "consider";
    return "reject";
  }
  function scoreColor(score) {
    if (score >= 85) return "#16a34a";
    if (score >= 70) return "#2563eb";
    if (score >= 50) return "#d97706";
    return "#dc2626";
  }
  function medal(rank) {
    return rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : "";
  }

  function renderResults(data) {
    resultsSection.style.display = "block";
    renderKPIs(data.candidates);
    renderTable(data.candidates);
    renderCharts(data);
    resultsSection.scrollIntoView({ behavior: "smooth" });
  }

  function renderKPIs(candidates) {
    const total = candidates.length;
    const avg = total ? (candidates.reduce((s, c) => s + c.scores.overall, 0) / total).toFixed(1) : 0;
    const strong = candidates.filter((c) => c.scores.recommendation === "Strongly Recommend").length;
    const recommended = candidates.filter((c) => ["Strongly Recommend", "Recommend"].includes(c.scores.recommendation)).length;
    const review = candidates.filter((c) => c.scores.recommendation === "Consider").length;

    document.getElementById("kpiGrid").innerHTML = `
      <div class="kpi-card"><div class="kpi-value">${total}</div><div class="kpi-label">Total Candidates</div></div>
      <div class="kpi-card"><div class="kpi-value">${avg}</div><div class="kpi-label">Average Score</div></div>
      <div class="kpi-card"><div class="kpi-value">${strong}</div><div class="kpi-label">Strong Candidates</div></div>
      <div class="kpi-card"><div class="kpi-value">${recommended}</div><div class="kpi-label">Recommended</div></div>
      <div class="kpi-card"><div class="kpi-value">${review}</div><div class="kpi-label">Requiring Review</div></div>
    `;
  }

  function getFilteredSorted() {
    if (!lastResults) return [];
    let list = [...lastResults.candidates];

    const q = (searchInput.value || "").toLowerCase().trim();
    if (q) list = list.filter((c) => c.name.toLowerCase().includes(q));

    if (activeFilter !== "all") {
      list = list.filter((c) => c.scores.recommendation === activeFilter);
    }
    if (missingOnlyChk.checked) {
      list = list.filter((c) => c.scores.missing_required_skills.length > 0);
    }

    const sortBy = sortSelect.value;
    if (sortBy === "score_desc") list.sort((a, b) => b.scores.overall - a.scores.overall);
    else if (sortBy === "score_asc") list.sort((a, b) => a.scores.overall - b.scores.overall);
    else if (sortBy === "name") list.sort((a, b) => a.name.localeCompare(b.name));

    return list;
  }

  function renderTable(allCandidates) {
    const list = getFilteredSorted();
    const tbody = document.getElementById("rankingTableBody");

    if (list.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8"><div class="empty-state">No candidates match the current filters.</div></td></tr>`;
      return;
    }

    tbody.innerHTML = list
      .map((c) => {
        const s = c.scores;
        return `
        <tr onclick="__openCandidate('${c.id}')">
          <td>${medal(c.rank)} #${c.rank}</td>
          <td><strong>${escapeHtml(c.name)}</strong><br><span style="color:var(--text-muted);font-size:12px;">${escapeHtml(c.email)}</span></td>
          <td>
            <div style="display:flex;align-items:center;">
              <div class="score-bar-wrap"><div class="score-bar" style="width:${s.overall}%;background:${scoreColor(s.overall)}"></div></div>
              <span class="score-text" style="color:${scoreColor(s.overall)}">${s.overall}</span>
            </div>
          </td>
          <td>${s.skill_match_percent}%</td>
          <td>${s.experience_match_percent}%</td>
          <td>${s.education_match_percent}%</td>
          <td>${s.keyword_match_percent}%</td>
          <td><span class="badge ${recBadgeClass(s.recommendation)}">${s.recommendation}</span></td>
        </tr>`;
      })
      .join("");
  }

  searchInput.addEventListener("input", () => renderTable());
  sortSelect.addEventListener("change", () => renderTable());
  missingOnlyChk.addEventListener("change", () => renderTable());

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      activeFilter = chip.dataset.filter;
      renderTable();
    });
  });

  // -------------------------------------------------------------------
  // Analytics charts
  // -------------------------------------------------------------------
  // Rendered with local HTML/CSS so the analytics work in Replit and
  // local/offline Flask environments without an external CDN.
  function escapeAttr(value) {
    return escapeHtml(String(value)).replace(/"/g, "&quot;");
  }

  function barChartHTML(items, maxValue, valueSuffix, emptyText) {
    if (!items || items.length === 0) {
      return `<div class="analytics-empty">${escapeHtml(emptyText || "No data available.")}</div>`;
    }
    return `
      <div class="bar-chart">
        ${items.map(item => {
          const value = Number(item.value) || 0;
          const width = maxValue > 0 ? Math.max(2, Math.min(100, (value / maxValue) * 100)) : 0;
          const decimals = Number.isInteger(item.decimals) ? item.decimals : 0;
          return `
            <div class="bar-row">
              <div class="bar-label" title="${escapeAttr(item.label)}">${escapeHtml(item.label)}</div>
              <div class="bar-track">
                <div class="bar-fill ${escapeAttr(item.className || "")}" style="width:${width}%"></div>
              </div>
              <div class="bar-value">${value.toFixed(decimals)}${escapeHtml(valueSuffix || "")}</div>
            </div>
          `;
        }).join("")}
      </div>`;
  }

  function recommendationChartHTML(counts) {
    const order = [
      ["Strongly Recommend", "strong"],
      ["Recommend", "recommend"],
      ["Consider", "consider"],
      ["Reject", "reject"]
    ];
    const total = order.reduce((sum, x) => sum + (counts[x[0]] || 0), 0);

    if (!total) return `<div class="analytics-empty">No recommendation data available.</div>`;

    let current = 0;
    const colors = {
      "Strongly Recommend": "#16a34a",
      "Recommend": "#2563eb",
      "Consider": "#d97706",
      "Reject": "#dc2626"
    };
    const stops = [];

    order.forEach(([label]) => {
      const pct = ((counts[label] || 0) / total) * 100;
      stops.push(`${colors[label]} ${current}% ${current + pct}%`);
      current += pct;
    });

    return `
      <div class="donut-layout">
        <div class="donut-chart" style="background:conic-gradient(${stops.join(",")})">
          <div class="donut-hole"><strong>${total}</strong><span>Candidates</span></div>
        </div>
        <div class="donut-legend">
          ${order.map(([label, cls]) => `
            <div class="legend-row">
              <span class="legend-dot ${cls}"></span>
              <span>${escapeHtml(label)}</span>
              <strong>${counts[label] || 0}</strong>
            </div>
          `).join("")}
        </div>
      </div>`;
  }

  function renderCharts(data) {
    const candidates = data.candidates || [];

    // 1. Candidate Score Comparison
    const scoreItems = candidates.map(c => ({
      label: c.name || "Unknown Candidate",
      value: Number(c.scores.overall) || 0,
      decimals: 1,
      className: "score-fill"
    }));
    document.getElementById("scoreChart").innerHTML =
      barChartHTML(scoreItems, 100, "%", "No candidate scores available.");

    // 2. Skill Match Comparison
    const skillItems = candidates.map(c => ({
      label: c.name || "Unknown Candidate",
      value: Number(c.scores.skill_match_percent) || 0,
      decimals: 1,
      className: "skill-fill"
    }));
    document.getElementById("skillChart").innerHTML =
      barChartHTML(skillItems, 100, "%", "No skill-match data available.");

    // 3. Recommendation Distribution
    const recCounts = {
      "Strongly Recommend": 0,
      "Recommend": 0,
      "Consider": 0,
      "Reject": 0
    };
    candidates.forEach(c => {
      const rec = c.scores && c.scores.recommendation;
      if (Object.prototype.hasOwnProperty.call(recCounts, rec)) recCounts[rec]++;
    });
    document.getElementById("recChart").innerHTML = recommendationChartHTML(recCounts);

    // 4. Top Required Skills Coverage
    const requiredSkills = (data.jd_analysis && data.jd_analysis.required_skills) || [];
    const reqItems = requiredSkills.map(skill => {
      const matched = candidates.filter(c =>
        (c.scores.matched_required_skills || []).some(s =>
          String(s).toLowerCase() === String(skill).toLowerCase()
        )
      ).length;
      return {
        label: skill,
        value: candidates.length ? (matched / candidates.length) * 100 : 0,
        decimals: 0,
        className: "required-fill"
      };
    }).sort((a, b) => b.value - a.value).slice(0, 8);

    document.getElementById("reqSkillChart").innerHTML =
      barChartHTML(reqItems, 100, "%", "No required skills were detected in the Job Description.");

    // 5. Most Common Missing Skills
    const missingCounts = {};
    candidates.forEach(c => {
      (c.scores.missing_required_skills || []).forEach(skill => {
        const key = String(skill);
        missingCounts[key] = (missingCounts[key] || 0) + 1;
      });
    });

    const missingItems = Object.entries(missingCounts)
      .map(([skill, count]) => ({
        label: skill,
        value: count,
        decimals: 0,
        className: "missing-fill"
      }))
      .sort((a, b) => b.value - a.value)
      .slice(0, 8);

    document.getElementById("missingChart").innerHTML =
      barChartHTML(missingItems, Math.max(1, candidates.length), " candidates", "No missing required skills were identified.");
  }

  // -------------------------------------------------------------------
  // Candidate detail modal
  // -------------------------------------------------------------------
  function openCandidate(id) {
    const c = lastResults.candidates.find((x) => x.id === id);
    if (!c) return;
    const s = c.scores;

    document.getElementById("modalCandidateName").textContent = c.name;
    document.getElementById("modalCandidateSub").innerHTML =
      `Rank #${c.rank} &nbsp;•&nbsp; <span class="badge ${recBadgeClass(s.recommendation)}">${s.recommendation}</span> &nbsp;•&nbsp; Overall Score: <strong style="color:${scoreColor(s.overall)}">${s.overall}</strong>`;

    document.getElementById("modalBody").innerHTML = `
      <div class="detail-grid">
        <div><div class="dg-label">Email</div>${escapeHtml(c.email)}</div>
        <div><div class="dg-label">Phone</div>${escapeHtml(c.phone)}</div>
        <div><div class="dg-label">Location</div>${escapeHtml(c.location)}</div>
        <div><div class="dg-label">Education</div>${escapeHtml(c.education_display)}</div>
        <div><div class="dg-label">Experience</div>${escapeHtml(c.experience_display)}</div>
        <div><div class="dg-label">File</div>${escapeHtml(c.file_name)} (${c.file_type})</div>
      </div>

      <div class="section-block">
        <h4>Score Breakdown</h4>
        ${Object.entries(s.breakdown).map(([key, b]) => `
          <div class="score-breakdown-row">
            <span>${key.replace(/_/g, " ")}</span>
            <span><strong>${b.points}</strong> / ${b.max}</span>
          </div>`).join("")}
      </div>

      <div class="section-block">
        <h4>Strengths</h4>
        <ul>${s.strengths.map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul>
      </div>

      <div class="section-block">
        <h4>Matched Required Skills</h4>
        <div class="tag-list">${s.matched_required_skills.map((x) => `<span class="tag">${escapeHtml(x)}</span>`).join("") || "<em>None</em>"}</div>
      </div>

      <div class="section-block">
        <h4>Missing Required Skills</h4>
        <div class="tag-list">${s.missing_required_skills.map((x) => `<span class="tag missing">${escapeHtml(x)}</span>`).join("") || "<em>None</em>"}</div>
      </div>

      <div class="section-block">
        <h4>Technical Skills (from resume)</h4>
        <div class="tag-list">${c.technical_skills.map((x) => `<span class="tag">${escapeHtml(x)}</span>`).join("") || "<em>Not Found</em>"}</div>
      </div>

      <div class="section-block">
        <h4>Projects</h4>
        <ul>${c.projects.map((x) => `<li>${escapeHtml(x)}</li>`).join("") || "<li>Not Found</li>"}</ul>
      </div>

      <div class="section-block">
        <h4>Certifications</h4>
        <ul>${c.certifications.map((x) => `<li>${escapeHtml(x)}</li>`).join("") || "<li>Not Found</li>"}</ul>
      </div>

      <div class="section-block">
        <h4>Ranking Explanation</h4>
        <p>${escapeHtml(s.ranking_reason)}</p>
      </div>
    `;

    document.getElementById("candidateModal").classList.add("show");
  }
  window.__openCandidate = openCandidate;

  document.getElementById("modalClose").addEventListener("click", () => {
    document.getElementById("candidateModal").classList.remove("show");
  });
  document.getElementById("candidateModal").addEventListener("click", (e) => {
    if (e.target.id === "candidateModal") e.currentTarget.classList.remove("show");
  });

  // -------------------------------------------------------------------
  // Exports
  // -------------------------------------------------------------------
  document.getElementById("downloadJsonBtn").addEventListener("click", () => {
    window.location.href = "/download/json";
  });
  document.getElementById("downloadCsvBtn").addEventListener("click", () => {
    window.location.href = "/download/csv";
  });
  document.getElementById("printBtn").addEventListener("click", () => {
    window.print();
  });

  updateAnalyzeButton();
})();
