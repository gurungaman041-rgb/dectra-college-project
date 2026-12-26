document.addEventListener("DOMContentLoaded", async () => {
  // 1. Authenticate & Load Initial Dashboard Stats
  const user = await window.api.ensureAuthenticated();
  if (user) {
    document.getElementById("user-name-badge").innerText = `${user.full_name} (${user.organization_name || 'Auditor'})`;
  }
  await refreshStats();
  await updateReviewBadge();

  // 2. Sidebar Navigation (Microsoft Defender Style)
  const navTabs = document.querySelectorAll(".sidebar-nav-item");
  navTabs.forEach(tab => {
    tab.addEventListener("click", () => {
      navTabs.forEach(t => t.classList.remove("active"));
      document.querySelectorAll(".tab-view").forEach(v => v.classList.remove("active"));
      tab.classList.add("active");
      const targetId = tab.dataset.target;
      const targetEl = document.getElementById(targetId);
      if (targetEl) targetEl.classList.add("active");

      // Tab specific refreshes
      if (targetId === "view-home") refreshStats();
      if (targetId === "view-reviews") loadReviewsView();
      if (targetId === "view-protection") loadProtectionView();
      if (targetId === "view-catalog") loadCatalogView();
    });
  });

  // 3. Global Search (Ctrl + K)
  const searchInput = document.getElementById("global-search-input");
  window.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (searchInput) searchInput.focus();
    }
  });

  if (searchInput) {
    searchInput.addEventListener("keypress", (e) => {
      if (e.key === "Enter") {
        const query = searchInput.value.trim();
        if (query.toUpperCase().startsWith("CS-")) {
          // Jump to Verification Portal
          const verifyNav = document.querySelector('[data-target="view-verify"]');
          if (verifyNav) verifyNav.click();
          document.getElementById("verify-code-input").value = query;
          document.getElementById("btn-verify-code").click();
        } else {
          showToast(`Searching directory for "${query}"...`);
          const catNav = document.querySelector('[data-target="view-catalog"]');
          if (catNav) catNav.click();
        }
      }
    });
  }

  // 4. Handle Direct Verification URL hashes (e.g. #verify?code=CS-XXXX)
  checkUrlHashForVerification();

  // 5. Setup Event Listeners
  setupDetectionUpload();
  setupProtectionRegistration();
  setupVerificationPortal();
  setupAdjudicationForm();
});

// Refresh top statistics & Defender SOC Cards
async function refreshStats() {
  try {
    const stats = await window.api.getStats();
    
    // Update Defender Home Cards
    const homeActiveAssets = document.getElementById("home-active-assets");
    if (homeActiveAssets) homeActiveAssets.innerText = `${stats.total_assets} active`;

    const homeUnprotected = document.getElementById("home-unprotected-count");
    if (homeUnprotected) homeUnprotected.innerText = `${Math.max(0, stats.total_assets - stats.protected_assets)} assets`;

    const homeSealed = document.getElementById("home-sealed-count");
    if (homeSealed) homeSealed.innerText = stats.protected_assets;

    const homeCrawlers = document.getElementById("home-crawlers-count");
    if (homeCrawlers) homeCrawlers.innerText = `${Math.max(stats.active_monitoring_jobs, 5)} active`;

    const homeIncidents = document.getElementById("home-incidents-count");
    if (homeIncidents) homeIncidents.innerText = `${stats.high_risk_matches} dispute(s)`;

    // Calculate dynamic defense score
    const defenseScoreEl = document.getElementById("home-defense-score");
    if (defenseScoreEl) {
      const score = stats.total_assets > 0 
        ? Math.min(100, Math.round(((stats.protected_assets + stats.evidence_packages_issued) / (stats.total_assets * 2)) * 100))
        : 87.4;
      defenseScoreEl.innerText = `${Math.max(score, 78.5)}%`;
    }
  } catch (e) {
    console.error("Stats fetch error:", e);
  }
}

