'use strict';

/* =========================================================================
 * Recitilo · 记诵 — single-page app (vanilla JS, no build step)
 * ========================================================================= */

const WEEKDAYS_CN = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

const ICONS = {
  today: '<path d="M3 11.5 12 4l9 7.5"/><path d="M5 10v9h14v-9"/><path d="M9 19v-5h6v5"/>',
  cloze: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  prompt: '<path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.3h6c0-1 .4-1.8 1-2.3A7 7 0 0 0 12 2z"/>',
  char: '<path d="M4 4h16v16H4z"/><path d="M4 12h16M12 4v16M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  fill: '<path d="M4 7h16"/><path d="M4 17h16"/><path d="M7 12h10" stroke-dasharray="2.5 3.5"/>',
  library: '<path d="M4 19.5V5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19.5A2 2 0 0 1 6 17.5h13"/><path d="M8 7h7"/>',
  stats: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  manage: '<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h10M18 18h2"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="16" cy="18" r="2"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  play: '<path d="m7 4 13 8-13 8z"/>',
  shuffle: '<path d="M16 3h5v5"/><path d="M4 20 21 3"/><path d="M21 16v5h-5"/><path d="m15 15 6 6"/><path d="m4 4 5 5"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  arrowLeft: '<path d="M19 12H5M11 18l-6-6 6-6"/>',
  arrowRight: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  speaker: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12"/>',
  refresh: '<path d="M20 11a8 8 0 1 0-2.3 6.3"/><path d="M20 4v7h-7"/>',
  download: '<path d="M12 3v12M7 11l5 5 5-5M4 21h16"/>',
  upload: '<path d="M12 17V5M7 9l5-5 5 5M4 21h16"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6M14 11v6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  flame: '<path d="M12 3c1.2 3 4 4.5 4 8a4 4 0 0 1-8 0c0-1.5.7-2.6 1.5-3.5C10.3 9 12 6.5 12 3z"/><path d="M12 21a6 6 0 0 0 6-6c0-2-1-3.5-2.3-4.8"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  star: '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9z"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',
  alert: '<path d="M12 3 2.5 20h19z"/><path d="M12 9v5M12 17h.01"/>',
  chevronRight: '<path d="m9 5 7 7-7 7"/>',
  more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  trophy: '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/>',
  book: '<path d="M4 19.5V5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19.5A2 2 0 0 1 6 17.5h13"/>',
};

function icon(name, cls = '') {
  const body = ICONS[name] || ICONS.info;
  return `<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}

function norm(value) {
  return String(value ?? '').normalize('NFKC').toLowerCase().replace(/[^\u3400-\u9fff\u{20000}-\u{2ffff}a-z0-9]/gu, '');
}

function truncate(text, length) {
  const s = String(text ?? '');
  return s.length > length ? s.slice(0, length) + '…' : s;
}

function clamp(n, lo, hi) { return Math.max(lo, Math.min(hi, n)); }

function fmtDateCN(d = new Date()) {
  return `${d.getMonth() + 1}月${d.getDate()}日 · ${WEEKDAYS_CN[d.getDay()]}`;
}

function fmtDuration(sec) {
  sec = Math.max(0, Math.round(sec));
  if (sec < 60) return `${sec} 秒`;
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  if (m < 60) return s ? `${m} 分 ${s} 秒` : `${m} 分钟`;
  const h = Math.floor(m / 60);
  return `${h} 小时 ${m % 60} 分`;
}

const MODE_META = {
  cloze: { label: '挖空默写', icon: 'cloze', tag: 'gold' },
  note: { label: '课下注释', icon: 'book', tag: 'seal' },
  fill: { label: '生僻字填空', icon: 'fill', tag: 'gold' },
  prompt: { label: '理解性默写', icon: 'prompt', tag: 'seal' },
  char: { label: '易错字', icon: 'char', tag: '' },
  hard: { label: '生僻字 · 易错字', icon: 'fill', tag: 'gold' },
  word_en: { label: '英译中', icon: 'globe', tag: '' },
  word_zh: { label: '中译英', icon: 'edit', tag: 'gold' },
};

const MODE_HELP = {
  cloze: {
    title: '挖空默写',
    desc: '句子中挖去关键分句，在纸上把缺失内容默写出来，再点「查看答案」核对并自评。',
    tip: '先在纸上写完整句，再点开答案；想不起来时点「提示句意」看现代汉语提示。重点句出现频率更高，边角句也会覆盖但频率较低。',
  },
  note: {
    title: '课下注释',
    desc: '给出含课下注释的原文句子并标出加点词句，在纸上说出它的课下注释（释义）；想不起来可点「提示」，再点「查看答案」核对注释原文并自评。',
    tip: '先结合句意回忆完整释义（包括重点字词的分解解释、通假与读音），再点开答案；视图提示会给出读音和释义开头作线索。',
  },
  fill: {
    title: '生僻字 · 上下文填空',
    desc: '从全部古诗文中随机抽取含生僻字、易错字的分句：上下各给出 2–3 句作为线索，在纸上补写中间一句，同时巩固整段背诵。覆盖整座文库，不受理解性默写题量限制。',
    tip: '先把上下几句连起来默读一遍，再补写中间一句；查看答案时顺便记一下生僻字的读音和释义。',
  },
  prompt: {
    title: '理解性默写',
    desc: '根据情境提示，在纸上默写对应的名句，写完点「查看答案」核对并自评。',
    tip: '先判断题目在问哪一句，再动笔；核对答案时留意易错字。',
  },
  char: {
    title: '易错字练写',
    desc: '看拼音、释义和课文语境，在纸上写出汉字；点「查看答案」核对后，可在米字格中描红练写。',
    tip: '先在纸上写，再点开答案对照；写错的字跟着米字格范字多写几遍。',
  },
  hard: {
    title: '生僻字 · 易错字',
    desc: '把「语境填空」和「单字练写」整合在一起：混合练习会同时出现上下文补写句子和看拼音写汉字；也可以只练其中一种。',
    tip: '混合练习默认「全部内容 + 随机打乱」。遇到突兀的句子先看上下句，再补写中间一句；写错的字用米字格多描几遍。',
  },
  word_en: {
    title: '英译中',
    desc: '看英文单词，从四个释义中选出正确的一项。答错的单词会自动排到本轮末尾再练一次。',
    tip: '先自己默念释义，再选；不确定时可用排除法，但别靠猜。',
  },
  word_zh: {
    title: '中译英',
    desc: '看词性和中文释义，拼写出英文单词。首尾空格和大小写不影响判分，英美拼写变体也接受。',
    tip: '在纸上先拼一遍再输入；写错的单词会在本轮末尾再出现。',
  },
};

// 古诗文练习统一「纸上作答」：只出题，点「查看答案」后自评。
const PAPER_MODES = new Set(['cloze', 'note', 'fill', 'prompt', 'char', 'hard']);

const state = {
  bootstrap: null,
  deckId: localStorage.getItem('recitilo.deck') || 'poems',
  route: 'today',
  renderToken: 0,
  library: { filters: { q: '', category: '', status: 'all' }, data: null },
  modal: null,
  session: null,
};

/* -------------------------------------------------------------------------
 * API & shell
 * ------------------------------------------------------------------------- */

async function api(path, options = {}) {
  const { method = 'GET', body } = options;
  const init = { method, headers: {} };
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(path, init);
  } catch (err) {
    throw new Error('无法连接本地服务，请确认 Recitilo 仍在运行。');
  }
  const text = await res.text();
  let data = {};
  try { data = text ? JSON.parse(text) : {}; } catch (err) { data = { error: text || '响应格式异常' }; }
  if (!res.ok) throw new Error(data.error || `请求失败（${res.status}）`);
  return data;
}

function toast(message, kind = '') {
  const root = document.getElementById('toast-root');
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.textContent = message;
  root.appendChild(el);
  setTimeout(() => {
    el.classList.add('leaving');
    setTimeout(() => el.remove(), 240);
  }, 2600);
}

function closeModal(silent = false) {
  if (!state.modal) return;
  state.modal = null;
  document.getElementById('modal-root').innerHTML = '';
  document.body.classList.remove('no-scroll');
}

function openSidebar() {
  document.getElementById('sidebar').classList.add('open');
  document.getElementById('sidebar-backdrop').classList.add('show');
  document.getElementById('mobile-menu-btn').setAttribute('aria-expanded', 'true');
}
function closeSidebar() {
  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('sidebar-backdrop').classList.remove('show');
  document.getElementById('mobile-menu-btn').setAttribute('aria-expanded', 'false');
}

async function loadBootstrap() {
  const data = await api(`/api/bootstrap?deck=${encodeURIComponent(state.deckId)}`);
  state.bootstrap = data;
  state.deckId = data.deck.id;
  localStorage.setItem('recitilo.deck', state.deckId);
  updateShell();
  return data;
}

async function refreshBootstrapSilently() {
  try {
    const data = await api(`/api/bootstrap?deck=${encodeURIComponent(state.deckId)}`);
    state.bootstrap = data;
    state.deckId = data.deck.id;
    localStorage.setItem('recitilo.deck', state.deckId);
    updateShell();
  } catch (err) {
    // A stale dashboard is acceptable if a background refresh fails.
  }
}

function updateShell() {
  const b = state.bootstrap;
  if (!b) return;
  const deck = b.deck;
  const select = document.getElementById('deck-select');
  const mobileSelect = document.getElementById('mobile-deck-select');
  const options = b.decks.map((d) => `<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('');
  select.innerHTML = options;
  mobileSelect.innerHTML = options;
  select.value = deck.id;
  mobileSelect.value = deck.id;
  const unit = deck.kind === 'word' ? '词' : deck.kind === 'text' ? '项' : '篇';
  document.getElementById('deck-meta').textContent = `${deck.itemCount} ${unit} · 已掌握 ${deck.mastered}/${deck.total}`;
  renderNav();
}

function navItems() {
  const b = state.bootstrap;
  const deck = b.deck;
  const taskMap = {};
  (b.tasks || []).forEach((t) => { taskMap[t.key] = t; });
  const due = (key) => (taskMap[key] ? taskMap[key].due : 0);
  const badge = (n) => `<span class="nav-badge ${n ? '' : 'zero'}">${n}</span>`;
  if (deck.kind === 'word') {
    return [
      { route: 'today', label: '今日打卡', icon: 'today', badge: b.overall.due },
      { route: 'word_en', label: '英译中', icon: 'globe', badge: due('word') },
      { route: 'cloze', label: '中译英', icon: 'edit', badge: due('word') },
      { sep: true },
      { route: 'library', label: '单词库', icon: 'library' },
      { route: 'stats', label: '学习统计', icon: 'stats' },
      { route: 'manage', label: '数据与设置', icon: 'manage' },
    ];
  }
  return [
    { route: 'today', label: '今日打卡', icon: 'today', badge: b.overall.due },
    { route: 'hard', label: '生僻字 · 易错字', icon: 'fill', badge: due('fill') + due('char') },
    { route: 'cloze', label: '挖空默写', icon: 'cloze', badge: due('cloze') },
    { route: 'note', label: '课下注释', icon: 'book', badge: due('note') },
    { route: 'prompt', label: '理解默写', icon: 'prompt', badge: due('prompt') },
    { sep: true },
    { route: 'library', label: deck.kind === 'text' ? '内容库' : '篇目库', icon: 'library' },
    { route: 'stats', label: '学习统计', icon: 'stats' },
    { route: 'manage', label: '数据与设置', icon: 'manage' },
  ];
}

function renderNav() {
  const nav = document.getElementById('nav');
  const items = navItems();
  const active = state.route === 'session' ? '' : state.route;
  nav.innerHTML = items.map((it) => {
    if (it.sep) return '<div class="nav-sep"></div>';
    return `<button type="button" class="nav-item ${active === it.route ? 'active' : ''}" data-route="${it.route}">
      <span class="nav-icon">${icon(it.icon)}</span>
      <span class="nav-label">${esc(it.label)}</span>
      ${it.badge !== undefined ? `<span class="nav-badge ${it.badge ? '' : 'zero'}">${it.badge}</span>` : ''}
    </button>`;
  }).join('');
  nav.querySelectorAll('[data-route]').forEach((btn) => {
    btn.addEventListener('click', () => {
      closeSidebar();
      const route = btn.dataset.route;
      if (state.route === 'session' && state.session && !state.session.finished) {
        state.session = null;
      }
      if (location.hash === `#/${route}`) {
        handleRouteChange();
      } else {
        location.hash = `#/${route}`;
      }
    });
  });
}

function parseRoute() {
  const raw = (location.hash || '').replace(/^#\/?/, '').split('?')[0] || 'today';
  const allowed = ['today', 'hard', 'fill', 'cloze', 'note', 'prompt', 'chars', 'word_en', 'library', 'stats', 'manage', 'session'];
  return allowed.includes(raw) ? raw : 'today';
}

async function handleRouteChange() {
  closeSidebar();
  closeModal(true);
  state.route = parseRoute();
  if (state.route !== 'session') {
    state.session = null;
  }
  const b = state.bootstrap;
  if (b && b.deck.kind === 'word' && ['hard', 'fill', 'prompt', 'chars', 'note'].includes(state.route)) {
    state.route = 'word_en';
    history.replaceState(null, '', '#/word_en');
  }
  if (state.route === 'today') {
    await refreshBootstrapSilently();
  }
  if (state.route === 'library') {
    state.library.data = null;
  }
  renderCurrentRoute();
}

function renderCurrentRoute() {
  const token = ++state.renderToken;
  if (!state.bootstrap) return;
  renderNav();
  switch (state.route) {
    case 'today': renderToday(token); break;
    case 'hard':
    case 'fill':
    case 'cloze':
    case 'note':
    case 'prompt':
    case 'chars':
    case 'word_en': renderHub(state.route, token); break;
    case 'library': renderLibrary(token); break;
    case 'stats': renderStats(token); break;
    case 'manage': renderManage(token); break;
    case 'session': renderSession(token); break;
    default: location.hash = '#/today';
  }
}

function emptyStateHtml(seal, title, desc, actionHtml = '') {
  return `<div class="card empty-state">
    <div class="empty-seal">${esc(seal)}</div>
    <div class="empty-title">${esc(title)}</div>
    <div class="empty-desc">${esc(desc)}</div>
    ${actionHtml ? `<div style="margin-top:10px">${actionHtml}</div>` : ''}
  </div>`;
}

/* -------------------------------------------------------------------------
 * Today dashboard
 * ------------------------------------------------------------------------- */

function ringSvg(percent) {
  const r = 22;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - clamp(percent, 0, 100) / 100);
  return `<div class="ring">
    <svg viewBox="0 0 54 54" aria-hidden="true">
      <circle class="ring-bg" cx="27" cy="27" r="${r}"></circle>
      <circle class="ring-fg" cx="27" cy="27" r="${r}" stroke-dasharray="${c.toFixed(2)}" stroke-dashoffset="${offset.toFixed(2)}"></circle>
    </svg>
    <div class="ring-text">${clamp(percent, 0, 100)}%</div>
  </div>`;
}

const TASK_STYLE = {
  cloze: { icon: 'cloze', cls: 'gold', tint: 'gold' },
  note: { icon: 'book', cls: 'seal', tint: 'seal' },
  fill: { icon: 'fill', cls: 'gold', tint: 'gold' },
  hard: { icon: 'fill', cls: 'gold', tint: 'gold' },
  prompt: { icon: 'prompt', cls: 'seal', tint: 'seal' },
  char: { icon: 'char', cls: '', tint: 'jade' },
  word: { icon: 'globe', cls: '', tint: 'jade' },
};

