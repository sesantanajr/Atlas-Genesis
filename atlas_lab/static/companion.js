import { goalView } from './goal-view.js';

const byId = (id) => document.getElementById(id);
const form = byId('access');
const view = byId('view');
const list = byId('goals');
let csrf = '';
let device = '';
let previous = null;
let cursor = 0;
let timer;
let sessionId = 0;
const lang = navigator.language.startsWith('pt') ? 'pt-BR' : 'en';
const pt = lang === 'pt-BR';
document.documentElement.lang = lang;
if (!pt) {
  document.title = 'Atlas Genesis · Goals';
  for (const [id, value] of Object.entries({ 'device-name': 'Device', pairing: 'Pairing code', connect: 'Connect',
    query: 'Query', refresh: 'Refresh', exit: 'Log out' })) byId(id).textContent = value;
}
byId('lookup').elements.text.placeholder = pt ? 'Mostre as metas' : 'Show goals';
let requestId = 0;
function reset() {
  sessionId++;
  clearInterval(timer);
  previous = null;
  cursor = 0;
  byId('notice').textContent = '';
  byId('status').textContent = pt ? 'Objetivos · Somente leitura' : 'Goals · Read only';
  csrf = device = '';
  form.reset();
  byId('lookup').reset();
  byId('lookup').hidden = false;
  list.replaceChildren();
  view.hidden = true;
  form.hidden = false;
}
async function call(operation, args = {}) {
  const reply = await fetch('/access', { method: 'POST', cache: 'no-store', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-Atlas-CSRF': csrf },
    body: JSON.stringify({ operation, device, lang, ...args }) });
  if (!reply.ok) throw Error('denied');
  return reply.json();
}
async function refresh(text) {
  const id = sessionId;
  const request = ++requestId;
  const data = await call(text ? 'query' : 'goals', { text, previous });
  if (id !== sessionId || request !== requestId) return;
  if (data.investigation) {
    byId('notice').textContent = data.investigation;
    return;
  }
  previous = data.goals.length === 1 ? data.goals[0].id : null;
  byId('notice').textContent = '';
  byId('status').textContent = data.clarify ? (pt ? 'Qual objetivo?' : 'Which goal?') :
    data.goals.some(g => g.control) ? (pt ? 'Pausa e retomada autorizadas' : 'Pause and resume enabled') :
    (pt ? 'Somente leitura' : 'Read only');
  list.replaceChildren(...data.goals.map(g => {
    const card = document.createElement('article');
    card.className = 'goal-entry';
    card.append(goalView(g.card, pt));
    if (g.control && ['active', 'paused'].includes(g.state)) {
      const pause = g.state === 'active';
      const op = pause ? 'pause' : 'resume';
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'btn';
      button.textContent = (pause ? (pt ? 'Pausar meta ' : 'Pause goal ') :
        (pt ? 'Retomar meta ' : 'Resume goal ')) + '#' + g.id;
      button.onclick = async () => {
        if (!window.confirm(button.textContent + '?')) return;
        button.disabled = true;
        try {
          await call(op, { goal: g.id, revision: g.revision, confirmed: true });
          if (id === sessionId) await refresh('');
        } catch (_) {
          if (id === sessionId) byId('notice').textContent = pt ?
            'Não foi possível confirmar. Consulte a meta de novo.' : 'Could not confirm. Refresh the goal.';
        } finally { button.disabled = false; }
      };
      card.append(button);
    }
    return card;
  }));
}
async function notices() {
  if (!csrf || document.hidden) return;
  const id = sessionId;
  try {
    const events = await call('notifications', { after: cursor });
    if (id !== sessionId) return;
    cursor = events.cursor;
    if (events.items.length) {
      byId('notice').textContent = events.items.length + (pt ? ' mudança(s). Consulte os objetivos.' :
        ' update(s). Refresh your goals.');
    }
  } catch (_) { if (id === sessionId) denied(); }
}
function denied() {
  reset();
  byId('status').textContent = pt ? 'Consulta ou sessão indisponível.' : 'Request or session unavailable.';
}

async function slides(id) {
  byId('lookup').hidden = true;
  byId('status').textContent = pt ? 'Canvas · Apresentação' : 'Canvas · Presentation';
  const prev = document.createElement('button'), next = document.createElement('button');
  prev.className = 'btn';
  next.className = 'btn primary';
  prev.textContent = pt ? 'Voltar' : 'Previous';
  next.textContent = pt ? 'Avançar' : 'Next';
  list.replaceChildren(prev, next);
  let revision = 0, busy = false;
  async function move(operation) {
    if (busy || id !== sessionId) return;
    busy = true;
    prev.disabled = next.disabled = true;
    try {
      const r = await call(operation, { revision });
      if (id !== sessionId) return;
      revision = r.revision;
      byId('notice').textContent = r.count ? r.slide + ' / ' + r.count :
        (pt ? 'Aguardando apresentação no computador.' : 'Waiting for a presentation on the computer.');
      prev.disabled = r.slide <= 1;
      next.disabled = r.slide >= r.count;
    } catch (_) {
      if (id === sessionId && operation === 'poll') denied();
    } finally { busy = false; }
  }
  prev.onclick = () => move('back');
  next.onclick = () => move('next');
  await move('poll');
  if (id === sessionId) timer = setInterval(() => move('poll'), 4000);
}
form.onsubmit = async (e) => {
  e.preventDefault();
  const id = ++sessionId;
  byId('connect').disabled = true;
  device = form.elements.device.value.trim();
  try {
    const grant = await call('pair', { code: form.elements.code.value });
    if (id !== sessionId) return;
    csrf = grant.csrf;
    form.reset();
    form.hidden = true;
    view.hidden = false;
    if (grant.presenter) { await slides(id); return; }
    await refresh('');
    if (id === sessionId) timer = setInterval(notices, 30000);
  } catch (_) { if (id === sessionId) denied(); }
  finally { byId('connect').disabled = false; }
};
byId('lookup').onsubmit = async (e) => {
  e.preventDefault();
  const id = sessionId;
  byId('refresh').disabled = true;
  try { await refresh(e.target.elements.text.value.trim()); }
  catch (_) {
    if (id === sessionId) {
      list.replaceChildren();
      previous = null;
      byId('notice').textContent = '';
      byId('status').textContent = pt ? 'Consulta negada.' : 'Request denied.';
    }
  } finally { byId('refresh').disabled = false; }
};
byId('exit').onclick = async () => {
  const logout = call('logout');
  reset();
  try { await logout; } catch (_) { /* local copy already cleared */ }
};
reset();
window.addEventListener('pagehide', reset);
