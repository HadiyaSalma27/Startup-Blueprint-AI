/**
 * chat.js — Chat interface controller
 * Handles message sending, agent activity simulation, history sidebar,
 * and blueprint result display on the index page.
 */

/* ── State ──────────────────────────────────────────────────────────────── */
let isGenerating = false;
let currentBlueprintText = '';
let currentIdea = '';

/* ── DOM refs ────────────────────────────────────────────────────────────── */
const chatInput      = () => document.getElementById('chatInput');
const sendBtn        = () => document.getElementById('sendBtn');
const sendIcon       = () => document.getElementById('sendIcon');
const chatMessages   = () => document.getElementById('chatMessages');
const welcomeScreen  = () => document.getElementById('welcomeScreen');
const agentActivity  = () => document.getElementById('agentActivity');
const charCount      = () => document.getElementById('charCount');

/* ── Init ────────────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  loadHistory();

  const input = chatInput();
  if (input) {
    input.addEventListener('input', onInputChange);
    input.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') sendMessage();
    });
    // Auto-resize textarea
    input.addEventListener('input', autoResizeTextarea);
  }
});

function autoResizeTextarea() {
  const ta = chatInput();
  if (!ta) return;
  ta.style.height = 'auto';
  ta.style.height = Math.min(ta.scrollHeight, 200) + 'px';
}

function onInputChange() {
  const ta = chatInput();
  const cc = charCount();
  if (!ta || !cc) return;
  cc.textContent = `${ta.value.length} / 2000`;
  cc.style.color = ta.value.length > 1800 ? 'var(--danger)' : 'var(--text-subtle)';
}

/* ── Send Message ────────────────────────────────────────────────────────── */
async function sendMessage() {
  if (isGenerating) return;
  const input = chatInput();
  const message = input?.value.trim();
  if (!message) return;

  isGenerating = true;
  input.value = '';
  autoResizeTextarea();
  onInputChange();

  // Show chat area, hide welcome
  showChatArea();

  // Append user message
  appendMessage('user', message);

  // Determine if this is a blueprint generation or follow-up chat
  const hasBlueprint = currentBlueprintText.length > 0;
  if (hasBlueprint && message.length < 100 && !isStartupIdeaInput(message)) {
    // Follow-up chat
    await sendChatMessage(message);
  } else {
    // Blueprint generation
    currentIdea = message;
    await generateBlueprint(message);
  }
}

function isStartupIdeaInput(text) {
  const keywords = ['startup', 'app', 'platform', 'service', 'product', 'business',
    'idea', 'build', 'create', 'launch', 'company', 'solution', 'want to'];
  return keywords.some(k => text.toLowerCase().includes(k));
}

/* ── Generate Blueprint ──────────────────────────────────────────────────── */
async function generateBlueprint(idea) {
  setLoading(true);
  showAgentActivity(true);
  simulateAgentProgress();

  const typingId = showTypingIndicator();

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ idea }),
    });
    const data = await res.json();

    removeTypingIndicator(typingId);
    hideAgentActivity();

    if (data.success) {
      currentBlueprintText = data.blueprint_text;

      // Render blueprint message
      appendBlueprintMessage(data);

      // Update sidebar history
      loadHistory();

      // Show active blueprint bar
      showActiveBlueprintBar(idea);
    } else {
      appendMessage('ai', `⚠️ Error: ${data.error || 'Generation failed. Please try again.'}`);
    }
  } catch (e) {
    removeTypingIndicator(typingId);
    hideAgentActivity();
    appendMessage('ai', `⚠️ Network error: ${e.message}`);
  } finally {
    setLoading(false);
  }
}

/* ── Follow-up Chat ──────────────────────────────────────────────────────── */
async function sendChatMessage(message) {
  setLoading(true);
  const typingId = showTypingIndicator();

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    removeTypingIndicator(typingId);

    if (data.success) {
      appendMessage('ai', data.response, { isMarkdown: true });
    } else {
      appendMessage('ai', `⚠️ ${data.error}`);
    }
  } catch (e) {
    removeTypingIndicator(typingId);
    appendMessage('ai', `⚠️ Error: ${e.message}`);
  } finally {
    setLoading(false);
  }
}

/* ── UI Helpers ──────────────────────────────────────────────────────────── */
function showChatArea() {
  const welcome = welcomeScreen();
  const msgs = chatMessages();
  if (welcome) welcome.classList.add('d-none');
  if (msgs) msgs.classList.remove('d-none');
}

function setLoading(loading) {
  isGenerating = loading;
  const btn = sendBtn();
  const icon = sendIcon();
  if (!btn || !icon) return;
  btn.disabled = loading;
  icon.className = loading ? 'bi bi-hourglass-split' : 'bi bi-send-fill';
}

function showAgentActivity(show) {
  const el = agentActivity();
  if (!el) return;
  el.classList.toggle('d-none', !show);
  if (show) resetAgentSteps();
}
function hideAgentActivity() { showAgentActivity(false); }