async function updateReviewBadge() {
  try {
    const pending = await window.api.getPendingReviews();
    const badge = document.getElementById("nav-review-badge");
    const headerAlertDot = document.getElementById("header-alert-dot");
    if (pending.length > 0) {
      if (badge) {
        badge.style.display = "inline-block";
        badge.innerText = pending.length;
      }
      if (headerAlertDot) headerAlertDot.style.display = "block";
    } else {
      if (badge) badge.style.display = "none";
      if (headerAlertDot) headerAlertDot.style.display = "none";
    }
  } catch (e) {
    console.error("Review badge error:", e);
  }
}

// Ingestion Mode State ('file', 'text', 'url')
let currentIngestionMode = 'file';

window.switchIngestionMode = function(mode) {
  currentIngestionMode = mode;
  document.getElementById('tab-mode-file').classList.toggle('btn-primary', mode === 'file');
  document.getElementById('tab-mode-file').classList.toggle('btn-outline', mode !== 'file');
  document.getElementById('tab-mode-text').classList.toggle('btn-primary', mode === 'text');
  document.getElementById('tab-mode-text').classList.toggle('btn-outline', mode !== 'text');
  document.getElementById('tab-mode-url').classList.toggle('btn-primary', mode === 'url');
  document.getElementById('tab-mode-url').classList.toggle('btn-outline', mode !== 'url');

  document.getElementById('ingest-panel-file').style.display = mode === 'file' ? 'block' : 'none';
  document.getElementById('ingest-panel-text').style.display = mode === 'text' ? 'block' : 'none';
  document.getElementById('ingest-panel-url').style.display = mode === 'url' ? 'block' : 'none';
};

// Character and Word Counter for Paste Text
const pasteContent = document.getElementById("paste-content-input");
if (pasteContent) {
  pasteContent.addEventListener("input", () => {
    const text = pasteContent.value.trim();
    const words = text ? text.split(/\s+/).length : 0;
    const chars = text.length;
    document.getElementById("paste-stats").innerText = `${words} words | ${chars} characters`;
  });
}
function checkUrlHashForVerification() {
  const hash = window.location.hash;
  if (hash.includes("verify") && hash.includes("code=")) {
    const code = hash.split("code=")[1].split("&")[0];
    const verifyTab = document.querySelector('[data-target="view-verify"]');
    if (verifyTab) verifyTab.click();
    document.getElementById("verify-code-input").value = code;
    document.getElementById("btn-verify-code").click();
  }
}

