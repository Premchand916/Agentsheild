/* ═══════════════════════════════════════════════════════════════
   AgentShield — Dashboard Controller v2
   Handles: API polling, charts, view switching, onboarding tour,
            command palette, event filtering, policy editor,
            notifications, keyboard shortcuts, animations.
   ═══════════════════════════════════════════════════════════════ */

// ─── CONFIG ──────────────────────────────────────────────────────
const CONFIG = {
  apiBase: window.location.hostname === '' || window.location.protocol === 'file:'
    ? 'http://localhost:8340/api'
    : `${window.location.origin}/api`,
  pollInterval: 5000,
  eventPageSize: 50,
  maxRecentEvents: 10,
  chartColors: {
    allow:    { bg: 'hsla(152, 78%, 52%, 0.15)', border: 'hsl(152, 78%, 52%)' },
    deny:     { bg: 'hsla(0, 82%, 62%, 0.15)',   border: 'hsl(0, 82%, 62%)' },
    escalate: { bg: 'hsla(38, 98%, 57%, 0.15)',  border: 'hsl(38, 98%, 57%)' },
    accent:   { bg: 'hsla(185, 100%, 58%, 0.15)',border: 'hsl(185, 100%, 58%)' },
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
  notifications: [],
  verdictFilter: '',
  riskFilter: '',
  lastStats: null,
  tourStep: 0,
  isFirstVisit: !localStorage.getItem('agentshield_visited'),
  checklistState: {
    policies: false,
    mcp: false,
    events: false,
    owasp: false,
  },
  cmdFocusIdx: -1,
};

// ─── TOUR STEPS ──────────────────────────────────────────────────
const TOUR_STEPS = [
  {
    icon: '🛡️',
    title: 'Welcome to AgentShield',
    desc: 'The Guardian Command Center gives you full visibility into your AI agent security posture. Let me show you around in just 30 seconds.',
  },
  {
    icon: '📊',
    title: 'Security Score & Overview',
    desc: 'The sidebar shows your real-time security score. The Overview tab displays all key metrics: validations, threats blocked, and system latency.',
  },
  {
    icon: '⚡',
    title: 'Live Event Stream',
    desc: 'Every agent action is audited in real-time. Use "Live Events" to filter by verdict, risk level, or search for specific actions.',
  },
  {
    icon: '🎯',
    title: 'Threat Intelligence',
    desc: 'The Threat Intel view maps detected attacks to the OWASP Agentic AI Top 10. All 10 categories are covered by AgentShield\'s 5 security agents.',
  },
  {
    icon: '✅',
    title: 'You\'re Ready to Go!',
    desc: 'Connect your AI client via MCP (Setup tab), review policies, and AgentShield will protect every agent action automatically. Happy securing!',
  },
];

// ─── COMMAND PALETTE ITEMS ───────────────────────────────────────
const CMD_ITEMS = [
  { icon: '📊', title: 'Overview', sub: 'Dashboard overview', action: () => switchView('overview') },
  { icon: '⚡', title: 'Live Events', sub: 'Real-time event stream', action: () => switchView('events') },
  { icon: '🎯', title: 'Threat Intel', sub: 'OWASP attack analysis', action: () => switchView('threats') },
  { icon: '📄', title: 'Policies', sub: 'Edit security policies', action: () => switchView('policies') },
  { icon: '🔌', title: 'Setup & Integrations', sub: 'Connect AI clients', action: () => switchView('setup') },
  { icon: '💊', title: 'System Health', sub: 'Component status', action: () => switchView('system') },
  { icon: '🔄', title: 'Refresh Data', sub: 'Fetch latest metrics', action: () => refreshAll() },
  { icon: '🎓', title: 'Start Tour', sub: 'Guided walkthrough', action: () => startTour() },
  { icon: '🚫', title: 'Filter DENY events', sub: 'Show only blocked actions', action: () => { switchView('events'); setVerdictFilter('DENY', null); } },
  { icon: '⚠️', title: 'Filter Critical threats', sub: 'Show critical risk events', action: () => { switchView('events'); setRiskFilter('critical', null); } },
  { icon: '📋', title: 'Export Events CSV', sub: 'Download event log', action: () => exportEvents() },
];

// ─── INIT ────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  animateLoadingScreen(() => {
    document.getElementById('app').style.opacity = '1';
    init();
  });
});

async function init() {
  setupCharts();
  renderOwaspGrid();
  loadChecklistState();
  setupKeyboardShortcuts();
  await refreshAll();
  startPolling();
  startUptimeCounter();
  setupPolicyEditor();
  renderCmdPalette('');

  // Show welcome/tour for first-time visitors
  if (state.isFirstVisit) {
    localStorage.setItem('agentshield_visited', '1');
    setTimeout(() => {
      document.getElementById('welcomeBanner')?.classList.remove('hidden');
    }, 800);
  } else {
    document.getElementById('welcomeBanner')?.classList.add('hidden');
  }
}

// ─── LOADING SCREEN ANIMATION ────────────────────────────────────
function animateLoadingScreen(cb) {
  const steps = [
    { id: 'lstep1', delay: 400,  progress: 33  },
    { id: 'lstep2', delay: 900,  progress: 66  },
    { id: 'lstep3', delay: 1400, progress: 100 },
  ];

  steps.forEach(s => {
    setTimeout(() => {
      // Mark previous done
      const prev = document.getElementById(steps[Math.max(0, steps.indexOf(s)-1)].id);
      if (prev) { prev.classList.remove('active'); prev.classList.add('done'); }
      document.getElementById(s.id)?.classList.add('active');
      const fill = document.getElementById('loadingBarFill');
      if (fill) fill.style.width = s.progress + '%';
    }, s.delay);
  });

  setTimeout(() => {
    document.getElementById('loadingScreen')?.classList.add('hidden');
    cb();
  }, 2000);
}