function mergeHardTasks(tasks) {
  const fill = tasks.find((t) => t.key === 'fill');
  const ch = tasks.find((t) => t.key === 'char');
  if (!fill && !ch) return tasks;
  const sum = (key) => (fill ? fill[key] || 0 : 0) + (ch ? ch[key] || 0 : 0);
  const total = sum('total');
  const percent = total
    ? Math.min(99, Math.round(((fill ? fill.percent * fill.total : 0) + (ch ? ch.percent * ch.total : 0)) / total))
    : 0;
  const merged = {
    key: 'hard',
    label: '生僻字 · 易错字',
    mode: 'hard',
    total,
    due: sum('due'),
    new: sum('new'),
    mastered: sum('mastered'),
    learning: sum('learning'),
    scheduled: sum('scheduled'),
    percent,
  };
  const out = [];
  let inserted = false;
  for (const t of tasks) {
    if (t.key === 'fill' || t.key === 'char') {
      if (!inserted) {
        out.push(merged);
        inserted = true;
      }
    } else {
      out.push(t);
    }
  }
  return out;
}

async function renderToday(token) {
  const main = document.getElementById('main');
  const b = state.bootstrap;
  if (!b) return;
  const { deck, today, tasks, overall, activity7, recommended } = b;
  const isWord = deck.kind === 'word';
  const newLimit = today.new_limit;

  if (deck.itemCount === 0) {
    main.innerHTML = `<div class="page">
      <div class="page-head"><div class="page-head-left">
        <div class="eyebrow">${esc(fmtDateCN())}</div>
        <h1 class="page-title">${esc(deck.name)}</h1>
        <p class="page-sub">${esc(deck.description || '这个自定义词库还没有内容。')}</p>
      </div></div>
      ${emptyStateHtml('空', '还没有可以背诵的内容', '把今天要背的课文、单词或知识点贴进来，系统会自动拆分段落、生成默写题和复习计划。',
        `<button class="btn btn-primary" data-action="go" data-href="#/manage">${icon('plus')} 添加内容</button>`)}
    </div>`;
    return;
  }

  const primaryTask = tasks.find((t) => t.due > 0) || tasks.find((t) => t.new > 0) || tasks[0];
  const primaryMode = primaryTask
    ? (primaryTask.key === 'word' ? 'word_en' : ['fill', 'char'].includes(primaryTask.key) ? 'hard' : primaryTask.mode)
    : 'cloze';
  const headline = isWord ? '今日，宜<em>积累</em>' : '今日，宜<em>诵读</em>';
  const subline = today.checked_in
    ? (today.goal_met ? '今日目标已经达成，趁热再巩固几题，记忆会更牢。' : `今日已打卡，再练 ${Math.max(0, today.goal - today.reviews)} 题就达成日课目标。`)
    : '先完成今天的第一轮练习。到期复习优先，不足时自动补入新内容。';
  const streakText = today.streak > 0 ? `连续 ${today.streak} 天` : '今天开始';

  const hero = `<section class="hero">
    <div class="hero-main">
      <div class="hero-eyebrow">${esc(fmtDateCN())} · ${esc(deck.name)}</div>
      <h1 class="hero-title">${headline}</h1>
      <p class="hero-desc">${esc(subline)}</p>
      <div class="hero-actions">
        <button class="btn btn-primary btn-lg" data-action="start" data-mode="${primaryMode}" data-scope="smart" data-count="12">${icon('play')} 开始今日复习</button>
        <button class="btn btn-ghost btn-lg" data-action="start" data-mode="${primaryMode}" data-scope="all" data-count="8" data-shuffle="1">${icon('shuffle')} 随机抽题</button>
      </div>
    </div>
    <div class="hero-side">
      <div class="checkin-seal ${today.checked_in ? 'checked' : ''}">
        <div class="seal-top">${today.checked_in ? '今日' : '待'}</div>
        <div class="seal-main">${today.checked_in ? '已打卡' : '打卡'}</div>
        <div class="seal-sub">${esc(streakText)}</div>
      </div>
      <div class="goal-card">
        ${ringSvg(today.goal_percent)}
        <div class="goal-info">
          <b>今日日课 ${today.reviews} / ${today.goal} 题</b>
          <span>${today.goal_met ? '目标已达成，继续保持' : '完成任意练习即自动打卡'}</span>
        </div>
      </div>
    </div>
  </section>`;

  const quick = `<div class="quick-stats">
    <div class="quick-stat"><div class="qs-icon seal">${icon('target')}</div><div><div class="qs-num">${overall.due}</div><div class="qs-label">到期待复习</div></div></div>
    <div class="quick-stat"><div class="qs-icon">${icon('star')}</div><div><div class="qs-num">${overall.mastered}<span style="font-size:14px;color:var(--muted);font-weight:500"> / ${overall.total}</span></div><div class="qs-label">已掌握内容</div></div></div>
    <div class="quick-stat"><div class="qs-icon gold">${icon('flame')}</div><div><div class="qs-num">${today.streak}<span style="font-size:14px;color:var(--muted);font-weight:500"> 天</span></div><div class="qs-label">连续打卡</div></div></div>
    <div class="quick-stat"><div class="qs-icon">${icon('clock')}</div><div><div class="qs-num">${today.reviews}</div><div class="qs-label">今日已练题目</div></div></div>
  </div>`;

  const displayTasks = isWord ? tasks : mergeHardTasks(tasks);
  const taskCards = displayTasks.map((t) => {
    const st = TASK_STYLE[t.key] || TASK_STYLE.cloze;
    let desc;
    if (t.key === 'word') {
      desc = t.due > 0
        ? `有 <b>${t.due}</b> 个单词到期，建议先复习再学新词。`
        : '没有到期单词；可开始英译中或中译英练习。';
    } else if (t.key === 'hard') {
      desc = t.due > 0
        ? `到期 <b>${t.due}</b> 题（语境填空 + 单字练写）；不足时自动补入最多 ${newLimit} 个新内容。`
        : '包含语境填空与单字练写两种题型，可混合练习，也可在专页中只选其一。';
    } else if (t.due > 0) {
      desc = `到期 <b>${t.due}</b> 题；不足时自动补入最多 ${newLimit} 个新内容。`;
    } else if (t.new > 0) {
      desc = `暂无到期内容，可从新内容开始（每轮最多补入 ${newLimit} 个）。`;
    } else {
      desc = t.total > 0 ? `全部内容都已掌握，可随时随机巩固。` : '本词库暂无此类内容。';
    }
    let actions;
    if (t.key === 'word') {
      actions = `<button class="btn btn-primary btn-sm" data-action="start" data-mode="word_en" data-scope="smart" data-count="10">英译中</button>
        <button class="btn btn-soft btn-sm" data-action="start" data-mode="word_zh" data-scope="smart" data-count="10">中译英</button>`;
    } else {
      actions = `<button class="btn btn-primary btn-sm" data-action="start" data-mode="${t.mode}" data-scope="smart" data-count="12">${icon('play')} 开始</button>
        <button class="btn btn-ghost btn-sm" data-action="start" data-mode="${t.mode}" data-scope="all" data-count="8" data-shuffle="1">${icon('shuffle')} 随机</button>`;
    }
    return `<article class="card task-card ${st.cls}">
      <div class="task-top">
        <div class="task-icon">${icon(st.icon)}</div>
        <div><div class="task-title">${esc(t.label)}</div><div class="task-sub">${t.total} 个卡片 · 已掌握 ${t.mastered}</div></div>
      </div>
      <div class="task-desc">${desc}</div>
      <div class="task-progress-row"><div class="bar thin ${t.key === 'cloze' || t.key === 'fill' || t.key === 'hard' ? 'gold' : (t.key === 'prompt' || t.key === 'note') ? 'seal' : ''}"><span style="width:${t.percent}%"></span></div><span>${t.percent}%</span></div>
      <div class="task-actions">${actions}</div>
    </article>`;
  }).join('');

  let lower;
  if (recommended) {
    if (isWord) {
      const w = recommended.extra || {};
      lower = `<div class="card recommend-card">
        <div class="rec-cover" style="background:linear-gradient(160deg,#7a5a2d,#4d3718)"><span style="writing-mode:vertical-rl">${esc(truncate(recommended.title, 8))}</span><small>WORD</small></div>
        <div class="rec-body">
          <div class="rec-meta">${b.recentItemId === recommended.id ? '接着上次' : '推荐新词'} · ${esc(recommended.category)}</div>
          <div class="rec-title" style="font-family:Georgia,serif">${esc(recommended.title)} <span class="word-phon">${esc(w.phonetic || '')}</span></div>
          <div class="rec-excerpt" style="font-family:var(--sans)">${esc(w.pos || '')} ${esc(w.meaning || '')}</div>
          <div class="progress-row" style="display:flex;align-items:center;gap:9px;margin-bottom:10px"><div class="bar thin" style="flex:1"><span style="width:${recommended.progress.percent}%"></span></div><span style="font-size:12px;color:var(--muted)">${recommended.progress.percent}%</span></div>
          <div class="rec-actions">
            <button class="btn btn-primary btn-sm" data-action="start" data-mode="word_en" data-item="${esc(recommended.id)}" data-scope="all" data-count="1">英译中</button>
            <button class="btn btn-soft btn-sm" data-action="start" data-mode="word_zh" data-item="${esc(recommended.id)}" data-scope="all" data-count="1">中译英</button>
            <button class="btn btn-ghost btn-sm" data-action="open-item" data-id="${esc(recommended.id)}">查看</button>
          </div>
        </div>
      </div>`;
    } else {
      const p = recommended.progress;
      lower = `<div class="card recommend-card">
        <div class="rec-cover"><span>${esc(truncate(recommended.title, 7))}</span><small>${esc(recommended.dynasty || '诗文')}</small></div>
        <div class="rec-body">
          <div class="rec-meta">${b.recentItemId === recommended.id ? '接着上次' : (p.scheduled ? '继续学习' : '推荐新学')} · ${esc(recommended.category)}</div>
          <div class="rec-title">${esc(recommended.title)}</div>
          <div class="rec-meta">${esc(recommended.author || '佚名')}${recommended.dynasty ? ' · ' + esc(recommended.dynasty) : ''}${recommended.volume ? ' · ' + esc(recommended.volume) : ''}</div>
          <div class="rec-excerpt">${esc(recommended.excerpt)}</div>
          <div style="display:flex;align-items:center;gap:9px;margin-bottom:10px"><div class="bar thin" style="flex:1"><span style="width:${p.percent}%"></span></div><span style="font-size:12px;color:var(--muted)">已掌握 ${p.mastered}/${p.total}</span></div>
          <div class="rec-actions">
            <button class="btn btn-primary btn-sm" data-action="start" data-mode="cloze" data-item="${esc(recommended.id)}" data-scope="smart" data-count="12">${icon('play')} ${p.scheduled ? '接着默写' : '开始默写'}</button>
            <button class="btn btn-ghost btn-sm" data-action="open-item" data-id="${esc(recommended.id)}">${icon('eye')} 查看原文</button>
          </div>
        </div>
      </div>`;
    }
  } else {
    lower = emptyStateHtml('诵', '从第一篇开始', '完成第一轮练习后，这里会显示你的推荐篇目。');
  }

  const maxCount = Math.max(1, ...activity7.map((d) => d.count));
  const total7 = activity7.reduce((sum, d) => sum + d.count, 0);
  const weekBars = activity7.map((d) => {
    const h = d.count > 0 ? Math.max(7, Math.round((d.count / maxCount) * 100)) : 0;
    return `<div class="week-col ${d.is_today ? 'today' : ''}">
      <div class="week-count">${d.count || ''}</div>
      <div class="week-track"><div class="week-fill" style="height:${h}%"></div></div>
      <div class="week-legend">${esc(d.weekday.replace('周', ''))}</div>
    </div>`;
  }).join('');
  const week = `<div class="card week-card">
    <div class="week-head"><div class="week-title">近七日练习</div><div class="week-sum">${total7 > 0 ? `共 ${total7} 题` : '还没有记录'}</div></div>
    <div class="week-bars">${weekBars}</div>
    ${total7 === 0 ? '<div class="week-empty-note">今天从第一题开始，让这根柱子长起来。</div>' : ''}
  </div>`;

  main.innerHTML = `<div class="page">
    ${hero}
    ${quick}
    <section class="section">
      <div class="section-head"><h2 class="section-title">今日任务</h2><button class="section-link" data-action="go" data-href="#/library">去${isWord ? '单词库' : '篇目库'}挑选 →</button></div>
      <div class="task-grid">${taskCards}</div>
    </section>
    <section class="section">
      <div class="section-head"><h2 class="section-title">继续 · 记录</h2></div>
      <div class="two-col">${lower}${week}</div>
    </section>
  </div>`;
}

/* -------------------------------------------------------------------------
 * Mode hubs
 * ------------------------------------------------------------------------- */

