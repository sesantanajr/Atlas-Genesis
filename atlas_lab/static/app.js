// Atlas Lab - application shell: navigation, worker status, theme, language.
import { get, post, runJob } from './api.js';
import { t, lang, setLang } from './i18n.js';
import { h, icon, mount, clear, emptyState, toast, errorText } from './ui.js';
import * as chat from './pages/chat.js';
import * as library from './pages/library.js';
import * as knowledge from './pages/knowledge.js';
import * as lab from './pages/lab.js';
import * as evolution from './pages/evolution.js';
import * as training from './pages/training.js';
import * as memory from './pages/memory.js';
import * as safety from './pages/safety.js';

const PAGES = { chat, library, knowledge, lab, evolution, training, memory, safety };
const THEME_KEY = 'atlas-lab-theme';

const state = {
  status: null, connected: true, failures: 0, listeners: new Set(),
  page: null, cleanup: null, timer: null,
};

const ctx = {
  get status() { return state.status; },
  onStatus(fn) { state.listeners.add(fn); return () => state.listeners.delete(fn); },
  get thread() { return location.hash.match(/^#\/chat\/([0-9a-f]{16})$/)?.[1] || 'main'; },
  refreshChats,
  go(page) { location.hash = `#/${page}`; },
  poll: () => poll(),
};

// ------------------------------------------------------------------ theme
function storedTheme() {
  try { return localStorage.getItem(THEME_KEY) || 'auto'; } catch (_) { return 'auto'; }
}
function setTheme(mode) {
  document.documentElement.dataset.theme = mode;
  try { localStorage.setItem(THEME_KEY, mode); } catch (_) { /* private mode */ }
}

// ------------------------------------------------------------------ chrome
let navVersion = 0;
const pt = () => lang() === 'pt-BR';
const drawer = document.getElementById('drawer');
const backdrop = document.getElementById('backdrop');
function toggleDrawer(open) {
  document.body.classList.toggle('open-nav', open);
  drawer.setAttribute('aria-expanded', String(open));
  backdrop.hidden = !open;
}
drawer.addEventListener('click', () => toggleDrawer(!document.body.classList.contains('open-nav')));
backdrop.addEventListener('click', () => toggleDrawer(false));
document.getElementById('side').addEventListener('click', (e) => {
  if (e.target.closest('a')) toggleDrawer(false);
});
window.addEventListener('keydown', (e) => { if (e.key === 'Escape') toggleDrawer(false); });
window.addEventListener('keydown', e => {
  if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== 'k' || document.querySelector('dialog[open]')) return;
  const input = document.querySelector('.find-chat input');
  if (!input) return;
  e.preventDefault();
  if (drawer.getClientRects().length) toggleDrawer(true);
  input.focus();
  input.select();
});

ctx.reveal = () => {
  if (!ctx.match || ctx.match.thread !== ctx.thread) return;
  const el = document.querySelectorAll('.chat-log > .msg:not(.thinking):not(.research-progress)')[ctx.match.index];
  ctx.match = null;
  if (!el) return;
  el.scrollIntoView({ block: 'center' });
  el.classList.add('found-message');
  setTimeout(() => el.classList.remove('found-message'), 3500);
};

let activeHistory;
async function refreshChats(resetSearch = false) {
  const version = ++navVersion;
  const wrap = document.getElementById('recent');
  const label = pt() ? 'Conversas recentes' : 'Recent chats';
  try {
    let { chats } = await get('/api/chats');
    if (version !== navVersion) return;
    // A background refresh after sending must not replace a focused search
    // field or invalidate an in-flight Enter/click.
    if (activeHistory?.filter.isConnected && activeHistory.lang === lang()) {
      activeHistory.update(chats, resetSearch);
      return;
    }
    const filter = h('input', { type: 'search', placeholder: pt() ? 'Buscar mensagens' : 'Search messages',
      'aria-label': pt() ? 'Buscar conversas' : 'Search chats', maxlength: 100, autocomplete: 'off' });
    const links = h('div', { class: 'thread-links' });
    let lookup = 0, timer = null;
    async function draw(openFirst = false) {
      const q = filter.value.trim().toLocaleLowerCase(), seq = ++lookup;
      let rows = chats.filter(c => c.title && c.title.toLocaleLowerCase().includes(q));
      if (q.length > 1) {
        try {
          rows = (await post('/api/chats/search', { query: q })).chats;
        } catch (_) { /* title search still works with an older local server */ }
        if (seq !== lookup || !filter.isConnected || filter.value.trim().toLocaleLowerCase() !== q) return;
      }
      mount(links, rows.map(c =>
        h('a', { href: c.id === 'main' ? '#/chat' : '#/chat/' + c.id, title: c.title,
          'aria-current': state.page === 'chat' && c.id === ctx.thread ? 'page' : null },
        icon('chat'), h('span', { class: 'truncate' }, c.title,
          c.snippet && h('small', { class: 'history-hit', text: c.snippet })))
      ));
      Array.from(links.children).forEach((link, i) => link.addEventListener('click', e => {
        if (e.ctrlKey || e.metaKey || e.shiftKey) return;
        const c = rows[i];
        ctx.match = c.index === undefined ? null : { thread: c.id, index: c.index };
        if (state.page === 'chat' && c.id === ctx.thread) {
          e.preventDefault();
          toggleDrawer(false);
          ctx.reveal();
        }
      }));
      if (openFirst) links.querySelector('a')?.click();
      if (!links.childElementCount) links.append(h('small', { text: q ? (pt() ? 'Nenhum resultado' : 'No matches')
        : (pt() ? 'Suas conversas aparecerão aqui.' : 'Your chats will appear here.') }));
    }
    filter.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(draw, 160); });
    filter.addEventListener('keydown', e => {
      if (e.key === 'Enter') { clearTimeout(timer); draw(true); }
      if (e.key === 'Escape') { filter.value = ''; draw(); toggleDrawer(false); document.getElementById('chat-input')?.focus(); }
    });
    mount(wrap, h('div', { class: 'side-label', text: label }), h('label', { class: 'find-chat' },
      icon('search'), filter, h('kbd', { text: 'Ctrl K' })), links);
    activeHistory = { filter, lang: lang(), update(rows, reset) {
      chats = rows;
      if (reset) { clearTimeout(timer); filter.value = ''; }
      if (!filter.value) draw();
    } };
    draw();
  } catch (e) { toast(errorText(e), 'warning'); }
}

