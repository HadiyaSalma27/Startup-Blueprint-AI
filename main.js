/**
 * main.js — Shared utilities across all pages
 * Dark mode, status check, KB modal, drag-and-drop
 */

/* ── Dark Mode ──────────────────────────────────────────────────────────── */
(function () {
  const savedTheme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', savedTheme);
})();

document.addEventListener('DOMContentLoaded', () => {
  // Sync icon with current theme
  const theme = document.documentElement.getAttribute('data-theme');
  updateDarkModeIcon(theme);

  const toggle = document.getElementById('darkModeToggle');
  if (toggle) {
    toggle.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme');
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
      updateDarkModeIcon(next);
    });
  }

  // Status check
  checkStatus();
  setInterval(checkStatus, 30000);

  // KB modal events
  setupKBModal();
});

function updateDarkModeIcon(theme) {
  const icon = document.getElementById('darkModeIcon');
  if (!icon) return;
  icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon-stars';
}

/* ── API Status Check ────────────────────────────────────────────────────── */
async function checkStatus() {
  const dot = document.getElementById('statusDot');
  const text = document.getElementById('statusText');
  if (!dot || !text) return;

  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    if (data.status === 'ok') {
      if (data.demo_mode) {
        dot.className = 'status-dot demo';
        text.textContent = 'Demo Mode';
      } else {
        dot.className = 'status-dot online';
        text.textContent = 'IBM watsonx';
      }
    }
  } catch {
    dot.className = 'status-dot offline';
    text.textContent = 'Offline';
  }
}

/* ── Knowledge Base Modal ────────────────────────────────────────────────── */
function setupKBModal() {
  const modal = document.getElementById('kbModal');
  if (!modal) return;

  modal.addEventListener('show.bs.modal', () => {
    loadDocuments();
    loadRAGStats();
  });

  // File input change
  const fileInput = document.getElementById('kbFileInput');
  if (fileInput) {
    fileInput.addEventListener('change', (e) => {
      uploadFiles(e.target.files);
    });
  }

  // Drag and drop
  const dropZone = document.getElementById('kbDropZone');
  if (dropZone) {
    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropZone.classList.add('drag-over');
    });
    dropZone.addEventListener('dragleave', () => {
      dropZone.classList.remove('drag-over');
    });
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropZone.classList.remove('drag-over');
      uploadFiles(e.dataTransfer.files);
    });
  }
}

async function loadDocuments() {
  const container = document.getElementById('documentsList');
  if (!container) return;

  container.innerHTML = `
    <div class="text-center text-muted py-3">
      <div class="spinner-border spinner-border-sm mb-2"></div>
      <div class="small">Loading documents...</div>
    </div>`;

  try {
    const res = await fetch('/api/documents');
    const data = await res.json();

    if (!data.documents || data.documents.length === 0) {
      container.innerHTML = `
        <div class="text-center text-muted py-3 small">
          <i class="bi bi-inbox d-block mb-2" style="font-size:24px"></i>
          No documents in knowledge base yet.<br>Upload some to enable RAG.
        </div>`;
      return;
    }

    const icons = { pdf: '📄', txt: '📝', docx: '📋', xlsx: '📊', csv: '📊', md: '📑', pptx: '📸' };
    container.innerHTML = data.documents.map(doc => {
      const ext = doc.filename.split('.').pop().toLowerCase();
      const icon = icons[ext] || '📎';
      const badge = doc.indexed
        ? `<span class="doc-badge-indexed">Indexed</span>`
        : `<span class="doc-badge-pending">Pending</span>`;
      return `
        <div class="doc-item" id="doc-${doc.filename.replace(/\./g, '_')}">
          <span class="doc-icon">${icon}</span>
          <div class="flex-grow-1 min-w-0">
            <div class="doc-name text-truncate">${doc.filename}</div>
            <div class="doc-meta">${doc.size_kb} KB · ${doc.location} ${badge}</div>
          </div>
          <button class="btn btn-icon btn-sm text-danger" onclick="deleteDocument('${doc.filename}')" title="Remove">
            <i class="bi bi-trash"></i>
          </button>
        </div>`;
    }).join('');
  } catch (e) {
    container.innerHTML = `<div class="text-danger small px-2">Failed to load documents: ${e.message}</div>`;
  }
}