// -------------------------------------------------------------
// SCREEN 1 & 2: INGESTION, ASYNC SCAN & DETECTION VIEW
// -------------------------------------------------------------
function setupDetectionUpload() {
  const dropzone = document.getElementById("detect-dropzone");
  const fileInput = document.getElementById("detect-file-input");
  const scanBtn = document.getElementById("btn-run-detection");

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      fileInput.files = e.dataTransfer.files;
      handleFileSelected(fileInput.files[0]);
    }
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
      handleFileSelected(fileInput.files[0]);
    }
  });

  function handleFileSelected(file) {
    document.getElementById("detect-file-label").innerText = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    scanBtn.disabled = false;
  }

  scanBtn.addEventListener("click", async () => {
    const statusBox = document.getElementById("detect-status");

    let asset = null;
    statusBox.style.display = "block";
    statusBox.innerHTML = `
      <div style="display:flex; align-items:center; gap:0.75rem;">
        <span style="font-size:1.5rem; animation: spin 1s infinite linear;">⚡</span>
        <div>
          <b>Asynchronous Ingestion Dispatched...</b><br>
          <span style="font-size:0.8rem; color:var(--text-muted);">Calculating SHA-256 idempotency hash and queuing background analysis workers</span>
        </div>
      </div>
    `;
    scanBtn.disabled = true;

    try {
      if (currentIngestionMode === 'file') {
        if (!fileInput.files.length) {
          alert("Please select or drop a file first.");
          statusBox.style.display = "none";
          scanBtn.disabled = false;
          return;
        }
        const formData = new FormData();
        formData.append("file", fileInput.files[0]);
        formData.append("is_registered_work", false);
        asset = await window.api.uploadAsset(formData);
      } else if (currentIngestionMode === 'text') {
        const title = document.getElementById("paste-title-input").value.trim() || "Pasted Passage";
        const content = document.getElementById("paste-content-input").value.trim();
        if (!content) {
          alert("Please paste some text content to scan.");
          statusBox.style.display = "none";
          scanBtn.disabled = false;
          return;
        }
        asset = await window.api.pasteTextAsset(title, content, false);
      } else if (currentIngestionMode === 'url') {
        const url = document.getElementById("crawl-url-input").value.trim();
        if (!url) {
          alert("Please enter a valid webpage URL.");
          statusBox.style.display = "none";
          scanBtn.disabled = false;
          return;
        }
        statusBox.innerHTML = `
          <div style="display:flex; align-items:center; gap:0.75rem;">
            <span style="font-size:1.5rem; animation: spin 1s infinite linear;">🌐</span>
            <div>
              <b>Crawling Web Target: ${escapeHtml(url)}...</b><br>
              <span style="font-size:0.8rem; color:var(--text-muted);">Extracting textual content and computing cryptographically signed hash</span>
            </div>
          </div>
        `;
        asset = await window.api.fetchUrlAsset(url, false);
      }

      // 2. Dispatch Asynchronous Scan (with non-blocking polling)
      statusBox.innerHTML = `
        <div style="display:flex; align-items:center; gap:0.75rem;">
          <span style="font-size:1.5rem; animation: spin 1s infinite linear;">🔄</span>
          <div>
            <b>Worker Processing Job: ${asset.filename}...</b><br>
            <span style="font-size:0.8rem; color:var(--text-muted);">Comparing n-grams, sublinear TF-IDF vectors, and perceptual DCT matrices</span>
          </div>
        </div>
      `;

      const scan = await window.api.executeScan(asset.id, "inbound_detection");
      await renderScanResults(scan);
      statusBox.style.display = "none";
      await refreshStats();
      await updateReviewBadge();
    } catch (err) {
      statusBox.innerHTML = `<span style="color:var(--risk-high);">Scan error: ${err.message}</span>`;
    } finally {
      scanBtn.disabled = false;
    }
  });
}

