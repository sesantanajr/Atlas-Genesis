// Conversation: talk to Atlas Genesis and give it commands. Every answer
// shows how the message was understood; programs, options, feedback and
// actions are buttons. Text from the server always goes in as textContent.
import { get, post, runJob } from '../api.js';
import { t, lang, num, pct, secs } from '../i18n.js';
import { h, icon, mount, codeBlock, toast, errorText, spinner, openDialog, confirmDialog } from '../ui.js';

const VOICE_KEY = 'atlas-chat-voice';
const DRAFT_KEY = 'atlas-chat-draft';
const STARTERS = {
  'pt-BR': [
    'transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]',
    'ordene [5, 3, 9, 1]',
    'quanto é 15% de 240?',
    'lembre que a reunião é às 15h',
    'abra a calculadora',
    'o que você sabe fazer?',
  ],
  en: [
    'turn [1, 2, 3] into [3, 2, 1] and [4, 5] into [5, 4]',
    'sort [5, 3, 9, 1]',
    'what is 15% of 240?',
    'remember that the meeting is at 3 pm',
    'open the calculator',
    'what can you do?',
  ],
};

function voiceOn() {
  try { return localStorage.getItem(VOICE_KEY) === '1'; } catch (_) { return false; }
}

function speak(text) {
  if (!voiceOn() || !('speechSynthesis' in window) || !text) return;
  const u = new SpeechSynthesisUtterance(text.replace(/[\[\]→•]/g, ' ').slice(0, 600));
  u.lang = lang() === 'pt-BR' ? 'pt-BR' : 'en-US';
  const local = speechSynthesis.getVoices().filter((v) => v.localService && v.lang.startsWith(u.lang.slice(0, 2)));
  if (local.length) u.voice = local[0];
  speechSynthesis.cancel();
  speechSynthesis.speak(u);
}

