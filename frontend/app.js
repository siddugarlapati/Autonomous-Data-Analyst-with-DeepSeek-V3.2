/* ── State ─────────────────────────────────── */
const API = localStorage.getItem('backendUrl') || 'http://localhost:8000';
let sessionId = null;
let datasetPath = null;
let currentCharts = [];
let isAnalyzing = false;

/* ── DOM refs ──────────────────────────────── */
const $ = id => document.getElementById(id);
const uploadZone = $('upload-zone');
const fileInput = $('file-input');
const datasetInfo = $('dataset-info');
const fileName = $('file-name');
const fileSize = $('file-size');
const datasetMeta = $('dataset-meta');
const queryInput = $('query-input');
const sendBtn = $('send-btn');
const messages = $('messages');
const welcomeState = $('welcome-state');
const chatContainer = $('chat-container');
const chartsGrid = $('charts-grid');
const statusDot = $('status-dot');
const statusText = $('status-text');
const toast = $('toast');
const tempInput = $('temperature');
const tempVal = $('temp-val');
const useLocalToggle = $('use-local-toggle');
const localUrlField = $('local-url-field');
const modelSelect = $('model-select');
const lightbox = $('lightbox');
const lightboxImg = $('lightbox-img');

/* ── Init ──────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  checkBackend();
  loadSampleQueries();
  setupEventListeners();
  restoreSettings();
  setInterval(checkBackend, 30000);
});

/* ── Backend Health ────────────────────────── */
async function checkBackend() {
  try {
    const res = await fetch(`${getBackendUrl()}/health`, { signal: AbortSignal.timeout(5000) });
    if (res.ok) {
      statusDot.className = 'status-dot online';
      statusText.textContent = 'Connected';
    } else { throw new Error(); }
  } catch {
    statusDot.className = 'status-dot offline';
    statusText.textContent = 'Offline';
  }
}

function getBackendUrl() {
  return $('backend-url')?.value || API;
}

/* ── Sample Queries ────────────────────────── */
async function loadSampleQueries() {
  try {
    const res = await fetch(`${getBackendUrl()}/sample-queries`);
    const data = await res.json();
    const list = $('queries-list');
    list.innerHTML = data.queries.slice(0, 6).map(q =>
      `<div class="query-chip" onclick="useQuery(this.textContent)">${q}</div>`
    ).join('');
  } catch {
    $('queries-list').innerHTML = [
      'Full exploratory data analysis with statistics.',
      'Find outliers and create box plots.',
      'Show correlation heatmap.',
      'Create 4 different chart types.',
      'Give 5 actionable insights.',
    ].map(q => `<div class="query-chip" onclick="useQuery(this.textContent)">${q}</div>`).join('');
  }
}

function useQuery(text) {
  queryInput.value = text.trim();
  updateSendBtn();
  queryInput.focus();
}

/* ── Event Listeners ───────────────────────── */
function setupEventListeners() {
  // Upload
  uploadZone.addEventListener('click', () => fileInput.click());
  uploadZone.addEventListener('dragover', e => { e.preventDefault(); uploadZone.classList.add('dragging'); });
  uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragging'));
  uploadZone.addEventListener('drop', e => { e.preventDefault(); uploadZone.classList.remove('dragging'); if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); });
  fileInput.addEventListener('change', e => { if (e.target.files[0]) handleFile(e.target.files[0]); });
  $('remove-file').addEventListener('click', removeFile);

  // Input
  queryInput.addEventListener('input', () => { autoResize(queryInput); updateSendBtn(); });
  queryInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); if (!sendBtn.disabled) sendMessage(); }
  });
  sendBtn.addEventListener('click', sendMessage);

  // Tabs
  document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  // Settings
  $('test-backend-btn').addEventListener('click', testBackendConnection);
  $('backend-url').addEventListener('change', e => localStorage.setItem('backendUrl', e.target.value));
  $('clear-charts-btn').addEventListener('click', clearCharts);

  // Model toggle
  useLocalToggle.addEventListener('change', () => {
    const isLocal = useLocalToggle.checked;
    localUrlField.style.display = isLocal ? 'block' : 'none';
    $('api-key-field').style.display = isLocal ? 'none' : 'block';
    populateModels(isLocal);
  });

  // Temperature
  tempInput.addEventListener('input', () => { tempVal.textContent = tempInput.value; });

  // Lightbox
  $('lightbox-close').addEventListener('click', closeLightbox);
  lightbox.querySelector('.lightbox-backdrop').addEventListener('click', closeLightbox);
}