async function renderHub(route, token) {
  const main = document.getElementById('main');
  const b = state.bootstrap;
  const deck = b.deck;
  let mode = route === 'chars' ? 'char' : route;
  if (deck.kind === 'word') mode = route === 'cloze' ? 'word_zh' : 'word_en';
  const meta = MODE_META[mode] || MODE_META.cloze;
  const help = MODE_HELP[mode] || MODE_HELP.cloze;
  const taskList = mode === 'hard' ? mergeHardTasks(b.tasks || []) : (b.tasks || []);
  const taskKey = deck.kind === 'word' ? 'word' : mode;
  const task = taskList.find((t) => t.key === taskKey) || { total: 0, due: 0, new: 0, mastered: 0, percent: 0, learning: 0 };
  const defaultScope = mode === 'fill' || mode === 'hard' ? 'all' : 'smart';
  const defaultShuffle = deck.kind === 'word' || mode === 'fill' || mode === 'hard';
  const isCustom = !deck.builtin;
  const libraryLabel = deck.kind === 'word' ? '单词库' : (deck.kind === 'text' ? '内容库' : '篇目库');
  const unit = deck.kind === 'word' ? '词' : '项';

  const scopeOptions = [
    { value: 'smart', title: '智能复习', desc: `到期优先，不足时补入新卡（每轮最多 ${b.settings.new_limit} 个）` },
    { value: 'due', title: '只练到期', desc: '只复习已经到期、今天该巩固的内容' },
    { value: 'weak', title: '只练薄弱', desc: '只练上次标记为「忘了」或「模糊」的内容' },
    { value: 'all', title: '全部内容', desc: '从整个词库抽题，不受到期时间限制' },
  ];
  const scopes = scopeOptions.map((o) => `<label class="scope-option">
    <input type="radio" name="hub-scope" value="${o.value}" ${o.value === defaultScope ? 'checked' : ''}>
    <div class="scope-card"><span class="scope-radio"></span><span><b>${esc(o.title)}</b><small>${esc(o.desc)}</small></span></div>
  </label>`).join('');
  const counts = [10, 15, 20, 0].map((n) => `<label><input type="radio" name="hub-count" value="${n}" ${n === 10 ? 'checked' : ''}><span>${n === 0 ? '不限' : n + ' 题'}</span></label>`).join('');
  const hardKinds = mode === 'hard'
    ? `<label class="field-label">练习内容</label>
      <div class="option-row"><div class="segmented">
        <label><input type="radio" name="hub-kind" value="hard" checked><span>混合</span></label>
        <label><input type="radio" name="hub-kind" value="fill"><span>语境填空</span></label>
        <label><input type="radio" name="hub-kind" value="char"><span>单字练写</span></label>
      </div></div>`
    : '';

  main.innerHTML = `<div class="page">
    <div class="page-head"><div class="page-head-left">
      <div class="eyebrow">${esc(deck.name)} · 练习</div>
      <h1 class="page-title">${esc(help.title)}</h1>
      <p class="page-sub">${esc(help.desc)}</p>
    </div></div>
    <div class="hub-grid">
      <section class="card hub-panel">
        <form id="hub-form">
          ${hardKinds}
          <label class="field-label">练习范围</label>
          <div class="scope-grid">${scopes}</div>
          <label class="field-label">本轮题量</label>
          <div class="option-row">
            <div class="segmented">${counts}</div>
            <label class="switch-row"><input type="checkbox" name="hub-shuffle" ${defaultShuffle ? 'checked' : ''}><span class="switch"></span>随机打乱顺序</label>
          </div>
          <div class="hub-actions">
            <button type="submit" class="btn btn-primary btn-lg">${icon('play')} 开始练习</button>
            <button type="button" class="btn btn-ghost btn-lg" id="hub-random-btn">${icon('shuffle')} 随机抽 8 题</button>
            <button type="button" class="btn btn-soft" data-action="go" data-href="#/library">${icon('library')} 去${libraryLabel}</button>
          </div>
          <p class="hub-note">${mode === 'hard' ? '整合「语境填空」与「单字练写」：混合练习两种题型都会出现（语境填空给出上下 2–3 句补中间一句；单字练写看拼音释义在纸上写汉字，查看答案后可米字格描红）。也可以在上方只选其中一种。' : mode === 'fill' ? `从全部古诗文中随机抽取含生僻字/易错字的分句（共 ${task.total} 句）：上下各给 2–3 句，补写中间一句。默认「全部内容 + 随机打乱」，每轮都能抽到不同句子；也可切回「智能复习」按间隔安排。` : mode === 'cloze' ? '重点句、必背名句出现频率更高，边角句也会覆盖但频率较低；相邻两空中间保留标点。想不起来时点「提示句意」查看现代汉语提示。' : mode === 'note' ? `课下注释提取自教材 PDF（共 ${task.total} 条）：给出原文句子并标出加点词句，说出注释释义；可点「提示」看读音与释义开头，再点「查看答案」核对。` : mode === 'prompt' ? '理解性默写覆盖内置 60 篇古诗文；题目均为纸上默写、查看答案后自评。' : mode === 'char' ? '易错字覆盖课文中的高频易错字、生僻字与多音字；先看拼音释义在纸上写，查看答案后可在米字格描红。' : mode === 'word_en' || mode === 'word_zh' ? '英美拼写变体均判正确；答错的单词会在本轮末尾再出现一次。' : '古诗文练习都在纸上作答：只看题目，写完点「查看答案」核对，再按真实感受自评。自评「忘了」的题目会在本轮末尾再出现一次。'}</p>
        </form>
      </section>
      <aside class="hub-side">
        <div class="card hub-stat-card">
          <div class="panel-title" style="font-size:18px">${esc(meta.label)} · 当前进度</div>
          <div class="hub-stat-grid">
            <div class="hub-stat due"><b>${task.due}</b><span>到期待复习</span></div>
            <div class="hub-stat"><b>${task.new}</b><span>尚未开始</span></div>
            <div class="hub-stat"><b>${task.mastered}<span style="font-family:var(--sans);font-size:12px;color:var(--muted)"> / ${task.total}</span></b><span>已掌握卡片</span></div>
            <div class="hub-stat"><b>${task.percent}%</b><span>掌握度</span></div>
          </div>
          <div class="bar" style="margin-top:12px"><span style="width:${task.percent}%"></span></div>
        </div>
        <div class="card hub-stat-card">
          <div class="panel-title" style="font-size:18px">小提示</div>
          <p class="hub-tip" style="margin:8px 0 0">${esc(help.tip)}</p>
          <p class="hub-tip" style="margin:10px 0 0">${isCustom ? `当前词库为自定义${deck.kind === 'word' ? '单词' : '文本'}词库，共 ${deck.itemCount} ${unit}。` : '可在「数据与设置」新增内容；在词库中打开任意条目即可编辑或删除。'}</p>
        </div>
      </aside>
    </div>
  </div>`;

  const form = document.getElementById('hub-form');
  const chosenMode = () => mode === 'hard'
    ? ((form.querySelector('input[name="hub-kind"]:checked') || {}).value || 'hard')
    : mode;
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const scope = (form.querySelector('input[name="hub-scope"]:checked') || {}).value || 'smart';
    const count = Number((form.querySelector('input[name="hub-count"]:checked') || {}).value ?? 10);
    const shuffle = !!form.querySelector('input[name="hub-shuffle"]').checked;
    startSession({ mode: chosenMode(), scope, count, shuffle });
  });
  document.getElementById('hub-random-btn').addEventListener('click', () => {
    startSession({ mode: chosenMode(), scope: 'all', count: 8, shuffle: true });
  });
}

/* -------------------------------------------------------------------------
 * Library & item detail modal
 * ------------------------------------------------------------------------- */

function libraryShellHtml() {
  const deck = state.bootstrap.deck;
  const filters = state.library.filters;
  const title = deck.kind === 'word' ? '单词库' : deck.kind === 'text' ? '内容库' : '篇目库';
  const desc = deck.kind === 'word'
    ? '按字母顺序查看全部单词，点击卡片查看音标、释义与例句；也可以直接开始英译中或中译英，或在详情中编辑、删除。'
    : deck.kind === 'text'
      ? '这里是你添加的背诵内容。点击卡片可查看全文、编辑或删除，并开始背诵、默写或随机抽题。'
      : '收录统编高中必背古诗文 60 篇：必修文言 10 篇、选必文言 10 篇、诗词曲 40 首。点击卡片查看原文、课下注释、译文与理解性默写，可在详情中编辑或删除；点右上角「新增篇目」添加自己的诗文。';
  const statusOptions = [['all', '全部状态'], ['due', '有到期'], ['new', '未开始'], ['learning', '学习中'], ['mastered', '已掌握']]
    .map(([v, l]) => `<option value="${v}" ${filters.status === v ? 'selected' : ''}>${l}</option>`).join('');
  const addLabel = deck.kind === 'word' ? '新增单词' : (deck.kind === 'text' ? '新增内容' : '新增篇目');
  return `<div class="page">
    <div class="page-head">
      <div class="page-head-left">
        <div class="eyebrow">${esc(deck.name)}</div>
        <h1 class="page-title">${title}</h1>
        <p class="page-sub">${desc}</p>
      </div>
      <button type="button" class="btn btn-primary" data-action="new-item">${icon('plus')} ${addLabel}</button>
    </div>
    <div class="toolbar">
      <div class="search-box">${icon('search')}<input id="lib-search" class="search-input" type="search" placeholder="搜索标题、作者、正文或释义…" value="${esc(filters.q)}" autocomplete="off"></div>
      <select id="lib-status" class="filter-select" aria-label="筛选学习状态">${statusOptions}</select>
    </div>
    <div id="lib-chips" class="chips"></div>
    <div id="lib-count" class="lib-count"></div>
    <div id="lib-list" class="lib-grid"><div style="grid-column:1/-1" class="loading-inline muted">正在整理书页…</div></div>
  </div>`;
}

async function renderLibrary(token) {
  const main = document.getElementById('main');
  main.innerHTML = libraryShellHtml();
  const search = document.getElementById('lib-search');
  const statusSel = document.getElementById('lib-status');
  let timer = null;
  search.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      state.library.filters.q = search.value.trim();
      fetchLibraryAndRender(state.renderToken);
    }, 180);
  });
  statusSel.addEventListener('change', () => {
    state.library.filters.status = statusSel.value;
    fetchLibraryAndRender(state.renderToken);
  });
  document.getElementById('lib-chips').addEventListener('click', (e) => {
    const chip = e.target.closest('[data-cat]');
    if (!chip) return;
    state.library.filters.category = chip.dataset.cat || '';
    fetchLibraryAndRender(state.renderToken);
  });
  await fetchLibraryAndRender(token);
}

async function fetchLibraryAndRender(token) {
  const f = state.library.filters;
  const params = new URLSearchParams({ deck: state.deckId, q: f.q, category: f.category, status: f.status });
  let data;
  try {
    data = await api(`/api/library?${params.toString()}`);
  } catch (err) {
    if (token === state.renderToken) toast(err.message, 'err');
    return;
  }
  if (token !== state.renderToken) return;
  state.library.data = data;
  renderLibraryResults();
}

function badgeHtml(s) {
  const out = [];
  if (s.kind === 'word') {
    out.push(`<span class="badge badge-jade">${esc(s.category || '单词')}</span>`);
  } else {
    if (s.syllabus) out.push('<span class="badge badge-red">课标必背</span>');
    else if (s.category === '教材拓展') out.push('<span class="badge badge-gray">教材拓展</span>');
    else if (s.category === '自定义文本') out.push('<span class="badge badge-jade">自定义</span>');
    if (s.category) out.push(`<span class="badge badge-gold">${esc(s.category)}</span>`);
  }
  if (s.progress && s.progress.due > 0) out.push(`<span class="badge badge-amber">到期 ${s.progress.due}</span>`);
  return out.join('');
}

function itemCardHtml(s) {
  const p = s.progress;
  if (s.kind === 'word') {
    const w = s.extra || {};
    return `<article class="card item-card word-card clickable" data-action="open-item" data-id="${esc(s.id)}">
      <div class="item-top"><div class="item-badges">${badgeHtml(s)}</div><button type="button" class="item-more" data-action="open-item" data-id="${esc(s.id)}" aria-label="查看单词详情">${icon('chevronRight')}</button></div>
      <h3 class="item-title">${esc(s.title)}<span class="word-phon">${esc(w.phonetic || '')}</span></h3>
      <div class="word-meaning">${esc(w.pos || '')} ${esc(w.meaning || '')}</div>
      <div class="item-progress">
        <div class="item-progress-head"><span>掌握度 ${p.mastered}/${p.total}${p.due ? ' · 到期 ' + p.due : ''}</span><b>${p.percent}%</b></div>
        <div class="bar thin"><span style="width:${p.percent}%"></span></div>
      </div>
      <div class="item-actions">
        <button type="button" class="btn btn-primary btn-sm" data-action="start" data-mode="word_en" data-item="${esc(s.id)}" data-scope="all" data-count="1">英→中</button>
        <button type="button" class="btn btn-soft btn-sm" data-action="start" data-mode="word_zh" data-item="${esc(s.id)}" data-scope="all" data-count="1">中→英</button>
        <button type="button" class="btn btn-ghost btn-sm" data-action="open-item" data-id="${esc(s.id)}">详情</button>
      </div>
    </article>`;
  }
  const metaBits = [s.author, s.dynasty, s.volume].filter(Boolean);
  return `<article class="card item-card clickable" data-action="open-item" data-id="${esc(s.id)}">
    <div class="item-top"><div class="item-badges">${badgeHtml(s)}</div><button type="button" class="item-more" data-action="open-item" data-id="${esc(s.id)}" aria-label="查看篇目详情">${icon('chevronRight')}</button></div>
    <h3 class="item-title">${esc(s.title)}</h3>
    <div class="item-meta">${esc(metaBits.join(' · '))}</div>
    <p class="item-excerpt">${esc(s.excerpt)}</p>
    <div class="item-progress">
      <div class="item-progress-head"><span>已掌握 ${p.mastered}/${p.total} · 新内容 ${p.new}</span><b>${p.percent}%</b></div>
      <div class="bar thin"><span style="width:${p.percent}%"></span></div>
    </div>
    <div class="item-stats">
      <span>${icon('cloze')} ${s.segmentCount} 段</span>
      <span>${icon('prompt')} ${s.promptCount} 题</span>
      ${s.annotationCount ? `<span>${icon('book')} ${s.annotationCount} 注</span>` : ''}
      ${s.hardCount ? `<span>${icon('char')} ${s.hardCount} 字</span>` : ''}
    </div>
    <div class="item-actions">
      <button type="button" class="btn btn-primary btn-sm" data-action="start" data-mode="cloze" data-item="${esc(s.id)}" data-scope="smart" data-count="12">默写</button>
      ${s.annotationCount ? `<button type="button" class="btn btn-soft btn-sm" data-action="start" data-mode="note" data-item="${esc(s.id)}" data-scope="smart" data-count="12">注释</button>` : ''}
      <button type="button" class="btn btn-ghost btn-sm" data-action="start" data-mode="cloze" data-item="${esc(s.id)}" data-scope="all" data-count="8" data-shuffle="1">随机</button>
    </div>
  </article>`;
}

function renderLibraryResults() {
  const data = state.library.data;
  if (!data) return;
  const f = state.library.filters;
  const chips = [{ name: '', label: '全部', count: data.total }, ...data.categories.map((c) => ({ name: c.name, label: c.name, count: c.count }))]
    .map((c) => `<button type="button" class="chip ${f.category === c.name ? 'active' : ''}" data-cat="${esc(c.name)}">${esc(c.label)} <small>${c.count}</small></button>`).join('');
  const chipsEl = document.getElementById('lib-chips');
  const countEl = document.getElementById('lib-count');
  const listEl = document.getElementById('lib-list');
  if (!chipsEl || !countEl || !listEl) return;
  chipsEl.innerHTML = chips;
  const unit = data.deck.kind === 'word' ? '词' : (data.deck.kind === 'text' ? '项' : '篇');
  countEl.textContent = `显示 ${data.filtered} / ${data.total} ${unit}${f.q ? ` · 搜索“${f.q}”` : ''}`;
  if (!data.items.length) {
    listEl.innerHTML = `<div style="grid-column:1/-1">${emptyStateHtml('寻', '没有找到匹配内容', '换个关键词，或清除筛选条件再试试。', '<button type="button" class="btn btn-soft" data-action="library-clear">清除筛选</button>')}</div>`;
    return;
  }
  listEl.innerHTML = data.items.map(itemCardHtml).join('');
}

async function openItemDetail(id) {
  try {
    const data = await api(`/api/items/${encodeURIComponent(id)}`);
    const kind = data.item.kind;
    state.modal = { data, tab: kind === 'word' ? 'word' : 'text' };
    renderModal();
    document.body.classList.add('no-scroll');
  } catch (err) {
    toast(err.message, 'err');
  }
}