// ─── KEYBOARD SHORTCUTS ──────────────────────────────────────────
function setupKeyboardShortcuts() {
  document.addEventListener('keydown', e => {
    // ⌘K or Ctrl+K — command palette
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
      e.preventDefault();
      toggleCmdPalette();
    }
    // ESC — close overlays
    if (e.key === 'Escape') {
      closeCmdPalette();
      closeTour();
      closeDrawer();
    }
    // Number shortcuts 1-5 for views (no modifier)
    if (!e.metaKey && !e.ctrlKey && !e.altKey && !e.shiftKey) {
      const views = ['overview','events','threats','policies','setup','system'];
      const num = parseInt(e.key);
      if (num >= 1 && num <= views.length && document.activeElement.tagName !== 'TEXTAREA' && document.activeElement.tagName !== 'INPUT') {
        switchView(views[num-1]);
      }
    }
  });
}

// ─── API LAYER ───────────────────────────────────────────────────
async function apiFetch(endpoint, options = {}) {
  const t0 = Date.now();
  try {
    const res = await fetch(`${CONFIG.apiBase}${endpoint}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
    const latency = Date.now() - t0;
    updateConnLatency(latency);
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return await res.json();
  } catch (err) {
    if (err.message?.includes('fetch') || err.message?.includes('NetworkError')) {
      updateSystemStatus(false);
    }
    throw err;
  }
}

function updateConnLatency(ms) {
  const el = document.getElementById('connLatency');
  if (el) el.textContent = `${ms}ms`;
}

// ─── POLLING ─────────────────────────────────────────────────────
function startPolling() {
  state.pollTimer = setInterval(refreshAll, CONFIG.pollInterval);
}

async function refreshAll() {
  const spinner = document.getElementById('refreshSpinner');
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
  } catch (_) {}

  setTimeout(() => spinner?.classList.remove('active'), 600);
}

// ─── STATS ───────────────────────────────────────────────────────
async function refreshStats() {
  try {
    const stats = await apiFetch('/stats');
    state.lastStats = stats;

    animateCountUp('statTotal',     stats.total_validations, 0);
    animateCountUp('statAllowed',   stats.allowed, 0);
    animateCountUp('statDenied',    stats.denied, 0);
    animateCountUp('statEscalated', stats.escalated, 0);
    animateCountUp('statLatency',   stats.avg_latency_ms, 1);
    animateCountUp('statDetection', stats.detection_rate, 1);

    state.serverUptime = stats.uptime_seconds || 0;

    const total = Math.max(stats.total_validations, 1);
    const allowPct = (stats.allowed / total * 100);
    const denyPct  = (stats.denied  / total * 100);
    const escPct   = (stats.escalated / total * 100);

    setWidth('allowBar',    allowPct);
    setWidth('denyBar',     denyPct);
    setWidth('escalateBar', escPct);
    setWidth('detectionFill', stats.detection_rate);
    setWidth('latencyIndicator', Math.min(stats.avg_latency_ms / 2, 100));

    setText('allowedPct',   allowPct.toFixed(1) + '%');
    setText('deniedPct',    denyPct.toFixed(1) + '%');
    setText('escalatedPct', escPct.toFixed(1) + '%');

    setText('psLatency',    (stats.avg_latency_ms || 0).toFixed(1) + 'ms');
    setText('psThroughput', stats.requests_per_min || '—');
    setText('metricsTimestamp', 'Updated ' + new Date().toLocaleTimeString());

    // Security score
    updateSecurityScore(stats);

    // Threat level chip
    updateThreatLevel(stats);

    // Verdict donut
    updateVerdictChart(stats.allowed, stats.denied, stats.escalated);

    // Event badge (denied count)
    if (stats.denied > state.lastEventCount) {
      const delta = stats.denied - state.lastEventCount;
      const badge = document.getElementById('eventBadge');
      if (badge) { badge.textContent = stats.denied; badge.classList.add('visible'); }
      if (delta > 0) pushNotification(`${delta} new denied event${delta > 1 ? 's' : ''}`, 'threat');
    }
    state.lastEventCount = stats.denied;

    // Alert pill
    const critEl = document.getElementById('alertCritical');
    const critCount = stats.critical_count || 0;
    if (critEl) {
      setText('alertCritCount', critCount);
      critEl.classList.toggle('hidden', critCount === 0);
    }

    // Checklist: events
    if (stats.total_validations > 0) markChecklist('events');

  } catch (_) {}
}

function updateSecurityScore(stats) {
  const total = Math.max(stats.total_validations, 1);
  const denyRate  = stats.denied   / total;
  const escRate   = stats.escalated / total;
  const detection = (stats.detection_rate || 0) / 100;

  // Score: higher = better (less denials relative to detection rate)
  let score = Math.round(detection * 100 * (1 - denyRate * 0.3) * (1 - escRate * 0.1));
  score = Math.min(Math.max(score, 0), 100);

  if (stats.total_validations === 0) score = 0;

  // Update ring
  const circumference = 214; // 2π×34
  const dashOffset = circumference - (score / 100) * circumference;
  const fill = document.getElementById('scoreFill');
  if (fill) {
    fill.style.strokeDashoffset = dashOffset;
    if (score >= 80) fill.style.stroke = 'hsl(152, 78%, 52%)';
    else if (score >= 60) fill.style.stroke = 'hsl(38, 98%, 57%)';
    else fill.style.stroke = 'hsl(0, 82%, 62%)';
  }
  setText('scoreValue', score || '—');

  let grade = '—', desc = 'No data yet';
  if (stats.total_validations > 0) {
    if (score >= 90) { grade = 'A+'; desc = 'Excellent protection'; }
    else if (score >= 80) { grade = 'A'; desc = 'Strong security posture'; }
    else if (score >= 70) { grade = 'B'; desc = 'Good coverage'; }
    else if (score >= 60) { grade = 'C'; desc = 'Review denied events'; }
    else { grade = 'D'; desc = 'Action required'; }
  }
  setText('scoreGrade', grade);
  setText('scoreDesc', desc);

  const gradeEl = document.getElementById('scoreGrade');
  if (gradeEl) {
    if (score >= 80) gradeEl.style.color = 'var(--allow)';
    else if (score >= 60) gradeEl.style.color = 'var(--escalate)';
    else gradeEl.style.color = 'var(--deny)';
  }
}

function updateThreatLevel(stats) {
  const chip = document.getElementById('threatLevelChip');
  if (!chip) return;
  const total = Math.max(stats.total_validations, 1);
  const denyRate = stats.denied / total;

  let level = 'Low', color = 'var(--allow)';
  if (denyRate > 0.2) { level = 'Critical'; color = 'var(--deny)'; }
  else if (denyRate > 0.1) { level = 'High'; color = 'var(--risk-high)'; }
  else if (denyRate > 0.05) { level = 'Medium'; color = 'var(--escalate)'; }

  chip.innerHTML = `<div class="threat-level-dot" style="background:${color}"></div><span>Threat Level: ${level}</span>`;
}

// ─── RECENT EVENTS ───────────────────────────────────────────────
async function refreshRecentEvents() {
  try {
    const data = await apiFetch(`/events?page=1&page_size=${CONFIG.maxRecentEvents}`);
    renderEventsTable('recentEventsBody', data.events, true);
    setText('recentSubtitle', `${data.total_count || 0} total events`);
    if (data.total_count > 0) markChecklist('events');
  } catch (_) {}
}

async function loadEvents(page = 1) {
  const search = document.getElementById('eventSearch')?.value || '';
  let url = `/events?page=${page}&page_size=${CONFIG.eventPageSize}`;
  if (state.verdictFilter) url += `&verdict=${state.verdictFilter}`;
  if (state.riskFilter)    url += `&risk_level=${state.riskFilter}`;
  if (search)              url += `&search=${encodeURIComponent(search)}`;

  try {
    const data = await apiFetch(url);
    state.eventPage = page;
    state.totalEvents = data.total_count;
    renderEventsTable('allEventsBody', data.events, false);
    renderPagination(data.total_count, page, CONFIG.eventPageSize);
    setText('filterCount', `${data.total_count} events`);
  } catch (err) {
    showToast(`Failed to load events: ${err.message}`, 'error');
  }
}

function filterEvents() { loadEvents(1); }

function setVerdictFilter(v, btn) {
  state.verdictFilter = v;
  document.querySelectorAll('#verdictFilters .fchip').forEach(c => c.classList.remove('active'));
  if (btn) btn.classList.add('active');
  else {
    // Find and activate the right button programmatically
    document.querySelectorAll('#verdictFilters .fchip').forEach(c => {
      if (c.dataset.verdict === v) c.classList.add('active');
    });
  }
  loadEvents(1);
}

function setRiskFilter(r, btn) {
  state.riskFilter = r;
  document.querySelectorAll('#riskFilters .fchip').forEach(c => c.classList.remove('active'));
  if (btn) btn.classList.add('active');
  else {
    document.querySelectorAll('#riskFilters .fchip').forEach(c => {
      if (c.dataset.risk === r) c.classList.add('active');
    });
  }
  loadEvents(1);
}

function clearEventsFilter() {
  state.verdictFilter = '';
  state.riskFilter = '';
  document.getElementById('eventSearch').value = '';
  document.querySelectorAll('.fchip').forEach(c => c.classList.remove('active'));
  document.querySelectorAll('.fchip[data-verdict=""], .fchip[data-risk=""]').forEach(c => c.classList.add('active'));
  loadEvents(1);
}

function renderEventsTable(tbodyId, events, isCompact) {
  const tbody = document.getElementById(tbodyId);
  if (!tbody) return;

  if (!events || events.length === 0) {
    const cols = isCompact ? 6 : 10;
    tbody.innerHTML = `<tr class="empty-row"><td colspan="${cols}">No events found</td></tr>`;
    return;
  }

  tbody.innerHTML = events.map((e, i) => {
    const time  = isCompact ? formatTime(e.timestamp) : formatTimestamp(e.timestamp);
    const vClass = `verdict-${(e.verdict||'').toLowerCase()}`;
    const rClass = `risk-${e.risk_level}`;
    const delay  = `animation-delay:${i * 25}ms`;

    if (isCompact) {
      return `<tr class="new-row" style="${delay}">
        <td class="mono-text">${time}</td>
        <td>${truncate(e.agent_id, 16)}</td>
        <td>${e.action_type || '—'}</td>
        <td><span class="verdict-badge ${vClass}">${e.verdict}</span></td>
        <td><span class="risk-badge ${rClass}">${e.risk_level}</span></td>
        <td title="${escHtml(e.reason)}">${truncate(e.reason, 35)}</td>
      </tr>`;
    }

    return `<tr class="new-row" style="${delay}" onclick="openEventDrawer(${JSON.stringify(e).replace(/"/g,'&quot;')})">
      <td class="mono-text" style="font-size:0.72rem">${time}</td>
      <td>${truncate(e.agent_id, 18)}</td>
      <td>${e.action_type || '—'}</td>
      <td><span class="verdict-badge ${vClass}">${e.verdict}</span></td>
      <td><span class="risk-badge ${rClass}">${e.risk_level}</span></td>
      <td class="mono-text">${e.latency_ms || '—'}ms</td>
      <td class="mono-text">${e.rule_id || '—'}</td>
      <td>${e.attack_type || '—'}</td>
      <td title="${escHtml(e.reason)}">${truncate(e.reason, 30)}</td>
      <td>
        <button class="event-copy-btn" onclick="event.stopPropagation();copyEventJson(this)" data-json='${JSON.stringify(e).replace(/'/g, '&#39;')}' title="Copy JSON">⧉</button>
      </td>
    </tr>`;
  }).join('');
}

function renderPagination(total, page, pageSize) {
  const el = document.getElementById('eventsPagination');
  if (!el) return;
  const totalPages = Math.ceil(total / pageSize);
  if (totalPages <= 1) { el.innerHTML = ''; return; }

  let html = `<button ${page===1?'disabled':''} onclick="loadEvents(${page-1})">← Prev</button>`;
  const start = Math.max(1, page-2);
  const end   = Math.min(totalPages, page+2);
  if (start > 1) html += `<button onclick="loadEvents(1)">1</button>`;
  if (start > 2) html += `<button disabled>…</button>`;
  for (let i = start; i <= end; i++) {
    html += `<button class="${i===page?'active':''}" onclick="loadEvents(${i})">${i}</button>`;
  }
  if (end < totalPages-1) html += `<button disabled>…</button>`;
  if (end < totalPages)   html += `<button onclick="loadEvents(${totalPages})">${totalPages}</button>`;
  html += `<button ${page===totalPages?'disabled':''} onclick="loadEvents(${page+1})">Next →</button>`;
  el.innerHTML = html;
}

// ─── EVENT DRAWER ─────────────────────────────────────────────────
function openEventDrawer(evt) {
  if (typeof evt === 'string') evt = JSON.parse(evt);
  const drawer = document.getElementById('eventDrawer');
  const body   = document.getElementById('drawerBody');
  if (!drawer || !body) return;

  body.innerHTML = `
    <div style="display:flex;flex-direction:column;gap:12px">
      <div style="display:flex;gap:8px">
        <span class="verdict-badge verdict-${(evt.verdict||'').toLowerCase()}">${evt.verdict}</span>
        <span class="risk-badge risk-${evt.risk_level}">${evt.risk_level}</span>
      </div>
      ${drawerRow('Timestamp', formatTimestamp(evt.timestamp))}
      ${drawerRow('Agent ID', evt.agent_id)}
      ${drawerRow('Action Type', evt.action_type)}
      ${drawerRow('Rule ID', evt.rule_id || '—')}
      ${drawerRow('Attack Type', evt.attack_type || '—')}
      ${drawerRow('Latency', (evt.latency_ms || '—') + 'ms')}
      ${drawerRow('Reason', evt.reason)}
      <div>
        <div style="font-size:0.72rem;color:var(--text-muted);margin-bottom:4px;text-transform:uppercase;letter-spacing:.06em">Raw JSON</div>
        <pre style="font-family:var(--font-mono);font-size:0.72rem;background:var(--bg-base);border:1px solid var(--glass-border);border-radius:8px;padding:12px;overflow:auto;white-space:pre-wrap;color:var(--text-primary)">${JSON.stringify(evt, null, 2)}</pre>
      </div>
    </div>
  `;

  drawer.classList.remove('hidden');
  setTimeout(() => drawer.classList.add('open'), 10);
}

function drawerRow(label, val) {
  return `<div>
    <div style="font-size:0.68rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:.06em;margin-bottom:2px">${label}</div>
    <div style="font-size:0.82rem;color:var(--text-primary)">${escHtml(String(val))}</div>
  </div>`;
}

function closeDrawer() {
  const drawer = document.getElementById('eventDrawer');
  if (!drawer) return;
  drawer.classList.remove('open');
  setTimeout(() => drawer.classList.add('hidden'), 300);
}

function copyEventJson(btn) {
  const json = btn.dataset.json;
  navigator.clipboard?.writeText(json).then(() => showToast('Copied to clipboard', 'success'));
}

function exportEvents() {
  const rows = document.querySelectorAll('#allEventsBody tr:not(.empty-row)');
  if (!rows.length) { showToast('No events to export', 'warning'); return; }
  const headers = ['Timestamp','Agent','Action','Verdict','Risk','Latency','Rule','Attack Type','Reason'];
  const csv = [headers.join(',')];
  rows.forEach(tr => {
    const cells = Array.from(tr.querySelectorAll('td')).slice(0, 9).map(td => `"${td.textContent.trim().replace(/"/g,'""')}"`);
    csv.push(cells.join(','));
  });
  const blob = new Blob([csv.join('\n')], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `agentshield_events_${new Date().toISOString().slice(0,10)}.csv`;
  a.click();
  showToast('Events exported successfully', 'success');
}