function renderNav() {
  drawer.setAttribute('aria-label', 'Menu');
  const create = h('button', { class: 'create-chat', type: 'button', onclick: async () => {
    create.disabled = true;
    try {
      const data = await runJob('/api/chats', {});
      toggleDrawer(false);
      ctx.go('chat/' + data.thread);
    } catch (e) { toast(errorText(e), 'warning'); }
    finally { create.disabled = false; }
  } }, icon('edit'), pt() ? 'Nova conversa' : 'New chat');
  mount(document.getElementById('new-chat'), create);
  const link = p => h('a', {
    href: '#/' + p, 'aria-current': state.page === p ? 'page' : null,
  }, icon(p), h('span', { text: t(p + '.title') }));
  mount(document.getElementById('nav'), link('library'), link('knowledge'), link('memory'),
    h('details', { open: ['lab','evolution','training','safety'].includes(state.page) },
      h('summary', null, icon('layers'), pt() ? 'Laboratório' : 'Lab', h('span', { text: '⌄' })),
      ['lab','evolution','training','safety'].map(link)));
  refreshChats();
}

function renderPrefs() {
  const theme = document.documentElement.dataset.theme || 'auto';
  const themes = [['auto', 'auto'], ['light', 'sun'], ['dark', 'moon']];
  mount(document.getElementById('prefs'),
    h('div', { class: 'seg', role: 'group', 'aria-label': t('prefs.theme') }, themes.map(([mode, ic]) => h('button', {
      type: 'button', 'aria-pressed': String(theme === mode), title: t(`prefs.${mode}`), 'aria-label': t(`prefs.${mode}`),
      onclick: () => { setTheme(mode); renderPrefs(); },
    }, icon(ic)))),
    h('div', { class: 'seg', role: 'group', 'aria-label': t('prefs.language') }, [['pt-BR', 'PT'], ['en', 'EN']].map(([code, label]) => h('button', {
      type: 'button', lang: code, 'aria-pressed': String(lang() === code),
      onclick: () => { if (lang() !== code) { setLang(code); renderAll(); } },
    }, label))));
}