export function render(root, ctx, actions) {
  let alive = true;
  let busy = false;
  let bridge = { enabled: false, model: '' };
  const sent = [];
  let recall = -1;

  const list = h('div', { class: 'chat-log', role: 'log', 'aria-live': 'polite', 'aria-label': t('chat.log') });
  const input = h('textarea', {
    id: 'chat-input', rows: 2, spellcheck: 'true', autocomplete: 'off', maxlength: 4000,
    placeholder: t('chat.placeholder'), 'aria-label': t('chat.placeholder'),
  });
  try { input.value = sessionStorage.getItem(DRAFT_KEY) || ''; } catch (_) { /* storage off */ }
  const sendBtn = h('button', { class: 'btn primary', type: 'button', onclick: () => send(input.value) },
    icon('send'), h('span', { text: t('chat.send') }));
  const starters = h('div', { class: 'chips chat-starters' });

  input.addEventListener('input', () => {
    try { sessionStorage.setItem(DRAFT_KEY, input.value); } catch (_) { /* storage off */ }
    autosize();
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(input.value); return; }
    if (e.key === 'ArrowUp' && !input.value.includes('\n') && sent.length && (input.value === '' || recall >= 0)) {
      e.preventDefault();
      recall = recall < 0 ? sent.length - 1 : Math.max(0, recall - 1);
      input.value = sent[recall];
    } else if (e.key === 'ArrowDown' && recall >= 0) {
      e.preventDefault();
      recall += 1;
      input.value = recall < sent.length ? sent[recall] : '';
      if (recall >= sent.length) recall = -1;
    }
  });
  function autosize() {
    input.style.height = 'auto';
    input.style.height = `${Math.min(200, input.scrollHeight + 2)}px`;
  }

  // ------------------------------------------------------------ messages
  function scrollDown() { list.scrollTop = list.scrollHeight; }

  function chips(items, cls, onPick) {
    if (!items || !items.length) return null;
    return h('div', { class: ['chips', cls] }, items.map((s) => h('button', {
      class: 'chip', type: 'button', title: s, onclick: () => onPick(s),
    }, s)));
  }

  function understood(m) {
    const it = m.intent || {};
    if (m.source === 'bridge') {
      return h('div', { class: 'chat-meta' }, icon('cpu'), h('span', { text: t('chat.viaBridge', { model: m.model || '' }) }));
    }
    const parts = [t(`chat.intent.${it.name}`) !== `chat.intent.${it.name}` ? t(`chat.intent.${it.name}`) : it.name];
    if (it.rule && it.rule !== parts[0]) parts.push(it.rule);
    if (typeof it.confidence === 'number') parts.push(t('chat.sure', { p: pct(it.confidence) }));
    if (it.via_alias) parts.push(t('chat.viaAlias', { a: it.via_alias }));
    if (it.learned_phrase) parts.push(t('chat.learnedPhrase'));
    return h('div', { class: 'chat-meta', title: t('chat.understoodHelp') }, icon('target'),
      h('span', { text: `${t('chat.understood')}: ${parts.join(' · ')}` }));
  }

  function details(m) {
    const d = m.details;
    if (!d || d.rows || d.stats) return null;
    const rows = [
      [t('chat.d.strategy'), d.strategy], [t('chat.d.candidates'), num(d.candidates)],
      [t('chat.d.cpu'), secs(d.cpu_s)], [t('chat.d.confidence'), pct(d.confidence)],
      [t('chat.d.type'), d.type], [t('chat.d.size'), d.size], [t('chat.d.library'), d.library_version],
    ].filter(([, v]) => v !== undefined && v !== null && v !== '');
    if (d.abstractions_used && d.abstractions_used.length) rows.push([t('chat.d.abstractions'), d.abstractions_used.join(', ')]);
    return h('details', { class: 'chat-details' }, h('summary', { text: t('chat.d.title') }),
      h('dl', null, rows.map(([k, v]) => [h('dt', { text: k }), h('dd', { text: String(v) })])));
  }

  function actionRow(m) {
    const acts = (m.actions || []).filter((a) => a.status === 'pending' && a.token);
    if (!acts.length) return null;
    return h('div', { class: 'row chat-actions' }, acts.map((a) => {
      const btn = h('button', { class: 'btn primary small', type: 'button' }, icon('check'),
        h('span', { text: t('chat.confirmOpen', { label: a.label || a.target }) }));
      btn.addEventListener('click', async () => {
        btn.disabled = true;
        try {
          const r = await runJob('/api/chat/confirm', { token: a.token, lang: lang() });
          add(r);
        } catch (e) { toast(errorText(e), 'warning'); btn.disabled = false; }
      });
      return btn;
    }));
  }

  function bubble(m) {
    const mine = m.role === 'user';
    if (mine) {
      return h('div', { class: 'msg user' }, h('div', { class: 'bubble' }, h('p', { text: m.text })));
    }
    const lines = String(m.text || '').split('\n');
    const body = h('div', { class: 'bubble' },
      lines.map((line) => h('p', { class: line.startsWith('• ') ? 'li' : null, text: line })),
      m.program ? codeBlock(m.program) : null,
      m.explanation ? h('p', { class: 'chat-expl', text: m.explanation }) : null,
      chips(m.options, 'chat-options', (s) => send(s)),
      actionRow(m),
      m.feedback ? h('div', { class: 'row chat-feedback' },
        h('button', { class: 'btn small', type: 'button', onclick: () => send(lang() === 'pt-BR' ? 'certo' : 'right') }, icon('check'), t('chat.right')),
        h('button', { class: 'btn small', type: 'button', onclick: () => send(lang() === 'pt-BR' ? 'errado' : 'wrong') }, icon('x'), t('chat.wrong'))) : null,
      chips(m.suggestions, 'chat-suggestions', (s) => { input.value = s; input.focus(); autosize(); }),
      details(m),
      understood(m));
    return h('div', { class: ['msg', 'atlas', m.source === 'bridge' && 'bridge'] },
      h('div', { class: 'avatar', 'aria-hidden': 'true' }, icon(m.source === 'bridge' ? 'cpu' : 'spark')), body);
  }

  function add(m) {
    if (!alive) return;
    list.append(bubble(m));
    starters.hidden = true;
    scrollDown();
  }

  function thinking(label) {
    const el = h('div', { class: 'msg atlas thinking' }, h('div', { class: 'avatar', 'aria-hidden': 'true' }, icon('spark')),
      h('div', { class: 'bubble' }, spinner(true), h('span', { text: label })));
    list.append(el);
    scrollDown();
    return el;
  }

  // ----------------------------------------------------------- handling
  async function clientActions(reply) {
    for (const a of reply.actions || []) {
      if (a.kind === 'navigate') setTimeout(() => ctx.go(a.target), 700);
      if (a.kind === 'consolidate') {
        try {
          await post('/api/consolidate', {});
          toast(t('chat.consolidating'), 'info');
          ctx.poll();
        } catch (e) { toast(errorText(e), 'warning'); }
      }
    }
  }

  async function send(text) {
    text = String(text || '').trim();
    if (!text || busy) return;
    busy = true;
    sendBtn.disabled = true;
    input.value = '';
    try { sessionStorage.removeItem(DRAFT_KEY); } catch (_) { /* storage off */ }
    autosize();
    sent.push(text);
    recall = -1;
    add({ role: 'user', text });
    const wait = thinking(t('chat.thinking'));
    try {
      const reply = await runJob('/api/chat', { message: text, lang: lang() });
      wait.remove();
      add(reply);
      speak(reply.text);
      await clientActions(reply);
      if (reply.intent && reply.intent.name === 'unknown' && bridge.enabled) {
        const w2 = thinking(t('chat.askingBridge'));
        try {
          const r2 = await runJob('/api/chat/bridge', { message: text, lang: lang() });
          w2.remove();
          add(r2);
          speak(r2.text);
        } catch (e) {
          w2.remove();
          toast(`${t('chat.bridgeFailed')}: ${errorText(e)}`, 'warning', 7000);
        }
      }
    } catch (e) {
      wait.remove();
      add({ role: 'atlas', text: errorText(e), intent: { name: 'error' } });
    } finally {
      busy = false;
      sendBtn.disabled = false;
      if (alive) input.focus();
      ctx.poll();
    }
  }

  // -------------------------------------------------------------- dialogs
  async function showSkills() {
    let data;
    try { data = await get('/api/chat/skills'); } catch (e) { toast(errorText(e), 'warning'); return; }
    const skills = data.skills || [];
    const aliases = data.aliases || [];
    const body = h('div', { class: 'stack' },
      h('p', { class: 'lead', text: t('chat.skillsLead') }),
      h('h3', { text: t('chat.skillsTitle', { n: skills.length }) }),
      skills.length ? h('ul', { class: 'skill-list' }, skills.map((s) => h('li', null,
        h('strong', { text: s.name }), ' ', h('code', { text: s.program }),
        h('div', { class: 'meta', text: `${s.signature} · ${t('chat.uses', { n: s.uses || 0 })}` })))) : h('p', { class: 'muted', text: t('chat.noSkills') }),
      h('h3', { text: t('chat.aliasesTitle', { n: aliases.length }) }),
      aliases.length ? h('ul', { class: 'skill-list' }, aliases.map((a) => h('li', null,
        h('strong', { text: a.pattern ? a.pattern.replace(/§/g, '…') : a.phrase }), ' → ',
        h('code', { text: a.template ? a.template.replace(/\{\d+\}/g, '…') : a.command })))) : h('p', { class: 'muted', text: t('chat.noAliases') }));
    await openDialog({ title: t('chat.skillsButton'), body, actions: [{ label: t('common.close'), value: '' }] });
  }

  async function showSettings() {
    let cfg;
    try { cfg = await get('/api/bridge?probe=1'); } catch (e) { toast(errorText(e), 'warning'); return; }
    const enabled = h('input', { type: 'checkbox', role: 'switch', checked: cfg.enabled, id: 'bridge-on' });
    const url = h('input', { type: 'text', value: cfg.url, id: 'bridge-url', spellcheck: 'false' });
    const model = h('select', { id: 'bridge-model' },
      h('option', { value: '', text: t('chat.bridgeAuto') }),
      (cfg.models || []).map((m) => h('option', { value: m, text: m, selected: m === cfg.model })));
    if (cfg.model && !(cfg.models || []).includes(cfg.model)) model.append(h('option', { value: cfg.model, text: cfg.model, selected: true }));
    const voice = h('input', { type: 'checkbox', role: 'switch', checked: voiceOn(), id: 'voice-on' });
    const body = h('div', { class: 'stack' },
      h('h3', { text: t('chat.voiceTitle') }),
      h('label', { class: 'switch', for: 'voice-on' }, voice, h('span', { text: t('chat.voiceLabel') })),
      h('p', { class: 'muted', text: t('chat.voiceHelp') }),
      h('h3', { text: t('chat.bridgeTitle') }),
      h('p', { class: 'lead', text: t('chat.bridgeLead') }),
      h('label', { class: 'switch', for: 'bridge-on' }, enabled, h('span', { text: t('chat.bridgeEnable') })),
      h('label', { class: 'field', for: 'bridge-url', text: t('chat.bridgeUrl') }), url,
      h('label', { class: 'field', for: 'bridge-model', text: t('chat.bridgeModel') }), model,
      h('p', { class: cfg.reachable ? 'good-text' : 'muted', text: cfg.reachable
        ? t('chat.bridgeFound', { n: (cfg.models || []).length }) : t('chat.bridgeMissing', { err: cfg.error || '' }) }));
    const value = await openDialog({ title: t('chat.settings'), body, actions: [
      { label: t('common.cancel'), value: 'cancel' }, { label: t('chat.save'), value: 'save', primary: true }] });
    if (value !== 'save') return;
    try { localStorage.setItem(VOICE_KEY, voice.checked ? '1' : '0'); } catch (_) { /* storage off */ }
    try {
      bridge = await post('/api/bridge', { enabled: enabled.checked, url: url.value.trim(), model: model.value });
      toast(t('chat.saved'), 'good');
    } catch (e) { toast(errorText(e), 'warning', 7000); }
  }

  async function clearChat() {
    if (!(await confirmDialog({ title: t('chat.clear'), text: t('chat.clearText'), confirm: t('chat.clear'), danger: true }))) return;
    try {
      await runJob('/api/chat/clear', {});
      mount(list);
      starters.hidden = false;
    } catch (e) { toast(errorText(e), 'warning'); }
  }

  // --------------------------------------------------------------- layout
  mount(actions,
    h('button', { class: 'btn', type: 'button', onclick: showSkills }, icon('layers'), h('span', { text: t('chat.skillsButton') })),
    h('button', { class: 'btn', type: 'button', onclick: showSettings }, icon('cpu'), h('span', { text: t('chat.settings') })),
    h('button', { class: 'btn ghost', type: 'button', onclick: clearChat, title: t('chat.clear') }, icon('archive'), h('span', { text: t('chat.clear') })));

  mount(starters, h('div', { class: 'label', text: t('chat.tryThese') }),
    (STARTERS[lang()] || STARTERS.en).map((s) => h('button', { class: 'chip', type: 'button', onclick: () => send(s) }, s)));

  mount(root, h('section', { class: 'card chat' },
    h('div', { class: 'chat-intro' }, icon('spark'), h('p', { text: t('chat.intro') })),
    list, starters,
    h('div', { class: 'composer' }, input, sendBtn),
    h('p', { class: 'chat-foot', text: t('chat.foot') })));

  (async () => {
    try {
      const data = await get('/api/chat/history?limit=120');
      bridge = data.bridge || bridge;
      if (!alive) return;
      for (const m of data.messages || []) { list.append(bubble(m)); sent.push(m.role === 'user' ? m.text : null); }
      for (let i = sent.length - 1; i >= 0; i -= 1) if (sent[i] === null) sent.splice(i, 1);
      starters.hidden = (data.messages || []).length > 0;
      scrollDown();
    } catch (e) {
      toast(errorText(e), 'warning');
    }
  })();
  autosize();
  input.focus();

  return () => { alive = false; };
}