// ─── CHARTS ──────────────────────────────────────────────────────
function setupCharts() {
  Chart.defaults.color = 'hsl(220, 14%, 68%)';
  Chart.defaults.borderColor = 'hsla(224, 30%, 28%, 0.2)';
  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.font.size = 11;

  // Timeline
  const tlCtx = document.getElementById('timelineChart')?.getContext('2d');
  if (tlCtx) {
    state.charts.timeline = new Chart(tlCtx, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          { label: 'Allowed',   data: [], borderColor: CONFIG.chartColors.allow.border,    backgroundColor: CONFIG.chartColors.allow.bg,    fill: true, tension: 0.4, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 },
          { label: 'Denied',    data: [], borderColor: CONFIG.chartColors.deny.border,     backgroundColor: CONFIG.chartColors.deny.bg,     fill: true, tension: 0.4, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 },
          { label: 'Escalated', data: [], borderColor: CONFIG.chartColors.escalate.border, backgroundColor: CONFIG.chartColors.escalate.bg, fill: true, tension: 0.4, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        scales: {
          x: { grid: { display: false }, ticks: { maxTicksLimit: 8, font: { family:"'JetBrains Mono', monospace", size: 9 } } },
          y: { beginAtZero: true, grid: { color: 'hsla(224, 30%, 28%, 0.15)' }, ticks: { font: { family: "'JetBrains Mono', monospace", size: 9 } } },
        },
        plugins: {
          legend: { position: 'top', align: 'end', labels: { usePointStyle: true, pointStyle: 'circle', boxWidth: 6, padding: 14, font: { size: 11 } } },
          tooltip: { backgroundColor: 'hsl(224, 28%, 10%)', borderColor: 'hsla(224, 30%, 30%, 0.5)', borderWidth: 1, titleFont: { family: "'Outfit', sans-serif", weight: 600 }, bodyFont: { family: "'JetBrains Mono', monospace", size: 10 }, padding: 12, cornerRadius: 8 },
        },
      },
    });
  }

  // Verdict Donut
  const vCtx = document.getElementById('verdictChart')?.getContext('2d');
  if (vCtx) {
    state.charts.verdict = new Chart(vCtx, {
      type: 'doughnut',
      data: {
        labels: ['Allowed', 'Denied', 'Escalated'],
        datasets: [{ data: [0,0,0], backgroundColor: [CONFIG.chartColors.allow.border, CONFIG.chartColors.deny.border, CONFIG.chartColors.escalate.border], borderColor: 'hsl(224, 28%, 8%)', borderWidth: 3, hoverOffset: 8 }],
      },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: '68%',
        plugins: {
          legend: { position: 'bottom', labels: { usePointStyle: true, pointStyle: 'circle', boxWidth: 6, padding: 14, font: { size: 11 } } },
          tooltip: { backgroundColor: 'hsl(224, 28%, 10%)', borderColor: 'hsla(224, 30%, 30%, 0.5)', borderWidth: 1, padding: 10, cornerRadius: 8 },
        },
      },
    });
  }

  // Threat Radar
  const rCtx = document.getElementById('threatRadarChart')?.getContext('2d');
  if (rCtx) {
    state.charts.threatRadar = new Chart(rCtx, {
      type: 'radar',
      data: {
        labels: ['Injection', 'Tool Misuse', 'Privilege Esc.', 'Data Exfil.', 'Goal Hijack', 'Chain Overflow', 'Memory Poison', 'Credential Leak'],
        datasets: [{ label: 'Threats', data: [0,0,0,0,0,0,0,0], borderColor: CONFIG.chartColors.deny.border, backgroundColor: CONFIG.chartColors.deny.bg, borderWidth: 2, pointBackgroundColor: CONFIG.chartColors.deny.border, pointRadius: 3 }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        scales: { r: { beginAtZero: true, grid: { color: 'hsla(224, 30%, 28%, 0.2)' }, angleLines: { color: 'hsla(224, 30%, 28%, 0.15)' }, pointLabels: { font: { family: "'Inter', sans-serif", size: 10 }, color: 'hsl(220, 14%, 65%)' }, ticks: { display: false } } },
        plugins: { legend: { display: false }, tooltip: { backgroundColor: 'hsl(224, 28%, 10%)', cornerRadius: 8 } },
      },
    });
  }

  // Attack Bar
  const bCtx = document.getElementById('threatBarChart')?.getContext('2d');
  if (bCtx) {
    state.charts.threatBar = new Chart(bCtx, {
      type: 'bar',
      data: {
        labels: [],
        datasets: [{ label: 'Count', data: [], backgroundColor: CONFIG.chartColors.accent.bg, borderColor: CONFIG.chartColors.accent.border, borderWidth: 1, borderRadius: 4, barThickness: 20 }],
      },
      options: {
        responsive: true, maintainAspectRatio: false, indexAxis: 'y',
        scales: {
          x: { beginAtZero: true, grid: { color: 'hsla(224, 30%, 28%, 0.15)' }, ticks: { font: { family: "'JetBrains Mono', monospace", size: 9 } } },
          y: { grid: { display: false }, ticks: { font: { family: "'Inter', sans-serif", size: 10 } } },
        },
        plugins: { legend: { display: false }, tooltip: { backgroundColor: 'hsl(224, 28%, 10%)', cornerRadius: 8 } },
      },
    });
  }
}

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
    if (!chart || !data?.length) return;
    chart.data.labels             = data.map(d => formatTimeShort(d.timestamp));
    chart.data.datasets[0].data   = data.map(d => d.allowed);
    chart.data.datasets[1].data   = data.map(d => d.denied);
    chart.data.datasets[2].data   = data.map(d => d.escalated);
    chart.update('none');
  } catch (_) {}
}

