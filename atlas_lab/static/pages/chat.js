// Conversation: talk to Atlas Genesis and give it commands. Every answer
// shows how the message was understood; programs, options, feedback and
// actions are buttons. Questions become research (with the user's consent)
// and lessons that cite their sources; "helped" / "wrong" teach it.
// Text from the server always goes in as textContent; links only if http(s).
import { get, post, runJob } from '../api.js';
import { t, lang, num, pct, secs } from '../i18n.js';
import { h, icon, badge, mount, codeBlock, toast, errorText, spinner, openDialog, confirmDialog } from '../ui.js';

const VOICE_KEY = 'atlas-chat-voice';
const DRAFT_KEY = 'atlas-chat-draft';
const STARTERS = {
  'pt-BR': [
    'pesquise como criar uma política de conformidade no Intune',
    'o que é BitLocker?',
    'como configurar o Windows Hello para Empresas?',
    'o que você aprendeu com os erros?',
    'transforme [1, 2, 3] em [3, 2, 1] e [4, 5] em [5, 4]',
    'abra a calculadora',
  ],
  en: [
    'research how to create a compliance policy in Intune',
    'what is BitLocker?',
    'how do I configure Windows Hello for Business?',
    'what did you learn from your mistakes?',
    'turn [1, 2, 3] into [3, 2, 1] and [4, 5] into [5, 4]',
    'open the calculator',
  ],
};
const SAFE_URL = /^https?:\/\/[^\s]+$/i;
const STAGE_SHARE = { queued: 0.02, search: 0.05, read: 0.35, follow: 0.8, learn: 0.92, done: 1 };

/** A link to a web page found by research: only http(s), opened outside the app. */
function extLink(url, text) {
  const u = String(url || '');
  if (!SAFE_URL.test(u)) return h('span', { text: text || u });
  return h('a', { href: u, target: '_blank', rel: 'noopener noreferrer', text: text || u });
}

function day(iso) {
  if (!iso || !/^\d{4}-\d{2}-\d{2}/.test(iso)) return iso || '';
  const [y, m, d] = iso.slice(0, 10).split('-');
  return lang() === 'pt-BR' ? `${d}/${m}/${y}` : `${y}-${m}-${d}`;
}