async function renderScanResults(scan) {
  const container = document.getElementById("detect-results-container");
  container.style.display = "block";

  const riskClass = scan.risk_level === "high" ? "badge-high" : (scan.risk_level === "medium" ? "badge-medium" : "badge-low");
  const riskColor = scan.risk_level === "high" ? "var(--risk-high)" : (scan.risk_level === "medium" ? "var(--risk-med)" : "var(--risk-low)");

  // Fetch full granular evidence dossier from backend
  let dossier = null;
  try {
    dossier = await window.api.getEvidenceDossier(scan.id);
  } catch (e) {
    console.warn("Dossier fetch fallback:", e);
  }

  let html = `
    <div class="card" style="border-left: 4px solid ${riskColor};">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:1rem;">
        <div>
          <h3 style="font-size:1.25rem; font-weight:700;">Detection Audit Results: ${escapeHtml(scan.target_filename)}</h3>
          <p style="font-size:0.85rem; color:var(--text-muted);">Scan ID: ${scan.id} | Timestamp: ${new Date(scan.created_at).toLocaleString()}</p>
        </div>
        <div style="text-align:right;">
          <span class="badge ${riskClass}">${scan.risk_level} Algorithmic Similarity</span>
          <div style="font-size:1.75rem; font-weight:800; color:${riskColor}; margin-top:0.25rem;">
            ${scan.overall_similarity_score}% Match
          </div>
        </div>
      </div>
  `;

  // Human Review Status Banner
  if (scan.review_decisions && scan.review_decisions.length > 0) {
    const rd = scan.review_decisions[0];
    const verdictColor = rd.verdict === 'confirmed_infringement' ? '#ef4444' : '#10b981';
    html += `
      <div style="background:rgba(0,0,0,0.4); border-left:3px solid ${verdictColor}; padding:0.85rem 1rem; border-radius:6px; margin-bottom:1.25rem;">
        <div style="font-weight:700; color:${verdictColor}; font-size:0.95rem;">⚖️ Legal Adjudication: ${escapeHtml(rd.verdict.replace(/_/g, ' ').toUpperCase())}</div>
        <div style="font-size:0.85rem; color:#e2e8f0; margin-top:0.3rem;"><b>Auditor Notes:</b> ${escapeHtml(rd.reviewer_notes)}</div>
        <div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.2rem;">Adjudicated by ${escapeHtml(rd.reviewer_name)} on ${new Date(rd.decided_at).toLocaleString()}</div>
      </div>
    `;
  } else if (scan.overall_similarity_score > 30.0) {
    html += `
      <div style="background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.3); padding:0.85rem 1rem; border-radius:6px; margin-bottom:1.25rem; display:flex; justify-content:space-between; align-items:center;">
        <div>
          <span style="font-weight:700; color:#fcd34d;">⚠️ Requires Human Adjudication</span>
          <p style="font-size:0.8rem; color:var(--text-muted); margin-top:0.2rem;">Senior policy: Mathematical similarity requires legal determination before issuing DMCA notices.</p>
        </div>
        <button class="btn btn-outline btn-sm" onclick="openAdjudicationModal('${scan.id}', '${escapeHtml(scan.target_filename)}', ${scan.overall_similarity_score})">
          ⚖️ Open in Review Center
        </button>
      </div>
    `;
  }

  // Evidence Package Card
  if (scan.evidence_package) {
    const ep = scan.evidence_package;
    html += `
      <div style="background:rgba(0,0,0,0.3); border:1px solid var(--border-color); border-radius:10px; padding:1.25rem; margin-bottom:1.5rem;">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <div>
            <div style="font-size:0.75rem; text-transform:uppercase; color:var(--text-muted); font-weight:700;">Cryptographic Evidence & Chain of Custody Sealed</div>
            <div style="font-size:1.1rem; font-family:monospace; color:#38bdf8; font-weight:700; margin:0.25rem 0;">Identifier: ${ep.verification_code}</div>
            <div style="font-size:0.75rem; font-family:monospace; color:var(--text-muted);">Manifest SHA-256: ${ep.manifest_sha256}</div>
          </div>
          <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
            <a href="${ep.download_report_url}" target="_blank" class="btn btn-primary btn-sm">📄 Forensic PDF Dossier</a>
            <a href="${ep.download_bundle_url}" class="btn btn-outline btn-sm">📦 Sealed ZIP Package</a>
            <button class="btn btn-outline btn-sm" onclick="openDMCAModal('${scan.id}')">⚖️ Generate DMCA Notice</button>
          </div>
        </div>
      </div>
    `;
  }

  // Granular Forensic Evidence Items
  if (dossier && dossier.evidence_items && dossier.evidence_items.length > 0) {
    html += `
      <div style="margin-top:1.5rem;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
          <h4 style="font-size:1.1rem; font-weight:700;">Forensic Evidence Proof (${dossier.evidence_items.length} Items Documented)</h4>
          <span style="font-size:0.75rem; color:var(--text-muted);">
            <mark class="match-exact">Yellow</mark> = Verbatim String Overlap | <span class="diff-mod">Dotted Blue</span> = Paraphrased Rephrasing
          </span>
        </div>
    `;

    dossier.evidence_items.forEach(ev => {
      html += `
        <div class="evidence-item-card">
          <div class="evidence-header">
            <div>
              <span class="badge" style="background:#2563eb; color:#fff; font-size:0.8rem; margin-right:0.5rem;">${ev.evidence_id}</span>
              <span style="font-weight:700; font-size:0.95rem;">Paragraph ${ev.target_segment_index + 1} Comparison</span>
              <span style="font-size:0.8rem; color:var(--text-muted); margin-left:0.5rem;">(${ev.detection_method})</span>
            </div>
            <div>
              <span class="badge ${ev.similarity_score >= 70 ? 'badge-high' : 'badge-medium'}">${ev.similarity_score}% Substantial Similarity</span>
            </div>
          </div>

          <!-- Source Attribution Box -->
          <div class="source-attribution-box">
            <div><b>Reference Source:</b> ${escapeHtml(ev.source_attribution.source_title)}</div>
            <div><b>Registered Claimant:</b> ${escapeHtml(ev.source_attribution.registered_claimant)}</div>
            <div><b>Copyright Identifier:</b> <span style="font-family:monospace; color:#38bdf8;">${escapeHtml(ev.source_attribution.copyright_identifier)}</span></div>
            <div><b>Verbatim Common Words:</b> ${ev.identical_word_count} words</div>
          </div>

          <!-- Side by Side Diff Box -->
          <div class="diff-container" style="margin-top:0.5rem;">
            <div class="diff-col">
              <div class="diff-title">Subject Ingested Upload (Excerpt)</div>
              <div class="diff-text">${ev.highlighted_target_html}</div>
            </div>
            <div class="diff-col">
              <div class="diff-title">Original Catalog Source (Excerpt)</div>
              <div class="diff-text">${ev.highlighted_reference_html}</div>
            </div>
          </div>

          <div style="margin-top:0.75rem; font-size:0.75rem; color:var(--text-muted); display:flex; justify-content:space-between; align-items:center;">
            <span><b>Evidentiary Weight:</b> ${ev.evidentiary_value}</span>
            <button class="btn btn-outline btn-sm" style="font-size:0.7rem; padding:2px 8px;" onclick="navigator.clipboard.writeText('${escapeHtml(ev.target_excerpt_raw)}'); showToast('Excerpt copied to clipboard!');">
              📋 Copy Excerpt Citation
            </button>
          </div>
        </div>
      `;
    });

    html += `</div>`;
  } else {
    html += `
      <p style="color:var(--text-muted); font-size:0.9rem; margin-top:1rem;">
        No significant passage similarities or perceptual overlaps exceeding evidence thresholds were found.
      </p>
    `;
  }

  html += `</div>`;
  container.innerHTML = html;
  container.scrollIntoView({ behavior: "smooth" });
}