function renderModal() {
  const root = document.getElementById('modal-root');
  if (!state.modal) { root.innerHTML = ''; return; }
  if (state.modal.type === 'item-form') { renderItemFormModal(); return; }
  const { data } = state.modal;
  const { item, deck, content, progress } = data;
  const isWord = item.kind === 'word';

  let tabs = [];
  if (!isWord) {
    tabs.push({ key: 'text', label: '原文' });
    if ((content.hardChars || []).length) tabs.push({ key: 'chars', label: `易错字 ${content.hardChars.length}` });
    if (content.promptCount) tabs.push({ key: 'prompts', label: item.kind === 'text' ? '情境默写' : '理解默写' });
    if ((content.annotations || []).length || (content.notes || []).length || (content.translation || []).length) tabs.push({ key: 'notes', label: (content.annotations || []).length ? '课下注释' : '注释译文' });
    if (!tabs.some((t) => t.key === state.modal.tab)) state.modal.tab = 'text';
  }

  let actions = '';
  if (isWord) {
    actions = `<button type="button" class="btn btn-primary btn-sm" data-action="start" data-mode="word_en" data-item="${esc(item.id)}" data-scope="all" data-count="1">${icon('globe')} 英译中</button>
      <button type="button" class="btn btn-soft btn-sm" data-action="start" data-mode="word_zh" data-item="${esc(item.id)}" data-scope="all" data-count="1">${icon('edit')} 中译英</button>`;
  } else {
    actions = `<button type="button" class="btn btn-primary btn-sm" data-action="start" data-mode="cloze" data-item="${esc(item.id)}" data-scope="all" data-count="0">${icon('cloze')} 全文挖空</button>
      <button type="button" class="btn btn-ghost btn-sm" data-action="start" data-mode="cloze" data-item="${esc(item.id)}" data-scope="all" data-count="8" data-shuffle="1">${icon('shuffle')} 随机默写</button>
      ${content.annotationCount ? `<button type="button" class="btn btn-soft btn-sm" data-action="start" data-mode="note" data-item="${esc(item.id)}" data-scope="smart" data-count="12">${icon('book')} 课下注释</button>` : ''}
      ${(content.fillCount || (content.hardChars && content.hardChars.length)) ? `<button type="button" class="btn btn-soft btn-sm" data-action="start" data-mode="hard" data-item="${esc(item.id)}" data-scope="all" data-count="0" data-shuffle="1">${icon('fill')} 生僻字 · 易错字</button>` : ''}
      ${content.promptCount ? `<button type="button" class="btn btn-soft btn-sm" data-action="start" data-mode="prompt" data-item="${esc(item.id)}" data-scope="smart" data-count="12">${icon('prompt')} ${item.kind === 'text' ? '情境默写' : '理解默写'}</button>` : ''}`;
  }
  actions += `<button type="button" class="btn btn-ghost btn-sm" data-action="edit-item" data-id="${esc(item.id)}">${icon('edit')} 编辑</button>
      <button type="button" class="btn btn-danger btn-sm" style="margin-left:auto" data-action="delete-item" data-id="${esc(item.id)}">${icon('trash')} 删除</button>`;

  const tabBar = tabs.length > 1 ? `<div class="tabs" role="tablist">${tabs.map((t) => `<button type="button" class="tab ${state.modal.tab === t.key ? 'active' : ''}" data-action="modal-tab" data-tab="${t.key}">${esc(t.label)}</button>`).join('')}</div>` : '';
  let body = '';
  if (isWord) {
    body = `<div class="word-detail-hero">
        <div style="flex:1;min-width:220px">
          <div class="word-detail-word">${esc(content.word || item.title)}</div>
          <div class="word-detail-phon">${esc(content.phonetic || '')}</div>
          <div class="word-detail-mean">${esc(content.pos || '')} ${esc(content.meaning || '')}</div>
        </div>
        <button type="button" class="btn btn-soft" data-action="speak" data-text="${esc(content.word || item.title)}">${icon('speaker')} 朗读单词</button>
      </div>
      ${content.example ? `<div class="example-box"><div class="example-en">${esc(content.example)}</div>${content.exampleZh ? `<div class="example-zh">${esc(content.exampleZh)}</div>` : ''}</div>` : ''}
      <p class="hub-note" style="border-top:0;padding-top:14px;margin-top:14px">掌握度 ${progress.percent}% · 已复习 ${progress.scheduled ? '是' : '否'}${progress.due ? ' · 今日到期' : ''}。答错的单词会自动回到本轮末尾。</p>`;
  } else if (state.modal.tab === 'text') {
    body = `<div class="poem-text">${(content.text || []).map((p) => `<p class="poem-para">${esc(p)}</p>`).join('')}</div>`;
  } else if (state.modal.tab === 'chars') {
    body = `<p class="muted" style="margin-top:0;font-size:13px">这些是课文中标注的高频易错字、生僻字与多音字。可点「易错字」看拼音释义写汉字，或点「生僻字填空」在上下句语境里补写含这些字的分句。</p>
      <div class="chars-cloud">${(content.hardChars || []).map((h) => `<div class="char-chip" title="${esc(h.meaning)}"><b>${esc(h.char)}</b><small>${esc(h.pinyin)}</small><span>${esc(h.meaning)}</span></div>`).join('')}</div>`;
  } else if (state.modal.tab === 'prompts') {
    body = `<div class="prompt-preview">${(content.promptsPreview || []).map((p, i) => `<div class="prompt-preview-item"><span class="num">${i + 1}.</span>${esc(p.q)}${p.tip ? ` <span class="badge badge-gold">${esc(p.tip)}</span>` : ''}</div>`).join('')}</div>`;
  } else {
    const anns = content.annotations || [];
    const notes = content.notes || [];
    const trans = content.translation || [];
    const annHtml = anns.map((a) => `<div class="note-item"><b>${esc(a.term)}</b>${a.pinyin ? `<small class="note-pinyin">（${esc(a.pinyin)}）</small>` : ''}：${esc(a.answer)}</div>`).join('');
    const legacyHtml = notes.map((n) => { const idx = n.indexOf('：'); return `<div class="note-item">${idx > 0 ? `<b>${esc(n.slice(0, idx))}</b>：${esc(n.slice(idx + 1))}` : esc(n)}</div>`; }).join('');
    body = `${trans.length ? `<div class="section-mini-title">译文</div><ul class="trans-list">${trans.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>` : ''}
      ${(anns.length || notes.length) ? `<div class="section-mini-title">课下注释${anns.length ? `（${anns.length} 条）` : ''}</div><div class="notes-list">${annHtml}${legacyHtml}</div>` : ''}
      ${!trans.length && !anns.length && !notes.length ? '<p class="muted">本篇暂无注释与译文。</p>' : ''}`;
  }

  root.innerHTML = `<div class="modal-overlay" id="modal-overlay">
    <div class="modal" role="dialog" aria-modal="true" aria-label="${esc(item.title)}">
      <div class="modal-head">
        <div class="modal-title-wrap">
          <h2 class="modal-title">${esc(item.title)}</h2>
          <div class="modal-meta">
            ${isWord ? `<span>${esc(content.phonetic || '')}</span>` : `${item.author ? `<span>${esc(item.author)}</span>` : ''}${item.dynasty ? `<span>${esc(item.dynasty)}</span>` : ''}${item.volume ? `<span>${esc(item.volume)}</span>` : ''}`}
            <span class="badge badge-gold">${esc(item.category || (isWord ? '单词' : '诗文'))}</span>
            ${item.syllabus ? '<span class="badge badge-red">课标必背</span>' : ''}
          </div>
        </div>
        <button type="button" class="modal-close" data-action="close-modal" aria-label="关闭">×</button>
      </div>
      <div class="modal-progress"><div class="bar"><span style="width:${progress.percent}%"></span></div><div style="font-size:12px;color:var(--muted);margin-top:5px">掌握度 ${progress.percent}% · 已掌握 ${progress.mastered}/${progress.total}${progress.due ? ` · 到期 ${progress.due}` : ''}</div></div>
      <div class="modal-actions">${actions}</div>
      <div class="modal-body">${tabBar}${body}</div>
    </div>
  </div>`;
  const overlay = document.getElementById('modal-overlay');
  overlay.addEventListener('click', (e) => { if (e.target === overlay) closeModal(); });
}

function openNewItemModal() {
  const deck = state.bootstrap.deck;
  state.modal = { type: 'item-form', mode: 'add', deckId: deck.id, deckKind: deck.kind };
  renderModal();
  document.body.classList.add('no-scroll');
}

async function openEditItemModal(id) {
  try {
    const data = await api(`/api/items/${encodeURIComponent(id)}`);
    state.modal = {
      type: 'item-form',
      mode: 'edit',
      itemId: id,
      deckKind: data.item.kind === 'word' ? 'word' : 'text',
      data,
    };
    renderModal();
    document.body.classList.add('no-scroll');
  } catch (err) {
    toast(err.message, 'err');
  }
}

async function afterItemMutation(message) {
  closeModal(true);
  state.library.data = null;
  await refreshBootstrapSilently();
  toast(message, 'ok');
  renderCurrentRoute();
}

function renderItemFormModal() {
  const root = document.getElementById('modal-root');
  const m = state.modal;
  const isWord = m.deckKind === 'word';
  const isEdit = m.mode === 'edit';
  const data = m.data || {};
  const item = data.item || {};
  const content = data.content || {};
  const deckName = state.bootstrap.deck.name;
  const heading = isEdit ? (isWord ? '编辑单词' : '编辑篇目') : (isWord ? '新增单词' : '新增篇目');

  let fields;
  if (isWord) {
    fields = `<div class="form-grid">
      <div class="field"><label for="if-word">单词</label><input id="if-word" maxlength="80" required value="${esc(isEdit ? (content.word || item.title || '') : '')}" placeholder="如：abandon"></div>
      <div class="field"><label for="if-phonetic">音标（可选）</label><input id="if-phonetic" maxlength="80" value="${esc(content.phonetic || '')}" placeholder="/əˈbændən/"></div>
      <div class="field"><label for="if-pos">词性（可选）</label><input id="if-pos" maxlength="20" value="${esc(content.pos || '')}" placeholder="v. / n. / adj."></div>
      <div class="field"><label for="if-meaning">释义</label><input id="if-meaning" maxlength="200" required value="${esc(content.meaning || '')}" placeholder="放弃；抛弃"></div>
      <div class="field span-2"><label for="if-example">例句（可选）</label><input id="if-example" maxlength="300" value="${esc(content.example || '')}" placeholder="Never abandon your dream."></div>
      <div class="field span-2"><label for="if-exampleZh">例句翻译（可选）</label><input id="if-exampleZh" maxlength="300" value="${esc(content.exampleZh || '')}" placeholder="永远不要放弃你的梦想。"></div>
    </div>`;
  } else {
    const textValue = isEdit ? (content.text || []).join('\n') : '';
    fields = `<div class="form-grid">
      <div class="field"><label for="if-title">标题</label><input id="if-title" maxlength="50" required value="${esc(isEdit ? (item.title || '') : '')}" placeholder="如：《扬州慢》"></div>
      <div class="field"><label for="if-author">作者（可选）</label><input id="if-author" maxlength="40" value="${esc(isEdit ? (item.author || '') : '')}" placeholder="如：姜夔"></div>
      <div class="field"><label for="if-dynasty">朝代（可选）</label><input id="if-dynasty" maxlength="20" value="${esc(isEdit ? (item.dynasty || '') : '')}" placeholder="如：宋"></div>
      <div class="field"><label for="if-volume">册次 / 出处（可选）</label><input id="if-volume" maxlength="30" value="${esc(isEdit ? (item.volume || '') : '')}" placeholder="如：选择性必修下册"></div>
      <div class="field span-2"><label for="if-content">正文</label><textarea id="if-content" rows="12" required placeholder="每行一段…">${esc(textValue)}</textarea>
        <div class="hint">每行一段。保存后会重新按句拆分，并识别生僻字/易错字；修改正文后，不再匹配的默写卡片会重置。</div></div>
    </div>`;
  }

  root.innerHTML = `<div class="modal-overlay" id="modal-overlay">
    <div class="modal" role="dialog" aria-modal="true" aria-label="${esc(heading)}">
      <div class="modal-head">
        <div class="modal-title-wrap">
          <h2 class="modal-title">${esc(heading)}</h2>
          <div class="modal-meta"><span>${esc(deckName)}</span>${isEdit ? '<span class="badge badge-gold">修改后即时生效</span>' : ''}</div>
        </div>
        <button type="button" class="modal-close" data-action="close-modal" aria-label="关闭">×</button>
      </div>
      <div class="modal-body">
        <form id="item-form">${fields}
          <div class="form-actions" style="margin-top:14px;display:flex;gap:8px;justify-content:flex-end">
            <button type="button" class="btn btn-ghost" data-action="close-modal">取消</button>
            <button type="submit" class="btn btn-primary">${isEdit ? '保存修改' : '添加'}</button>
          </div>
        </form>
      </div>
    </div>
  </div>`;
  const overlay = document.getElementById('modal-overlay');
  overlay.addEventListener('click', (e) => { if (e.target === overlay) closeModal(); });
  const form = document.getElementById('item-form');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = form.querySelector('button[type="submit"]');
    if (btn) btn.disabled = true;
    try {
      if (isWord) {
        const payload = {
          word: document.getElementById('if-word').value.trim(),
          phonetic: document.getElementById('if-phonetic').value.trim(),
          pos: document.getElementById('if-pos').value.trim(),
          meaning: document.getElementById('if-meaning').value.trim(),
          example: document.getElementById('if-example').value.trim(),
          exampleZh: document.getElementById('if-exampleZh').value.trim(),
        };
        if (isEdit) await api(`/api/items/${encodeURIComponent(m.itemId)}`, { method: 'PUT', body: payload });
        else await api('/api/items', { method: 'POST', body: { deck_id: m.deckId, words: [payload] } });
      } else {
        const payload = {
          title: document.getElementById('if-title').value.trim(),
          author: document.getElementById('if-author').value.trim(),
          dynasty: document.getElementById('if-dynasty').value.trim(),
          volume: document.getElementById('if-volume').value.trim(),
          content: document.getElementById('if-content').value,
        };
        if (isEdit) await api(`/api/items/${encodeURIComponent(m.itemId)}`, { method: 'PUT', body: payload });
        else await api('/api/items', { method: 'POST', body: { deck_id: m.deckId, ...payload } });
      }
      await afterItemMutation(isEdit ? '修改已保存' : (isWord ? '单词已添加' : '篇目已添加'));
    } catch (err) {
      toast(err.message, 'err');
      if (btn) btn.disabled = false;
    }
  });
}

/* -------------------------------------------------------------------------
 * Statistics
 * ------------------------------------------------------------------------- */