function workerLabel(job) {
  const base = t(`worker.kind.${job.kind}`);
  const p = job.progress || {};
  return p.total ? `${base} · ${p.done}/${p.total}` : base;
}

// Update operations never originate from chat or research. Explicit clicks only.
let updateState = {state: 'idle'};
let updateBusy = false;
async function updateAction(path, body = {}) {
  if (updateBusy) return;
  updateBusy = true;
  try {
    updateState = await post(path, body);
    while (['checking', 'downloading'].includes(updateState.state)) {
      renderUpdater();
      await new Promise(resolve => setTimeout(resolve, 800));
      updateState = await get('/api/update');
    }
  } catch (e) {
    toast(errorText(e), 'warning');
  } finally {
    updateBusy = false;
    renderUpdater();
  }
}
function renderUpdater() {
  const panel = document.getElementById('updater');
  if (!state.status?.updater) { panel.hidden = true; return; }
  panel.hidden = false;
  const L = (a, b) => pt() ? a : b;
  const u = updateState;
  let label = L('Verificar atualização', 'Check for updates');
  let message = '';
  let action = () => updateAction('/api/update/check', {lang: pt() ? 'pt-BR' : 'en-US'});
  if (u.state === 'current') message = L('Versão atualizada.', 'Up to date.');
  if (u.state === 'checking') message = L('Verificando…', 'Checking…');
  if (u.state === 'available') {
    label = L('Baixar atualização', 'Download update');
    message = 'v' + u.version + ' · ' + Math.ceil(u.size / 1048576) + ' MB';
    action = () => updateAction('/api/update/download');
  }
  if (u.state === 'downloading') message = L('Baixando… ', 'Downloading… ') +
    Math.floor(100 * (u.downloaded || 0) / (u.size || 1)) + '%';
  if (u.state === 'ready') {
    label = L('Instalar atualização', 'Install update');
    message = L('SHA-256 verificado. O Windows poderá alertar sobre a assinatura.',
                'SHA-256 verified. Windows may warn about the signature.');
    action = () => updateAction('/api/update/install', {confirmed: true});
  }
  if (u.state === 'closing') message = L('Fechando para instalar…', 'Closing to install…');
  if (u.state === 'error') message = u.error || L('Falha na atualização.', 'Update failed.');
  mount(panel, h('div', {class: 'worker'}, h('button', {type: 'button',
    class: 'btn', disabled: updateBusy || u.state === 'closing', onclick: action}, label),
    message ? h('div', {class: 'meta', text: message}) : null));
}

function renderWorker() {
  const el = document.getElementById('worker');
  const head = (cls, text) => h('div', { class: 'head' }, h('span', { class: ['led', cls] }), h('span', { text }));
  if (!state.connected) {
    mount(el, head('off', t('worker.offline')), h('div', { class: 'meta', text: t('worker.offlineMeta') }));
    return;
  }
  const st = state.status;
  if (!st) { mount(el, head('busy', t('worker.connecting'))); return; }
  const w = st.worker;
  if (w.fatal) { mount(el, head('off', t('worker.fatal')), h('div', { class: 'meta', text: w.fatal })); return; }
  const fg = w.running && !w.running.background ? w.running : null;
  const job = fg || w.background;
  let label = t('worker.ready');
  if (job) label = workerLabel(job);
  else if (w.queued) label = t('worker.queued', { n: w.queued });
  const ap = w.autopilot;
  const meta = `${t('worker.profile', { p: st.profile })} · ${ap.enabled ? (ap.due ? t('worker.autoDue') : t('worker.autoOn')) : t('worker.autoOff')}`;
  const p = job && job.progress;
  let bar = null;
  if (p && p.total) {
    const fill = h('span');
    fill.style.width = `${Math.min(1, p.done / p.total) * 100}%`;
    bar = h('div', { class: 'bar' }, fill);
  }
  mount(el, head(job || w.queued ? 'busy' : null, label), h('div', { class: 'meta', text: meta }), bar);
  renderUpdater();
  document.getElementById('brand-sub').textContent = 'Studio · ' + st.studio + ' · v' + st.version;
}

