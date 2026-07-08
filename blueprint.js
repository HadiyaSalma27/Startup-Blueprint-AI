/**
 * blueprint.js — Blueprint page controller
 * Renders markdown blueprint, generates TOC, score strip, history sidebar
 */

document.addEventListener('DOMContentLoaded', () => {
  const dataEl = document.getElementById('blueprintData');
  if (!dataEl) return;

  let blueprint;
  try {
    blueprint = JSON.parse(dataEl.textContent);
  } catch {
    return;
  }

  if (!blueprint || !blueprint.blueprint_text) return;

  // Render blueprint content
  renderBlueprintContent(blueprint.blueprint_text);

  // Animate score strip
  animateScoreStrip(blueprint.scores || {});

  // Generate TOC
  generateTOC();

  // Load history sidebar
  loadBlueprintHistorySidebar();
});

/* ── Render Blueprint ────────────────────────────────────────────────────── */
function renderBlueprintContent(markdownText) {
  const container = document.getElementById('blueprintContent');
  if (!container) return;
  container.innerHTML = renderMarkdown(markdownText);
  container.classList.add('fade-in');

  // Add copy buttons to code blocks
  container.querySelectorAll('table').forEach(table => {
    table.classList.add('table', 'table-bordered');
  });
}

/* ── Score Strip Animation ───────────────────────────────────────────────── */
function animateScoreStrip(scores) {
  const map = {
    'score-innovation': scores.innovation || 6.5,
    'score-market': scores.market_potential || 7.0,
    'score-execution': scores.execution_feasibility || 6.5,
    'score-funding': scores.funding_attractiveness || 6.5,
    'score-regulatory': scores.regulatory_complexity || 6.0,
    'score-overall': scores.overall || 6.5,
  };

  Object.entries(map).forEach(([id, val]) => {
    const el = document.getElementById(id);
    if (!el) return;
    // Animate count up
    let start = 0;
    const end = parseFloat(val);
    const duration = 800;
    const step = end / (duration / 16);
    const timer = setInterval(() => {
      start = Math.min(start + step, end);
      el.textContent = start.toFixed(1);
      if (start >= end) {
        el.textContent = end.toFixed(1);
        clearInterval(timer);
      }
    }, 16);

    // Color based on score
    const parent = el.closest('.score-item');
    if (parent) {
      if (val >= 7) parent.style.borderColor = 'var(--success)';
      else if (val >= 5) parent.style.borderColor = 'var(--warning)';
      else parent.style.borderColor = 'var(--danger)';
    }
  });
}

/* ── Generate Table of Contents ──────────────────────────────────────────── */
function generateTOC() {
  const content = document.getElementById('blueprintContent');
  const toc = document.getElementById('blueprintTOC');
  if (!content || !toc) return;

  const headings = content.querySelectorAll('h2, h3');
  if (headings.length === 0) {
    toc.innerHTML = '<div class="text-muted small ps-2 py-1">No sections found</div>';
    return;
  }

  toc.innerHTML = '';
  headings.forEach((h, i) => {
    const id = `section-${i}`;
    h.id = id;
    const link = document.createElement('a');
    link.className = 'toc-item';
    link.href = `#${id}`;
    link.style.paddingLeft = h.tagName === 'H3' ? '20px' : '10px';
    link.style.fontSize = h.tagName === 'H3' ? '12px' : '13px';
    link.textContent = h.textContent.replace(/[🚀💡💰⚠️]/g, '').trim();
    link.onclick = (e) => {
      e.preventDefault();
      h.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };
    toc.appendChild(link);
  });
}

/* ── History Sidebar ─────────────────────────────────────────────────────── */
async function loadBlueprintHistorySidebar() {
  const container = document.getElementById('blueprintHistorySidebar');
  if (!container) return;

  try {
    const res = await fetch('/api/history');
    const data = await res.json();
    const blueprints = (data.blueprints || []).reverse();

    if (!blueprints.length) {
      container.innerHTML = '<div class="text-muted small p-3">No previous blueprints</div>';
      return;
    }

    container.innerHTML = blueprints.map(b => `
      <div class="history-item" onclick="navigateToBlueprint('${b.id}')">
        <div class="history-item-idea">${b.idea}</div>
        <div class="d-flex justify-content-between mt-1">
          <span class="history-item-meta">${new Date(b.timestamp).toLocaleDateString()}</span>
          <span class="history-item-score">${b.scores?.overall ? b.scores.overall + '/10' : '—'}</span>
        </div>
      </div>`).join('');
  } catch {
    container.innerHTML = '<div class="text-muted small p-3">History unavailable</div>';
  }
}

async function navigateToBlueprint(id) {
  // In a full app we'd load the blueprint by ID and re-render;
  // For now, navigate to chat and load it there
  window.location.href = '/';
}

/* ── Export wrappers ────────────────────────────────────────────────────────*/
function getStoredBlueprintData() {
  const dataEl = document.getElementById('blueprintData');
  try {
    return JSON.parse(dataEl?.textContent || '{}');
  } catch { return {}; }
}

function exportPDF() {
  const b = getStoredBlueprintData();
  window.exportPDF(b.blueprint_text || '', b.idea || 'Startup Blueprint');
}

function exportDOCX() {
  const b = getStoredBlueprintData();
  window.exportDOCX(b.blueprint_text || '', b.idea || 'Startup Blueprint');
}