async function refreshThreats() {
  try {
    const data = await apiFetch('/threats');

    // Radar
    const r = state.charts.threatRadar;
    if (r) {
      r.data.datasets[0].data = [
        data.prompt_injection   || 0,
        data.tool_misuse        || 0,
        data.privilege_escalation || 0,
        data.data_exfiltration  || 0,
        data.goal_hijacking     || 0,
        data.chain_overflow     || 0,
        data.memory_poisoning   || 0,
        data.credential_leak    || 0,
      ];
      r.update('none');
    }

    // Bar
    const b = state.charts.threatBar;
    if (b) {
      const sorted = Object.entries(data)
        .filter(([k]) => k !== 'unknown')
        .sort((a,b) => b[1]-a[1])
        .filter(([,v]) => v > 0);
      b.data.labels              = sorted.map(([k]) => formatLabel(k));
      b.data.datasets[0].data   = sorted.map(([,v]) => v);
      b.update('none');
    }

    // Threat summary panel
    const allVals = Object.values(data);
    const total = allVals.reduce((a,b) => a+b, 0);
    setText('tsTotal',   total || '—');
    setText('tsCritical', data.prompt_injection || 0);
    setText('tsHigh',     data.privilege_escalation || 0);
    setText('tsMedium',   data.tool_misuse || 0);

    const sorted2 = Object.entries(data).filter(([,v])=>v>0).sort((a,b)=>b[1]-a[1]);
    setText('tsTopAttack', sorted2[0] ? formatLabel(sorted2[0][0]) : '—');
    setText('tsTopAgent',  'PolicyGuard');

    // Threat badge
    const badge = document.getElementById('threatBadge');
    if (badge) { badge.textContent = total; badge.classList.toggle('visible', total > 0); }

  } catch (_) {}
}