function renderBanner() {
  const el = document.getElementById('banner');
  if (state.connected) { el.hidden = true; clear(el); return; }
  mount(el, icon('octagon'), h('div', null,
    h('strong', { text: t('banner.offlineTitle') }), ' ',
    h('span', { text: t('banner.offlineText') }), ' ', h('code', { text: 'python -m atlas_lab' })));
  el.hidden = false;
}

// ------------------------------------------------------------------ router
function route(focus) {
  const name = (location.hash.match(/^#\/([a-z]+)/) || [])[1];
  const page = PAGES[name] ? name : 'chat';
  if (state.cleanup) {
    try { state.cleanup(); } catch (e) { console.error(e); }
  }
  state.cleanup = null;
  state.page = page;
  document.body.dataset.page = page;
  toggleDrawer(false);
  renderNav();
  const actions = h('div', { class: 'row' });
  mount(document.getElementById('page-head'),
    h('div', null, h('h1', { id: 'page-title', tabindex: '-1', text: t(`${page}.title`) }), h('p', { text: t(`${page}.subtitle`) })),
    actions);
  const view = clear(document.getElementById('view'));
  try {
    const cleanup = PAGES[page].render(view, ctx, actions);
    state.cleanup = typeof cleanup === 'function' ? cleanup : null;
  } catch (e) {
    console.error(e);
    mount(view, h('section', { class: 'card' }, emptyState('alert', t('err.renderTitle'), String(e && e.message))));
  }
  document.title = `${t(`${page}.title`)} · Atlas Genesis`;
  if (focus && page !== 'chat') document.getElementById('page-title').focus();
}

function renderAll() {
  document.documentElement.lang = lang();
  document.getElementById('skip').textContent = t('skip');
  renderPrefs();
  renderWorker();
  renderBanner();
  route(false);
}

// ----------------------------------------------------------------- polling
async function poll() {
  try {
    const st = await get('/api/status');
    const prev = state.status;
    state.status = st;
    state.failures = 0;
    if (!state.connected) { state.connected = true; renderBanner(); }
    renderWorker();
    for (const fn of [...state.listeners]) {
      try { fn(st, prev); } catch (e) { console.error(e); }
    }
  } catch (_) {
    state.failures += 1;
    if (state.failures >= 2 && state.connected) {
      state.connected = false;
      renderBanner();
      renderWorker();
    }
  }
}

function schedule() {
  clearTimeout(state.timer);
  const w = state.status && state.status.worker;
  const active = w && (w.running || w.background || w.queued);
  const delay = document.hidden ? 15000 : !state.connected ? 3000 : active ? 900 : 2500;
  state.timer = setTimeout(async () => { await poll(); schedule(); }, delay);
}

document.addEventListener('visibilitychange', () => {
  if (!document.hidden) poll().then(schedule);
});
window.addEventListener('hashchange', () => route(true));

setTheme(storedTheme());
setLang(lang());
renderAll();
poll().then(schedule);

// The desktop app stops its server when no window is left: say goodbye on close
// (a reload says goodbye too, then comes straight back).
window.addEventListener('pagehide', () => {
  try {
    fetch('/api/bye', { method: 'POST', keepalive: true, headers: { 'X-Atlas-Lab': '1', 'Content-Type': 'application/json' }, body: '{}' });
  } catch (_) { /* closing */ }
});

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js').catch(() => { /* optional: install as an app */ });
}