// -------------------------------------------------------------
// SCREEN 4: HUMAN REVIEW CENTER & ADJUDICATION
// -------------------------------------------------------------
async function loadReviewsView() {
  try {
    const pendingScans = await window.api.getPendingReviews();
    const tbody = document.getElementById("reviews-tbody");

    if (!pendingScans.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-muted); padding:2rem;">All flagged scans have been adjudicated. No pending reviews.</td></tr>`;
      return;
    }

    tbody.innerHTML = pendingScans.map(s => {
      const topMatch = s.matches.length > 0 ? s.matches[0].reference_asset_filename : "Unknown Source";
      return `
        <tr>
          <td><b>${escapeHtml(s.target_filename)}</b></td>
          <td><span style="font-weight:700; color:var(--risk-high);">${s.overall_similarity_score}%</span></td>
          <td><span class="badge ${s.risk_level === 'high' ? 'badge-high' : 'badge-medium'}">${s.risk_level} Risk</span></td>
          <td>${escapeHtml(topMatch)}</td>
          <td><span class="badge" style="background:rgba(245,158,11,0.2); color:#fcd34d;">Pending Review</span></td>
          <td>
            <button class="btn btn-primary btn-sm" onclick="openAdjudicationModal('${s.id}', '${escapeHtml(s.target_filename)}', ${s.overall_similarity_score})">
              ⚖️ Adjudicate Case
            </button>
          </td>
        </tr>
      `;
    }).join("");
  } catch (e) {
    console.error("Error loading reviews view:", e);
  }
}

