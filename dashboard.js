/**
 * dashboard.js — Dashboard page controller
 * Renders charts, Lean Canvas, roadmap, risk analysis, funding panel,
 * competitor cards using blueprint data from the server.
 */

document.addEventListener('DOMContentLoaded', () => {
  const dataEl = document.getElementById('blueprintData');
  if (!dataEl) return;

  let blueprint;
  try {
    blueprint = JSON.parse(dataEl.textContent);
  } catch { return; }

  if (!blueprint || !blueprint.blueprint_text) return;

  const scores = blueprint.scores || {};
  const text = blueprint.blueprint_text || '';

  initRadarChart(scores);
  initBarChart(scores);
  parseLeanCanvas(text);
  parseRoadmap(text);
  parseFunding(text);
  parseRisks(text);
  parseCompetitors(text);
  parsePriorities(text);
  parseSuccessFactors(text);
  animateScoreCards(scores);
});

/* ── Chart Colours ───────────────────────────────────────────────────────── */
function getChartColors() {
  const dark = document.documentElement.getAttribute('data-theme') === 'dark';
  return {
    text: dark ? '#e6edf3' : '#1f2328',
    muted: dark ? '#8b949e' : '#57606a',
    border: dark ? '#30363d' : '#e5e7eb',
    grid: dark ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.05)',
  };
}

/* ── Radar Chart ─────────────────────────────────────────────────────────── */
function initRadarChart(scores) {
  const ctx = document.getElementById('radarChart');
  if (!ctx) return;
  const c = getChartColors();
  new Chart(ctx, {
    type: 'radar',
    data: {
      labels: ['Innovation', 'Market\nPotential', 'Execution', 'Funding', 'Regulatory'],
      datasets: [{
        label: 'Viability Scores',
        data: [
          scores.innovation || 6.5,
          scores.market_potential || 7,
          scores.execution_feasibility || 6.5,
          scores.funding_attractiveness || 6.5,
          scores.regulatory_complexity || 6,
        ],
        backgroundColor: 'rgba(59,130,212,0.15)',
        borderColor: 'rgba(59,130,212,0.9)',
        pointBackgroundColor: 'rgba(59,130,212,1)',
        pointBorderColor: '#fff',
        pointHoverBackgroundColor: '#fff',
        pointHoverBorderColor: 'rgba(59,130,212,1)',
        borderWidth: 2,
        pointRadius: 5,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        r: {
          min: 0, max: 10,
          ticks: { stepSize: 2, color: c.muted, font: { size: 10 }, backdropColor: 'transparent' },
          grid: { color: c.grid },
          pointLabels: { color: c.text, font: { size: 11, weight: '600' } },
          angleLines: { color: c.grid },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: ctx => `${ctx.label}: ${ctx.raw}/10` } },
      },
    },
  });
}

/* ── Bar Chart ───────────────────────────────────────────────────────────── */
function initBarChart(scores) {
  const ctx = document.getElementById('barChart');
  if (!ctx) return;
  const c = getChartColors();

  const vals = [
    scores.innovation || 6.5,
    scores.market_potential || 7,
    scores.execution_feasibility || 6.5,
    scores.funding_attractiveness || 6.5,
    scores.regulatory_complexity || 6,
    scores.overall || 6.5,
  ];

  const bgColors = vals.map(v => v >= 7 ? 'rgba(22,163,74,0.75)' : v >= 5 ? 'rgba(217,119,6,0.75)' : 'rgba(220,38,38,0.75)');

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Innovation', 'Market', 'Execution', 'Funding', 'Regulatory', 'Overall'],
      datasets: [{
        label: 'Score / 10',
        data: vals,
        backgroundColor: bgColors,
        borderRadius: 6,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        y: {
          min: 0, max: 10,
          grid: { color: c.grid },
          ticks: { color: c.muted, font: { size: 11 } },
        },
        x: {
          grid: { display: false },
          ticks: { color: c.text, font: { size: 11, weight: '600' } },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: ctx => `${ctx.raw}/10` } },
      },
      animation: { duration: 1000, easing: 'easeOutQuart' },
    },
  });
}

/* ── Animate Score Cards ─────────────────────────────────────────────────── */
function animateScoreCards(scores) {
  const map = {
    'dash-overall': scores.overall || 6.5,
  };
  Object.entries(map).forEach(([id, val]) => {
    const el = document.getElementById(id);
    if (!el) return;
    let start = 0;
    const end = parseFloat(val);
    const step = end / (800 / 16);
    const timer = setInterval(() => {
      start = Math.min(start + step, end);
      el.textContent = start.toFixed(1);
      if (start >= end) { el.textContent = end.toFixed(1); clearInterval(timer); }
    }, 16);
  });
}

/* ── Extract section from blueprint text ─────────────────────────────────── */
function extractSection(text, headingPattern) {
  const regex = new RegExp(`##\\s+(?:.*?)?${headingPattern}(?:[^]*?)(?=##\\s|$)`, 'i');
  const match = text.match(regex);
  return match ? match[0] : '';
}