function restoreSettings() {
  const savedUrl = localStorage.getItem('backendUrl');
  if (savedUrl) $('backend-url').value = savedUrl;
  const savedKey = localStorage.getItem('apiKey');
  if (savedKey) $('api-key').value = savedKey;
}

/* ── Model Population ──────────────────────── */
async function populateModels(local) {
  try {
    const res = await fetch(`${getBackendUrl()}/models`);
    const data = await res.json();
    const models = local ? data.local : data.deepseek;
    modelSelect.innerHTML = models.map(m =>
      `<option value="${m.id}">${m.name}</option>`
    ).join('');
  } catch {
    modelSelect.innerHTML = local
      ? '<option value="deepseek-r1:7b">DeepSeek-R1 7B (Local)</option>'
      : '<option value="deepseek-chat">DeepSeek-V3.2 (Cloud)</option>';
  }
}

/* ── File Upload ───────────────────────────── */
async function handleFile(file) {
  const formData = new FormData();
  formData.append('file', file);
  showToast('📂 Uploading dataset...');
  try {
    const res = await fetch(`${getBackendUrl()}/upload`, { method: 'POST', body: formData });
    if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Upload failed'); }
    const data = await res.json();
    sessionId = data.session_id;
    datasetPath = data.dataset_path;
    $('session-id-display').textContent = `Session: ${sessionId}`;

    fileName.textContent = file.name;
    fileSize.textContent = formatBytes(data.file_size);
    datasetMeta.textContent = `Session: ${sessionId}`;
    datasetInfo.style.display = 'block';
    uploadZone.style.display = 'none';
    updateSendBtn();
    showToast('✅ Dataset uploaded!', 'success');
  } catch (e) {
    showToast(`❌ ${e.message}`, 'error');
  }
}

function removeFile() {
  datasetPath = null;
  datasetInfo.style.display = 'none';
  uploadZone.style.display = 'block';
  fileInput.value = '';
  updateSendBtn();
}