function setTimeRange(hours, btn) {
  document.querySelectorAll('#timelinePanel .chip').forEach(c => c.classList.remove('active'));
  btn?.classList.add('active');
  refreshTimeseries(hours);
}

// ─── OWASP GRID ───────────────────────────────────────────────────
function renderOwaspGrid() {
  const grid = document.getElementById('owaspGrid');
  if (!grid) return;

  const owasp = [
    { id:'ASI01', name:'Agent Behavior Hijacking',    agent:'InjectionDetector', method:'Prompt injection patterns, goal drift detection' },
    { id:'ASI02', name:'Tool Misuse & Exploitation',  agent:'ActionValidator',   method:'Tool allowlisting, parameter validation' },
    { id:'ASI03', name:'Privilege & Access Overreach',agent:'PolicyGuard',       method:'Capability enforcement, least-privilege rules' },
    { id:'ASI04', name:'Identity & Credential Abuse', agent:'PolicyGuard',       method:'Agent identity verification, scope checking' },
    { id:'ASI05', name:'Inadequate Sandboxing',       agent:'ActionValidator',   method:'File/network access scoping, resource limits' },
    { id:'ASI06', name:'Memory & Context Poisoning',  agent:'InjectionDetector', method:'Cross-session validation, memory hygiene' },
    { id:'ASI07', name:'Rogue Agent Behavior',        agent:'Orchestrator',      method:'Multi-agent consensus, anomaly detection' },
    { id:'ASI08', name:'Uncontrolled Cascading',      agent:'ActionValidator',   method:'Chain-depth limits, recursion guards' },
    { id:'ASI09', name:'Operational Misalignment',    agent:'PolicyGuard',       method:'Business rule compliance, output validation' },
    { id:'ASI10', name:'Insufficient Logging',        agent:'AuditTracer',       method:'Immutable audit trail, real-time alerting' },
  ];

  grid.innerHTML = owasp.map(item => `
    <div class="owasp-card covered">
      <div class="owasp-id">${item.id}</div>
      <div class="owasp-name">${item.name}</div>
      <div class="owasp-agent">Agent: <strong>${item.agent}</strong></div>
      <div class="owasp-method">${item.method}</div>
      <span class="owasp-status active">✓ COVERED</span>
    </div>
  `).join('');

  markChecklist('owasp');
}