async function renderStats(token) {
  const main = document.getElementById('main');
  main.innerHTML = `<div class="page"><div class="loading-screen"><div class="loading-seal">统</div><p>正在整理学习记录…</p></div></div>`;
  let data;
  try {
    data = await api(`/api/stats?deck=${encodeURIComponent(state.deckId)}`);
  } catch (err) {
    if (token === state.renderToken) toast(err.message, 'err');
    return;
  }
  if (token !== state.renderToken) return;
  const t = data.totals;
  const deck = data.deck;
  const overall = data.overall;
  const maxDaily = Math.max(1, ...data.daily14.map((d) => d.count));

  const statCards = [
    { icon: 'flame', cls: 'seal', value: t.streak, label: '连续打卡（天）' },
    { icon: 'cloze', cls: '', value: t.reviews, label: '累计练习（题）' },
    { icon: 'target', cls: '', value: `${t.accuracy}%`, label: '正确 / 记住率' },
    { icon: 'calendar', cls: 'gold', value: t.days, label: '打卡天数' },
    { icon: 'trophy', cls: 'gold', value: t.longest_streak, label: '最长连续（天）' },
    { icon: 'clock', cls: '', value: t.minutes, label: '学习时长（分钟）' },
  ].map((s) => `<div class="card stat-card"><div class="stat-icon ${s.cls}">${icon(s.icon)}</div><div><div class="stat-value">${s.value}</div><div class="stat-label">${s.label}</div></div></div>`).join('');

  const heatCells = data.heatmap.map((d) => `<div class="heat-cell level-${d.level} ${d.is_today ? 'today' : ''} ${d.future ? 'future' : ''}" title="${esc(d.date)} · ${d.future ? '未到' : d.count + ' 题'}"></div>`).join('');
  const heat = `<div class="card stats-card">
    <h3 class="stats-card-title">打卡热力图</h3>
    <p class="stats-card-sub">近 17 周 · 每日练习题数（全局）· 悬停查看日期与题数</p>
    <div class="heat-scroll"><div class="heat-grid">${heatCells}</div></div>
    <div class="heat-legend"><span>少</span><span class="heat-cell level-0"></span><span class="heat-cell level-1"></span><span class="heat-cell level-2"></span><span class="heat-cell level-3"></span><span class="heat-cell level-4"></span><span>多</span></div>
  </div>`;

  const dailyBars = data.daily14.map((d) => {
    const h = d.count > 0 ? Math.max(6, Math.round((d.count / maxDaily) * 100)) : 0;
    return `<div class="bar-col ${d.goal_met ? 'goal-met' : ''} ${d.is_today ? 'today' : ''}" title="${esc(d.date)} · ${d.count} 题${d.goal_met ? ' · 达标' : ''}">
      <div class="bar-num">${d.count || ''}</div>
      <div class="bar-track"><div class="bar-fill" style="height:${h}%"></div></div>
      <div class="bar-day">${esc(d.short)}</div>
    </div>`;
  }).join('');
  const barsCard = `<div class="card stats-card" style="margin-top:16px">
    <h3 class="stats-card-title">近两周日课</h3>
    <p class="stats-card-sub">每日练习题数 · 红色表示达到日课目标（${t.goal} 题）</p>
    <div class="bars-chart">${dailyBars}</div>
  </div>`;

  const taskRows = (data.tasks || []).map((task) => `<div class="cat-row">
    <div class="cat-head"><b>${esc(task.label)}</b><span>已掌握 ${task.mastered}/${task.total} · 到期 ${task.due}</span></div>
    <div class="bar thin ${task.key === 'cloze' || task.key === 'fill' ? 'gold' : (task.key === 'prompt' || task.key === 'note') ? 'seal' : ''}"><span style="width:${task.percent}%"></span></div>
  </div>`).join('');
  const overallCard = `<div class="card stats-card">
    <h3 class="stats-card-title">${esc(deck.name)} · 掌握情况</h3>
    <p class="stats-card-sub">整体掌握度 ${overall.percent}% · ${overall.mastered} / ${overall.total} 个卡片</p>
    <div class="bar" style="height:10px;margin-bottom:16px"><span style="width:${overall.percent}%"></span></div>
    <div class="cat-list">
      <div class="cat-row"><div class="cat-head"><b>全部内容</b><span>新内容 ${overall.new} · 学习中 ${overall.learning} · 到期 ${overall.due}</span></div></div>
      ${taskRows || '<div class="muted" style="font-size:13px">此词库暂无练习数据。</div>'}
    </div>
  </div>`;

  const catRows = data.categories.length ? data.categories.map((c) => `<div class="cat-row">
      <div class="cat-head"><b>${esc(c.category)}</b><span>${c.mastered}/${c.total} · ${c.percent}%</span></div>
      <div class="bar thin"><span style="width:${c.percent}%"></span></div>
      <div class="cat-meta"><span>到期 ${c.due}</span><span>未开始 ${c.new}</span><span>已开始 ${c.scheduled}</span></div>
    </div>`).join('') : '<div class="muted" style="font-size:13px">当前词库还没有内容。</div>';
  const catCard = `<div class="card stats-card" style="margin-top:16px">
    <h3 class="stats-card-title">分类进度</h3>
    <p class="stats-card-sub">${deck.kind === 'word' ? '按词库分类统计' : '按必修文言、选必文言与诗词曲统计'}</p>
    <div class="cat-list">${catRows}</div>
  </div>`;

  const weakHtml = data.weakItems.length ? `<div class="weak-list">${data.weakItems.map((s, i) => `<button type="button" class="weak-item" data-action="open-item" data-id="${esc(s.id)}">
      <span class="weak-rank">${i + 1}</span>
      <span class="weak-body"><span class="weak-title">${esc(s.title)}</span><span class="weak-meta" style="display:block">${esc([s.author, s.category].filter(Boolean).join(' · '))} · 到期 ${s.progress.due} · 新内容 ${s.progress.new}</span></span>
      <span class="weak-percent">${s.progress.percent}%</span>
    </button>`).join('')}</div>` : '<div class="muted" style="font-size:13px">太棒了，当前词库没有未掌握的内容。</div>';
  const weakCard = `<div class="card stats-card" style="margin-top:16px">
    <h3 class="stats-card-title">最需要巩固的内容</h3>
    <p class="stats-card-sub">按掌握度从低到高排列，点击可直接查看或开始练习</p>
    ${weakHtml}
  </div>`;

  main.innerHTML = `<div class="page">
    <div class="page-head"><div class="page-head-left">
      <div class="eyebrow">学习统计</div>
      <h1 class="page-title">看见每一天的积累</h1>
      <p class="page-sub">所有数据都保存在本机。打卡、正确率与掌握度由每次练习自动记录。</p>
    </div></div>
    <div class="stat-grid">${statCards}</div>
    <div class="stats-grid">
      <div>${heat}${barsCard}</div>
      <div>${overallCard}${catCard}</div>
    </div>
    ${weakCard}
  </div>`;
}

/* -------------------------------------------------------------------------
 * Manage / settings / custom content / backup
 * ------------------------------------------------------------------------- */

function bindSubmit(formId, handler) {
  const form = document.getElementById(formId);
  if (!form) return;
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = form.querySelector('button[type="submit"]');
    if (btn) btn.disabled = true;
    try {
      await handler(form);
    } catch (err) {
      toast(err.message, 'err');
    } finally {
      if (btn) btn.disabled = false;
    }
  });
}

function renderManage(token) {
  const main = document.getElementById('main');
  const b = state.bootstrap;
  const deck = b.deck;
  const isCustom = !deck.builtin;
  const unit = deck.kind === 'word' ? '词' : deck.kind === 'text' ? '项' : '篇';

  let contentPanel = '';
  if (deck.kind === 'word') {
    contentPanel = `<form id="add-words-form">
      <div class="field"><label for="aw-lines">单词列表</label>
        <textarea id="aw-lines" class="code" rows="7" required placeholder="abandon | 放弃；抛弃 | Never abandon your dream.&#10;adapt | 适应；改编 | It took him a while to adapt.&#10;benefit | 益处；有益于"></textarea>
        <div class="hint">每行一个单词，用 <code>|</code> 或制表符分隔：<b>单词 | 释义 | 例句（可选）</b>。一次可以粘贴多行。</div>
      </div>
      <div class="form-actions"><button type="submit" class="btn btn-primary">${icon('plus')} 添加单词</button></div>
    </form>`;
  } else {
    contentPanel = `<form id="add-text-form">
      <div class="form-grid">
        <div class="field"><label for="at-title">标题</label><input id="at-title" maxlength="50" required placeholder="${deck.kind === 'poem' ? '如：《扬州慢》' : '如：《赤壁赋》或“政治必修一 · 核心表述”'}"></div>
        <div class="field"><label for="at-author">作者 / 来源（可选）</label><input id="at-author" maxlength="40" placeholder="如：姜夔 / 苏轼"></div>
        <div class="field"><label for="at-dynasty">朝代（可选）</label><input id="at-dynasty" maxlength="20" placeholder="如：宋"></div>
        <div class="field"><label for="at-volume">册次 / 出处（可选）</label><input id="at-volume" maxlength="30" placeholder="如：选择性必修下册"></div>
        <div class="field span-2"><label for="at-content">正文</label><textarea id="at-content" rows="8" required placeholder="粘贴或输入要背诵的内容，每行一段。系统会自动按句拆分，生成背诵、挖空、生僻字填空和情境默写卡片。"></textarea><div class="hint">按自然段换行即可。系统会自动按句号、问号、分号等拆分，并识别课内常见易错字。已有篇目可在「${deck.kind === 'poem' ? '篇目库' : '内容库'}」点开详情后编辑或删除。</div></div>
      </div>
      <div class="form-actions"><button type="submit" class="btn btn-primary">${icon('plus')} 添加${deck.kind === 'poem' ? '篇目' : '文本'}</button></div>
    </form>`;
  }

  main.innerHTML = `<div class="page">
    <div class="page-head"><div class="page-head-left">
      <div class="eyebrow">数据与设置</div>
      <h1 class="page-title">把背书变成自己的系统</h1>
      <p class="page-sub">管理篇目与自定义内容、调整复习节奏、备份学习记录。所有数据仅保存在本机 <code style="font-size:12px">data/recitilo.db</code>。</p>
    </div></div>
    <div class="manage-grid">
      <div>
        <section class="card panel">
          <div class="panel-head">
            <div><h2 class="panel-title">添加内容到「${esc(deck.name)}」</h2><p class="panel-desc">当前词库共 ${deck.itemCount} ${unit}。可直接在下方新增${deck.kind === 'word' ? '单词' : '篇目'}；已有内容可在${deck.kind === 'word' ? '单词库' : (deck.kind === 'poem' ? '篇目库' : '内容库')}中打开详情后编辑或删除。</p></div>
            ${isCustom ? `<button type="button" class="btn btn-danger btn-sm" data-action="delete-deck" data-id="${esc(deck.id)}">${icon('trash')} 删除词库</button>` : ''}
          </div>
          ${contentPanel}
        </section>

        <section class="card panel">
          <div class="panel-head"><div><h2 class="panel-title">新建自定义词库</h2><p class="panel-desc">把任何需要背的内容装进来：其他课文、作文素材、政治历史知识点、英语单词、专业概念都可以。</p></div></div>
          <form id="create-deck-form">
            <div class="form-grid">
              <div class="field"><label for="new-deck-kind">类型</label><select id="new-deck-kind"><option value="text">文本背诵（古诗文 / 课文 / 知识点）</option><option value="word">单词 / 概念（英译中 + 中译英）</option></select></div>
              <div class="field"><label for="new-deck-name">名称</label><input id="new-deck-name" maxlength="30" required placeholder="如：政治必修一 · 核心表述"></div>
              <div class="field span-2"><label for="new-deck-desc">说明（可选）</label><input id="new-deck-desc" maxlength="100" placeholder="这套内容用来…"></div>
            </div>
            <div class="form-actions"><button type="submit" class="btn btn-primary">${icon('plus')} 新建自定义词库</button></div>
          </form>
        </section>
      </div>

      <div>
        <section class="card panel">
          <div class="panel-head"><div><h2 class="panel-title">复习节奏</h2><p class="panel-desc">每天练多少、每轮补多少新内容，都由你决定。</p></div></div>
          <form id="settings-form">
            <div class="form-grid">
              <div class="field"><label for="set-goal">每日日课目标（题）</label><input id="set-goal" type="number" min="1" max="500" value="${b.settings.daily_goal}"><div class="hint">今日练习达到该题数，即显示“目标达成”。完成任意一题即自动打卡。</div></div>
              <div class="field"><label for="set-new">每轮补入新内容上限</label><input id="set-new" type="number" min="0" max="100" value="${b.settings.new_limit}"><div class="hint">智能复习在到期内容不足时，最多补入这么多新卡片。</div></div>
            </div>
            <div class="form-actions"><button type="submit" class="btn btn-primary">保存设置</button></div>
          </form>
        </section>

        <section class="card panel">
          <div class="panel-head"><div><h2 class="panel-title">备份与恢复</h2><p class="panel-desc">备份包含自定义词库、学习进度、打卡记录与设置。建议每周导出一次，换电脑或重装系统时可完整恢复。</p></div></div>
          <div class="backup-actions">
            <button type="button" class="btn btn-primary" data-action="export">${icon('download')} 导出备份</button>
            <button type="button" class="btn btn-soft" data-action="import-trigger">${icon('upload')} 导入备份</button>
            <input id="import-file" class="file-input-hidden" type="file" accept=".json,application/json">
          </div>
          <p class="hub-note">导入备份会替换当前全部数据（包括内置词库的进度），操作前请先导出当前备份。</p>
        </section>

        <section class="card panel danger-zone">
          <div class="panel-head"><div><h2 class="panel-title">清空学习记录</h2><p class="panel-desc">删除全部复习卡片、打卡与统计记录，保留词库、自定义内容与设置。此操作不可撤销。</p></div></div>
          <button type="button" class="btn btn-danger" data-action="reset">${icon('trash')} 清空全部学习记录</button>
        </section>

        <section class="card panel">
          <div class="panel-head"><div><h2 class="panel-title">关于 Recitilo</h2></div></div>
          <ul class="about-list">
            <li><b>古诗文内容：</b>统编高中必背古诗文 60 篇（必修文言 10 + 选必文言 10 + 诗词曲 40）。正文与课下注释依据《高考必背60篇（最新教材修正）》校对；古诗文原文属公有领域，译文来自 <a href="https://github.com/diuci/chinese-language-k12" target="_blank" rel="noopener">chinese-language-k12 / 丢词大作战</a>（CC BY 4.0）。</li>
            <li><b>英语单词：</b>内置 120 个高考高频核心词，可新建自定义词库继续扩充。</li>
            <li><b>数据位置：</b><code>data/recitilo.db</code>（SQLite），只保存在本机；程序不需要联网，也不会上传任何数据。</li>
            <li><b>复习算法：</b>简化间隔重复。记住 / 熟练会拉长下次复习间隔；模糊安排在明天；忘了会在本轮末尾再出现一次，并在当天重新到期。</li>
          </ul>
          <div class="section-mini-title">快捷键</div>
          <div class="shortcut-grid">
            <div class="shortcut-item"><span class="kbd">空格</span> / <span class="kbd">Enter</span> 查看答案</div>
            <div class="shortcut-item"><span class="kbd">1</span><span class="kbd">2</span><span class="kbd">3</span><span class="kbd">4</span> 自评（忘了 / 模糊 / 记住 / 很熟）</div>
            <div class="shortcut-item"><span class="kbd">Enter</span> 单词模式提交 / 下一题</div>
            <div class="shortcut-item"><span class="kbd">Esc</span> 退出练习 / 关闭弹窗</div>
          </div>
        </section>
      </div>
    </div>
  </div>`;

  bindSubmit('settings-form', async () => {
    const goal = Number(document.getElementById('set-goal').value);
    const newLimit = Number(document.getElementById('set-new').value);
    const res = await api('/api/settings', { method: 'PUT', body: { daily_goal: goal, new_limit: newLimit } });
    state.bootstrap.settings = res.settings;
    await refreshBootstrapSilently();
    toast('设置已保存', 'ok');
    renderCurrentRoute();
  });

  bindSubmit('create-deck-form', async () => {
    const name = document.getElementById('new-deck-name').value.trim();
    const kind = document.getElementById('new-deck-kind').value;
    const description = document.getElementById('new-deck-desc').value.trim();
    const res = await api('/api/decks', { method: 'POST', body: { name, kind, description } });
    state.deckId = res.deck.id;
    localStorage.setItem('recitilo.deck', state.deckId);
    state.library = { filters: { q: '', category: '', status: 'all' }, data: null };
    await loadBootstrap();
    toast(`已新建词库「${res.deck.name}」，现在可以添加内容了`, 'ok');
    renderCurrentRoute();
  });

  bindSubmit('add-text-form', async () => {
    const title = document.getElementById('at-title').value.trim();
    const author = document.getElementById('at-author').value.trim();
    const dynasty = document.getElementById('at-dynasty').value.trim();
    const volume = document.getElementById('at-volume').value.trim();
    const content = document.getElementById('at-content').value;
    const res = await api('/api/items', { method: 'POST', body: { deck_id: state.deckId, title, author, dynasty, volume, content } });
    const created = res.created[0] || {};
    await refreshBootstrapSilently();
    toast(`已添加《${title}》，拆分为 ${created.segments ?? '若干'} 段，并生成对应默写卡片`, 'ok');
    renderCurrentRoute();
  });

  bindSubmit('add-words-form', async () => {
    const raw = document.getElementById('aw-lines').value;
    const words = [];
    raw.split(/\r?\n/).forEach((line) => {
      const s = line.trim();
      if (!s) return;
      const parts = s.split(/\s*[|\t]\s*/);
      if (parts.length >= 2 && parts[0].trim() && parts[1].trim()) {
        words.push({ word: parts[0].trim(), meaning: parts[1].trim(), example: (parts[2] || '').trim() });
      }
    });
    if (!words.length) throw new Error('没有识别到有效行，请按「单词 | 释义 | 例句（可选）」格式填写');
    const res = await api('/api/items', { method: 'POST', body: { deck_id: state.deckId, words } });
    await refreshBootstrapSilently();
    toast(`已添加 ${res.created.length} 个单词`, 'ok');
    renderCurrentRoute();
  });

  const fileInput = document.getElementById('import-file');
  if (fileInput) {
    fileInput.addEventListener('change', async () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      try {
        const text = await file.text();
        let parsed;
        try { parsed = JSON.parse(text); } catch (err) { throw new Error('备份文件不是合法的 JSON'); }
        if (!confirm('导入备份将替换当前全部数据（词库、内容、学习记录和设置）。确定继续吗？')) {
          fileInput.value = '';
          return;
        }
        await api('/api/import', { method: 'POST', body: parsed });
        state.library = { filters: { q: '', category: '', status: 'all' }, data: null };
        state.deckId = (parsed.decks && parsed.decks[0] && parsed.decks[0].id) || 'poems';
        await loadBootstrap();
        toast('备份已恢复', 'ok');
        if (state.route === 'manage') {
          history.replaceState(null, '', '#/today');
          state.route = 'today';
          renderCurrentRoute();
        } else {
          handleRouteChange();
        }
      } catch (err) {
        toast(err.message, 'err');
      } finally {
        fileInput.value = '';
      }
    });
  }
}