/* ── Send Message ──────────────────────────── */
async function sendMessage() {
  const query = queryInput.value.trim();
  if (!query || isAnalyzing) return;

  // Hide welcome, show messages
  welcomeState.style.display = 'none';
  isAnalyzing = true;
  updateSendBtn();

  appendMessage('user', query);
  queryInput.value = '';
  autoResize(queryInput);

  const thinkingId = appendThinking();

  try {
    const payload = buildPayload(query);
    const endpoint = sessionId ? '/chat' : '/analyze';
    const body = sessionId
      ? { session_id: sessionId, message: query, ...getModelConfig() }
      : { query, dataset_path: datasetPath, ...getModelConfig() };

    const res = await fetch(`${getBackendUrl()}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    removeThinking(thinkingId);

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Analysis failed');
    }

    const data = await res.json();
    if (!sessionId) {
      sessionId = data.session_id;
      $('session-id-display').textContent = `Session: ${sessionId}`;
    }

    appendMessage('assistant', data.response, data.charts || []);
    if (data.charts?.length) {
      currentCharts = [...new Set([...currentCharts, ...data.charts])];
      updateChartsTab();
    }
  } catch (e) {
    removeThinking(thinkingId);
    appendMessage('assistant', `❌ Error: ${e.message}\n\nMake sure the backend is running and your API key is set.`);
    showToast(`❌ ${e.message}`, 'error');
  } finally {
    isAnalyzing = false;
    updateSendBtn();
  }
}

function getModelConfig() {
  const apiKey = $('api-key').value;
  if (apiKey) localStorage.setItem('apiKey', apiKey);
  return {
    model_name: modelSelect.value,
    use_local: useLocalToggle.checked,
    local_url: $('local-url').value,
    api_key: apiKey,
    temperature: parseFloat(tempInput.value),
  };
}

function buildPayload(query) {
  return { query, dataset_path: datasetPath, ...getModelConfig() };
}

/* ── Message Rendering ─────────────────────── */
function appendMessage(role, content, charts = []) {
  const id = `msg-${Date.now()}`;
  const isUser = role === 'user';
  const avatar = isUser ? '👤' : '🧠';
  const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  const chartsHtml = charts.length
    ? `<div class="message-charts">${charts.map(c =>
        `<img src="${getBackendUrl()}${c}" class="message-chart-thumb" onclick="openLightbox('${getBackendUrl()}${c}')" />`
      ).join('')}</div>`
    : '';

  const html = `
    <div class="message ${role}" id="${id}">
      <div class="message-avatar">${avatar}</div>
      <div class="message-body">
        <div class="message-content">${formatMarkdown(content)}</div>
        ${chartsHtml}
        <span class="message-time">${time}</span>
      </div>
    </div>`;

  messages.insertAdjacentHTML('beforeend', html);
  chatContainer.scrollTop = chatContainer.scrollHeight;
  return id;
}

function appendThinking() {
  const id = `thinking-${Date.now()}`;
  const html = `
    <div class="message assistant thinking-msg" id="${id}">
      <div class="message-avatar">🧠</div>
      <div class="message-body">
        <div class="message-content">
          <span>Analyzing</span>
          <div class="thinking-dots"><span></span><span></span><span></span></div>
        </div>
      </div>
    </div>`;
  messages.insertAdjacentHTML('beforeend', html);
  chatContainer.scrollTop = chatContainer.scrollHeight;
  return id;
}

function removeThinking(id) { document.getElementById(id)?.remove(); }

function formatMarkdown(text) {
  return text
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/```(\w+)?\n?([\s\S]*?)```/g, (_, lang, code) =>
      `<pre><code class="${lang||''}">${code.trim()}</code></pre>`)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    .replace(/^# (.+)$/gm, '<h3>$1</h3>')
    .replace(/^\- (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>)/gs, '<ul>$1</ul>')
    .replace(/\n\n/g, '<br><br>')
    .replace(/\n/g, '<br>');
}

/* ── Charts Tab ────────────────────────────── */
function updateChartsTab() {
  if (currentCharts.length === 0) {
    chartsGrid.innerHTML = `<div class="empty-charts"><div class="empty-icon">📈</div><p>No charts yet.</p></div>`;
    return;
  }
  chartsGrid.innerHTML = currentCharts.map((c, i) => `
    <div class="chart-card">
      <img src="${getBackendUrl()}${c}" alt="Chart ${i+1}" onclick="openLightbox('${getBackendUrl()}${c}')" />
      <div class="chart-card-meta">Chart ${i+1} · ${c.split('/').pop()}</div>
    </div>`).join('');
}

async function clearCharts() {
  try {
    await fetch(`${getBackendUrl()}/charts`, { method: 'DELETE' });
    currentCharts = [];
    updateChartsTab();
    showToast('🗑 Charts cleared');
  } catch { showToast('❌ Failed to clear charts', 'error'); }
}

/* ── Lightbox ──────────────────────────────── */
function openLightbox(src) { lightboxImg.src = src; lightbox.classList.add('open'); }
function closeLightbox() { lightbox.classList.remove('open'); }

/* ── Tabs ──────────────────────────────────── */
function switchTab(tab) {
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.id === `tab-${tab}`));
  if (tab === 'charts') updateChartsTab();
}

/* ── Settings ──────────────────────────────── */
async function testBackendConnection() {
  const resultEl = $('connection-result');
  resultEl.textContent = 'Testing...';
  resultEl.className = 'connection-result';
  try {
    const res = await fetch(`${getBackendUrl()}/health`, { signal: AbortSignal.timeout(5000) });
    if (res.ok) {
      resultEl.textContent = '✅ Connected successfully!';
      resultEl.className = 'connection-result success';
      checkBackend();
    } else throw new Error();
  } catch {
    resultEl.textContent = '❌ Cannot reach backend. Is it running?';
    resultEl.className = 'connection-result error';
  }
}

/* ── Utilities ─────────────────────────────── */
function updateSendBtn() {
  const hasQuery = queryInput.value.trim().length > 0;
  sendBtn.disabled = !hasQuery || isAnalyzing;
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 150) + 'px';
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

let toastTimer;
function showToast(msg, type = 'info') {
  toast.textContent = msg;
  toast.className = 'toast show';
  if (type === 'success') toast.style.borderColor = 'var(--green)';
  else if (type === 'error') toast.style.borderColor = 'var(--red)';
  else toast.style.borderColor = 'var(--border)';
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3500);
}
