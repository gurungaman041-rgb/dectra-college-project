const API_BASE = '/api/v1';

class CopyShieldAPI {
  constructor() {
    this.token = localStorage.getItem('copyshield_token') || null;
    this.currentUser = JSON.parse(localStorage.getItem('copyshield_user') || 'null');
  }

  async ensureAuthenticated() {
    if (this.token && this.currentUser) {
      return this.currentUser;
    }
    // Auto login demo account
    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: 'demo@copyshield.ai',
          password: 'CopyShield2026!'
        })
      });
      if (res.ok) {
        const data = await res.json();
        this.setAuth(data.access_token, data.user);
        return data.user;
      }
    } catch (e) {
      console.warn("Auto-login fallback error:", e);
    }
    return null;
  }

  setAuth(token, user) {
    this.token = token;
    this.currentUser = user;
    localStorage.setItem('copyshield_token', token);
    localStorage.setItem('copyshield_user', JSON.stringify(user));
  }

  getHeaders(isMultipart = false) {
    const headers = {};
    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }
    if (!isMultipart) {
      headers['Content-Type'] = 'application/json';
    }
    return headers;
  }

  async request(endpoint, options = {}) {
    await this.ensureAuthenticated();
    const isMultipart = options.body instanceof FormData;
    const headers = { ...this.getHeaders(isMultipart), ...(options.headers || {}) };
    
    let response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers
    });

    if (response.status === 401) {
      localStorage.removeItem('copyshield_token');
      localStorage.removeItem('copyshield_user');
      this.token = null;
      this.currentUser = null;
      await this.ensureAuthenticated();
      const retryHeaders = { ...this.getHeaders(isMultipart), ...(options.headers || {}) };
      response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers: retryHeaders
      });
    }

    if (!response.ok) {
      let errorMsg = `HTTP Error ${response.status}`;
      try {
        const errJson = await response.json();
        errorMsg = errJson.detail || errorMsg;
      } catch (e) {}
      throw new Error(errorMsg);
    }

    return response.json();
  }

  // Dashboard Stats
  async getStats() {
    return this.request('/stats');
  }

  // Assets
  async uploadAsset(formData) {
    return this.request('/assets/upload', {
      method: 'POST',
      body: formData
    });
  }

  async pasteTextAsset(title, content, isRegistered = false, claimType = 'author', regId = null) {
    return this.request('/assets/paste-text', {
      method: 'POST',
      body: JSON.stringify({
        title,
        content,
        is_registered_work: isRegistered,
        claim_type: claimType,
        registration_identifier: regId
      })
    });
  }

  async fetchUrlAsset(url, isRegistered = false, claimType = 'author') {
    return this.request('/assets/fetch-url', {
      method: 'POST',
      body: JSON.stringify({
        url,
        is_registered_work: isRegistered,
        claim_type: claimType
      })
    });
  }

  async listAssets(isRegisteredOnly = false) {
    return this.request(`/assets?is_registered_only=${isRegisteredOnly}`);
  }

  async registerClaim(assetId, claimData) {
    return this.request(`/assets/${assetId}/register-claim`, {
      method: 'POST',
      body: JSON.stringify(claimData)
    });
  }

  // Scans with Asynchronous Polling
  async executeScan(assetId, scanMode = 'inbound_detection') {
    const initial = await this.request('/scans/execute', {
      method: 'POST',
      body: JSON.stringify({ asset_id: assetId, scan_mode: scanMode })
    });

    if (initial.status === 'completed' || initial.status === 'failed') {
      return initial;
    }

    // Poll until background processing completes
    const scanId = initial.id;
    for (let i = 0; i < 30; i++) {
      await new Promise(r => setTimeout(r, 1000));
      const updated = await this.getScan(scanId);
      if (updated.status === 'completed' || updated.status === 'failed') {
        return updated;
      }
    }
    return initial;
  }

  async listScans() {
    return this.request('/scans');
  }

  async getScan(scanId) {
    return this.request(`/scans/${scanId}`);
  }

  // Human Review & Adjudication Center
  async getPendingReviews() {
    return this.request('/scans/pending-reviews');
  }

  async submitReview(scanId, verdict, reviewerNotes) {
    return this.request(`/scans/${scanId}/review`, {
      method: 'POST',
      body: JSON.stringify({ verdict, reviewer_notes: reviewerNotes })
    });
  }

  // Evidence Verification & Forensic Dossier
  async getEvidenceDossier(scanId) {
    return this.request(`/evidence/${scanId}/dossier`);
  }

  async generateDMCANotice(scanId, options = {}) {
    return this.request(`/evidence/${scanId}/generate-dmca-notice`, {
      method: 'POST',
      body: JSON.stringify(options)
    });
  }

  async verifyCode(code) {
    const res = await fetch(`${API_BASE}/evidence/verify-code/${encodeURIComponent(code)}`);
    return res.json();
  }

  async verifyPackageFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/evidence/verify-package-file`, {
      method: 'POST',
      body: formData
    });
    return res.json();
  }

  // Monitoring
  async listMonitoringJobs() {
    return this.request('/monitoring/jobs');
  }

  async createMonitoringJob(assetId) {
    return this.request('/monitoring/jobs', {
      method: 'POST',
      body: JSON.stringify({ asset_id: assetId })
    });
  }

  async runMonitoringNow(jobId) {
    return this.request(`/monitoring/jobs/${jobId}/run-now`, {
      method: 'POST'
    });
  }

  async listAlerts() {
    return this.request('/monitoring/alerts');
  }

  async updateAlert(alertId, status) {
    return this.request(`/monitoring/alerts/${alertId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status })
    });
  }
}

window.api = new CopyShieldAPI();