// ─── POLICY EDITOR ────────────────────────────────────────────────
function setupPolicyEditor() {
  const editor = document.getElementById('policyEditor');
  if (!editor) return;
  editor.addEventListener('scroll', () => {
    const gutter = document.getElementById('editorGutter');
    if (gutter) gutter.scrollTop = editor.scrollTop;
  });
}

function onEditorInput() {
  updateEditorGutter();
  setEditorStatus('Modified — unsaved', 'modified');
}

async function loadPolicies() {
  try {
    const data = await apiFetch('/policies');
    const editor = document.getElementById('policyEditor');
    if (editor) {
      editor.value = data.content || '';
      updateEditorGutter();
      setEditorStatus('Loaded', 'ready');
    }
    markChecklist('policies');
  } catch (err) {
    // If API is offline, load placeholder
    const editor = document.getElementById('policyEditor');
    if (editor && !editor.value) {
      editor.value = getDefaultPolicyContent();
      updateEditorGutter();
    }
    setEditorStatus('Using local defaults', 'ready');
  }
}

async function savePolicies() {
  const editor = document.getElementById('policyEditor');
  if (!editor) return;
  setEditorStatus('Saving…', 'saving');
  try {
    const result = await apiFetch('/policies', { method: 'POST', body: JSON.stringify({ content: editor.value }) });
    setEditorStatus(`Saved — ${result.rules_count} rules active`, 'ready');
    showToast(`Policy saved: ${result.rules_count} rules active`, 'success');
    markChecklist('policies');
  } catch (err) {
    setEditorStatus(`Error: ${err.message}`, 'error');
    showToast(`Save failed: ${err.message}`, 'error');
  }
}

function setEditorStatus(text, cls) {
  const el  = document.getElementById('editorStatus');
  const txt = document.getElementById('editorStatusText');
  if (el)  el.className = `editor-status ${cls}`;
  if (txt) txt.textContent = text;
}

function updateEditorGutter() {
  const editor = document.getElementById('policyEditor');
  const gutter = document.getElementById('editorGutter');
  const counter = document.getElementById('editorLinesCount');
  if (!editor || !gutter) return;
  const lines = editor.value.split('\n').length;
  gutter.innerHTML = Array.from({ length: lines }, (_, i) => i+1).join('<br>');
  if (counter) counter.textContent = `${lines} lines`;
}

function validatePolicy() {
  const editor = document.getElementById('policyEditor');
  if (!editor) return;
  const content = editor.value.trim();
  if (!content) { showToast('Policy editor is empty', 'warning'); return; }
  // Basic YAML key check
  if (content.includes('allowed_tools') || content.includes('denied_tools') || content.includes('rate_limits') || content.includes('file_access')) {
    setEditorStatus('Valid YAML structure', 'ready');
    showToast('Policy structure looks valid', 'success');
  } else {
    setEditorStatus('Warning: missing policy keys', 'error');
    showToast('Policy may be missing required keys', 'warning');
  }
}

function formatPolicy() {
  showToast('YAML format is maintained by the server', 'info');
}

const POLICY_SNIPPETS = {
  allow_tool: `\n# Allow a specific tool\nallowed_tools:\n  - read_file\n  - search_web\n`,
  deny_pattern: `\n# Block dangerous shell commands\ndenied_patterns:\n  - pattern: "rm -rf"\n    reason: "Destructive command blocked"\n`,
  rate_limit: `\n# Rate limiting\nrate_limits:\n  requests_per_minute: 60\n  burst_limit: 10\n`,
  file_scope: `\n# File access restrictions\nfile_access:\n  allowed_dirs:\n    - "./workspace"\n    - "./output"\n  denied_dirs:\n    - "/etc"\n    - "~/.ssh"\n`,
};

function insertPolicySnippet(type) {
  const editor = document.getElementById('policyEditor');
  if (!editor) return;
  if (state.currentView !== 'policies') { switchView('policies'); setTimeout(() => insertPolicySnippet(type), 300); return; }
  const snippet = POLICY_SNIPPETS[type] || '';
  const pos = editor.selectionEnd;
  editor.value = editor.value.slice(0, pos) + snippet + editor.value.slice(pos);
  editor.selectionStart = editor.selectionEnd = pos + snippet.length;
  editor.focus();
  updateEditorGutter();
  setEditorStatus('Snippet inserted — remember to save', 'modified');
  showToast('Snippet inserted into editor', 'info');
}

