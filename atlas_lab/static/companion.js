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
  const data = await call(text ? 'query' : 'goals', { text, previous });
  if (id !== sessionId) return;
  if (data.investigation) {
    byId('notice').textContent = data.investigation;
    return;
  }
  previous = data.goals.length === 1 ? data.goals[0].id : null;
  byId('notice').textContent = '';
  byId('status').textContent = data.clarify ? (pt ? 'Qual objetivo?' : 'Which goal?') :
    (pt ? 'Somente leitura' : 'Read only');
  list.replaceChildren(...data.goals.map(g => {
    const card = document.createElement('article');
    card.className = 'goal-entry';
    const item = document.createElement('p');
    item.textContent = g.text;
    card.append(item);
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
form.onsubmit = async (e) => {
  e.preventDefault();
  device = form.elements.device.value.trim();
  try {
    csrf = (await call('pair', { code: form.elements.code.value })).csrf;
    form.reset();
    form.hidden = true;
    view.hidden = false;
    await refresh('');
    timer = setInterval(notices, 30000);
  } catch (_) { denied(); }
};
byId('lookup').onsubmit = async (e) => {
  e.preventDefault();
  try { await refresh(e.target.elements.text.value.trim()); }
  catch (_) { list.replaceChildren(); byId('status').textContent = pt ? 'Consulta negada.' : 'Request denied.'; }
};
byId('exit').onclick = async () => {
  try { await call('logout'); } catch (_) { /* local copy still cleared */ } finally { reset(); }
};
reset();
window.addEventListener('pagehide', reset);