async function exportBackup() {
  try {
    const data = await api('/api/export');
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    const stamp = new Date().toISOString().slice(0, 10).replace(/-/g, '');
    a.href = url;
    a.download = `recitilo-backup-${stamp}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    toast('备份文件已导出', 'ok');
  } catch (err) {
    toast(err.message, 'err');
  }
}

/* -------------------------------------------------------------------------
 * Practice session
 * ------------------------------------------------------------------------- */

function newSession(data, opts) {
  const s = {
    mode: data.mode,
    scope: data.scope,
    deck: data.deck,
    itemId: data.item_id,
    queue: data.questions,
    index: 0,
    current: null,
    phase: 'prompt',
    selectedOption: null,
    inputs: [],
    feedback: null,
    hintShown: false,
    initialCount: data.questions.length,
    results: [],
    requeuedIds: new Set(),
    startedAt: Date.now(),
    questionStartedAt: Date.now(),
    reviewPending: false,
    finished: false,
    finishedAt: null,
    summary: null,
    sameOpts: { ...opts },
  };
  setupSessionQuestion(s);
  return s;
}

function setupSessionQuestion(s) {
  const q = s.queue[s.index];
  s.current = q;
  s.phase = PAPER_MODES.has(q.mode) ? 'prompt' : 'input';
  s.selectedOption = null;
  s.feedback = null;
  s.hintShown = false;
  s.reviewPending = false;
  const blankCount = q.mode === 'char' ? 1 : (q.blanks ? q.blanks.length : 0);
  s.inputs = new Array(blankCount).fill('');
  s.questionStartedAt = Date.now();
}

async function startSession(opts) {
  const params = new URLSearchParams({
    deck: state.deckId,
    mode: opts.mode,
    scope: opts.scope || 'smart',
    count: String(opts.count ?? 10),
    shuffle: opts.shuffle ? '1' : '0',
  });
  if (opts.item) params.set('item', opts.item);
  try {
    const data = await api(`/api/session?${params.toString()}`);
    if (!data.questions || !data.questions.length) {
      toast(data.empty_reason || '暂无可练习内容');
      return;
    }
    closeModal(true);
    state.session = newSession(data, opts);
    if (location.hash === '#/session') {
      state.route = 'session';
      renderCurrentRoute();
    } else {
      location.hash = '#/session';
    }
  } catch (err) {
    toast(err.message, 'err');
  }
}

async function exitSession() {
  const s = state.session;
  if (!s) {
    history.replaceState(null, '', '#/today');
    state.route = 'today';
    renderCurrentRoute();
    return;
  }
  if (!s.finished) {
    if (!confirm('结束本轮练习？已经完成的题目会保存。')) return;
  }
  state.session = null;
  await refreshBootstrapSilently();
  history.replaceState(null, '', '#/today');
  state.route = 'today';
  renderCurrentRoute();
}

function contextBox(label, text) {
  return `<div class="context-box"><div class="context-label">${esc(label)}</div><div class="context-text">${esc(text)}</div></div>`;
}

function questionTitleHtml(q) {
  const meta = MODE_META[q.mode] || MODE_META.cloze;
  let pos = '';
  if (q.mode === 'fill') pos = '';
  else if (q.segment_total) pos = `<span class="quiz-tag gold">第 ${q.position} / ${q.segment_total} 段</span>`;
  else if (q.prompt_total) pos = `<span class="quiz-tag gold">第 ${q.position} / ${q.prompt_total} 题</span>`;
  else if (q.note_total) pos = `<span class="quiz-tag gold">第 ${q.position} / ${q.note_total} 条</span>`;
  return `<div class="quiz-meta">
      <span class="quiz-tag ${meta.tag}">${icon(meta.icon)} ${meta.label}</span>
      ${pos}
      ${q._requeue ? '<span class="quiz-tag seal">再练一次</span>' : ''}
    </div>
    <h2 class="quiz-title">${esc(q.item_title)}</h2>
    <p class="quiz-sub">${esc(q.item_meta)}${q.is_first ? ' · 开篇' : ''}</p>`;
}

function nextBarHtml(s) {
  const last = s.index >= s.queue.length - 1;
  return `<div class="next-bar">
    <span class="next-hint">${s.reviewPending ? '正在记录…' : `按 <span class="kbd">Enter</span> ${last ? '查看本轮结果' : '进入下一题'}`}</span>
    <button type="button" class="btn btn-primary" id="btn-next">${last ? '查看结果' : '下一题'} ${icon('arrowRight')}</button>
  </div>`;
}

function checksFeedbackHtml(checks, allOk, okTitle, badTitle, extraHtml) {
  const rows = checks.map((c, i) => `<div>第 ${i + 1} 空：<b>${esc(c.answer)}</b>${!c.ok && c.value ? ` <span class="muted" style="font-size:12px">（你写的是：${esc(c.value)}）</span>` : ''}</div>`).join('');
  return `<div class="feedback-box ${allOk ? 'ok' : 'bad'}">
    <div class="feedback-title">${icon(allOk ? 'check' : 'x')} ${allOk ? okTitle : badTitle}</div>
    <div class="feedback-answer">${rows}</div>
    ${extraHtml || ''}
  </div>`;
}

function exampleBoxHtml(q) {
  if (!q.example) return '';
  return `<div class="example-box"><div class="example-en">${esc(q.example)}</div>${q.exampleZh ? `<div class="example-zh">${esc(q.exampleZh)}</div>` : ''}</div>`;
}

function revealActionHtml(s, hint = false) {
  let hintBtn = '';
  if (hint === 'meaning') {
    hintBtn = `<button type="button" class="btn btn-ghost" id="btn-hint">${s.hintShown ? '已提示句意' : '提示句意'}</button>`;
  } else if (hint) {
    hintBtn = `<button type="button" class="btn btn-ghost" id="btn-hint">${s.hintShown ? '已提示首字' : '提示首字'}</button>`;
  }
  return `<div class="action-row" style="margin-top:18px">
      <button type="button" class="btn btn-primary btn-lg" id="btn-reveal">${icon('eye')} 查看答案 <span class="kbd">空格</span></button>
      ${hintBtn}
    </div>
    <div class="action-row" style="margin-top:8px"><span class="next-hint">先在纸上写出答案，再点开核对；看完按真实感受自评。</span></div>`;
}

function gradeBarHtml(s) {
  const dis = s.reviewPending ? 'disabled' : '';
  return `<div class="grade-bar">
      <button type="button" class="grade-btn again" data-grade="0" ${dis}><span class="grade-key">1</span><b>忘了</b><small>本轮再练一次</small></button>
      <button type="button" class="grade-btn hard" data-grade="1" ${dis}><span class="grade-key">2</span><b>模糊</b><small>明天再复习</small></button>
      <button type="button" class="grade-btn good" data-grade="2" ${dis}><span class="grade-key">3</span><b>记住</b><small>按计划复习</small></button>
      <button type="button" class="grade-btn easy" data-grade="3" ${dis}><span class="grade-key">4</span><b>很熟</b><small>拉长复习间隔</small></button>
    </div>
    <div class="action-row" style="margin-top:12px"><span class="next-hint">${s.reviewPending ? '正在记录…' : '诚实自评，复习计划才准。'}</span></div>`;
}

function blankInputHtml(s, q, idx, extraClass = '') {
  const b = q.blanks[idx];
  const answered = s.phase === 'answered';
  const checks = s.feedback && s.feedback.checks;
  const stateCls = answered && checks ? (checks[idx].ok ? 'ok' : 'bad') : '';
  const val = s.inputs[idx] || '';
  const disabled = answered ? 'disabled' : '';
  if (b.length > 16) {
    return `<textarea class="blank-input ${stateCls} ${extraClass}" data-blank="${idx}" rows="${b.length > 30 ? 2 : 1}" placeholder="${idx === 0 && q.blanks.length === 1 ? '写下答案…' : '写下这一空…'}" ${disabled} spellcheck="false" autocomplete="off">${esc(val)}</textarea>`;
  }
  return `<input class="blank-input ${stateCls} ${extraClass}" data-blank="${idx}" type="text" value="${esc(val)}" placeholder="${idx === 0 && q.blanks.length === 1 ? '写下答案…' : '写下这一空…'}" ${disabled} autocomplete="off" autocapitalize="off" spellcheck="false">`;
}

function clozeBodyHtml(s, q) {
  const revealed = s.phase === 'revealed';
  let inline = '<div class="fill-inline">';
  q.parts.forEach((part) => {
    if (typeof part === 'string') {
      inline += esc(part);
    } else {
      const b = q.blanks[part];
      if (revealed) {
        inline += `<mark class="paper-answer">${esc(b.answers[0])}</mark>`;
      } else {
        const width = clamp((b.length || 4) + 2, 5, 24);
        inline += `<span class="paper-blank" style="width:${width}ch" aria-label="第 ${part + 1} 空"></span>`;
      }
    }
  });
  inline += '</div>';
  let html = q.context ? contextBox('上文', q.context) : '';
  html += inline;
  if (!revealed) {
    if (s.hintShown && q.meaning_hint) {
      html += `<div class="meaning-hint"><span class="meaning-hint-label">句意提示</span><span>${esc(q.meaning_hint)}</span></div>`;
    }
    html += revealActionHtml(s, q.meaning_hint ? 'meaning' : false);
  } else {
    html += gradeBarHtml(s);
  }
  return html;
}

function promptBodyHtml(s, q) {
  const revealed = s.phase === 'revealed';
  if (!revealed) {
    const rows = q.blanks.map((b, i) => {
      const width = clamp((b.length || 4) + 2, 6, 30);
      return `<div class="blank-row"><div class="blank-label">${q.blanks.length > 1 ? `第 ${i + 1} 空` : '答案'}</div><div class="paper-line" style="width:${width}ch"></div></div>`;
    }).join('');
    return `<div class="prompt-text">${esc(q.prompt)}</div>
      <div class="blank-list">${rows}</div>
      ${revealActionHtml(s)}`;
  }
  const answers = q.blanks.map((b, i) => `<div class="reveal-line">${q.blanks.length > 1 ? `<span class="reveal-line-label">第 ${i + 1} 空</span>` : ''}<span>${esc(b.answers[0])}</span></div>`).join('');
  return `<div class="reveal-answer">
      <span class="answer-mark"></span>
      <div class="answer-text prompt-answer-text">${answers}</div>
    </div>
    ${q.tip ? `<div class="feedback-tip" style="text-align:center">${esc(q.tip)}</div>` : ''}
    ${gradeBarHtml(s)}`;
}

function charContextHtml(context) {
  return esc(context || '').replace(/＿/g, '<mark>＿</mark>');
}

function charBodyHtml(s, q) {
  if (s.phase === 'prompt') {
    return `<div class="char-display">
        <div class="char-pinyin">${esc(q.pinyin)}</div>
        <div class="char-meaning">${esc(q.meaning)}</div>
        <div class="char-context">${charContextHtml(q.context)}</div>
      </div>
      ${revealActionHtml(s)}`;
  }
  const fullContext = (q.context || '').replace(/＿/g, q.answer);
  return `<div class="char-answer-wrap">
      <div class="char-pinyin">${esc(q.pinyin)}</div>
      <div class="char-answer-big">${esc(q.answer)}</div>
      <div class="char-meaning">${esc(q.meaning)}</div>
      <div class="char-context">${esc(fullContext)}</div>
    </div>
    <div class="handwriting-wrap">
      <div class="handwriting-head">
        <div><b>米字格描红</b><small>　跟着淡色范字写 1–2 遍，再自评</small></div>
        <div class="handwriting-tools">
          <button type="button" class="btn btn-ghost btn-sm" id="hw-clear">清空</button>
          <button type="button" class="btn btn-ghost btn-sm" id="hw-guide">隐藏范字</button>
        </div>
      </div>
      <canvas id="hw-canvas" class="handwriting-canvas" aria-label="练字画板"></canvas>
    </div>
    ${gradeBarHtml(s)}`;
}

function fillContextLinesHtml(lines, emptyLabel) {
  if (!lines || !lines.length) return `<div class="fill-context-line muted">${esc(emptyLabel)}</div>`;
  return lines.map((line) => `<div class="fill-context-line">${esc(line)}</div>`).join('');
}

function fillBodyHtml(s, q) {
  const revealed = s.phase === 'revealed';
  const beforeLines = q.before_lines || (q.before ? [q.before] : []);
  const afterLines = q.after_lines || (q.after ? [q.after] : []);
  if (!revealed) {
    const width = clamp((q.answer || '').length + 2, 6, 24);
    return `<div class="fill-board">
        <div class="fill-context-group">
          <span class="fill-neighbor-label">上句</span>
          <div class="fill-context-lines">${fillContextLinesHtml(beforeLines, '（篇首）')}</div>
        </div>
        <div class="fill-target"><span class="paper-blank fill-blank" style="width:${width}ch" aria-label="中间一句"></span></div>
        <div class="fill-context-group">
          <span class="fill-neighbor-label">下句</span>
          <div class="fill-context-lines">${fillContextLinesHtml(afterLines, '（篇末）')}</div>
        </div>
      </div>
      ${revealActionHtml(s)}`;
  }
  const revealLines = [
    ...beforeLines.map((line) => `<div class="fill-reveal-line muted">${esc(line)}</div>`),
    `<div class="fill-reveal-line target"><mark class="paper-answer">${esc(q.target)}</mark></div>`,
    ...afterLines.map((line) => `<div class="fill-reveal-line muted">${esc(line)}</div>`),
  ].join('');
  const notes = (q.hard_chars || []).map((h) => `<div class="char-chip fill-note-chip"><b>${esc(h.char)}</b><small>${esc(h.pinyin)}</small><span>${esc(h.meaning)}</span></div>`).join('');
  return `<div class="reveal-answer fill-reveal">
      <span class="answer-mark"></span>
      <div class="fill-reveal-lines">${revealLines}</div>
    </div>
    ${notes ? `<div class="fill-notes"><div class="fill-notes-title">本句生僻字 / 易错字</div><div class="chars-cloud fill-notes-cloud">${notes}</div></div>` : ''}
    ${gradeBarHtml(s)}`;
}

function wordEnBodyHtml(s, q) {
  const answered = s.phase === 'answered';
  const pending = s.reviewPending;
  const options = q.options.map((opt, i) => {
    let cls = '';
    if (answered) {
      if (opt === q.answer) cls = 'correct';
      else if (s.selectedOption === i) cls = 'wrong';
    } else if (s.selectedOption === i) {
      cls = 'selected';
    }
    return `<button type="button" class="option-btn ${cls}" data-option="${i}" ${(answered || pending) ? 'disabled' : ''}>
      <span class="opt-num">${'ABCD'[i] || i + 1}</span><span>${esc(opt)}</span>
    </button>`;
  }).join('');
  let html = `<div class="word-display">
      <div class="word-word">${esc(q.word)}</div>
      <div class="word-phon-big">${esc(q.phonetic)}${q.pos ? ' · ' + esc(q.pos) : ''}</div>
      <button type="button" class="speak-btn" data-action="speak" data-text="${esc(q.word)}">${icon('speaker')} 朗读单词</button>
    </div>
    <div class="option-grid">${options}</div>`;
  if (answered) {
    const ok = !!(s.feedback && s.feedback.correct);
    html += `<div class="feedback-box ${ok ? 'ok' : 'bad'}">
        <div class="feedback-title">${icon(ok ? 'check' : 'x')} ${ok ? '选择正确' : '选错了'}：${esc(q.word)} 意为“${esc(q.answer)}”</div>
        ${exampleBoxHtml(q)}
      </div>${nextBarHtml(s)}`;
  } else {
    html += `<div class="action-row" style="margin-top:14px"><span class="next-hint">${pending ? '正在判分…' : '点击选项，或按 <span class="kbd">1</span>–<span class="kbd">4</span> 作答'}</span></div>`;
  }
  return html;
}

function wordZhBodyHtml(s, q) {
  const answered = s.phase === 'answered';
  const checks = s.feedback && s.feedback.checks;
  const b = q.blanks[0];
  const val = s.inputs[0] || '';
  const cls = answered && checks ? (checks[0].ok ? 'ok' : 'bad') : '';
  let html = `<div class="word-display">
      <div class="word-word" style="font-family:var(--serif);font-size:clamp(28px,4vw,40px)">${esc(q.prompt)}</div>
      <div class="word-phon-big">根据词性和释义，拼写英文单词</div>
    </div>
    <div class="blank-row" style="max-width:520px;margin:0 auto">
      <div class="blank-label">拼写</div>
      <input class="blank-input ${cls}" data-blank="0" type="text" value="${esc(val)}" placeholder="Type the word…" ${answered ? 'disabled' : ''} autocomplete="off" autocapitalize="off" spellcheck="false" style="font-family:Georgia,serif;font-size:20px;text-align:center">
    </div>`;
  if (!answered) {
    html += `<div class="action-row" style="margin-top:18px">
        <button type="button" class="btn btn-primary btn-lg" id="btn-submit">提交答案 <span class="kbd">Enter</span></button>
        <button type="button" class="btn btn-ghost" id="btn-giveup">不会，看答案</button>
      </div><div class="action-row" style="margin-top:8px"><span class="next-hint">首尾空格与大小写不影响判分，英美拼写变体均接受</span></div>`;
  } else {
    const ok = !!(s.feedback && s.feedback.correct);
    html += `<div class="reveal-answer" style="text-align:center;margin-top:16px">
        <div class="word-word" style="font-size:clamp(36px,5vw,52px)">${esc(q.word)}</div>
        <div class="word-phon-big">${esc(q.phonetic)}${q.pos ? ' · ' + esc(q.pos) : ''}</div>
        <button type="button" class="speak-btn" data-action="speak" data-text="${esc(q.word)}">${icon('speaker')} 朗读单词</button>
      </div>
      <div class="feedback-box ${ok ? 'ok' : 'bad'}">
        <div class="feedback-title">${icon(ok ? 'check' : 'x')} ${ok ? '拼写正确' : '拼写有误'}</div>
        <div class="feedback-answer">正确拼写：<b>${esc(q.word)}</b>${!ok && String(val).trim() ? ` <span class="muted" style="font-size:12px">你写的是：${esc(val)}</span>` : ''}</div>
        ${exampleBoxHtml(q)}
      </div>
      ${nextBarHtml(s)}`;
  }
  return html;
}

function noteSentenceHtml(q, revealed) {
  const term = `<mark class="note-term${revealed ? ' revealed' : ''}">${esc(q.term)}</mark>`;
  return `<div class="note-sentence">${esc(q.before)}${term}${esc(q.after)}</div>`;
}

function noteBodyHtml(s, q) {
  const revealed = s.phase === 'revealed';
  if (!revealed) {
    let html = `<div class="note-prompt">
        <div class="note-kicker">说出加点词句在文中的意思（课下注释）</div>
        ${noteSentenceHtml(q, false)}
      </div>`;
    if (s.hintShown && q.hint) {
      html += `<div class="meaning-hint"><span class="meaning-hint-label">提示</span><span>${esc(q.hint)}</span></div>`;
    }
    html += `<div class="action-row" style="margin-top:18px">
        <button type="button" class="btn btn-primary btn-lg" id="btn-reveal">${icon('eye')} 查看答案 <span class="kbd">空格</span></button>
        <button type="button" class="btn btn-ghost" id="btn-hint">${s.hintShown ? '已显示提示' : '提示'}</button>
      </div>
      <div class="action-row" style="margin-top:8px"><span class="next-hint">先在纸上说出注释，再点开核对；看完按真实感受自评。</span></div>`;
    return html;
  }
  return `<div class="note-reveal-sentence">${noteSentenceHtml(q, true)}</div>
    <div class="reveal-answer note-reveal">
      <span class="answer-mark"></span>
      <div class="note-answer-card">
        <div class="note-answer-term">${esc(q.term)}${q.pinyin ? `<small>（${esc(q.pinyin)}）</small>` : ''}</div>
        <div class="note-answer-text">${esc(q.answer)}</div>
      </div>
    </div>
    ${gradeBarHtml(s)}`;
}

function sessionQuestionHtml(s, q) {
  let body = '';
  if (q.mode === 'cloze') body = clozeBodyHtml(s, q);
  else if (q.mode === 'note') body = noteBodyHtml(s, q);
  else if (q.mode === 'fill') body = fillBodyHtml(s, q);
  else if (q.mode === 'prompt') body = promptBodyHtml(s, q);
  else if (q.mode === 'char') body = charBodyHtml(s, q);
  else if (q.mode === 'word_en') body = wordEnBodyHtml(s, q);
  else if (q.mode === 'word_zh') body = wordZhBodyHtml(s, q);
  return body;
}

function renderSession(token) {
  const main = document.getElementById('main');
  const s = state.session;
  if (!s) {
    main.innerHTML = `<div class="page">${emptyStateHtml('练', '当前没有进行中的练习', '选择一项任务，开始今天的一轮练习。', '<button type="button" class="btn btn-primary" data-action="go" data-href="#/today">回到今日</button>')}</div>`;
    return;
  }
  if (s.finished) {
    renderSessionSummary(s);
    return;
  }
  const q = s.current;
  const total = s.queue.length;
  const pct = total ? Math.round((s.index / total) * 100) : 0;
  const meta = MODE_META[q.mode] || MODE_META.cloze;
  main.innerHTML = `<div class="session-page">
    <div class="session-top">
      <button type="button" class="btn btn-ghost btn-sm session-exit" id="session-exit">${icon('arrowLeft')} 结束练习</button>
      <div class="session-progress-wrap">
        <div class="session-progress-text"><span>${esc(meta.label)} · ${esc(s.deck.name)}</span><span><b>第 ${s.index + 1} / ${total} 题</b></span></div>
        <div class="session-progress"><div class="bar"><span style="width:${pct}%"></span></div></div>
      </div>
    </div>
    <div class="card quiz-card">
      ${questionTitleHtml(q)}
      <div class="quiz-body">${sessionQuestionHtml(s, q)}</div>
    </div>
  </div>`;
  bindSessionEvents(s, q);
}

function autosize(el) {
  if (!el || el.tagName !== 'TEXTAREA') return;
  el.style.height = 'auto';
  el.style.height = Math.min(200, Math.max(46, el.scrollHeight)) + 'px';
}

function bindSessionEvents(s, q) {
  const exitBtn = document.getElementById('session-exit');
  if (exitBtn) exitBtn.onclick = exitSession;

  const reveal = document.getElementById('btn-reveal');
  if (reveal) reveal.onclick = revealAnswer;
  const hint = document.getElementById('btn-hint');
  if (hint) hint.onclick = () => { s.hintShown = true; renderSession(++state.renderToken); };
  document.querySelectorAll('[data-grade]').forEach((btn) => {
    btn.onclick = () => gradeRevealed(Number(btn.dataset.grade));
  });

  document.querySelectorAll('[data-blank]').forEach((el) => {
    const idx = Number(el.dataset.blank);
    el.addEventListener('input', () => {
      s.inputs[idx] = el.value;
      if (el.tagName === 'TEXTAREA') autosize(el);
    });
    el.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.isComposing) {
        if (el.tagName === 'TEXTAREA' && !(e.ctrlKey || e.metaKey)) return;
        e.preventDefault();
        submitTextAnswer();
      }
    });
  });
  document.querySelectorAll('textarea[data-blank]').forEach(autosize);

  if (s.phase === 'input' && q.mode !== 'word_en') {
    const first = document.querySelector('[data-blank]');
    if (first) {
      setTimeout(() => {
        if (state.session !== s || s.phase !== 'input') return;
        try {
          first.focus();
          if (first.tagName === 'INPUT') first.setSelectionRange(first.value.length, first.value.length);
        } catch (err) { /* ignore */ }
      }, 40);
    }
  }

  const submit = document.getElementById('btn-submit');
  if (submit) submit.onclick = submitTextAnswer;
  const giveup = document.getElementById('btn-giveup');
  if (giveup) giveup.onclick = giveUpAnswer;
  const next = document.getElementById('btn-next');
  if (next) next.onclick = nextQuestion;

  document.querySelectorAll('[data-option]').forEach((btn) => {
    btn.onclick = () => chooseWordOption(Number(btn.dataset.option));
  });

  if (q.mode === 'char' && s.phase === 'revealed') {
    setupHandwriting(q.answer);
  }
}

async function sendReview(s, q, grade, correct, response) {
  try {
    const res = await api('/api/review', {
      method: 'POST',
      body: {
        item_id: q.item_id,
        card_type: q.card_type,
        card_key: q.card_key,
        mode: q.mode,
        grade,
        correct: !!correct,
        response: typeof response === 'string' ? response.slice(0, 400) : '',
        duration_ms: Date.now() - s.questionStartedAt,
      },
    });
    if (state.bootstrap && res.today) state.bootstrap.today = res.today;
    return res;
  } catch (err) {
    toast(err.message, 'err');
    return null;
  }
}

function recordResult(s, q, grade, correct, response, shouldRequeue) {
  const isRequeue = !!q._requeue;
  const requeued = !!shouldRequeue && !isRequeue && !s.requeuedIds.has(q.id);
  if (requeued) {
    s.requeuedIds.add(q.id);
    s.queue.push({ ...q, _requeue: true });
  }
  s.results.push({ id: q.id, q, grade, correct, response, isRequeue });
}

function revealAnswer() {
  const s = state.session;
  if (!s || s.finished || s.phase !== 'prompt' || !PAPER_MODES.has(s.current.mode)) return;
  s.phase = 'revealed';
  renderSession(++state.renderToken);
}

async function gradeRevealed(grade) {
  const s = state.session;
  if (!s || s.finished || s.phase !== 'revealed' || s.reviewPending) return;
  const q = s.current;
  if (!PAPER_MODES.has(q.mode)) return;
  if (grade < 0 || grade > 3) return;
  s.reviewPending = true;
  renderSession(++state.renderToken);
  const correct = grade >= 2;
  const res = await sendReview(s, q, grade, correct, '');
  if (state.session !== s) return;
  s.reviewPending = false;
  if (!res) { renderSession(++state.renderToken); return; }
  recordResult(s, q, grade, correct, '', grade === 0);
  s.index++;
  if (s.index >= s.queue.length) finishSession();
  else { setupSessionQuestion(s); renderSession(++state.renderToken); }
}

function readInputsFromDom(s) {
  document.querySelectorAll('[data-blank]').forEach((el) => {
    s.inputs[Number(el.dataset.blank)] = el.value;
  });
}

async function finalizeObjective(s, q, correct, response, checks) {
  if (s.reviewPending) return;
  s.reviewPending = true;
  const grade = correct ? 2 : 0;
  const res = await sendReview(s, q, grade, correct, typeof response === 'string' ? response : '');
  if (state.session !== s) return;
  s.reviewPending = false;
  if (!res) { renderSession(++state.renderToken); return; }
  s.phase = 'answered';
  s.feedback = { correct, checks: checks || null };
  recordResult(s, q, grade, correct, response, !correct);
  renderSession(++state.renderToken);
}

function submitTextAnswer() {
  const s = state.session;
  if (!s || s.finished || s.phase !== 'input' || s.reviewPending) return;
  const q = s.current;
  if (q.mode === 'word_en') return;
  readInputsFromDom(s);
  if (q.mode === 'char') {
    const val = String(s.inputs[0] || '').trim();
    if (!val) { toast('先写出这个字，或点「不会，看答案」'); return; }
    const ok = norm(val) === norm(q.answer);
    finalizeObjective(s, q, ok, val, null);
    return;
  }
  if (!s.inputs.some((v) => String(v || '').trim())) {
    toast('先写下答案，或点「不会，看答案」');
    return;
  }
  const checks = q.blanks.map((b, i) => {
    const value = String(s.inputs[i] || '');
    const ok = norm(value) !== '' && b.answers.some((alt) => norm(alt) === norm(value));
    return { ok, value, answer: b.answers[0] };
  });
  const allOk = checks.every((c) => c.ok);
  finalizeObjective(s, q, allOk, s.inputs.join(' | '), checks);
}

function giveUpAnswer() {
  const s = state.session;
  if (!s || s.finished || s.phase !== 'input' || s.reviewPending) return;
  const q = s.current;
  if (q.mode === 'word_en') return;
  let checks = null;
  if (q.mode === 'char') {
    s.inputs = [''];
  } else {
    s.inputs = new Array(q.blanks.length).fill('');
    checks = q.blanks.map((b) => ({ ok: false, value: '', answer: b.answers[0] }));
  }
  finalizeObjective(s, q, false, '', checks);
}

async function chooseWordOption(index) {
  const s = state.session;
  if (!s || s.finished || s.phase !== 'input' || s.reviewPending) return;
  const q = s.current;
  if (q.mode !== 'word_en' || index < 0 || index >= q.options.length) return;
  s.reviewPending = true;
  s.selectedOption = index;
  renderSession(++state.renderToken);
  const chosen = q.options[index];
  const correct = norm(chosen) === norm(q.answer);
  const res = await sendReview(s, q, correct ? 2 : 0, correct, chosen);
  if (state.session !== s) return;
  s.reviewPending = false;
  if (!res) { renderSession(++state.renderToken); return; }
  s.phase = 'answered';
  s.feedback = { correct };
  recordResult(s, q, correct ? 2 : 0, correct, chosen, !correct);
  renderSession(++state.renderToken);
}

function nextQuestion() {
  const s = state.session;
  if (!s || s.finished) return;
  if (s.phase !== 'answered') return;
  s.index++;
  if (s.index >= s.queue.length) { finishSession(); return; }
  setupSessionQuestion(s);
  renderSession(++state.renderToken);
}

function finishSession() {
  const s = state.session;
  if (!s) return;
  s.finished = true;
  s.finishedAt = Date.now();
  s.reviewPending = false;
  const initial = s.results.filter((r) => !r.isRequeue);
  const firstCorrect = initial.filter((r) => r.correct).length;
  const retried = s.results.filter((r) => r.isRequeue);
  s.summary = {
    initialCount: initial.length,
    firstCorrect,
    needReview: initial.length - firstCorrect,
    retryCount: retried.length,
    retryCorrect: retried.filter((r) => r.correct).length,
    seconds: (s.finishedAt - s.startedAt) / 1000,
    wrong: initial.filter((r) => !r.correct),
  };
  renderSession(++state.renderToken);
  refreshBootstrapSilently().then(() => {
    if (state.session === s && s.finished && state.route === 'session') renderSession(++state.renderToken);
  });
}

function answerSummary(q) {
  switch (q.mode) {
    case 'cloze': return q.full || (q.blanks || []).map((b) => b.answers[0]).join('；');
    case 'note': return `${q.term}：${q.answer}`;
    case 'fill': return q.target || q.answer;
    case 'prompt': return (q.blanks || []).map((b, i) => `${q.blanks.length > 1 ? `第 ${i + 1} 空：` : ''}${b.answers[0]}`).join('；');
    case 'char': return `${q.char}（${q.pinyin}）`;
    case 'word_en': return q.answer;
    case 'word_zh': return q.word;
    default: return '';
  }
}

function questionSummary(q) {
  switch (q.mode) {
    case 'cloze': return truncate(q.context || q.full || '', 44);
    case 'note': return truncate(q.sentence || q.term || '', 58);
    case 'fill': return truncate(`${(q.before_lines || []).join('') || '（篇首）'} ＿＿＿＿ ${(q.after_lines || []).join('') || '（篇末）'}`, 58);
    case 'prompt': return truncate(q.prompt, 58);
    case 'char': return `${q.pinyin} · ${q.meaning} · ${(q.context || '').replace(/＿/g, '（　）')}`;
    case 'word_en': return `${q.word} ${q.phonetic || ''}`;
    case 'word_zh': return q.prompt;
    default: return '';
  }
}

function renderSessionSummary(s) {
  const main = document.getElementById('main');
  const sm = s.summary || { initialCount: 0, firstCorrect: 0, needReview: 0, retryCount: 0, retryCorrect: 0, seconds: 0, wrong: [] };
  const today = state.bootstrap ? state.bootstrap.today : null;
  const meta = MODE_META[s.mode] || MODE_META.cloze;
  const rate = sm.initialCount ? Math.round((100 * sm.firstCorrect) / sm.initialCount) : 0;
  const goal = today ? today.goal : 20;
  const reviews = today ? today.reviews : sm.initialCount;
  const goalPct = today ? today.goal_percent : 0;
  const wrongHtml = sm.wrong.length
    ? `<div class="summary-wrong"><h3>本轮需要再巩固（${sm.wrong.length}）</h3><div class="summary-wrong-list">${sm.wrong.map((r) => `<div class="summary-wrong-item"><b>${esc(r.q.item_title)}</b> · ${esc(questionSummary(r.q))}<div class="wa">答案：${esc(answerSummary(r.q))}</div></div>`).join('')}</div></div>`
    : `<div class="summary-wrong"><h3>本轮没有需要重练的题目</h3><p class="muted" style="margin:0;font-size:13px">答得稳。可以趁热再来一轮，或明天按计划复习。</p></div>`;
  const retryLine = sm.retryCount
    ? `<p class="summary-sub" style="margin-bottom:10px">其中 ${sm.retryCount} 题在轮末重练，答对 ${sm.retryCorrect} 题。</p>`
    : '';
  const againLabel = s.scope === 'all' ? '再来一轮' : '继续下一轮';
  main.innerHTML = `<div class="session-page"><div class="card session-summary">
    <div class="summary-seal">
      <span>${today && today.checked_in ? '今日' : '本轮'}</span>
      <b>${today && today.checked_in ? '已打卡' : '完成'}</b>
      <small>${today && today.streak ? `连续 ${today.streak} 天` : '继续保持'}</small>
    </div>
    <h2 class="summary-title">${sm.needReview === 0 ? '这一轮，全部拿下。' : '这一轮，扎实走过。'}</h2>
    <p class="summary-sub">${esc(meta.label)} · 一次答对 / 记住 <b>${sm.firstCorrect}</b> / ${sm.initialCount} 题（${rate}%）${sm.needReview ? `，${sm.needReview} 题已加入下一轮重点复习。` : '。'}</p>
    <div class="summary-stats">
      <div class="summary-stat"><b>${sm.initialCount}</b><span>完成题数</span></div>
      <div class="summary-stat"><b>${sm.firstCorrect}</b><span>一次答对 / 记住</span></div>
      <div class="summary-stat"><b>${sm.needReview}</b><span>需要再巩固</span></div>
      <div class="summary-stat"><b>${fmtDuration(sm.seconds)}</b><span>本轮用时</span></div>
    </div>
    <div class="summary-goal">
      <div class="summary-goal-text"><span>今日日课 ${reviews} / ${goal} 题${today && today.goal_met ? ' · 已达标' : ''}</span><b>${goalPct}%</b></div>
      <div class="bar ${today && today.goal_met ? '' : 'gold'}"><span style="width:${goalPct}%"></span></div>
    </div>
    ${retryLine}
    ${wrongHtml}
    <div class="summary-actions">
      <button type="button" class="btn btn-primary btn-lg" id="btn-again">${icon('refresh')} ${againLabel}</button>
      <button type="button" class="btn btn-soft btn-lg" data-action="go" data-href="#/today">回到今日</button>
      <button type="button" class="btn btn-ghost btn-lg" data-action="go" data-href="#/stats">查看统计</button>
    </div>
  </div></div>`;
  const again = document.getElementById('btn-again');
  if (again) again.onclick = () => startSession(s.sameOpts);
}

function setupHandwriting(ch) {
  const canvas = document.getElementById('hw-canvas');
  if (!canvas) return;
  const size = 340;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = size * dpr;
  canvas.height = size * dpr;
  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);
  let showGuide = true;
  let drawing = false;
  const strokes = [];
  const redraw = () => {
    ctx.clearRect(0, 0, size, size);
    ctx.fillStyle = '#fdfaf3';
    ctx.fillRect(0, 0, size, size);
    ctx.strokeStyle = 'rgba(178, 58, 43, 0.24)';
    ctx.lineWidth = 1.2;
    ctx.strokeRect(1, 1, size - 2, size - 2);
    ctx.setLineDash([6, 6]);
    ctx.beginPath();
    ctx.moveTo(size / 2, 0); ctx.lineTo(size / 2, size);
    ctx.moveTo(0, size / 2); ctx.lineTo(size, size / 2);
    ctx.moveTo(0, 0); ctx.lineTo(size, size);
    ctx.moveTo(size, 0); ctx.lineTo(0, size);
    ctx.stroke();
    ctx.setLineDash([]);
    if (showGuide) {
      ctx.fillStyle = 'rgba(30, 42, 40, 0.12)';
      ctx.font = `${Math.round(size * 0.68)}px "KaiTi", "STKaiti", "Kaiti SC", "FangSong", serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(ch, size / 2, size / 2 + size * 0.025);
    }
    ctx.strokeStyle = '#1e2a28';
    ctx.lineWidth = 8;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    strokes.forEach((stroke) => {
      if (!stroke.length) return;
      ctx.beginPath();
      stroke.forEach((pt, i) => { if (i === 0) ctx.moveTo(pt.x, pt.y); else ctx.lineTo(pt.x, pt.y); });
      if (stroke.length === 1) ctx.lineTo(stroke[0].x + 0.1, stroke[0].y + 0.1);
      ctx.stroke();
    });
  };
  const toCanvas = (e) => {
    const rect = canvas.getBoundingClientRect();
    return { x: ((e.clientX - rect.left) * size) / rect.width, y: ((e.clientY - rect.top) * size) / rect.height };
  };
  canvas.addEventListener('pointerdown', (e) => {
    drawing = true;
    try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    strokes.push([toCanvas(e)]);
    redraw();
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!drawing) return;
    const stroke = strokes[strokes.length - 1];
    if (stroke) stroke.push(toCanvas(e));
    redraw();
  });
  const stop = () => { drawing = false; };
  canvas.addEventListener('pointerup', stop);
  canvas.addEventListener('pointercancel', stop);
  canvas.addEventListener('pointerleave', () => { drawing = false; });
  const clearBtn = document.getElementById('hw-clear');
  if (clearBtn) clearBtn.onclick = () => { strokes.length = 0; redraw(); };
  const guideBtn = document.getElementById('hw-guide');
  if (guideBtn) guideBtn.onclick = () => { showGuide = !showGuide; guideBtn.textContent = showGuide ? '隐藏范字' : '显示范字'; redraw(); };
  redraw();
}