function resetAgentSteps() {
  for (let i = 0; i <= 5; i++) {
    const step = document.getElementById(`agentStep${i}`);
    if (!step) continue;
    step.classList.remove('active', 'done');
    const status = step.querySelector('.step-status');
    if (status) status.innerHTML = '<i class="bi bi-clock text-muted"></i>';
  }
  const step0 = document.getElementById('agentStep0');
  if (step0) {
    step0.classList.add('active');
    const status = step0.querySelector('.step-status');
    if (status) status.innerHTML = '<div class="spinner-border spinner-border-sm text-primary"></div>';
  }
}

function simulateAgentProgress() {
  const delays = [800, 2000, 4000, 6000, 8000, 10000];
  delays.forEach((delay, i) => {
    setTimeout(() => {
      // Mark previous step as done
      if (i > 0) markStepDone(i - 1);
      // Activate current step
      if (i < 6) activateStep(i);
    }, delay);
  });
}

function activateStep(index) {
  const step = document.getElementById(`agentStep${index}`);
  if (!step) return;
  step.classList.add('active');
  const status = step.querySelector('.step-status');
  if (status) status.innerHTML = '<div class="spinner-border spinner-border-sm text-primary"></div>';
}

function markStepDone(index) {
  const step = document.getElementById(`agentStep${index}`);
  if (!step) return;
  step.classList.remove('active');
  step.classList.add('done');
  const status = step.querySelector('.step-status');
  if (status) status.innerHTML = '<i class="bi bi-check-circle-fill text-success"></i>';
}

function appendMessage(role, content, options = {}) {
  const msgs = chatMessages();
  if (!msgs) return;

  const isAI = role === 'ai' || role === 'assistant';
  const avatarIcon = isAI ? 'bi-cpu-fill' : 'bi-person-fill';
  const avatarClass = isAI ? 'ai' : 'user';
  const roleName = isAI ? 'Startup Blueprint AI' : 'You';
  const msgClass = isAI ? '' : 'user-message';

  const rendered = options.isMarkdown !== false && isAI
    ? renderMarkdown(content)
    : escapeHtml(content);

  const id = 'msg-' + Date.now();
  const el = document.createElement('div');
  el.className = 'chat-message fade-in';
  el.id = id;
  el.innerHTML = `
    <div class="message-avatar ${avatarClass}">
      <i class="bi ${avatarIcon}"></i>
    </div>
    <div class="message-body">
      <div class="message-role">${roleName}</div>
      <div class="message-content ${msgClass}">${rendered}</div>
    </div>`;
  msgs.appendChild(el);
  msgs.scrollTop = msgs.scrollHeight;
  return id;
}

function appendBlueprintMessage(data) {
  const msgs = chatMessages();
  if (!msgs) return;

  const scores = data.scores || {};
  const overall = scores.overall || 6.5;
  const scoreColor = overall >= 7 ? 'success' : overall >= 5 ? 'warning' : 'danger';

  const scoreStrip = `
    <div class="d-flex flex-wrap gap-2 mb-3">
      ${[
        ['Innovation', scores.innovation, 'secondary'],
        ['Market', scores.market_potential, 'success'],
        ['Execution', scores.execution_feasibility, 'info'],
        ['Funding', scores.funding_attractiveness, 'warning'],
        ['Regulatory', scores.regulatory_complexity, 'danger'],
      ].map(([label, val, color]) => `
        <span class="badge bg-${color}-soft text-${color}" style="font-size:12px;padding:5px 10px">
          ${label}: ${val || '—'}/10
        </span>`).join('')}
      <span class="badge bg-primary text-white" style="font-size:13px;padding:5px 12px;font-weight:700">
        Overall: ${overall}/10
      </span>
    </div>`;

  const rendered = renderMarkdown(data.blueprint_text);

  const el = document.createElement('div');
  el.className = 'chat-message fade-in';
  el.innerHTML = `
    <div class="message-avatar ai">
      <i class="bi bi-cpu-fill"></i>
    </div>
    <div class="message-body">
      <div class="message-role d-flex align-items-center gap-2">
        Startup Blueprint AI
        ${data.metadata?.demo_mode
          ? '<span class="badge bg-warning text-dark" style="font-size:10px">DEMO</span>'
          : '<span class="badge bg-success" style="font-size:10px"><i class="bi bi-cpu me-1"></i>IBM watsonx</span>'}
        <span class="text-muted" style="font-size:11px">${data.metadata?.elapsed_seconds || '—'}s · ${data.metadata?.sources_count || 0} KB sources</span>
      </div>
      <div class="message-content">
        ${scoreStrip}
        ${rendered}
        <div class="message-actions mt-3 pt-3" style="border-top:1px solid var(--border)">
          <a href="/blueprint" class="btn btn-xs btn-primary">
            <i class="bi bi-eye me-1"></i>Full Blueprint
          </a>
          <a href="/dashboard" class="btn btn-xs btn-outline-primary">
            <i class="bi bi-bar-chart me-1"></i>Dashboard
          </a>
          <button class="btn btn-xs btn-outline-success" onclick="exportCurrentPDF()">
            <i class="bi bi-filetype-pdf me-1"></i>PDF
          </button>
          <button class="btn btn-xs btn-outline-info" onclick="exportCurrentDOCX()">
            <i class="bi bi-file-word me-1"></i>DOCX
          </button>
        </div>
      </div>
    </div>`;
  msgs.appendChild(el);
  msgs.scrollTop = msgs.scrollHeight;
}