function extractBullets(sectionText) {
  const lines = sectionText.split('\n');
  return lines
    .filter(l => /^[-*•]\s+/.test(l.trim()) || /^\d+\.\s+/.test(l.trim()))
    .map(l => l.replace(/^[-*•\d.]+\s+/, '').trim())
    .filter(Boolean)
    .slice(0, 6);
}

/* ── Lean Canvas Parser ──────────────────────────────────────────────────── */
function parseLeanCanvas(text) {
  const section = extractSection(text, 'Lean Canvas');
  if (!section) { populateLCDefaults(); return; }

  const blockMap = {
    'lc-problem': ['problem'],
    'lc-solution': ['solution'],
    'lc-uvp': ['unique value', 'value proposition', 'uvp'],
    'lc-advantage': ['unfair advantage', 'advantage'],
    'lc-segments': ['customer segment', 'segments'],
    'lc-metrics': ['key metric', 'metrics'],
    'lc-channels': ['channel'],
    'lc-costs': ['cost structure', 'cost'],
    'lc-revenue': ['revenue stream', 'revenue'],
  };

  const rows = section.split('\n').filter(r => r.includes('|'));
  const cells = {};
  rows.forEach(row => {
    const parts = row.split('|').map(p => p.trim()).filter(Boolean);
    if (parts.length >= 2) {
      const key = parts[0].toLowerCase();
      const val = parts.slice(1).join(' | ');
      Object.entries(blockMap).forEach(([id, patterns]) => {
        if (patterns.some(p => key.includes(p))) {
          cells[id] = val;
        }
      });
    }
  });

  Object.entries(blockMap).forEach(([id, patterns]) => {
    const el = document.getElementById(id);
    if (!el) return;
    if (cells[id]) {
      el.textContent = cells[id];
    } else {
      el.textContent = `See ${patterns[0]} section in blueprint`;
      el.style.color = 'var(--text-subtle)';
    }
  });
}

function populateLCDefaults() {
  const defaults = {
    'lc-problem': 'Extracted from blueprint',
    'lc-solution': 'Extracted from blueprint',
    'lc-uvp': 'See blueprint for value proposition',
    'lc-advantage': 'See blueprint for unfair advantage',
    'lc-segments': 'See target customers section',
    'lc-metrics': 'DAU, MRR, CAC, LTV, NPS',
    'lc-channels': 'See go-to-market section',
    'lc-costs': 'See cost structure section',
    'lc-revenue': 'See revenue streams section',
  };
  Object.entries(defaults).forEach(([id, text]) => {
    const el = document.getElementById(id);
    if (el) { el.textContent = text; el.style.color = 'var(--text-subtle)'; }
  });
}

/* ── Roadmap Parser ──────────────────────────────────────────────────────── */
function parseRoadmap(text) {
  const section = extractSection(text, 'Roadmap|Implementation');
  if (!section) return;

  const phases = {
    'phase1Items': /phase\s*1|validation|0.?3/i,
    'phase2Items': /phase\s*2|launch|3.?9/i,
    'phase3Items': /phase\s*3|scale|9.?24/i,
  };

  const lines = section.split('\n');
  let currentPhase = null;
  const phaseContent = { phase1Items: [], phase2Items: [], phase3Items: [] };

  lines.forEach(line => {
    const l = line.trim();
    Object.entries(phases).forEach(([key, re]) => {
      if (re.test(l)) currentPhase = key;
    });
    if (currentPhase && /^[-*•]\s+/.test(l)) {
      phaseContent[currentPhase].push(l.replace(/^[-*•]\s+/, ''));
    }
  });

  Object.entries(phaseContent).forEach(([id, items]) => {
    const el = document.getElementById(id);
    if (!el || !items.length) return;
    el.innerHTML = items.slice(0, 4).map(i => `<li>${i}</li>`).join('');
  });
}

/* ── Funding Parser ──────────────────────────────────────────────────────── */
function parseFunding(text) {
  const section = extractSection(text, 'Funding');
  if (!section) return;

  const stageEl = document.getElementById('fundingStage');
  const routesEl = document.getElementById('fundingRoutes');

  // Extract stage
  const stageMatch = section.match(/(?:stage|recommended)[:\s]+([^\n.]+)/i);
  if (stageEl && stageMatch) {
    stageEl.textContent = stageMatch[1].trim();
  }

  // Extract routes
  if (routesEl) {
    const bullets = extractBullets(section);
    routesEl.innerHTML = bullets.map((b, i) => `
      <div class="funding-route">
        <div class="funding-route-label">${['Primary', 'Secondary', 'Government', 'Accelerator', 'Milestone', 'Note'][i] || 'Option ' + (i+1)}</div>
        <div class="funding-route-detail">${b}</div>
      </div>`).join('');
  }
}