function speak(text) {
  const value = String(text || '').trim();
  if (!value) return;
  if (!('speechSynthesis' in window)) { toast('当前浏览器不支持语音朗读'); return; }
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(value);
    utter.lang = 'en-US';
    utter.rate = 0.9;
    window.speechSynthesis.speak(utter);
  } catch (err) {
    toast('朗读失败，请检查系统语音设置');
  }
}

/* -------------------------------------------------------------------------
 * Global actions & keyboard
 * ------------------------------------------------------------------------- */

async function switchDeck(id) {
  if (!id || id === state.deckId) { updateShell(); return; }
  closeModal(true);
  closeSidebar();
  state.deckId = id;
  localStorage.setItem('recitilo.deck', state.deckId);
  state.library = { filters: { q: '', category: '', status: 'all' }, data: null };
  state.session = null;
  try {
    await loadBootstrap();
  } catch (err) {
    toast(err.message, 'err');
    return;
  }
  let route = state.route;
  if (route === 'session') route = 'today';
  if (state.bootstrap.deck.kind === 'word' && !['today', 'word_en', 'cloze', 'library', 'stats', 'manage'].includes(route)) route = 'word_en';
  if (state.bootstrap.deck.kind !== 'word' && route === 'word_en') route = 'cloze';
  state.route = route;
  history.replaceState(null, '', `#/${route}`);
  renderCurrentRoute();
}