function domainOf(url) {
  const m = String(url || '').match(/^https?:\/\/([^/?#]+)/i);
  return m ? m[1].replace(/^www\./, '') : String(url || '');
}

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
    if (!d || d.rows || d.stats || m.lesson || (d.strategy === undefined && d.candidates === undefined)) return null;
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

  // ------------------------------------------------------------- lessons
  function cite(n) { return h('sup', { class: 'cite', title: t('chat.l.sourceN', { n }) }, `[${n}]`); }

  function section(title, iconName, ...children) {
    return h('section', { class: 'lesson-sec' }, h('h4', null, icon(iconName), h('span', { text: title })), children);
  }

  function howLearned(m) {
    const d = m.details || {};
    const r = d.research;
    const parts = [];
    if (d.learned) parts.push(h('p', { text: t('chat.l.learned', d.learned) }));
    if (r && r.engines && r.engines.length) {
      parts.push(h('h5', { text: t('chat.l.searched') }), h('ul', null, r.engines.map((e) => h('li', {
        text: `${e.name}: “${e.query || ''}” → ${e.error ? (e.error === 'paused' ? t('chat.l.paused') : e.error) : t('chat.l.results', { n: e.results || 0 })}`,
      }))));
    }
    if (r && r.pages && r.pages.length) {
      parts.push(h('h5', { text: t('chat.l.pages') }), h('ul', null, r.pages.filter((p) => p.url).map((p) => h('li', null,
        p.status === 'ok' ? extLink(p.url, p.title || p.url) : h('span', { text: domainOf(p.url) }),
        h('span', { class: 'meta', text: ` · ${t(`chat.l.page.${p.status}`)}${p.reason ? ` (${p.reason})` : ''}` })))));
    }
    if (r && r.followed && r.followed.length) {
      parts.push(h('h5', { text: t('chat.l.followed') }), h('ul', null, r.followed.map((u) => h('li', null, extLink(u, u)))));
    }
    if (r && typeof r.elapsed === 'number') parts.push(h('p', { class: 'meta', text: `${t('chat.l.elapsed')}: ${secs(r.elapsed)}` }));
    if (d.choice && d.choice.length) {
      parts.push(h('h5', { text: t('chat.l.choice') }), h('ul', null, d.choice.map((c) => h('li', {
        text: `${t(`chat.l.role.${c.role}`)} · ${c.domain}${typeof c.score === 'number' ? ` · ${pct(c.score)}` : ''}`,
      }))));
    }
    if (!parts.length) return null;
    return h('details', { class: 'chat-details' }, h('summary', { text: t('chat.l.how') }), parts);
  }

  function lessonFeedback() {
    const say = (text) => () => {
      row.querySelectorAll('button').forEach((b) => { b.disabled = true; });
      send(text);
    };
    const pt = lang() === 'pt-BR';
    const row = h('div', { class: 'row chat-feedback lesson-feedback' },
      h('button', { class: 'btn small', type: 'button', onclick: say(pt ? 'ajudou' : 'it helped') }, icon('check'), h('span', { text: t('chat.l.helped') })),
      h('button', { class: 'btn small', type: 'button', onclick: say(pt ? 'está errado' : "that's wrong") }, icon('x'), h('span', { text: t('chat.l.wrong') })),
      h('button', { class: 'btn small ghost', type: 'button', onclick: () => { input.value = t('chat.l.fixStepDraft'); input.focus(); autosize(); } }, icon('edit'), h('span', { text: t('chat.l.fixStep') })),
      h('button', { class: 'btn small ghost', type: 'button', onclick: say(pt ? 'pesquise de novo' : 'search again') }, icon('refresh'), h('span', { text: t('chat.l.again') })));
    return row;
  }

  function lessonCard(m) {
    const L = m.lesson;
    const memory = L.origin === 'memory';
    const parts = [h('div', { class: 'lesson-head' },
      h('h3', { class: 'lesson-title', text: L.title }),
      h('div', { class: 'row lesson-badges' },
        badge(memory ? 'neutral' : 'info', memory ? t('chat.l.fromMemory', { d: day(L.studied) }) : t('chat.l.fromResearch'), memory ? 'memory' : 'globe'),
        h('span', { class: ['badge', L.confidence >= 0.75 ? 'good' : L.confidence >= 0.5 ? 'neutral' : 'warning'], title: t('chat.l.confidenceHelp') },
          icon('target'), h('span', { text: t('chat.l.confidence', { p: pct(L.confidence) }) }))))];
    if (L.taught && L.taught.length) {
      parts.push(section(t('chat.l.taught'), 'user', h('ul', null, L.taught.map((x) => h('li', { text: x.text })))));
    }
    if (L.summary && L.summary.length) {
      parts.push(h('p', { class: 'lesson-summary' }, L.summary.map((x) => [x.text, ' ', cite(x.source), ' '])));
    }
    if (L.prerequisites && L.prerequisites.length) {
      parts.push(section(t('chat.l.before'), 'check-circle', h('ul', null, L.prerequisites.map((x) => h('li', { text: x.text })))));
    }
    if (L.steps && L.steps.length) {
      parts.push(section(`${t('chat.l.steps')} · ${t('chat.l.stepsFrom', { n: L.steps[0].source })}`, 'list',
        h('ol', { class: 'lesson-steps' }, L.steps.map((x) => h('li', { class: x.fixed ? 'fixed' : null },
          h('span', { text: x.text }), x.fixed ? [' ', badge('good', t('chat.l.fixed'), 'user')] : null)))));
    }
    if (L.notes && L.notes.length) {
      parts.push(section(t('chat.l.watch'), 'alert', L.notes.map((x) => h('div', { class: 'lesson-note' },
        x.label ? h('strong', { text: `${x.label}: ` }) : null, h('span', { text: x.text }), ' ', cite(x.source)))));
    }
    if (L.weak) parts.push(h('p', { class: 'lesson-weak' }, icon('alert'), h('span', { text: t('chat.l.weak') })));
    if (L.sources && L.sources.length) {
      parts.push(section(t('chat.l.sources'), 'link', h('ol', { class: 'lesson-sources' }, L.sources.map((x) => h('li', { value: x.n },
        extLink(x.url, x.title),
        h('div', { class: 'meta', text: [x.domain, x.date ? t('chat.l.updated', { d: day(x.date) }) : null,
          typeof x.trust === 'number' ? t('chat.l.trust', { p: pct(x.trust) }) : null].filter(Boolean).join(' · ') }))))));
    }
    if (L.related && L.related.length) {
      parts.push(section(t('chat.l.also'), 'layers', h('ul', { class: 'lesson-related' }, L.related.map((x) => h('li', null,
        extLink(x.url, x.title), h('span', { class: 'meta', text: ` — ${x.domain}` }))))));
    }
    return h('article', { class: 'lesson', 'aria-label': L.title }, parts);
  }

  // ------------------------------------------------------------ research
  const following = new Set();

  function stageText(snap) {
    const st = snap.state === 'queued' ? 'queued' : (snap.stage || snap.state);
    const generic = !snap.detail && ['search', 'read', 'follow'].includes(st);
    let text = generic ? t(`chat.r.stage.${st}0`) : t(`chat.r.stage.${st}`, { d: snap.detail || '' });
    if (snap.total && (st === 'read' || st === 'follow' || st === 'search')) text += ` (${snap.done}/${snap.total})`;
    return text;
  }

  function follow(id, query, quiet) {
    if (following.has(id)) return;
    following.add(id);
    const label = h('span', { class: 'meta', text: t('chat.r.stage.queued') });
    const fill = h('span');
    const el = h('div', { class: 'msg atlas research-progress', role: 'status' },
      h('div', { class: 'avatar', 'aria-hidden': 'true' }, icon('globe')),
      h('div', { class: 'bubble' },
        h('div', { class: 'row' }, spinner(true), h('strong', { text: t('chat.r.title', { q: query || '' }) })),
        label, h('div', { class: 'bar' }, fill)));
    let shown = false;
    const show = () => { if (!shown && alive) { shown = true; list.append(el); scrollDown(); } };
    if (!quiet) show();
    const tick = async () => {
      if (!alive) return;
      let snap;
      try { snap = await get(`/api/research/${id}`); } catch (_) { el.remove(); following.delete(id); return; }
      if (snap.state === 'done') {
        el.remove();
        following.delete(id);
        if (!quiet && snap.result) { add(snap.result); speak(snap.result.text); }
        if (quiet && shown && snap.result) add(snap.result);
        ctx.poll();
        return;
      }
      if (snap.state === 'error') {
        el.remove();
        following.delete(id);
        if (!quiet || shown) add({ role: 'atlas', text: `${t('chat.r.stage.error')}: ${snap.error || ''}`, intent: { name: 'research_failed' } });
        return;
      }
      show();
      label.textContent = stageText(snap);
      const base = STAGE_SHARE[snap.stage] ?? 0.05;
      const next = snap.stage === 'search' ? STAGE_SHARE.read : snap.stage === 'read' ? STAGE_SHARE.follow : base;
      const frac = snap.total ? Math.min(1, snap.done / snap.total) : 0;
      fill.style.width = `${Math.round((base + (next - base) * frac) * 100)}%`;
      setTimeout(tick, 700);
    };
    tick();
  }

  function consentCard(m, acts) {
    const a = acts[0];
    const queries = acts.map((x) => (x.urls && x.urls.length ? x.urls.join(', ') : x.query)).filter(Boolean);
    const row = h('div', { class: 'row' });
    const card = h('div', { class: 'consent', role: 'group', 'aria-label': t('chat.r.consentTitle') },
      h('div', { class: 'consent-head' }, icon('globe'), h('strong', { text: t('chat.r.consentTitle') })),
      h('p', { text: t('chat.r.consentText', { q: queries.join(' · ') }) }), row);
    const lock = (on) => row.querySelectorAll('button').forEach((b) => { b.disabled = on; });
    const go = async (always) => {
      lock(true);
      try {
        const r = await post('/api/research/start', { token: a.token, always });
        card.remove();
        if (always) toast(t('chat.r.allowed'), 'good', 7000);
        for (const item of r.research || []) follow(item.id, item.query);
      } catch (e) {
        if (e && e.status === 404) { card.remove(); toast(t('chat.r.expired'), 'warning', 7000); return; }
        lock(false);
        toast(errorText(e), 'warning');
      }
    };
    const no = async () => {
      lock(true);
      try { const r = await runJob('/api/research/decline', { token: a.token, lang: lang() }); card.remove(); add(r); } catch (e) {
        card.remove();
        if (!(e && e.status === 404)) toast(errorText(e), 'warning');
      }
    };
    row.append(
      h('button', { class: 'btn primary small', type: 'button', onclick: () => go(false) }, icon('search'), h('span', { text: t('chat.r.now') })),
      h('button', { class: 'btn small', type: 'button', onclick: () => go(true) }, icon('check'), h('span', { text: t('chat.r.always') })),
      h('button', { class: 'btn small ghost', type: 'button', onclick: no }, icon('x'), h('span', { text: t('chat.r.no') })));
    return card;
  }

  function researchRow(m, live) {
    const acts = (m.actions || []).filter((a) => a.kind === 'research');
    if (!acts.length) return null;
    const a = acts[0];
    const fresh = live || (typeof m.time === 'number' && Date.now() / 1000 - m.time < 540);
    if (a.status === 'consent' && a.token && fresh) return consentCard(m, acts);
    if (a.status === 'running') {
      setTimeout(() => acts.forEach((x) => x.research_id && follow(x.research_id, x.query, !live)), 0);
      return null;
    }
    if (a.status === 'denied') return h('p', { class: 'muted', text: t('chat.r.denied') });
    return null;
  }

  function bubble(m, live) {
    const mine = m.role === 'user';
    if (mine) {
      return h('div', { class: 'msg user' }, h('div', { class: 'bubble' }, h('p', { text: m.text })));
    }
    const lines = m.lesson ? String(m.note || '').split('\n').filter(Boolean) : String(m.text || '').split('\n');
    const body = h('div', { class: ['bubble', m.lesson && 'has-lesson'] },
      lines.map((line) => h('p', { class: line.startsWith('• ') ? 'li' : null, text: line })),
      m.lesson ? lessonCard(m) : null,
      researchRow(m, live),
      m.lesson ? howLearned(m) : null,
      m.lesson ? lessonFeedback() : null,
      m.program ? codeBlock(m.program) : null,
      m.explanation ? h('p', { class: 'chat-expl', text: m.explanation }) : null,
      chips(m.options, m.intent && m.intent.name === 'lesson_error' ? 'chat-reasons' : 'chat-options', (s) => send(s)),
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
    if (m.lesson) list.querySelectorAll('.lesson-feedback').forEach((el) => el.remove());
    list.append(bubble(m, true));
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
      const msgs = data.messages || [];
      const lastLesson = msgs.map((m) => !!m.lesson).lastIndexOf(true);
      msgs.forEach((m, i) => {
        const el = bubble(m, false);
        if (i !== lastLesson) el.querySelectorAll('.lesson-feedback').forEach((x) => x.remove());
        list.append(el);
        sent.push(m.role === 'user' ? m.text : null);
      });
      for (let i = sent.length - 1; i >= 0; i -= 1) if (sent[i] === null) sent.splice(i, 1);
      starters.hidden = msgs.length > 0;
      scrollDown();
    } catch (e) {
      toast(errorText(e), 'warning');
    }
  })();
  autosize();
  input.focus();

  return () => { alive = false; };
}
