/* ============================================================
   DataChain Marketplace — SPA Logic
   ============================================================ */

const API = 'http://localhost:8000';

// ─── State ──────────────────────────────────────────────────
let state = {
  token: null,
  user: null,
  datasets: [],
  activeTask: null,       // current mission
  activeMissionDataset: null, // dataset that triggered mission
  selectedFiles: [],
  verifyResult: null,
  chatHistory: [],
};

// ─── Bootstrap ──────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
  const saved = localStorage.getItem('dc_token');
  const savedUser = localStorage.getItem('dc_user');
  if (saved && savedUser) {
    state.token = saved;
    state.user = JSON.parse(savedUser);
    enterApp();
  }
});

// ─── Auth helpers ───────────────────────────────────────────
function showRegister() {
  document.getElementById('auth-login-form').style.display = 'none';
  document.getElementById('auth-register-form').style.display = 'block';
  document.getElementById('auth-sub').textContent = 'Create your marketplace account';
}
function showLogin() {
  document.getElementById('auth-login-form').style.display = 'block';
  document.getElementById('auth-register-form').style.display = 'none';
  document.getElementById('auth-sub').textContent = 'Sign in to access AI datasets';
}

async function doLogin() {
  const username = document.getElementById('login-username').value.trim();
  const password = document.getElementById('login-password').value.trim();
  if (!username || !password) return toast('Please fill in all fields.', 'error');

  const btn = document.getElementById('login-btn');
  btn.disabled = true; btn.textContent = 'Signing in…';
  try {
    const res = await api('/auth/login', 'POST', { username, password });
    onAuthSuccess(res);
  } catch (e) {
    toast(e.message || 'Login failed.', 'error');
  } finally {
    btn.disabled = false; btn.textContent = 'Sign In';
  }
}

async function doRegister() {
  const username = document.getElementById('reg-username').value.trim();
  const password = document.getElementById('reg-password').value.trim();
  if (!username || !password) return toast('Please fill in all fields.', 'error');
  if (password.length < 4) return toast('Password must be at least 4 characters.', 'error');

  const btn = document.getElementById('reg-btn');
  btn.disabled = true; btn.textContent = 'Creating account…';
  try {
    const res = await api('/auth/register', 'POST', { username, password });
    onAuthSuccess(res);
    toast(`Welcome, ${res.user.username}! You start with 5 🪙 tokens.`, 'success');
  } catch (e) {
    toast(e.message || 'Registration failed.', 'error');
  } finally {
    btn.disabled = false; btn.textContent = 'Create Account';
  }
}

function onAuthSuccess(res) {
  state.token = res.access_token;
  state.user = res.user;
  localStorage.setItem('dc_token', state.token);
  localStorage.setItem('dc_user', JSON.stringify(state.user));
  enterApp();
  document.getElementById('chat-widget').style.display = 'block';
  toast(`Welcome back, ${state.user.username}!`, 'success');
}

function logout() {
  localStorage.removeItem('dc_token');
  localStorage.removeItem('dc_user');
  state = { token: null, user: null, datasets: [], activeTask: null, activeMissionDataset: null, selectedFiles: [], verifyResult: null };
  document.getElementById('main-nav').style.display = 'none';
  document.getElementById('chat-widget').style.display = 'none';
  showPage('auth');
}

function enterApp() {
  document.getElementById('main-nav').style.display = 'flex';
  updateNavBalance();
  document.getElementById('chat-widget').style.display = 'block';
  navigate('marketplace');
}

// ─── Navigation ─────────────────────────────────────────────
function navigate(page) {
  // Close modal
  document.getElementById('token-modal').classList.remove('open');

  document.querySelectorAll('.nav-links a').forEach(a => a.classList.remove('active'));
  const navEl = document.getElementById('nav-' + page);
  if (navEl) navEl.classList.add('active');

  showPage(page);

  if (page === 'marketplace') loadMarketplace();
  if (page === 'wallet') loadWallet();
  if (page === 'tasks') renderTaskPage();
}

function showPage(name) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const el = document.getElementById('page-' + name);
  if (el) el.classList.add('active');
}

// ─── Balance Sync ───────────────────────────────────────────
async function refreshUser() {
  try {
    const u = await api('/auth/me');
    state.user = u;
    localStorage.setItem('dc_user', JSON.stringify(u));
    updateNavBalance();
  } catch (_) { }
}

