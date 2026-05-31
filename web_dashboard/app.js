/* ═══════════════════════════════════════════════════════════════
   AgentShield — Dashboard Controller
   Handles: API polling, Chart.js rendering, view switching,
            event filtering, policy editing, toast notifications.
   ═══════════════════════════════════════════════════════════════ */

// ─── CONFIG ──────────────────────────────────────────────────────
const CONFIG = {
  apiBase: window.location.hostname === '' || window.location.protocol === 'file:'
    ? 'http://localhost:8340/api'
    : `${window.location.origin}/api`,
  pollInterval: 5000,       // 5 seconds
  eventPageSize: 50,
  maxRecentEvents: 10,
  chartColors: {
    allow:    { bg: 'hsla(155, 75%, 50%, 0.15)', border: 'hsl(155, 75%, 50%)' },
    deny:     { bg: 'hsla(0, 80%, 60%, 0.15)', border: 'hsl(0, 80%, 60%)' },
    escalate: { bg: 'hsla(38, 95%, 55%, 0.15)', border: 'hsl(38, 95%, 55%)' },
    accent:   { bg: 'hsla(185, 100%, 55%, 0.15)', border: 'hsl(185, 100%, 55%)' },
  },
};

// ─── STATE ───────────────────────────────────────────────────────
const state = {
  currentView: 'overview',
  eventPage: 1,
  totalEvents: 0,
  pollTimer: null,
  uptimeTimer: null,
  serverUptime: 0,
  charts: {},
  lastEventCount: 0,
};

// ─── INIT ────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Show loading screen, then reveal app
  setTimeout(() => {
    document.getElementById('loadingScreen').classList.add('hidden');
    document.getElementById('app').style.opacity = '1';
    init();
  }, 2000);
});

async function init() {
  setupCharts();
  renderOwaspGrid();
  await refreshAll();
  startPolling();
  startUptimeCounter();
  updateEditorGutter();

  // Editor gutter sync
  const editor = document.getElementById('policyEditor');
  if (editor) {
    editor.addEventListener('input', updateEditorGutter);
    editor.addEventListener('scroll', syncGutterScroll);
  }
}