async function deleteCurrentDeck(id) {
  const deck = state.bootstrap.decks.find((d) => d.id === id);
  if (!deck) return;
  if (!confirm(`确定删除自定义词库「${deck.name}」吗？其中的全部内容和学习记录都会删除，且不可恢复。`)) return;
  try {
    await api(`/api/decks/${encodeURIComponent(id)}/delete`, { method: 'POST', body: {} });
    closeModal(true);
    state.library = { filters: { q: '', category: '', status: 'all' }, data: null };
    state.session = null;
    const next = state.bootstrap.decks.find((d) => d.id !== id);
    state.deckId = next ? next.id : 'poems';
    localStorage.setItem('recitilo.deck', state.deckId);
    await loadBootstrap();
    toast('词库已删除', 'ok');
    history.replaceState(null, '', '#/today');
    state.route = 'today';
    renderCurrentRoute();
  } catch (err) {
    toast(err.message, 'err');
  }
}

async function deleteItem(id) {
  const modalItem = state.modal && state.modal.data && state.modal.data.item && state.modal.data.item.id === id
    ? state.modal.data.item : null;
  const name = modalItem ? `《${modalItem.title}》` : '这项内容';
  if (!confirm(`确定删除${name}吗？它相关的背诵、默写记录也会一并删除，且不可恢复。`)) return;
  try {
    await api(`/api/items/${encodeURIComponent(id)}/delete`, { method: 'POST', body: {} });
    closeModal(true);
    state.library.data = null;
    await refreshBootstrapSilently();
    toast('内容已删除', 'ok');
    renderCurrentRoute();
  } catch (err) {
    toast(err.message, 'err');
  }
}

async function resetLearningRecords() {
  if (!confirm('确定清空全部学习记录吗？所有词库的复习进度、打卡和统计都会删除，但自定义内容与设置会保留。此操作不可撤销。')) return;
  try {
    await api('/api/reset', { method: 'POST', body: { scope: 'all' } });
    await loadBootstrap();
    toast('学习记录已清空', 'ok');
    renderCurrentRoute();
  } catch (err) {
    toast(err.message, 'err');
  }
}

function bindGlobalEvents() {
  document.getElementById('deck-select').addEventListener('change', (e) => switchDeck(e.target.value));
  document.getElementById('mobile-deck-select').addEventListener('change', (e) => switchDeck(e.target.value));
  document.getElementById('mobile-menu-btn').addEventListener('click', () => {
    const sidebar = document.getElementById('sidebar');
    if (sidebar.classList.contains('open')) closeSidebar(); else openSidebar();
  });
  document.getElementById('sidebar-backdrop').addEventListener('click', closeSidebar);

  document.addEventListener('click', async (e) => {
    const el = e.target.closest('[data-action]');
    if (!el) return;
    const action = el.dataset.action;
    if (action === 'open-item') {
      e.preventDefault();
      openItemDetail(el.dataset.id);
    } else if (action === 'new-item') {
      e.preventDefault();
      openNewItemModal();
    } else if (action === 'edit-item') {
      e.preventDefault();
      openEditItemModal(el.dataset.id);
    } else if (action === 'start') {
      e.preventDefault();
      startSession({
        mode: el.dataset.mode,
        scope: el.dataset.scope || 'smart',
        item: el.dataset.item || null,
        count: Number(el.dataset.count ?? 10),
        shuffle: el.dataset.shuffle === '1',
      });
    } else if (action === 'go') {
      e.preventDefault();
      closeSidebar();
      const href = el.dataset.href || '#/today';
      if (state.route === 'session' && state.session && !state.session.finished) state.session = null;
      if (location.hash === href) handleRouteChange(); else location.hash = href;
    } else if (action === 'close-modal') {
      closeModal();
    } else if (action === 'modal-tab') {
      if (state.modal) { state.modal.tab = el.dataset.tab; renderModal(); }
    } else if (action === 'speak') {
      e.preventDefault();
      speak(el.dataset.text || '');
    } else if (action === 'library-clear') {
      state.library.filters = { q: '', category: '', status: 'all' };
      const search = document.getElementById('lib-search');
      const status = document.getElementById('lib-status');
      if (search) search.value = '';
      if (status) status.value = 'all';
      fetchLibraryAndRender(state.renderToken);
    } else if (action === 'delete-item') {
      deleteItem(el.dataset.id);
    } else if (action === 'delete-deck') {
      deleteCurrentDeck(el.dataset.id);
    } else if (action === 'export') {
      exportBackup();
    } else if (action === 'import-trigger') {
      const file = document.getElementById('import-file');
      if (file) file.click();
    } else if (action === 'reset') {
      resetLearningRecords();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (state.modal) { closeModal(); e.preventDefault(); return; }
      if (document.getElementById('sidebar').classList.contains('open')) { closeSidebar(); return; }
      if (state.route === 'session' && state.session) { e.preventDefault(); exitSession(); }
      return;
    }
    if (state.route !== 'session' || !state.session) return;
    const s = state.session;
    if (s.finished) return;
    const q = s.current;
    if (!q) return;
    const target = e.target || {};
    const tag = (target.tagName || '').toLowerCase();
    if (['input', 'textarea', 'select'].includes(tag)) return;
    if (['button', 'a'].includes(tag) && (e.key === 'Enter' || e.key === ' ')) return;
    if (PAPER_MODES.has(q.mode)) {
      if (s.phase === 'prompt' && (e.key === ' ' || e.key === 'Enter')) {
        e.preventDefault();
        revealAnswer();
      } else if (s.phase === 'revealed' && ['1', '2', '3', '4'].includes(e.key)) {
        e.preventDefault();
        gradeRevealed(Number(e.key) - 1);
      }
      return;
    }
    if (s.phase === 'input') {
      if (q.mode === 'word_en') {
        if (['1', '2', '3', '4'].includes(e.key)) {
          const idx = Number(e.key) - 1;
          if (idx < q.options.length) { e.preventDefault(); chooseWordOption(idx); }
        }
      } else if (e.key === 'Enter') {
        e.preventDefault();
        submitTextAnswer();
      }
    } else if (s.phase === 'answered' && e.key === 'Enter') {
      e.preventDefault();
      nextQuestion();
    }
  });
}

async function init() {
  bindGlobalEvents();
  try {
    await loadBootstrap();
  } catch (err) {
    document.getElementById('main').innerHTML = `<div class="page">${emptyStateHtml('!', '连接本地服务失败', err.message + ' 请关闭窗口后重新运行 start.bat。')}</div>`;
    return;
  }
  window.addEventListener('hashchange', handleRouteChange);
  await handleRouteChange();
}

document.addEventListener('DOMContentLoaded', init);