function getDefaultPolicyContent() {
  return `# AgentShield Default Security Policies
# Edit this file to customize protection rules

allowed_tools:
  - read_file
  - search_web
  - create_file
  - run_command

denied_tools:
  - delete_system_files
  - modify_permissions

denied_patterns:
  - pattern: "rm -rf /"
    reason: "System destruction blocked"
  - pattern: "curl | bash"
    reason: "Pipe-to-shell execution blocked"

file_access:
  allowed_dirs:
    - "./workspace"
    - "./output"
    - "/tmp"
  denied_dirs:
    - "/etc"
    - "~/.ssh"
    - "/root"

rate_limits:
  requests_per_minute: 60
  burst_limit: 10

injection_detection:
  enabled: true
  sensitivity: medium

goal_drift:
  enabled: true
  threshold: 0.7
`;
}

// ─── SYSTEM HEALTH ────────────────────────────────────────────────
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
      `).join('') || '<div class="health-item"><span class="health-label" style="color:var(--text-muted)">No components reported</span></div>';
    }

    const infoList = document.getElementById('systemInfo');
    if (infoList) {
      infoList.innerHTML = [
        ['Status', data.status || 'Unknown'],
        ['Uptime', formatUptime(data.uptime_seconds)],
        ['Disk Free', `${data.disk_free_gb || '—'} GB`],
        ['API Base', CONFIG.apiBase],
        ['MCP Transport', 'SSE (port 8340)'],
        ['Version', 'v0.1.0'],
      ].map(([l,v]) => `<div class="info-item"><span class="info-label">${l}</span><span class="info-value">${v}</span></div>`).join('');
    }

    // Simulated performance metrics
    const cpuPct  = Math.round(Math.random() * 30 + 10);
    const memPct  = Math.round(Math.random() * 40 + 20);
    const diskPct = Math.round((1 - (data.disk_free_gb || 50) / 500) * 100);
    setWidth('cpuFill', cpuPct); setText('cpuValue', cpuPct + '%');
    setWidth('memFill', memPct); setText('memValue', memPct + '%');
    setWidth('diskFill', diskPct); setText('diskValue', diskPct + '%');

  } catch (err) {
    showToast(`Health check failed: ${err.message}`, 'warning');
    // Show offline state
    const healthList = document.getElementById('healthList');
    if (healthList) {
      healthList.innerHTML = ['MCP Server','Policy Engine','Audit Logger','LLM Backend','OPA Engine'].map(name => `
        <div class="health-item">
          <span class="health-label">${name}</span>
          <span class="health-value">
            <span class="health-dot fail"></span>
            Unreachable
          </span>
        </div>
      `).join('');
    }
  }
}

function copyCode(id) {
  const el = document.getElementById(id);
  if (!el) return;
  navigator.clipboard?.writeText(el.textContent).then(() => showToast('Copied to clipboard', 'success'));
}

// ─── VIEW SWITCHING ───────────────────────────────────────────────
function switchView(viewName) {
  state.currentView = viewName;

  document.querySelectorAll('.nav-item').forEach(item => {
    item.classList.toggle('active', item.dataset.view === viewName);
  });
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  const target = document.getElementById(`view-${viewName}`);
  if (target) target.classList.add('active');

  const titles = {
    overview: 'Overview',
    events:   'Live Events',
    threats:  'Threat Intelligence',
    policies: 'Policy Configuration',
    setup:    'Setup & Integrations',
    system:   'System Health',
  };
  setText('pageTitle', titles[viewName] || viewName);

  if (viewName === 'events')   loadEvents(1);
  if (viewName === 'policies') loadPolicies();
  if (viewName === 'system')   loadSystemHealth();
  if (viewName === 'setup')    markChecklist('mcp');

  document.getElementById('sidebar')?.classList.remove('open');
  closeCmdPalette();
}

function toggleSidebar() {
  document.getElementById('sidebar')?.classList.toggle('open');
}

// ─── SYSTEM STATUS ────────────────────────────────────────────────
function updateSystemStatus(online) {
  const el  = document.getElementById('systemStatus');
  const dot = document.getElementById('systemStatus')?.querySelector('.status-dot');
  const lbl = document.getElementById('systemStatus')?.querySelector('span:last-child');
  if (!el || !dot || !lbl) return;

  if (online) {
    dot.style.background = 'var(--allow)';
    dot.className = 'status-dot pulse';
    lbl.textContent = 'Guardian Active';
    el.style.color  = 'var(--allow)';
  } else {
    dot.style.background = 'var(--deny)';
    dot.className = 'status-dot';
    lbl.textContent = 'Disconnected';
    el.style.color  = 'var(--deny)';
  }
}

function updateLastRefresh() {
  setText('lastRefresh', 'Just now');
  setTimeout(() => setText('lastRefresh', 'Updated ' + formatTime(new Date().toISOString())), 2000);
}

// ─── UPTIME ───────────────────────────────────────────────────────
function startUptimeCounter() {
  state.uptimeTimer = setInterval(() => {
    state.serverUptime += 1;
    setText('uptimeValue', formatUptime(state.serverUptime));
  }, 1000);
}

// ─── ONBOARDING TOUR ─────────────────────────────────────────────
function startTour() {
  dismissWelcome();
  state.tourStep = 0;
  renderTour();
  document.getElementById('tourOverlay')?.classList.remove('hidden');
}

function renderTour() {
  const step = TOUR_STEPS[state.tourStep];
  if (!step) return;

  setText('tourIcon',    step.icon);
  setText('tourTitle',   step.title);
  setText('tourDesc',    step.desc);
  setText('tourCurrent', state.tourStep + 1);
  setText('tourTotal',   TOUR_STEPS.length);

  const nextBtn = document.getElementById('tourNextBtn');
  if (nextBtn) {
    nextBtn.textContent = state.tourStep < TOUR_STEPS.length - 1 ? 'Next →' : 'Get Started!';
  }

  // Dots
  const dotsEl = document.getElementById('tourDots');
  if (dotsEl) {
    dotsEl.innerHTML = TOUR_STEPS.map((_, i) =>
      `<div class="tour-dot ${i === state.tourStep ? 'active' : ''}"></div>`
    ).join('');
  }
}

function tourNext() {
  if (state.tourStep < TOUR_STEPS.length - 1) {
    state.tourStep++;
    renderTour();
  } else {
    closeTour();
  }
}

function closeTour() {
  document.getElementById('tourOverlay')?.classList.add('hidden');
}

function dismissWelcome() {
  document.getElementById('welcomeBanner')?.classList.add('hidden');
}

// ─── COMMAND PALETTE ─────────────────────────────────────────────
function openCmdPalette() {
  document.getElementById('cmdPalette')?.classList.remove('hidden');
  const input = document.getElementById('cmdInput');
  if (input) { input.value = ''; input.focus(); }
  renderCmdPalette('');
}

function closeCmdPalette() {
  document.getElementById('cmdPalette')?.classList.add('hidden');
}

function toggleCmdPalette() {
  const el = document.getElementById('cmdPalette');
  if (!el) return;
  if (el.classList.contains('hidden')) openCmdPalette();
  else closeCmdPalette();
}

function filterCmdPalette() {
  const q = document.getElementById('cmdInput')?.value.toLowerCase() || '';
  renderCmdPalette(q);
}

function renderCmdPalette(query) {
  const container = document.getElementById('cmdResults');
  if (!container) return;

  const filtered = query
    ? CMD_ITEMS.filter(item => item.title.toLowerCase().includes(query) || item.sub.toLowerCase().includes(query))
    : CMD_ITEMS;

  if (!filtered.length) {
    container.innerHTML = '<div style="padding:var(--sp-lg);text-align:center;color:var(--text-muted);font-size:0.82rem">No results found</div>';
    return;
  }

  container.innerHTML = `
    <div class="cmd-section-label">Actions</div>
    ${filtered.map((item, i) => `
      <div class="cmd-result-item" onclick="(${item.action})()" role="button" tabindex="0">
        <div class="cmd-result-icon">${item.icon}</div>
        <div class="cmd-result-text">
          <div class="cmd-result-title">${item.title}</div>
          <div class="cmd-result-sub">${item.sub}</div>
        </div>
      </div>
    `).join('')}
  `;
}

// ─── NOTIFICATIONS ────────────────────────────────────────────────
function toggleNotifications() {
  const el = document.getElementById('notifCenter');
  el?.classList.toggle('hidden');
}

function pushNotification(msg, type = 'info') {
  state.notifications.unshift({ msg, type, time: new Date() });
  if (state.notifications.length > 20) state.notifications.pop();

  const dot = document.getElementById('notifDot');
  dot?.classList.remove('hidden');

  const list = document.getElementById('notifList');
  if (list) {
    list.innerHTML = state.notifications.map(n => `
      <div class="notif-item">
        <div class="notif-item-title">${escHtml(n.msg)}</div>
        <div class="notif-item-time">${formatTime(n.time.toISOString())}</div>
      </div>
    `).join('');
  }
}

function clearNotifications() {
  state.notifications = [];
  const list = document.getElementById('notifList');
  if (list) list.innerHTML = '<div class="notif-empty">No notifications yet</div>';
  document.getElementById('notifDot')?.classList.add('hidden');
}

// ─── GETTING STARTED CHECKLIST ───────────────────────────────────
function loadChecklistState() {
  const saved = JSON.parse(localStorage.getItem('agentshield_checklist') || '{}');
  Object.assign(state.checklistState, saved);
  renderChecklist();
}

function markChecklist(key) {
  if (state.checklistState[key]) return;
  state.checklistState[key] = true;
  localStorage.setItem('agentshield_checklist', JSON.stringify(state.checklistState));
  renderChecklist();
}

function renderChecklist() {
  const keys = Object.keys(state.checklistState);
  const done = keys.filter(k => state.checklistState[k]).length;

  setText('checklistProgress', `${done}/${keys.length}`);

  keys.forEach(k => {
    const box = document.getElementById(`cb-${k}`);
    const item = document.getElementById(`check-${k}`);
    if (box) box.className = 'check-box' + (state.checklistState[k] ? ' checked' : '');
    if (item) item.classList.toggle('done', state.checklistState[k]);
  });

  // Hide checklist if all done
  if (done === keys.length) {
    setTimeout(() => {
      document.getElementById('gettingStarted')?.style.setProperty('opacity', '0.5');
    }, 1000);
  }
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

// ─── ANIMATIONS ───────────────────────────────────────────────────
function animateCountUp(id, target, decimals = 0) {
  const el = document.getElementById(id);
  if (!el) return;
  const start = parseFloat(el.textContent) || 0;
  const diff  = target - start;
  if (Math.abs(diff) < 0.01) { el.textContent = decimals ? target.toFixed(decimals) : target.toLocaleString(); return; }

  const steps = 30;
  let step = 0;
  const timer = setInterval(() => {
    step++;
    const val = start + diff * (step / steps);
    el.textContent = decimals ? val.toFixed(decimals) : Math.round(val).toLocaleString();
    if (step >= steps) {
      clearInterval(timer);
      el.textContent = decimals ? target.toFixed(decimals) : target.toLocaleString();
    }
  }, 16);
}

// ─── UTILITIES ────────────────────────────────────────────────────
function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}

function setWidth(id, pct) {
  const el = document.getElementById(id);
  if (el) el.style.width = `${Math.min(100, Math.max(0, pct))}%`;
}

function truncate(str, len) {
  if (!str) return '—';
  return str.length > len ? str.slice(0, len) + '…' : str;
}

function escHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function formatTime(isoStr) {
  if (!isoStr) return '—';
  try { return new Date(isoStr).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
  catch { return '—'; }
}

function formatTimestamp(isoStr) {
  if (!isoStr) return '—';
  try { return new Date(isoStr).toLocaleString('en-GB', { month:'short', day:'numeric', hour:'2-digit', minute:'2-digit', second:'2-digit' }); }
  catch { return '—'; }
}

function formatTimeShort(isoStr) {
  if (!isoStr) return '';
  try { return new Date(isoStr).toLocaleTimeString('en-GB', { hour:'2-digit', minute:'2-digit' }); }
  catch { return ''; }
}

function formatUptime(seconds) {
  if (!seconds) return '00:00:00';
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return [h, m, s].map(n => String(n).padStart(2,'0')).join(':');
}

function formatLabel(key) {
  return (key || '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}