// ─── API LAYER ───────────────────────────────────────────────────
async function apiFetch(endpoint, options = {}) {
  try {
    const res = await fetch(`${CONFIG.apiBase}${endpoint}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return await res.json();
  } catch (err) {
    if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
      updateSystemStatus(false);
    }
    throw err;
  }
}

// ─── POLLING ─────────────────────────────────────────────────────
function startPolling() {
  state.pollTimer = setInterval(refreshAll, CONFIG.pollInterval);
}

async function refreshAll() {
  const spinner = document.querySelector('.spin-icon');
  spinner?.classList.add('active');

  try {
    await Promise.allSettled([
      refreshStats(),
      refreshRecentEvents(),
      refreshTimeseries(),
      refreshThreats(),
    ]);
    updateSystemStatus(true);
    updateLastRefresh();
  } catch (_) {
    // Individual handlers manage their own errors
  }

  setTimeout(() => spinner?.classList.remove('active'), 600);
}

// ─── STATS ───────────────────────────────────────────────────────
async function refreshStats() {
  try {
    const stats = await apiFetch('/stats');

    animateValue('statTotal', stats.total_validations);
    animateValue('statAllowed', stats.allowed);
    animateValue('statDenied', stats.denied);
    animateValue('statEscalated', stats.escalated);
    animateValue('statLatency', stats.avg_latency_ms);
    animateValue('statDetection', stats.detection_rate);

    state.serverUptime = stats.uptime_seconds;

    // Update bars
    const total = stats.total_validations || 1;
    setBarWidth('allowBar', (stats.allowed / total) * 100);
    setBarWidth('denyBar', (stats.denied / total) * 100);
    setBarWidth('escalateBar', (stats.escalated / total) * 100);

    // Update verdict donut
    updateVerdictChart(stats.allowed, stats.denied, stats.escalated);

    // Badge
    if (stats.denied > state.lastEventCount) {
      const badge = document.getElementById('eventBadge');
      badge.textContent = stats.denied;
      badge.classList.add('visible');
    }
    state.lastEventCount = stats.denied;
  } catch (_) {
    // Server might be down — stats stay at last known
  }
}

// ─── EVENTS ──────────────────────────────────────────────────────
async function refreshRecentEvents() {
  try {
    const data = await apiFetch(`/events?page=1&page_size=${CONFIG.maxRecentEvents}`);
    renderEventsTable('recentEventsBody', data.events, true);
  } catch (_) {}
}

async function loadEvents(page = 1) {
  const verdict = document.getElementById('verdictFilter')?.value || '';
  const risk = document.getElementById('riskFilter')?.value || '';
  const search = document.getElementById('eventSearch')?.value || '';

  let url = `/events?page=${page}&page_size=${CONFIG.eventPageSize}`;
  if (verdict) url += `&verdict=${verdict}`;
  if (risk) url += `&risk_level=${risk}`;
  if (search) url += `&search=${encodeURIComponent(search)}`;

  try {
    const data = await apiFetch(url);
    state.eventPage = page;
    state.totalEvents = data.total_count;
    renderEventsTable('allEventsBody', data.events, false);
    renderPagination(data.total_count, page, CONFIG.eventPageSize);
  } catch (err) {
    showToast(`Failed to load events: ${err.message}`, 'error');
  }
}

// Global hook for filter change
function filterEvents() {
  loadEvents(1);
}

function renderEventsTable(tbodyId, events, isCompact) {
  const tbody = document.getElementById(tbodyId);
  if (!tbody) return;

  if (!events || events.length === 0) {
    const cols = isCompact ? 7 : 9;
    tbody.innerHTML = `<tr class="empty-row"><td colspan="${cols}">No events found</td></tr>`;
    return;
  }

  tbody.innerHTML = events.map((e, i) => {
    const time = formatTime(e.timestamp);
    const verdictClass = `verdict-${e.verdict.toLowerCase()}`;
    const riskClass = `risk-${e.risk_level}`;

    if (isCompact) {
      return `<tr class="new-row" style="animation-delay:${i * 30}ms">
        <td class="mono-text">${time}</td>
        <td>${truncate(e.agent_id, 18)}</td>
        <td>${e.action_type}</td>
        <td><span class="verdict-badge ${verdictClass}">${e.verdict}</span></td>
        <td><span class="risk-badge ${riskClass}">${e.risk_level}</span></td>
        <td class="mono-text">${e.latency_ms}ms</td>
        <td title="${escapeHtml(e.reason)}">${truncate(e.reason, 40)}</td>
      </tr>`;
    }

    return `<tr class="new-row" style="animation-delay:${i * 20}ms">
      <td class="mono-text">${formatTimestamp(e.timestamp)}</td>
      <td>${truncate(e.agent_id, 20)}</td>
      <td>${e.action_type}</td>
      <td><span class="verdict-badge ${verdictClass}">${e.verdict}</span></td>
      <td><span class="risk-badge ${riskClass}">${e.risk_level}</span></td>
      <td class="mono-text">${e.latency_ms}ms</td>
      <td class="mono-text">${e.rule_id || '—'}</td>
      <td>${e.attack_type || '—'}</td>
      <td title="${escapeHtml(e.reason)}">${truncate(e.reason, 35)}</td>
    </tr>`;
  }).join('');
}

function renderPagination(total, currentPage, pageSize) {
  const container = document.getElementById('eventsPagination');
  if (!container) return;

  const totalPages = Math.ceil(total / pageSize);
  if (totalPages <= 1) { container.innerHTML = ''; return; }

  let html = `<button ${currentPage === 1 ? 'disabled' : ''} onclick="loadEvents(${currentPage - 1})">← Prev</button>`;

  const start = Math.max(1, currentPage - 2);
  const end = Math.min(totalPages, currentPage + 2);

  if (start > 1) html += `<button onclick="loadEvents(1)">1</button>`;
  if (start > 2) html += `<button disabled>…</button>`;

  for (let i = start; i <= end; i++) {
    html += `<button class="${i === currentPage ? 'active' : ''}" onclick="loadEvents(${i})">${i}</button>`;
  }

  if (end < totalPages - 1) html += `<button disabled>…</button>`;
  if (end < totalPages) html += `<button onclick="loadEvents(${totalPages})">${totalPages}</button>`;

  html += `<button ${currentPage === totalPages ? 'disabled' : ''} onclick="loadEvents(${currentPage + 1})">Next →</button>`;

  container.innerHTML = html;
}

// ─── CHARTS SETUP ────────────────────────────────────────────────
function setupCharts() {
  // Chart.js global defaults
  Chart.defaults.color = 'hsl(220, 12%, 65%)';
  Chart.defaults.borderColor = 'hsla(222, 30%, 28%, 0.2)';
  Chart.defaults.font.family = "'DM Sans', sans-serif";
  Chart.defaults.font.size = 11;

  // Timeline Chart (Area)
  const timelineCtx = document.getElementById('timelineChart')?.getContext('2d');
  if (timelineCtx) {
    state.charts.timeline = new Chart(timelineCtx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: 'Allowed',
            data: [],
            borderColor: CONFIG.chartColors.allow.border,
            backgroundColor: CONFIG.chartColors.allow.bg,
            fill: true,
            tension: 0.4,
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 4,
          },
          {
            label: 'Denied',
            data: [],
            borderColor: CONFIG.chartColors.deny.border,
            backgroundColor: CONFIG.chartColors.deny.bg,
            fill: true,
            tension: 0.4,
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 4,
          },
          {
            label: 'Escalated',
            data: [],
            borderColor: CONFIG.chartColors.escalate.border,
            backgroundColor: CONFIG.chartColors.escalate.bg,
            fill: true,
            tension: 0.4,
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        scales: {
          x: {
            grid: { display: false },
            ticks: { maxTicksLimit: 8, font: { family: "'JetBrains Mono', monospace", size: 10 } },
          },
          y: {
            beginAtZero: true,
            grid: { color: 'hsla(222, 30%, 28%, 0.15)' },
            ticks: { font: { family: "'JetBrains Mono', monospace", size: 10 } },
          },
        },
        plugins: {
          legend: {
            position: 'top',
            align: 'end',
            labels: {
              usePointStyle: true,
              pointStyle: 'circle',
              boxWidth: 6,
              padding: 16,
              font: { size: 11, family: "'DM Sans', sans-serif" },
            },
          },
          tooltip: {
            backgroundColor: 'hsl(222, 24%, 12%)',
            borderColor: 'hsla(222, 30%, 28%, 0.5)',
            borderWidth: 1,
            titleFont: { family: "'Outfit', sans-serif", weight: 600 },
            bodyFont: { family: "'JetBrains Mono', monospace", size: 11 },
            padding: 12,
            cornerRadius: 8,
          },
        },
      },
    });
  }

  // Verdict Donut
  const verdictCtx = document.getElementById('verdictChart')?.getContext('2d');
  if (verdictCtx) {
    state.charts.verdict = new Chart(verdictCtx, {
      type: 'doughnut',
      data: {
        labels: ['Allowed', 'Denied', 'Escalated'],
        datasets: [{
          data: [0, 0, 0],
          backgroundColor: [
            CONFIG.chartColors.allow.border,
            CONFIG.chartColors.deny.border,
            CONFIG.chartColors.escalate.border,
          ],
          borderColor: 'hsl(222, 24%, 9%)',
          borderWidth: 3,
          hoverOffset: 6,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '65%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              usePointStyle: true,
              pointStyle: 'circle',
              boxWidth: 6,
              padding: 16,
              font: { size: 11 },
            },
          },
          tooltip: {
            backgroundColor: 'hsl(222, 24%, 12%)',
            borderColor: 'hsla(222, 30%, 28%, 0.5)',
            borderWidth: 1,
            padding: 10,
            cornerRadius: 8,
            bodyFont: { family: "'JetBrains Mono', monospace" },
          },
        },
      },
    });
  }

  // Threat Radar
  const radarCtx = document.getElementById('threatRadarChart')?.getContext('2d');
  if (radarCtx) {
    state.charts.threatRadar = new Chart(radarCtx, {
      type: 'radar',
      data: {
        labels: [
          'Injection', 'Tool Misuse', 'Privilege Esc.', 'Data Exfil.',
          'Goal Hijack', 'Chain Overflow', 'Memory Poison', 'Credential Leak',
        ],
        datasets: [{
          label: 'Threat Count',
          data: [0, 0, 0, 0, 0, 0, 0, 0],
          borderColor: CONFIG.chartColors.deny.border,
          backgroundColor: CONFIG.chartColors.deny.bg,
          borderWidth: 2,
          pointBackgroundColor: CONFIG.chartColors.deny.border,
          pointRadius: 3,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            beginAtZero: true,
            grid: { color: 'hsla(222, 30%, 28%, 0.2)' },
            angleLines: { color: 'hsla(222, 30%, 28%, 0.15)' },
            pointLabels: {
              font: { family: "'DM Sans', sans-serif", size: 10 },
              color: 'hsl(220, 12%, 65%)',
            },
            ticks: { display: false },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: 'hsl(222, 24%, 12%)',
            borderColor: 'hsla(222, 30%, 28%, 0.5)',
            borderWidth: 1,
            cornerRadius: 8,
          },
        },
      },
    });
  }

  // Threat Bar
  const barCtx = document.getElementById('threatBarChart')?.getContext('2d');
  if (barCtx) {
    state.charts.threatBar = new Chart(barCtx, {
      type: 'bar',
      data: {
        labels: [],
        datasets: [{
          label: 'Occurrences',
          data: [],
          backgroundColor: CONFIG.chartColors.accent.bg,
          borderColor: CONFIG.chartColors.accent.border,
          borderWidth: 1,
          borderRadius: 4,
          barThickness: 24,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y',
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: 'hsla(222, 30%, 28%, 0.15)' },
            ticks: { font: { family: "'JetBrains Mono', monospace", size: 10 } },
          },
          y: {
            grid: { display: false },
            ticks: { font: { family: "'DM Sans', sans-serif", size: 11 } },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: 'hsl(222, 24%, 12%)',
            cornerRadius: 8,
          },
        },
      },
    });
  }
}

// ─── CHART UPDATES ───────────────────────────────────────────────
function updateVerdictChart(allowed, denied, escalated) {
  const chart = state.charts.verdict;
  if (!chart) return;
  chart.data.datasets[0].data = [allowed, denied, escalated];
  chart.update('none');
}

async function refreshTimeseries(buckets = 24) {
  try {
    const data = await apiFetch(`/timeseries?buckets=${buckets}`);
    const chart = state.charts.timeline;
    if (!chart || !data.length) return;

    chart.data.labels = data.map(d => formatTimeShort(d.timestamp));
    chart.data.datasets[0].data = data.map(d => d.allowed);
    chart.data.datasets[1].data = data.map(d => d.denied);
    chart.data.datasets[2].data = data.map(d => d.escalated);
    chart.update('none');
  } catch (_) {}
}

async function refreshThreats() {
  try {
    const data = await apiFetch('/threats');

    // Radar
    const radarChart = state.charts.threatRadar;
    if (radarChart) {
      radarChart.data.datasets[0].data = [
        data.prompt_injection || 0,
        data.tool_misuse || 0,
        data.privilege_escalation || 0,
        data.data_exfiltration || 0,
        data.goal_hijacking || 0,
        data.chain_overflow || 0,
        data.memory_poisoning || 0,
        data.credential_leak || 0,
      ];
      radarChart.update('none');
    }

    // Bar
    const barChart = state.charts.threatBar;
    if (barChart) {
      const sorted = Object.entries(data)
        .filter(([k]) => k !== 'unknown')
        .sort((a, b) => b[1] - a[1])
        .filter(([, v]) => v > 0);

      barChart.data.labels = sorted.map(([k]) => formatLabel(k));
      barChart.data.datasets[0].data = sorted.map(([, v]) => v);
      barChart.update('none');
    }
  } catch (_) {}
}

function setTimeRange(hours, btn) {
  // Update chip UI
  btn.parentElement.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  btn.classList.add('active');
  refreshTimeseries(hours);
}

// ─── OWASP GRID ──────────────────────────────────────────────────
function renderOwaspGrid() {
  const grid = document.getElementById('owaspGrid');
  if (!grid) return;

  const owasp = [
    { id: 'ASI01', name: 'Agent Behavior Hijacking', agent: 'InjectionDetector', method: 'Prompt injection patterns, goal drift' },
    { id: 'ASI02', name: 'Tool Misuse & Exploitation', agent: 'ActionValidator', method: 'Tool allowlisting, param validation' },
    { id: 'ASI03', name: 'Privilege & Access Overreach', agent: 'PolicyGuard', method: 'Capability enforcement, least-privilege' },
    { id: 'ASI04', name: 'Identity & Credential Abuse', agent: 'PolicyGuard', method: 'Agent identity verification, scope' },
    { id: 'ASI05', name: 'Inadequate Sandboxing', agent: 'ActionValidator', method: 'File/network access, resource scoping' },
    { id: 'ASI06', name: 'Memory & Context Poisoning', agent: 'InjectionDetector', method: 'Cross-session validation, memory hygiene' },
    { id: 'ASI07', name: 'Rogue Agent Behavior', agent: 'Orchestrator', method: 'Multi-agent consensus, anomaly detection' },
    { id: 'ASI08', name: 'Uncontrolled Cascading', agent: 'ActionValidator', method: 'Chain-depth limits, recursion guards' },
    { id: 'ASI09', name: 'Operational Misalignment', agent: 'PolicyGuard', method: 'Business rule compliance, output validation' },
    { id: 'ASI10', name: 'Insufficient Logging', agent: 'AuditTracer', method: 'Immutable audit trail, real-time alerting' },
  ];

  grid.innerHTML = owasp.map(item => `
    <div class="owasp-card covered">
      <div class="owasp-id">${item.id}</div>
      <div class="owasp-name">${item.name}</div>
      <div class="owasp-agent">Agent: <strong>${item.agent}</strong></div>
      <div style="font-size:0.72rem;color:var(--text-muted);margin-top:4px">${item.method}</div>
      <span class="owasp-status active">COVERED</span>
    </div>
  `).join('');
}

// ─── POLICY EDITOR ───────────────────────────────────────────────
async function loadPolicies() {
  try {
    const data = await apiFetch('/policies');
    const editor = document.getElementById('policyEditor');
    if (editor) {
      editor.value = data.content;
      updateEditorGutter();
      setEditorStatus('Loaded', 'ready');
    }
  } catch (err) {
    setEditorStatus(`Error: ${err.message}`, 'error');
    showToast(`Failed to load policies: ${err.message}`, 'error');
  }
}

async function savePolicies() {
  const editor = document.getElementById('policyEditor');
  if (!editor) return;

  const content = editor.value;
  setEditorStatus('Saving…', 'saving');

  try {
    const result = await apiFetch('/policies', {
      method: 'POST',
      body: JSON.stringify({ content }),
    });
    setEditorStatus(`Saved — ${result.rules_count} rules active`, 'ready');
    showToast(`Policy saved: ${result.rules_count} rules active`, 'success');
  } catch (err) {
    setEditorStatus(`Error: ${err.message}`, 'error');
    showToast(`Save failed: ${err.message}`, 'error');
  }
}

function setEditorStatus(text, statusClass) {
  const container = document.getElementById('editorStatus');
  const textEl = document.getElementById('editorStatusText');
  if (container) {
    container.className = `editor-status ${statusClass}`;
  }
  if (textEl) {
    textEl.textContent = text;
  }
}

// Helper to count lines and sync scroll
function updateEditorGutter() {
  const editor = document.getElementById('policyEditor');
  const gutter = document.getElementById('editorGutter');
  if (!editor || !gutter) return;

  const lines = editor.value.split('\n').length;
  gutter.innerHTML = Array.from({ length: lines }, (_, i) => i + 1).join('<br>');
}

function syncGutterScroll() {
  const editor = document.getElementById('policyEditor');
  const gutter = document.getElementById('editorGutter');
  if (editor && gutter) {
    gutter.scrollTop = editor.scrollTop;
  }
}

// ─── SYSTEM HEALTH ───────────────────────────────────────────────
async function loadSystemHealth() {
  try {
    const data = await apiFetch('/health');

    const healthList = document.getElementById('healthList');
    if (healthList) {
      const components = data.components || {};
      healthList.innerHTML = Object.entries(components).map(([name, ok]) => `
        <div class="health-item">
          <span class="health-label">${formatLabel(name)}</span>
          <span class="health-value">
            <span class="health-dot ${ok ? 'ok' : 'fail'}"></span>
            ${ok ? 'Operational' : 'Offline'}
          </span>
        </div>
      `).join('');
    }

    const infoList = document.getElementById('systemInfo');
    if (infoList) {
      infoList.innerHTML = `
        <div class="info-item">
          <span class="info-label">Status</span>
          <span class="info-value">${data.status}</span>
        </div>
        <div class="info-item">
          <span class="info-label">Uptime</span>
          <span class="info-value">${formatUptime(data.uptime_seconds)}</span>
        </div>
        <div class="info-item">
          <span class="info-label">Disk Free</span>
          <span class="info-value">${data.disk_free_gb} GB</span>
        </div>
        <div class="info-item">
          <span class="info-label">API Endpoint</span>
          <span class="info-value">${CONFIG.apiBase}</span>
        </div>
        <div class="info-item">
          <span class="info-label">MCP Transport</span>
          <span class="info-value">SSE (port 8340)</span>
        </div>
      `;
    }
  } catch (err) {
    showToast(`Health check failed: ${err.message}`, 'warning');
  }
}

// ─── VIEW SWITCHING ──────────────────────────────────────────────
function switchView(viewName) {
  state.currentView = viewName;

  // Update nav
  document.querySelectorAll('.nav-item').forEach(item => {
    item.classList.toggle('active', item.dataset.view === viewName);
  });

  // Update views
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  const target = document.getElementById(`view-${viewName}`);
  if (target) target.classList.add('active');

  // Update title
  const titles = {
    overview: 'Overview',
    events: 'Live Events',
    threats: 'Threat Intelligence',
    policies: 'Policy Configuration',
    system: 'System Health',
  };
  document.getElementById('pageTitle').textContent = titles[viewName] || viewName;

  // View-specific data loads
  if (viewName === 'events') loadEvents(1);
  if (viewName === 'policies') loadPolicies();
  if (viewName === 'system') loadSystemHealth();

  // Close mobile sidebar
  document.getElementById('sidebar')?.classList.remove('open');
}

function toggleSidebar() {
  document.getElementById('sidebar')?.classList.toggle('open');
}

// ─── SYSTEM STATUS ───────────────────────────────────────────────
function updateSystemStatus(isOnline) {
  const el = document.getElementById('systemStatus');
  if (!el) return;

  const dot = el.querySelector('.status-dot');
  const label = el.querySelector('span:last-child');

  if (isOnline) {
    dot.style.background = 'var(--allow)';
    dot.className = 'status-dot pulse';
    label.textContent = 'Guardian Active';
    el.style.color = 'var(--allow)';
  } else {
    dot.style.background = 'var(--deny)';
    dot.className = 'status-dot';
    label.textContent = 'Disconnected';
    el.style.color = 'var(--deny)';
  }
}

// ─── UPTIME COUNTER ──────────────────────────────────────────────
function startUptimeCounter() {
  state.uptimeTimer = setInterval(() => {
    state.serverUptime += 1;
    const el = document.getElementById('uptimeValue');
    if (el) el.textContent = formatUptime(state.serverUptime);
  }, 1000);
}

// ─── TOAST NOTIFICATIONS ─────────────────────────────────────────
function showToast(message, type = 'info', duration = 4000) {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add('exiting');
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// ─── UTILITIES ───────────────────────────────────────────────────
function animateValue(elementId, targetValue) {
  const el = document.getElementById(elementId);
  if (!el) return;

  const isFloat = !Number.isInteger(targetValue);
  const formatted = isFloat ? targetValue.toFixed(1) : targetValue.toLocaleString();
  el.textContent = formatted;
}

function setBarWidth(elementId, percent) {
  const el = document.getElementById(elementId);
  if (el) el.style.width = `${Math.min(100, percent)}%`;
}

function formatTime(isoStr) {
  if (!isoStr) return '—';
  try {
    const d = new Date(isoStr);
    return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch { return '—'; }
}

function formatTimestamp(isoStr) {
  if (!isoStr) return '—';
  try {
    const d = new Date(isoStr);
    return d.toLocaleString('en-GB', {
      month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
    });
  } catch { return '—'; }
}

function formatTimeShort(isoStr) {
  if (!isoStr) return '';
  try {
    const d = new Date(isoStr);
    return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
}

function formatUptime(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

function formatLabel(str) {
  return str.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function truncate(str, len) {
  if (!str) return '—';
  return str.length > len ? str.slice(0, len) + '…' : str;
}

function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function updateLastRefresh() {
  const el = document.getElementById('lastRefresh');
  if (el) el.textContent = 'Just now';
}

// ─── KEYBOARD SHORTCUTS ──────────────────────────────────────────
document.addEventListener('keydown', (e) => {
  // Ctrl/Cmd + S in policy editor
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    if (state.currentView === 'policies') {
      e.preventDefault();
      savePolicies();
    }
  }

  // 1-5 for view switching
  if (!e.ctrlKey && !e.metaKey && !e.altKey) {
    const target = e.target;
    if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT') return;

    const viewMap = { '1': 'overview', '2': 'events', '3': 'threats', '4': 'policies', '5': 'system' };
    if (viewMap[e.key]) switchView(viewMap[e.key]);
  }
});