async function loadRAGStats() {
  const el = document.getElementById('ragStatsContent');
  if (!el) return;
  try {
    const res = await fetch('/api/rag/stats');
    const data = await res.json();
    const s = data.stats || {};
    el.innerHTML = `
      <div class="d-flex flex-wrap gap-3">
        <span><strong>${s.total_documents || 0}</strong> documents</span>
        <span><strong>${s.vector_store_type || '—'}</strong> vector store</span>
        <span>Ready: <strong>${s.vector_store_ready ? '✅' : '❌'}</strong></span>
        <span>Chunk size: <strong>${s.chunk_size || 512}</strong></span>
      </div>`;
  } catch {
    el.innerHTML = '<span class="text-muted">Stats unavailable</span>';
  }
}

async function uploadFiles(fileList) {
  if (!fileList || !fileList.length) return;
  const progressEl = document.getElementById('uploadProgress');
  const progressText = document.getElementById('uploadProgressText');

  for (const file of Array.from(fileList)) {
    if (progressEl) progressEl.classList.remove('d-none');
    if (progressText) progressText.textContent = `Uploading ${file.name}...`;

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('/api/upload', { method: 'POST', body: formData });
      const data = await res.json();
      if (data.success) {
        showToast(`✅ ${file.name} ingested (${data.chunks} chunks)`, 'success');
      } else {
        showToast(`❌ ${file.name}: ${data.error}`, 'danger');
      }
    } catch (e) {
      showToast(`❌ Upload failed: ${e.message}`, 'danger');
    }
  }

  if (progressEl) progressEl.classList.add('d-none');
  loadDocuments();
  loadRAGStats();
}

async function deleteDocument(filename) {
  if (!confirm(`Remove "${filename}" from the knowledge base?`)) return;
  try {
    const res = await fetch(`/api/documents/${encodeURIComponent(filename)}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.success) {
      showToast(`Removed: ${filename}`, 'warning');
      loadDocuments();
    }
  } catch (e) {
    showToast('Delete failed: ' + e.message, 'danger');
  }
}

/* ── Toast Notifications ────────────────────────────────────────────────── */
function showToast(message, type = 'info', duration = 4000) {
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:9999;display:flex;flex-direction:column;gap:8px;';
    document.body.appendChild(container);
  }

  const bgMap = { success: '#16a34a', danger: '#dc2626', warning: '#d97706', info: '#3b82d4' };
  const toast = document.createElement('div');
  toast.style.cssText = `
    background:${bgMap[type] || bgMap.info};
    color:#fff;
    padding:12px 18px;
    border-radius:10px;
    font-size:13.5px;
    font-weight:500;
    box-shadow:0 4px 12px rgba(0,0,0,0.2);
    max-width:340px;
    animation:slideUp 0.2s ease;
    cursor:pointer;
  `;
  toast.textContent = message;
  toast.onclick = () => toast.remove();
  container.appendChild(toast);
  setTimeout(() => toast.remove(), duration);
}

/* ── Export helpers (shared across pages) ───────────────────────────────── */
async function exportPDF(blueprintText, idea) {
  showToast('Generating PDF...', 'info');
  try {
    const res = await fetch('/api/export/pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ blueprint_text: blueprintText || '', idea: idea || 'Startup Blueprint' }),
    });
    if (!res.ok) throw new Error('PDF generation failed');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `startup_blueprint_${Date.now()}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('✅ PDF downloaded!', 'success');
  } catch (e) {
    showToast('❌ PDF export failed: ' + e.message, 'danger');
  }
}

async function exportDOCX(blueprintText, idea) {
  showToast('Generating DOCX...', 'info');
  try {
    const res = await fetch('/api/export/docx', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ blueprint_text: blueprintText || '', idea: idea || 'Startup Blueprint' }),
    });
    if (!res.ok) throw new Error('DOCX generation failed');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `startup_blueprint_${Date.now()}.docx`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('✅ DOCX downloaded!', 'success');
  } catch (e) {
    showToast('❌ DOCX export failed: ' + e.message, 'danger');
  }
}

/* ── Markdown renderer ────────────────────────────────────────────────────── */
function renderMarkdown(text) {
  if (typeof marked === 'undefined') return `<pre>${text}</pre>`;
  marked.setOptions({ breaks: true, gfm: true });
  const raw = marked.parse(text);
  return typeof DOMPurify !== 'undefined' ? DOMPurify.sanitize(raw) : raw;
}

/* ── Scroll to element ────────────────────────────────────────────────────── */
function scrollToSection(id) {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