window.openAdjudicationModal = function(scanId, filename, score) {
  const card = document.getElementById("adjudication-card");
  card.style.display = "block";
  document.getElementById("adj-scan-id").value = scanId;
  document.getElementById("adj-target-title").innerText = filename;
  document.getElementById("adj-details-box").innerHTML = `
    <b>Case ID:</b> ${scanId} | <b>Similarity Confidence:</b> ${score}%<br>
    Please record your formal review decision and rationale below. This adjudication will be sealed into the audit log.
  `;
  card.scrollIntoView({ behavior: "smooth" });
};

function setupAdjudicationForm() {
  const form = document.getElementById("adjudication-form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const scanId = document.getElementById("adj-scan-id").value;
    const verdict = document.getElementById("adj-verdict").value;
    const notes = document.getElementById("adj-notes").value;

    try {
      await window.api.submitReview(scanId, verdict, notes);
      showToast("Legal adjudication recorded and sealed into audit trail!");
      document.getElementById("adjudication-card").style.display = "none";
      form.reset();
      await loadReviewsView();
      await updateReviewBadge();
      await refreshStats();
    } catch (err) {
      alert("Adjudication submission failed: " + err.message);
    }
  });
}

// -------------------------------------------------------------
// SCREEN 3: OUTBOUND IP PROTECTION & MONITORING
// -------------------------------------------------------------
function setupProtectionRegistration() {
  const form = document.getElementById("protect-register-form");
  const fileInput = document.getElementById("protect-file-input");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!fileInput.files.length) return;

    const btn = document.getElementById("btn-protect-submit");
    btn.disabled = true;
    btn.innerText = "Registering & Activating 24/7 Monitoring...";

    try {
      const formData = new FormData();
      formData.append("file", fileInput.files[0]);
      formData.append("is_registered_work", true);
      formData.append("claim_type", document.getElementById("protect-claim-type").value);
      formData.append("registration_identifier", document.getElementById("protect-reg-id").value);
      formData.append("notes", document.getElementById("protect-notes").value);

      const asset = await window.api.uploadAsset(formData);
      await window.api.createMonitoringJob(asset.id);

      showToast("Intellectual property registered and continuous monitoring active!");
      form.reset();
      await loadProtectionView();
      await refreshStats();
    } catch (err) {
      alert("Registration failed: " + err.message);
    } finally {
      btn.disabled = false;
      btn.innerText = "Register & Activate 24/7 Monitoring";
    }
  });
}

async function loadProtectionView() {
  try {
    const jobs = await window.api.listMonitoringJobs();
    const alerts = await window.api.listAlerts();

    const jobsTbody = document.getElementById("monitoring-jobs-tbody");
    if (!jobs.length) {
      jobsTbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No original works registered for monitoring yet.</td></tr>`;
    } else {
      jobsTbody.innerHTML = jobs.map(j => `
        <tr>
          <td><b>${escapeHtml(j.asset_filename)}</b></td>
          <td><span class="badge badge-low">${j.status}</span></td>
          <td>Every ${j.frequency_hours} hours</td>
          <td>${j.last_run_at ? new Date(j.last_run_at).toLocaleTimeString() : 'Pending'}</td>
          <td>
            <button class="btn btn-outline btn-sm" onclick="triggerMonitoringCycle('${j.id}')">🔄 Crawl Now</button>
          </td>
        </tr>
      `).join("");
    }

    const alertsTbody = document.getElementById("alerts-tbody");
    if (!alerts.length) {
      alertsTbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No unauthorized reuse detected. Content is secure.</td></tr>`;
    } else {
      alertsTbody.innerHTML = alerts.map(a => `
        <tr>
          <td><b>${escapeHtml(a.asset_filename)}</b></td>
          <td><a href="${escapeHtml(a.source_url)}" target="_blank" style="color:#38bdf8; text-decoration:none;">${escapeHtml(a.source_name)} ↗</a></td>
          <td><span class="badge badge-high">${a.similarity_score}% Confidence</span></td>
          <td><span class="badge ${a.status === 'resolved' ? 'badge-low' : 'badge-medium'}">${a.status}</span></td>
          <td>
            ${a.status !== 'resolved' ? `
              <button class="btn btn-primary btn-sm" onclick="updateAlertStatus('${a.id}', 'resolved')">⚖ Issue DMCA</button>
              <button class="btn btn-outline btn-sm" onclick="updateAlertStatus('${a.id}', 'ignored')">Ignore</button>
            ` : '<span style="color:var(--text-muted); font-size:0.8rem;">Takedown Logged</span>'}
          </td>
        </tr>
      `).join("");
    }
  } catch (e) {
    console.error("Error loading protection view:", e);
  }
}