function showTypingIndicator() {
  const msgs = chatMessages();
  if (!msgs) return null;

  const id = 'typing-' + Date.now();
  const el = document.createElement('div');
  el.className = 'chat-message fade-in';
  el.id = id;
  el.innerHTML = `
    <div class="message-avatar ai"><i class="bi bi-cpu-fill"></i></div>
    <div class="message-body">
      <div class="message-role">Startup Blueprint AI</div>
      <div class="typing-indicator">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    </div>`;
  msgs.appendChild(el);
  msgs.scrollTop = msgs.scrollHeight;
  return id;
}

function removeTypingIndicator(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function showActiveBlueprintBar(idea) {
  const bar = document.getElementById('activeBlueprintBar');
  const title = document.getElementById('activeBlueprintTitle');
  if (bar) bar.classList.remove('d-none');
  if (title) title.textContent = `Blueprint ready: "${idea.substring(0, 60)}..."`;
}

/* ── Quick Starts ────────────────────────────────────────────────────────── */
function useQuickStart(btn) {
  const input = chatInput();
  if (!input) return;
  // Strip icon text (first word if it's an icon)
  let text = btn.textContent.trim();
  input.value = text;
  onInputChange();
  autoResizeTextarea();
  input.focus();
}

/* ── Export from chat page ───────────────────────────────────────────────── */
function exportCurrentPDF() {
  exportPDF(currentBlueprintText, currentIdea);
}
function exportCurrentDOCX() {
  exportDOCX(currentBlueprintText, currentIdea);
}

/* ── Clear History ───────────────────────────────────────────────────────── */
async function clearHistory() {
  if (!confirm('Clear all conversation history?')) return;
  try {
    await fetch('/api/history/clear', { method: 'POST' });
    currentBlueprintText = '';
    currentIdea = '';
    const msgs = chatMessages();
    if (msgs) { msgs.innerHTML = ''; msgs.classList.add('d-none'); }
    const welcome = welcomeScreen();
    if (welcome) welcome.classList.remove('d-none');
    document.getElementById('activeBlueprintBar')?.classList.add('d-none');
    loadHistory();
    showToast('History cleared', 'info');
  } catch (e) {
    showToast('Failed to clear history', 'danger');
  }
}

/* ── Load History Sidebar ────────────────────────────────────────────────── */
async function loadHistory() {
  const container = document.getElementById('blueprintHistory');
  if (!container) return;

  try {
    const res = await fetch('/api/history');
    const data = await res.json();

    const blueprints = (data.blueprints || []).reverse();
    if (blueprints.length === 0) {
      container.innerHTML = `
        <div class="empty-history">
          <i class="bi bi-inbox"></i>
          <span>No blueprints yet</span>
        </div>`;
      return;
    }

    container.innerHTML = blueprints.map(b => `
      <div class="history-item" onclick="loadBlueprint('${b.id}')">
        <div class="history-item-idea">${b.idea}</div>
        <div class="d-flex justify-content-between mt-1">
          <span class="history-item-meta">${new Date(b.timestamp).toLocaleDateString()}</span>
          <span class="history-item-score">
            ${b.scores?.overall ? b.scores.overall + '/10' : '—'}
          </span>
        </div>
      </div>`).join('');
  } catch {
    container.innerHTML = `<div class="text-muted small px-2 py-1">History unavailable</div>`;
  }
}

async function loadBlueprint(blueprintId) {
  try {
    const res = await fetch(`/api/blueprint/${blueprintId}`);
    const data = await res.json();
    if (data.success && data.blueprint) {
      const b = data.blueprint;
      currentBlueprintText = b.blueprint_text;
      currentIdea = b.idea;

      showChatArea();
      appendMessage('user', b.idea);
      appendBlueprintMessage({
        blueprint_text: b.blueprint_text,
        scores: b.scores,
        rag_sources: [],
        agent_outputs: {},
        metadata: b.metadata || {},
      });
      showActiveBlueprintBar(b.idea);
    }
  } catch (e) {
    showToast('Failed to load blueprint', 'danger');
  }
}

/* ── Escape HTML ─────────────────────────────────────────────────────────── */
function escapeHtml(text) {
  const div = document.createElement('div');
  div.appendChild(document.createTextNode(text));
  return div.innerHTML;
}