function updateNavBalance() {
  const bal = state.user?.token_balance ?? 0;
  document.getElementById('nav-balance-val').textContent = bal.toFixed(2);
  document.getElementById('market-balance') && (document.getElementById('market-balance').textContent = bal.toFixed(2));
}

// ─── Marketplace ────────────────────────────────────────────
async function loadMarketplace() {
  await refreshUser();
  updateNavBalance();
  const grid = document.getElementById('dataset-grid');
  grid.innerHTML = `
    <div class="card dataset-card"><div class="skeleton" style="height:220px"></div></div>
    <div class="card dataset-card"><div class="skeleton" style="height:220px"></div></div>
    <div class="card dataset-card"><div class="skeleton" style="height:220px"></div></div>`;

  try {
    state.datasets = await api('/datasets');
    renderDatasets();
  } catch (e) {
    grid.innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">Failed to load datasets</div><div class="empty-sub">${e.message}</div></div>`;
  }
}

function renderDatasets() {
  const grid = document.getElementById('dataset-grid');
  const balance = state.user?.token_balance ?? 0;
  if (!state.datasets.length) {
    grid.innerHTML = `<div class="empty-state"><div class="empty-icon">📭</div><div class="empty-title">No datasets available</div></div>`;
    return;
  }

  grid.innerHTML = state.datasets.map(d => {
    const canAfford = balance >= d.dynamic_price;
    const catClass = `cat-${d.category}`;
    const catLabel = { images: '🖼 Images', audio: '🎙 Audio', text: '📝 Text', medical: '🏥 Medical', annotations: '✏️ Annotations' }[d.category] || d.category;
    const tagList = (d.tags || '').split(',').filter(Boolean).slice(0, 3);
    const qPct = Math.round(d.quality_score * 100);

    return `
    <div class="card dataset-card">
      <div class="dataset-category-tag ${catClass}">${catLabel}</div>
      <div class="dataset-name">${d.name}</div>
      <div class="dataset-desc">${d.description}</div>

      <div class="dataset-meta">
        <div class="meta-item">
          <span class="meta-label">Records</span>
          <span class="meta-value">${fmtNum(d.records_count)}</span>
        </div>
        <div class="meta-item">
          <span class="meta-label">Size</span>
          <span class="meta-value">${d.size_mb >= 1000 ? (d.size_mb / 1000).toFixed(1) + ' GB' : d.size_mb + ' MB'}</span>
        </div>
        <div class="meta-item">
          <span class="meta-label">Demand</span>
          <span class="meta-value text-gold">${d.demand_index}×</span>
        </div>
      </div>

      <div class="quality-bar-wrap">
        <div class="quality-bar-label">
          <span>Quality Score</span><span>${qPct}%</span>
        </div>
        <div class="quality-bar-bg">
          <div class="quality-bar-fill" style="width:${qPct}%"></div>
        </div>
      </div>

      ${tagList.length ? `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px">${tagList.map(t => `<span class="chip">${t}</span>`).join('')}</div>` : ''}

      <div class="dataset-footer">
        <div class="price-display">
          <span class="price-value">${d.dynamic_price}</span>
          <span class="price-unit">🪙 DCTK</span>
        </div>
        ${canAfford
        ? `<button class="btn btn-success" onclick="downloadDataset(${d.id})">⬇ Download</button>`
        : `<button class="btn btn-purple" onclick="triggerMission(${d.id})">🎯 Get Mission</button>`
      }
      </div>
    </div>`;
  }).join('');
}

async function downloadDataset(id) {
  const d = state.datasets.find(x => x.id === id);
  if (!d) return;
  try {
    const res = await api(`/datasets/${id}/download`, 'POST');
    await refreshUser();
    renderDatasets();
    toast(`✅ ${res.message} (−${res.tokens_spent} 🪙)`, 'success');
  } catch (e) {
    if (e.status === 402) {
      triggerMission(id);
    } else {
      toast(e.message || 'Download failed.', 'error');
    }
  }
}

// ─── Mission Modal ──────────────────────────────────────────
async function triggerMission(datasetId) {
  const d = state.datasets.find(x => x.id === datasetId);
  if (!d) return;
  state.activeMissionDataset = d;

  const balance = state.user?.token_balance ?? 0;
  const shortfall = (d.dynamic_price - balance).toFixed(2);

  document.getElementById('modal-subtitle').textContent = `You need more tokens to download "${d.name}".`;
  document.getElementById('modal-shortfall').textContent = `${shortfall} 🪙`;
  document.getElementById('mission-loading').style.display = 'block';
  document.getElementById('mission-content').style.display = 'none';
  document.getElementById('token-modal').classList.add('open');

  try {
    const task = await api('/agent/task', 'POST', {
      user_balance: balance,
      dataset_price: d.dynamic_price,
      dataset_id: datasetId,
    });

    state.activeTask = task;

    document.getElementById('mission-title').textContent = task.title;
    document.getElementById('mission-reward').textContent = `+${task.reward_tokens} 🪙`;
    document.getElementById('mission-desc').textContent = task.description;
    document.getElementById('mission-count').textContent = `📦 Dataset: ${task.required_count} images`;
    document.getElementById('mission-time').textContent = `⏱ ${task.estimated_time}`;
    document.getElementById('mission-diff').textContent = `⚡ ${task.difficulty}`;

    document.getElementById('mission-loading').style.display = 'none';
    document.getElementById('mission-content').style.display = 'block';
  } catch (e) {
    toast('Failed to generate mission: ' + e.message, 'error');
    closeModal();
  }
}

function closeModal() {
  document.getElementById('token-modal').classList.remove('open');
}

function acceptMission() {
  closeModal();
  navigate('tasks');
}

// ─── Task Page ──────────────────────────────────────────────
function renderTaskPage() {
  const noTask = document.getElementById('no-task-state');
  const active = document.getElementById('task-active-view');

  if (!state.activeTask) {
    noTask.style.display = 'block';
    active.style.display = 'none';
    return;
  }

  noTask.style.display = 'none';
  active.style.display = 'block';

  const t = state.activeTask;
  document.getElementById('task-title-view').textContent = t.title;
  document.getElementById('task-desc-view').textContent = t.description;
  document.getElementById('task-reward-view').textContent = `${t.reward_tokens} 🪙`;
  document.getElementById('task-count-view').textContent = t.required_count;
  document.getElementById('task-category-badge').textContent = t.category;
  document.getElementById('task-difficulty-badge').textContent = `⚡ ${t.difficulty}`;
  document.getElementById('task-time-badge').textContent = `⏱ ${t.estimated_time}`;

  // Reset upload zone
  state.selectedFiles = [];
  document.getElementById('file-count-badge').style.display = 'none';
  document.getElementById('submit-task-btn').disabled = true;
}

function onDragOver(e) {
  e.preventDefault();
  document.getElementById('upload-zone').classList.add('dragover');
}

async function onDrop(e) {
  e.preventDefault();
  document.getElementById('upload-zone').classList.remove('dragover');

  const items = e.dataTransfer.items;
  const files_list = e.dataTransfer.files;
  let allFiles = [];

  // Show scanning state
  const badge = document.getElementById('file-count-badge');
  const countText = document.getElementById('file-count-text');
  badge.style.display = 'inline-flex';
  countText.textContent = "Analyse en cours...";

  try {
    if (items && items.length > 0 && items[0].webkitGetAsEntry) {
      for (let i = 0; i < items.length; i++) {
        const item = items[i].webkitGetAsEntry();
        if (item) {
          const files = await getFilesFromEntry(item);
          allFiles = allFiles.concat(files);
        }
      }
    } else if (files_list && files_list.length > 0) {
      allFiles = Array.from(files_list);
    }

    setFiles(allFiles);
  } catch (err) {
    console.error('Drop error:', err);
    toast('Error reading files: ' + err.message, 'error');
    setFiles([]);
  }
}

async function getFilesFromEntry(entry) {
  if (entry.isFile) {
    return new Promise((resolve) => entry.file(file => resolve([file]), () => resolve([])));
  } else if (entry.isDirectory) {
    const reader = entry.createReader();
    // Helper to read all entries from the directory (handles pagination)
    const readAllEntries = async (dirReader) => {
      let entries = [];
      let readBatch = await new Promise(resolve => dirReader.readEntries(resolve, () => resolve([])));
      while (readBatch.length > 0) {
        entries = entries.concat(readBatch);
        readBatch = await new Promise(resolve => dirReader.readEntries(resolve, () => resolve([])));
      }
      return entries;
    };

    const entries = await readAllEntries(reader);
    let files = [];
    for (const child of entries) {
      files = files.concat(await getFilesFromEntry(child));
    }
    return files;
  }
  return [];
}

function onFileSelect(e) {
  const files = Array.from(e.target.files);
  setFiles(files);
  // Reset value to allow re-selection of the same files/folder
  e.target.value = '';
}

function setFiles(files) {
  // Filter out system files, hidden files, and empty entries
  state.selectedFiles = Array.from(files).filter(f => f && f.name && !f.name.startsWith('.'));

  const badge = document.getElementById('file-count-badge');
  const btn = document.getElementById('submit-task-btn');
  const countText = document.getElementById('file-count-text');

  if (state.selectedFiles.length > 0) {
    badge.style.display = 'inline-flex';
    countText.textContent = `${state.selectedFiles.length} fichier${state.selectedFiles.length > 1 ? 's' : ''} détecté${state.selectedFiles.length > 1 ? 's' : ''}`;
    btn.disabled = false;
  } else {
    badge.style.display = 'none';
    btn.disabled = true;
  }
}

async function submitTask() {
  if (!state.activeTask || !state.user) return;

  const btn = document.getElementById('submit-task-btn');
  btn.disabled = true;
  btn.innerHTML = '<div class="spinner"></div> Submitting…';

  // Navigate to verify page and show loading
  showPage('verify');
  document.getElementById('verify-loading').style.display = 'block';
  document.getElementById('verify-result').style.display = 'none';

  try {
    const result = await api('/agent/verify', 'POST', {
      task_id: state.activeTask.task_id,
      user_id: state.user.id,
      category: state.activeTask.category,
      file_count: state.selectedFiles.length,
      required_count: state.activeTask.required_count,
      reward_tokens: state.activeTask.reward_tokens,
    });

    state.verifyResult = result;
    await refreshUser();
    renderVerifyResult(result);

    if (result.accepted) {
      state.activeTask = null;
      state.selectedFiles = [];
    }
  } catch (e) {
    toast('Verification error: ' + e.message, 'error');
    navigate('tasks');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '🚀 Submit for Verification';
  }
}

function clearTask() {
  state.activeTask = null;
  state.selectedFiles = [];
  navigate('marketplace');
}

// ─── Verify Result ──────────────────────────────────────────
function renderVerifyResult(result) {
  document.getElementById('verify-loading').style.display = 'none';
  document.getElementById('verify-result').style.display = 'block';

  const banner = document.getElementById('result-banner');
  const icon = document.getElementById('result-icon');
  const label = document.getElementById('result-label');
  const msg = document.getElementById('result-message');
  const qDisplay = document.getElementById('quality-score-display');
  const qBar = document.getElementById('quality-fill-bar');
  const rewardBox = document.getElementById('token-reward-box');
  const rejBox = document.getElementById('rejection-reason-box');
  const retryBtn = document.getElementById('retry-btn');

  const score = result.quality_score;
  qDisplay.textContent = score.toFixed(3);
  qBar.style.width = `${Math.round(score * 100)}%`;

  if (result.accepted) {
    banner.className = 'result-banner accepted';
    icon.textContent = '✅';
    label.textContent = 'Accepted';
    label.className = 'result-label green';
    msg.textContent = result.message;

    rewardBox.style.display = 'block';
    rejBox.style.display = 'none';
    retryBtn.style.display = 'none';

    document.getElementById('reward-amount').textContent = `+${result.tokens_earned} 🪙`;
    document.getElementById('new-balance-display').textContent = `${result.new_balance.toFixed(2)} DCTK`;
    document.getElementById('reward-tx-hash').textContent = result.tx_hash ? `Tx: ${result.tx_hash}` : '';

    toast(`🎉 +${result.tokens_earned} tokens earned!`, 'success');
    updateNavBalance();
  } else {
    banner.className = 'result-banner rejected';
    icon.textContent = '❌';
    label.textContent = 'Rejected';
    label.className = 'result-label red';
    msg.textContent = result.message;

    rewardBox.style.display = 'none';
    rejBox.style.display = 'block';
    retryBtn.style.display = 'inline-flex';

    document.getElementById('rejection-reason-text').textContent = result.rejection_reason;
    toast('Submission rejected. Check the reason and retry.', 'error');
  }

  // Render Detailed Results
  const detailsList = document.getElementById('check-results-list');
  detailsList.innerHTML = '';
  if (result.detailed_results) {
    const labels = {
      count_check: 'Quantité de données',
      theme_check: 'Similarité CLIP (VLM)',
      duplicate_check: 'Similarité Visuelle (VLM)',
      quality_check: 'Qualité & Résolution'
    };

    Object.entries(result.detailed_results).forEach(([key, check]) => {
      const item = document.createElement('div');
      item.className = 'check-item';
      item.innerHTML = `
        <div class="check-info">
          <div class="check-icon ${check.pass ? 'pass' : 'fail'}">${check.pass ? '✓' : '✗'}</div>
          <div class="check-label">${labels[key] || key}</div>
        </div>
        <div class="check-status">${check.details}</div>
      `;
      detailsList.appendChild(item);
    });
  }
}

// ─── Wallet ─────────────────────────────────────────────────
async function loadWallet() {
  await refreshUser();
  document.getElementById('wallet-amount').textContent = (state.user?.token_balance ?? 0).toFixed(2);

  try {
    const wallet = await api('/auth/wallet');
    renderWallet(wallet);
  } catch (e) {
    toast('Failed to load wallet: ' + e.message, 'error');
  }
}

function renderWallet(wallet) {
  document.getElementById('wallet-amount').textContent = wallet.balance.toFixed(2);

  const txs = wallet.transactions;
  document.getElementById('stat-txcount').textContent = txs.length;

  const earned = txs.filter(t => t.amount > 0).reduce((s, t) => s + t.amount, 0);
  const spent = txs.filter(t => t.amount < 0).reduce((s, t) => s + Math.abs(t.amount), 0);
  const tasks = txs.filter(t => t.transaction_type === 'reward').length;

  document.getElementById('stat-earned').textContent = earned.toFixed(2);
  document.getElementById('stat-spent').textContent = spent.toFixed(2);
  document.getElementById('stat-tasks').textContent = tasks;

  const tbody = document.getElementById('tx-tbody');
  const table = document.getElementById('tx-table');
  const empty = document.getElementById('tx-empty');

  if (!txs.length) {
    table.style.display = 'none';
    empty.style.display = 'flex';
    return;
  }

  table.style.display = 'table';
  empty.style.display = 'none';

  tbody.innerHTML = txs.map((t, i) => {
    const positive = t.amount > 0;
    const amtClass = positive ? 'tx-positive' : 'tx-negative';
    const amtStr = positive ? `+${t.amount.toFixed(2)}` : t.amount.toFixed(2);
    const typeBadge = {
      reward: '<span class="badge badge-success">Reward</span>',
      purchase: '<span class="badge badge-cyan">Purchase</span>',
      refund: '<span class="badge badge-purple">Refund</span>',
    }[t.transaction_type] || `<span class="badge">${t.transaction_type}</span>`;

    const date = new Date(t.created_at).toLocaleString();
    const hash = t.tx_hash ? t.tx_hash.slice(0, 12) + '…' : '—';

    return `<tr>
      <td class="text-muted">#${txs.length - i}</td>
      <td>${typeBadge}</td>
      <td class="${amtClass}">${amtStr} 🪙</td>
      <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${t.reason || ''}">${t.reason || '—'}</td>
      <td class="tx-hash">${hash}</td>
      <td class="text-muted">${date}</td>
    </tr>`;
  }).join('');
}

// ─── API Helper ─────────────────────────────────────────────
async function api(path, method = 'GET', body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (state.token) opts.headers['Authorization'] = `Bearer ${state.token}`;
  if (body) opts.body = JSON.stringify(body);

  const res = await fetch(API + path, opts);

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
    } catch (_) { }
    const e = new Error(detail);
    e.status = res.status;
    throw e;
  }
  return res.json();
}

// ─── Toast ──────────────────────────────────────────────────
function toast(msg, type = 'info') {
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  const container = document.getElementById('toast-container');
  const el = document.createElement('div');
  el.className = `toast toast-${type}`;
  el.innerHTML = `<span>${icons[type]}</span><span>${msg}</span>`;
  container.appendChild(el);

  setTimeout(() => {
    el.classList.add('leaving');
    el.addEventListener('animationend', () => el.remove());
  }, 4000);
}

// ─── Utils ──────────────────────────────────────────────────
function fmtNum(n) {
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + 'M';
  if (n >= 1_000) return (n / 1_000).toFixed(1) + 'K';
  return String(n);
}

// ─── Chatbot ────────────────────────────────────────────────
function toggleChat() {
  const win = document.getElementById('chat-window');
  win.classList.toggle('open');
  document.getElementById('chat-notif').style.display = 'none';
  if (win.classList.contains('open')) {
    document.getElementById('chat-input').focus();
  }
}

function handleChatKey(e) {
  if (e.key === 'Enter') sendChatMessage();
}

async function sendChatMessage() {
  const input = document.getElementById('chat-input');
  const text = input.value.trim();
  if (!text) return;

  input.value = '';
  appendChatMessage('user', text);

  // Loading state
  const loadingId = 'msg-' + Date.now();
  appendChatMessage('bot', '<div class="spinner" style="width:12px;height:12px"></div> Réfléchit...', loadingId);

  try {
    const res = await api('/agent/chat', 'POST', {
      message: text,
      history: state.chatHistory,
      user_balance: state.user?.token_balance ?? 0
    });

    // Remove loading
    const loadingEl = document.getElementById(loadingId);
    if (loadingEl) loadingEl.remove();

    appendChatMessage('bot', res.reply);
    state.chatHistory.push({ role: 'user', content: text });
    state.chatHistory.push({ role: 'assistant', content: res.reply });

    // Handle potential datasets
    const matchedArea = document.getElementById('chat-matched-area');
    matchedArea.innerHTML = '';

    if (res.matched_datasets && res.matched_datasets.length > 0) {
      res.matched_datasets.forEach(d => {
        const dDiv = document.createElement('div');
        dDiv.className = 'chat-card-small';
        dDiv.innerHTML = `
          <div style="font-size:12px;font-weight:700">${d.name}</div>
          <div style="font-size:10px;color:var(--cyan)">${d.dynamic_price} 🪙 • Match: ${Math.round(d.match_score * 100)}%</div>
        `;
        dDiv.onclick = () => {
          navigate('marketplace');
          // Simple scroll to card logic (cards have no IDs but we could add them if needed)
          toast(`Recherche de ${d.name}...`, 'info');
        };
        matchedArea.appendChild(dDiv);
      });
    }

    if (res.suggested_mission) {
      const m = res.suggested_mission;
      const mDiv = document.createElement('div');
      mDiv.className = 'chat-mission-card';
      mDiv.innerHTML = `
        <div style="font-size:11px;text-transform:uppercase;color:var(--purple);font-weight:800;margin-bottom:4px">🎯 Mission Suggérée</div>
        <div style="font-size:12px;font-weight:700">${m.title}</div>
        <div style="font-size:10px;color:var(--text-secondary);margin:4px 0">${m.description}</div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px">
          <span style="font-size:11px;font-weight:700;color:var(--green)">+${m.reward_tokens} 🪙</span>
          <button class="btn btn-purple" style="padding:4px 10px;font-size:10px" onclick="acceptSuggestedMission('${m.title}', '${m.category}', ${m.reward_tokens})">Accepter</button>
        </div>
      `;
      matchedArea.appendChild(mDiv);
    }

    const msgContainer = document.getElementById('chat-messages');
    msgContainer.scrollTop = msgContainer.scrollHeight;

  } catch (e) {
    const loadingEl = document.getElementById(loadingId);
    if (loadingEl) loadingEl.remove();
    appendChatMessage('bot', "Désolé, j'ai rencontré une erreur technique. Réessayez plus tard.");
  }
}

function appendChatMessage(role, text, id = null) {
  const container = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = `chat-msg ${role}`;
  if (id) div.id = id;
  div.innerHTML = text;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function acceptSuggestedMission(title, category, reward) {
  // Mock accepting a suggested mission from chat
  state.activeTask = {
    task_id: 'chat-' + Math.random().toString(36).substr(2, 9),
    title,
    description: "Mission générée via le chat en fonction de vos besoins spécifiques.",
    category,
    reward_tokens: reward,
    required_count: category === 'images' ? 20 : 10,
    shortfall: 0,
    difficulty: "Medium",
    estimated_time: "30 min"
  };
  toggleChat();
  navigate('tasks');
  toast("Mission du chat acceptée !", "success");
}