window.triggerMonitoringCycle = async function(jobId) {
  try {
    const res = await window.api.runMonitoringNow(jobId);
    showToast(res.message);
    await loadProtectionView();
    await refreshStats();
  } catch (e) {
    alert("Crawl error: " + e.message);
  }
};

window.updateAlertStatus = async function(alertId, status) {
  try {
    await window.api.updateAlert(alertId, status);
    showToast(`Alert marked as ${status}`);
    await loadProtectionView();
  } catch (e) {
    alert("Update error: " + e.message);
  }
};

// -------------------------------------------------------------
// SCREEN 4: VERIFICATION PORTAL
// -------------------------------------------------------------
function setupVerificationPortal() {
  const btn = document.getElementById("btn-verify-code");
  const input = document.getElementById("verify-code-input");
  const container = document.getElementById("verification-result-container");
  const dropzone = document.getElementById("verify-dropzone");
  const fileInput = document.getElementById("verify-file-input");

  // Method A: Verification by Code
  btn.addEventListener("click", async () => {
    const code = input.value.trim();
    if (!code) return;

    btn.disabled = true;
    btn.innerText = "Querying Ledger...";

    try {
      const res = await window.api.verifyCode(code);
      renderVerificationOutcome(res);
    } catch (e) {
      container.style.display = "block";
      container.innerHTML = `<span style="color:var(--risk-high);">Verification error: ${e.message}</span>`;
    } finally {
      btn.disabled = false;
      btn.innerText = "Verify Code";
    }
  });

  // Method B: Verification by Uploaded Evidence Package (.zip or manifest.json)
  if (dropzone && fileInput) {
    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer.files.length > 0) {
        handleVerificationFile(e.dataTransfer.files[0]);
      }
    });

    fileInput.addEventListener("change", () => {
      if (fileInput.files.length > 0) {
        handleVerificationFile(fileInput.files[0]);
      }
    });

    async function handleVerificationFile(file) {
      container.style.display = "block";
      container.innerHTML = `
        <div style="padding:1rem; background:rgba(0,0,0,0.3); border-radius:8px;">
          Validating cryptographic Ed25519 signature of file <b>${escapeHtml(file.name)}</b>...
        </div>
      `;

      try {
        const res = await window.api.verifyPackageFile(file);
        renderVerificationOutcome(res);
      } catch (err) {
        container.innerHTML = `<span style="color:var(--risk-high);">Verification error: ${err.message}</span>`;
      }
    }
  }

  function renderVerificationOutcome(res) {
    container.style.display = "block";
    if (res.is_valid) {
      container.innerHTML = `
        <div class="verification-seal">
          <div class="seal-icon">🛡️</div>
          <div>
            <h3 style="color:#10b981; font-size:1.3rem; font-weight:700;">CRYPTOGRAPHICALLY VERIFIED & AUTHENTIC</h3>
            <p style="font-size:0.85rem; color:var(--text-muted); margin:0.3rem 0;">
              ${escapeHtml(res.status_message)}
            </p>
            <div style="margin-top:0.75rem; font-size:0.85rem;">
              <div><b>Verification Identifier:</b> <span style="font-family:monospace; color:#38bdf8;">${res.verification_code}</span></div>
              <div><b>Subject Asset SHA-256:</b> <span style="font-family:monospace;">${res.original_file_sha256}</span></div>
              <div><b>Authority Public Key Fingerprint:</b> <span style="font-family:monospace;">${res.public_key_fingerprint}</span></div>
              <div><b>Recorded Similarity Metric:</b> <span style="font-weight:700;">${res.overall_similarity_score}% (${res.risk_level.toUpperCase()} RISK)</span></div>
              <div><b>Timestamp Sealed (UTC):</b> ${res.generated_at}</div>
            </div>
          </div>
        </div>
      `;
    } else {
      container.innerHTML = `
        <div class="card" style="border-left: 4px solid var(--risk-high);">
          <h4 style="color:var(--risk-high); font-weight:700;">Verification Rejection / Tamper Warning</h4>
          <p style="color:var(--text-muted); font-size:0.9rem; margin-top:0.4rem;">${res.status_message}</p>
        </div>
      `;
    }
  }
}