/* ── Risk Parser ─────────────────────────────────────────────────────────── */
function parseRisks(text) {
  const section = extractSection(text, 'Risk');
  if (!section) return;

  const itemsEl = document.getElementById('riskItems');
  const highEl = document.getElementById('riskHigh');
  const medEl = document.getElementById('riskMedium');
  const lowEl = document.getElementById('riskLow');

  // Count severities
  const high = (section.match(/🔴|high/gi) || []).length;
  const med  = (section.match(/🟡|medium/gi) || []).length;
  const low  = (section.match(/🟢|low/gi) || []).length;

  if (highEl) highEl.textContent = Math.min(high, 9);
  if (medEl)  medEl.textContent  = Math.min(med,  9);
  if (lowEl)  lowEl.textContent  = Math.min(low,  9);

  // Extract risk lines
  if (itemsEl) {
    const rows = section.split('\n').filter(l => l.includes('|'));
    const risks = rows
      .map(r => r.split('|').map(c => c.trim()).filter(Boolean))
      .filter(p => p.length >= 2 && !p[0].toLowerCase().includes('risk') && !p[0].includes('---'))
      .slice(0, 8);

    if (risks.length) {
      itemsEl.innerHTML = risks.map(p => {
        const severity = p[1] || '';
        const icon = severity.toLowerCase().includes('high') || severity.includes('🔴') ? '🔴'
          : severity.toLowerCase().includes('low') || severity.includes('🟢') ? '🟢' : '🟡';
        return `
          <div class="risk-item">
            <span class="risk-severity">${icon}</span>
            <div>
              <div class="risk-desc">${p[0]}</div>
              <div class="risk-mitigation">${p[2] || ''}</div>
            </div>
          </div>`;
      }).join('');
    } else {
      const bullets = extractBullets(section);
      itemsEl.innerHTML = bullets.map(b => `
        <div class="risk-item">
          <span class="risk-severity">🟡</span>
          <div><div class="risk-desc">${b}</div></div>
        </div>`).join('') || '<div class="text-muted small">See risk section in full blueprint</div>';
    }
  }
}

/* ── Competitor Parser ───────────────────────────────────────────────────── */
function parseCompetitors(text) {
  const section = extractSection(text, 'Competitor');
  if (!section) return;

  const container = document.getElementById('competitorCards');
  if (!container) return;

  const rows = section.split('\n').filter(l => l.includes('|'));
  const competitors = rows
    .map(r => r.split('|').map(c => c.trim()).filter(Boolean))
    .filter(p => p.length >= 2 && !p[0].toLowerCase().includes('competitor') && !p[0].includes('---'));

  if (!competitors.length) {
    container.innerHTML = '<div class="col-12 text-muted small">See competitor analysis in full blueprint</div>';
    return;
  }

  const html = competitors.slice(0, 4).map((comp, i) => `
    <div class="col-md-3 col-sm-6">
      <div class="competitor-card ${i === 3 ? 'you' : ''}">
        <div class="competitor-name">${i === 3 ? '🚀 ' : ''}${comp[0]}</div>
        <div class="competitor-meta">
          ${comp.slice(1).map((c, j) => `
            <div class="mb-1">
              <span class="fw-semibold text-muted" style="font-size:10px">${['Strengths', 'Weaknesses', 'Your Advantage'][j] || 'Note'}: </span>
              <span>${c}</span>
            </div>`).join('')}
        </div>
      </div>
    </div>`).join('');

  container.innerHTML = html;
}

/* ── Priorities Parser ───────────────────────────────────────────────────── */
function parsePriorities(text) {
  const section = extractSection(text, 'Priorit');
  if (!section) return;

  const el = document.getElementById('prioritiesPanel');
  if (!el) return;

  const bullets = extractBullets(section).slice(0, 3);
  el.innerHTML = bullets.length
    ? bullets.map((b, i) => `
        <div class="priority-item">
          <div class="priority-number">${i + 1}</div>
          <div class="priority-text">${b}</div>
        </div>`).join('')
    : '<div class="text-muted small">See priorities in blueprint</div>';
}

/* ── Success Factors Parser ──────────────────────────────────────────────── */
function parseSuccessFactors(text) {
  const section = extractSection(text, 'Success Factor');
  if (!section) return;

  const el = document.getElementById('successFactorsPanel');
  if (!el) return;

  const bullets = extractBullets(section).slice(0, 5);
  el.innerHTML = bullets.length
    ? bullets.map(b => `
        <div class="d-flex align-items-start gap-2 mb-2">
          <i class="bi bi-star-fill text-warning mt-1" style="font-size:12px;flex-shrink:0"></i>
          <span style="font-size:13.5px">${b}</span>
        </div>`).join('')
    : '<div class="text-muted small">See success factors in blueprint</div>';
}

/* ── Export wrappers ────────────────────────────────────────────────────────*/
function getStoredBlueprintData() {
  const dataEl = document.getElementById('blueprintData');
  try { return JSON.parse(dataEl?.textContent || '{}'); } catch { return {}; }
}
function exportPDF() {
  const b = getStoredBlueprintData();
  window.exportPDF(b.blueprint_text || '', b.idea || 'Startup Blueprint');
}
function exportDOCX() {
  const b = getStoredBlueprintData();
  window.exportDOCX(b.blueprint_text || '', b.idea || 'Startup Blueprint');
}