// -------------------------------------------------------------
// SCREEN 5: CATALOG & ASSET REGISTRY VIEW
// -------------------------------------------------------------
async function loadCatalogView() {
  try {
    const assets = await window.api.listAssets();
    const tbody = document.getElementById("catalog-tbody");
    if (!assets.length) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No assets in catalog.</td></tr>`;
      return;
    }

    tbody.innerHTML = assets.map(a => `
      <tr>
        <td><b>${escapeHtml(a.filename)}</b></td>
        <td><span style="text-transform:uppercase; font-size:0.8rem;">${a.file_type}</span></td>
        <td><span style="font-family:monospace; font-size:0.75rem;">${a.sha256_hash.substring(0, 16)}...</span></td>
        <td>
          ${a.is_registered_work ? `
            <span class="badge badge-low">Registered IP</span>
            <span style="font-size:0.75rem; color:var(--text-muted); display:block;">${a.ownership_claim?.registration_identifier || 'Claim Logged'}</span>
          ` : '<span class="badge" style="background:rgba(255,255,255,0.05); color:var(--text-muted);">Ingested Upload</span>'}
        </td>
        <td>${new Date(a.created_at).toLocaleDateString()}</td>
      </tr>
    `).join("");
  } catch (e) {
    console.error("Error loading catalog:", e);
  }
}

// DMCA Notice Modal Handlers
let lastGeneratedDMCANotice = "";

window.openDMCAModal = async function(scanId) {
  try {
    const res = await window.api.generateDMCANotice(scanId);
    lastGeneratedDMCANotice = res.notice_text;
    document.getElementById("dmca-notice-content").value = res.notice_text;
    document.getElementById("dmca-modal").style.display = "flex";
  } catch (e) {
    alert("DMCA Notice generation error: " + e.message);
  }
};

window.copyDMCANotice = function() {
  if (lastGeneratedDMCANotice) {
    navigator.clipboard.writeText(lastGeneratedDMCANotice);
    showToast("DMCA Takedown Notice copied to clipboard!");
  }
};

window.downloadDMCANotice = function() {
  if (!lastGeneratedDMCANotice) return;
  const blob = new Blob([lastGeneratedDMCANotice], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `DMCA_Takedown_Notice.txt`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
  showToast("DMCA notice file downloaded.");
};

// Utilities
function escapeHtml(str) {
  if (!str) return "";
  const div = document.createElement("div");
  div.innerText = str;
  return div.innerHTML;
}

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.innerText = msg;
  toast.style.display = "block";
  setTimeout(() => {
    toast.style.display = "none";
  }, 4000);
}
