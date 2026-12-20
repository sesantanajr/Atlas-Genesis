// Conversation: talk to Atlas Genesis and give it commands. Every answer
// shows how the message was understood; programs, options, feedback and
// actions are buttons. Questions become research (with the user's consent)
// and lessons that cite their sources; "helped" / "wrong" teach it.
// Text from the server always goes in as textContent; links only if http(s).
import { goalView, localTime, term } from '../goal-view.js';
import { createCanvas } from './canvas.js';
import { get, post, runJob } from '../api.js';
import { t, lang, num, secs } from '../i18n.js';
import { h, icon, badge, mount, codeBlock, copyText, toast, errorText, spinner, openDialog, confirmDialog } from '../ui.js';

const noticesBySession = new Map();
const VOICE_KEY = 'atlas-chat-voice';
const SAFE_URL = /^https?:\/\/[^\s]+$/i;
const STAGE_SHARE = { queued: 0.02, search: 0.05, refine: 0.28, read: 0.35, follow: 0.8, learn: 0.92, done: 1 };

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

function speak(text, stop) {
  if (!voiceOn() || !('speechSynthesis' in window) || !text) return;
  const u = new SpeechSynthesisUtterance(text.replace(/[\[\]→•]/g, ' ').slice(0, 600));
  u.lang = lang() === 'pt-BR' ? 'pt-BR' : 'en-US';
  const local = speechSynthesis.getVoices().filter((v) => v.localService && v.lang.startsWith(u.lang.slice(0, 2)));
  if (!local.length) return;
  let selected = '';
  try { selected = localStorage.getItem('atlas-local-voice-id') || ''; } catch (_) { /* optional */ }
  u.voice = local.find(v => v.voiceURI === selected) || local.find(v => v.lang === u.lang) || local[0];
  speechSynthesis.cancel();
  u.onstart = () => { stop.hidden = false; };
  u.onend = u.onerror = () => { if (!speechSynthesis.speaking) stop.hidden = true; };
  speechSynthesis.speak(u);
}

export function render(root, ctx, actions) {
  let alive = true;
  let busy = false;
  const pt = lang() === 'pt-BR';
  const thread = ctx.thread;
  const canvas = createCanvas(root, ctx, thread, pt);
  let session = '';
  let draftKey = '';
  const sent = [];
  let listening = null;
  const stopAudio = () => {
    stop.hidden = true;
    if (listening) listening.abort();
    listening = null;
    if ('speechSynthesis' in window) speechSynthesis.cancel();
  };
  const voiceLabel = pt ? 'Ditar localmente' : 'Local dictation';
  const voice = h('button', { type: 'button', class: 'mode voice-mode', title: voiceLabel,
    'aria-label': voiceLabel, text: pt ? 'Voz' : 'Voice' });
  const stop = h('button', { type: 'button', class: 'mode voice-mode',
    title: pt ? 'Parar áudio' : 'Stop audio', 'aria-label': pt ? 'Parar áudio' : 'Stop audio',
    onclick: stopAudio }, icon('stop'));
  stop.hidden = true;
  voice.onclick = async () => {
    if (listening) { stopAudio(); return; }
    stopAudio();
    const Engine = window.SpeechRecognition || window.webkitSpeechRecognition;
    const code = pt ? 'pt-BR' : 'en-US';
    const unavailable = () => toast(pt ? 'Ditado local indisponível. Digite sua mensagem.' :
      'Local dictation unavailable. Type your message.', 'info');
    if (!Engine || !('processLocally' in Engine.prototype) || !Engine.available) { unavailable(); return; }
    voice.disabled = true;
    try {
      const status = await Engine.available({ langs: [code], processLocally: true });
      if (!alive || status !== 'available') { unavailable(); return; }
      const rec = new Engine();
      rec.lang = code;
      rec.processLocally = true;
      rec.continuous = false;
      rec.interimResults = false;
      if (!rec.processLocally) { unavailable(); return; }
      listening = rec;
      const timeout = setTimeout(() => rec.abort(), 12000);
      rec.onend = () => {
        clearTimeout(timeout);
        if (listening === rec) listening = null;
        voice.textContent = pt ? 'Voz' : 'Voice';
        voice.setAttribute('aria-label', voiceLabel);
      };
      rec.onerror = e => { if (e.error !== 'aborted') unavailable(); };
      rec.onresult = async e => {
        if (!alive || listening !== rec) return;
        const draft = h('textarea', { rows: 4, maxlength: 4000, value: e.results[0][0].transcript,
          'aria-label': pt ? 'Transcrição' : 'Transcript' });
        const ok = await openDialog({ title: pt ? 'Revise o ditado' : 'Review dictation',
          body: h('div', { class: 'stack' }, draft,
            pt ? 'Confira nomes, números, prazos e negações antes de enviar.' :
              'Check names, numbers, deadlines and negations before sending.'),
          actions: [{ label: t('common.cancel'), value: '' }, { label: pt ? 'Inserir' : 'Insert', value: 'insert', primary: true }] });
        if (alive && ok === 'insert') { input.setRangeText(draft.value); input.focus(); autosize(); }
      };
      voice.textContent = pt ? 'Parar' : 'Stop';
      voice.setAttribute('aria-label', voice.textContent);
      rec.start();
    } catch (_) { if (listening) listening.onend(); unavailable(); }
    finally { voice.disabled = false; }
  };
  let recall = -1;

  const list = h('div', { class: 'chat-log', role: 'log', 'aria-live': 'polite', 'aria-label': t('chat.log') });
  const placeholder = pt ? 'O que você quer fazer?' : 'How can I help?';
  const input = h('textarea', {
    id: 'chat-input', rows: 1, spellcheck: 'true', autocomplete: 'off', maxlength: 4000,
    placeholder, 'aria-label': placeholder,
  });
  const sendBtn = h('button', { class: 'btn primary', type: 'button', title: t('chat.send'), 'aria-label': t('chat.send'),
    onclick: () => send(input.value) }, icon('arrow'));
  const starters = h('div', { class: 'welcome' });
  const inputModes = h('div', { class: 'input-modes' });
  const mark = size => h('img', { src: '/static/icons/atlas.png', width: size, height: size, alt: '' });

  input.addEventListener('input', () => {
    try { if (draftKey) sessionStorage.setItem(draftKey, input.value); } catch (_) { /* storage off */ }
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
    return h('div', { class: ['chips', cls] }, items.map((s, i) => h('button', {
      class: 'chip', type: 'button', title: s, onclick: () => onPick(s, i),
    }, s)));
  }

  function understood(m) {
    const it = m.intent || {};

    const parts = [t(`chat.intent.${it.name}`) !== `chat.intent.${it.name}` ? t(`chat.intent.${it.name}`) : it.name];
    if (it.rule && it.rule !== parts[0]) parts.push(it.rule);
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
      [t('chat.d.cpu'), secs(d.cpu_s)], [pt ? 'Evidência' : 'Evidence', d.evidence === 'confirmed' ? (pt ? 'Confirmada' : 'Confirmed') : (pt ? 'Hipótese' : 'Hypothesis')],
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
          const r = await runJob('/api/chat/confirm', { token: a.token, lang: lang(), thread });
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
    if (d.working) parts.push(h('p', { text: pt
      ? d.working.read + ' páginas lidas em RAM · ' + d.working.relations + ' relações novas'
      : d.working.read + ' pages read in RAM · ' + d.working.relations + ' new relations' }));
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
        text: `${t(`chat.l.role.${c.role}`)} · ${c.domain}`,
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
    const status = L.conflicts?.length ? (pt ? 'Fontes divergentes' : 'Conflicting sources')
      : L.weak ? (pt ? 'Evidência limitada' : 'Limited evidence')
      : L.sources?.length ? (pt ? 'Relatado nas fontes' : 'Reported in sources')
      : (pt ? 'Informado por você' : 'User provided');
    const parts = [h('div', { class: 'lesson-head' },
      h('h3', { class: 'lesson-title', text: L.title }),
      h('div', { class: 'row lesson-badges' },
        badge(memory ? 'neutral' : 'info', memory ? t('chat.l.fromMemory', { d: day(L.studied) }) : t('chat.l.fromResearch'), memory ? 'memory' : 'globe'),
        badge(L.weak || L.conflicts?.length ? 'warning' : 'neutral', status, 'target')))];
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
          x.version ? 'v' + x.version : null, x.valid_until ? (pt ? 'Rever em ' : 'Review by ') + day(x.valid_until) : null,
          x.read ? (pt ? 'Consulta em ' : 'Read on ') + day(x.read) : null].filter(Boolean).join(' · ') }))))));
    }
    if (L.related && L.related.length) {
      parts.push(section(t('chat.l.also'), 'layers', h('ul', { class: 'lesson-related' }, L.related.map((x) => h('li', null,
        extLink(x.url, x.title), h('span', { class: 'meta', text: ` — ${x.domain}` }))))));
    }
    if (m.layout === 'steps') {
      const steps = parts.findIndex(part => part.querySelector('.lesson-steps'));
      if (steps > 0) parts.splice(1, 0, parts.splice(steps, 1)[0]);
    }
    if (m.layout === 'short' && parts.length > 2) {
      const rest = parts.splice(2);
      parts.push(h('details', { class: 'expanded-answer' },
        h('summary', { text: pt ? 'Ver detalhes e fontes' : 'Show details and sources' }), rest));
    }
    return h('article', { class: 'lesson', 'aria-label': L.title }, parts);
  }

  // ------------------------------------------------------------ research
  const following = new Set();
  const provider = name => ({duckduckgo: 'DuckDuckGo', wikipedia: pt ? 'Wikipédia' : 'Wikipedia',
    mslearn: 'Microsoft Learn', mwmbl: 'Mwmbl', crossref: 'Crossref', ibge: 'IBGE',
    github: 'GitHub', serverfault: 'Server Fault', stackoverflow: 'Stack Overflow',
    superuser: 'Super User', searxng: 'SearXNG'})[name] || name;
  const webMode = h('button', { class: 'web-mode', type: 'button', onclick: webSettings,
    title: pt ? 'Configurar a pesquisa na internet' : 'Web search settings' }, icon('globe'), 'Web');
  const webLabels = pt ? {ask:'Perguntar', allow:'Automática', deny:'Desligada'} :
    {ask:'Ask first', allow:'Automatic', deny:'Off'};
  const setWebMode = settings => {
    if (!alive) return;
    mount(webMode, icon(settings.internet === 'deny' ? 'lock' : 'globe'), 'Web · ' + webLabels[settings.internet]);
    webMode.dataset.mode = settings.internet;
  };
  async function webSettings() {
    try {
      const settings = await get('/api/research/settings');
      if (!alive) return;
      const select = h('select', { class: 'web-select', 'aria-label': t('knowledge.internet'), value: settings.internet },
        Object.entries(webLabels).map(([key, label]) => h('option', { value:key, text:label })));
      const sources = ['reference','mwmbl','ibge','crossref'].map(name => {
        const box = h('input', { type:'checkbox', checked:settings.engines[name], name });
        return { box, row:h('label', { class:'switch' }, box, t(`knowledge.engine.${name}`)) };
      });
      const body = h('div', { class:'stack web-settings' },
        h('label', null, t('knowledge.internet'), select),
        h('p', { text:pt ? 'No modo automático, o Atlas pode consultar a web quando a resposta local for insuficiente. Escolha Perguntar para revisar cada busca.' :
          'Automatic mode can use the web when local information is insufficient. Choose Ask first to review each search.' }),
        h('strong', { text:pt ? 'Fontes adicionais' : 'Additional sources' }), sources.map(s=>s.row),
        h('small', { text:pt ? 'Buscadores recebem palavras da consulta. As centrais oficiais recebem um tema ou uma visita à página. Você pode ajustar as outras fontes em Conhecimento.' :
          'Search providers receive query terms. Official help sites receive a topic or a page visit. Manage other providers in Knowledge.' }));
      const ok = await openDialog({ title:pt ? 'Pesquisa na web' : 'Web search', body, actions:[
        {label:t('common.cancel'), value:''}, {label:pt ? 'Salvar preferências' : 'Save preferences', value:'save', primary:true}] });
      if (!alive || ok !== 'save') return;
      const engines = Object.fromEntries(sources.map(({box}) => [box.name, box.checked]));
      setWebMode(await post('/api/research/settings', {internet:select.value, engines}));
      toast(pt ? 'Preferências de pesquisa salvas.' : 'Search preferences saved.', 'good');
    } catch (err) { toast(errorText(err), 'warning'); }
  }

  function webReport(report) {
    const direct = report.type === 'summary';
    return h('section', {class:'web-report'},
      h('div', {class:'web-kicker'}, icon('globe'),
        report.type === 'reference' ? (pt ? 'Documentação relacionada' : 'Related documentation') :
        report.type === 'abstract' ? (pt ? 'Resumo da fonte' : 'Source abstract') :
        direct ? (pt ? 'Síntese das fontes oficiais' : 'Summary of official sources') :
          (pt ? 'Trechos relevantes' : 'Relevant excerpts')),
      report.sections.map((s,i) => {
        const link = extLink(s.url, '['+(i+1)+'] '+s.host+' ↗');
        link.title = s.title;
        return h('section', {class:'web-finding'},
          h('div',{class:'web-heading'},h('strong',{text:s.label}),link),
          !s.points.length ? null : s.points.length === 1 ? h('p',{text:s.points[0]}) :
            h('ul',null,s.points.map(text => h('li',{text}))));
      }),
      report.note ? h('p',{class:'web-note',text:report.note}) : null);
  }

  function webActivity(m) {
    const log = m.web_activity;
    const state = pt ? {paused:'Busca em pausa',empty:'Sem resultados',unavailable:'Indisponível'} :
      {paused:'Search paused',empty:'No results',unavailable:'Unavailable'};
    const pages = log.pages === 1 ? (pt ? '1 página lida' : '1 page read') :
      log.pages + (pt ? ' páginas lidas' : ' pages read');
    return h('div', {class:'web-footer'},
      h('details',{class:'web-activity'},
        h('summary',{text:pages+(log.abstracts ? ' · '+log.abstracts+(pt ? ' resumo(s)' : ' abstract(s)') : '') +
          ' · '+num(log.elapsed,1)+' s'}),
        log.refined ? h('small',{text:pt ? 'A busca foi ampliada.' : 'Expanded search.'}) : null,
        log.providers.map(e=>h('div',null,h('span',{text:provider(e.provider)}),
          h('span',{text:state[e.state] || (e.count===1 ? (pt ? '1 referência' : '1 reference') :
            e.count+(pt ? ' referências' : ' references'))}))),
        log.unreadable ? h('small',{text:(pt ? 'Falhas de leitura · ' : 'Unreadable pages · ')+log.unreadable}) : null),
      m.web_query ? h('button',{type:'button',class:'web-more',
        onclick:()=>send((pt ? 'Investigue a fundo ' : 'Investigate further ')+m.web_query, true)},
        icon('search'), pt ? 'Investigar mais' : 'Dig deeper') : null,
      !log.pages || m.intent?.name === 'research_none' ? h('button',{type:'button',class:'web-more',onclick:webSettings},
        icon('globe'), pt ? 'Ajustar fontes' : 'Manage sources') : null);
  }

  function stageText(snap) {
    const st = snap.state === 'queued' ? 'queued' : (snap.stage || snap.state);
    if (st === 'refine') return (pt ? 'Tentando outras buscas · ' : 'Trying other searches · ') + provider(snap.detail);
    const generic = !snap.detail && ['search', 'read', 'follow'].includes(st);
    let text = generic ? t(`chat.r.stage.${st}0`) : t(`chat.r.stage.${st}`, { d: snap.detail || '' });
    if (snap.total && (st === 'read' || st === 'follow' || st === 'search')) text += ` (${snap.done}/${snap.total})`;
    return text;
  }

  // Hold the combined report only in this live view. Loading an old chat
  // must not silently rehydrate web excerpts from a completed research job.
  function followGroup(items, plan, quiet = false) {
    const answers = new Map();
    function collect(id, reply) {
      if (!plan || quiet || !alive) return;
      answers.set(id, reply);
      if (answers.size !== items.length) return;
      const sections = items.map(({ id, query }, i) => {
        const answer = answers.get(id);
        const available = answer?.lesson?.sources?.length || answer?.web_brief?.sections?.length;
        const urls = (answer?.lesson?.sources || []).map(s => '[' + s.n + '] ' + s.url).join('\n');
        const note = available ? answer.review || (answer.text + '\n' + urls) :
          (pt ? 'Nenhuma resposta com fonte disponível.' : 'No sourced answer available.');
        const warning = answer?.lesson?.weak || answer?.lesson?.conflicts?.length || answer?.evidence_status === 'limited' ?
          (pt ? 'Evidência limitada ou divergente.\n' : 'Limited or conflicting evidence.\n') : '';
        return '## ' + (i + 1) + '. ' + query + '\n' + warning + note;
      });
      const report = sections.join('\n\n---\n\n');
      const label = pt ? 'Relatório de pesquisa' : 'Research report';
      list.append(h('section', { class: 'cv-research' }, h('strong', { text: label + ' · ' + items.length }),
        h('p', { text: pt ? 'As referências são numeradas por consulta. Salve no Canvas para guardar os trechos.' :
          'Citations are numbered per question. Save in Canvas to keep the excerpts.' }),
        report.length <= 16000 ? h('button', { type: 'button', class: 'btn small primary',
          text: pt ? 'Abrir relatório no Canvas' : 'Open report in Canvas',
          onclick: () => canvas.open({ title: label, text: report }) }) :
          h('button', { type: 'button', class: 'btn small',
            text: pt ? 'Relatório extenso · Copiar texto completo' : 'Long report · Copy full text',
            onclick: () => copyText(report) })));
      scrollDown();
    }
    for (const item of items) follow(item.id, item.query, quiet, collect);
  }

  function follow(id, query, quiet, collect) {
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
      try { snap = await get('/api/research/'+id+'?thread='+thread); } catch (_) {
        el.remove(); following.delete(id); collect(id, null);
        if (!quiet || shown) add({role:'atlas', text:pt ? 'Perdi a conexão com a pesquisa. Tente novamente.' :
          'Lost connection to the search. Please try again.', intent:{name:'research_failed'}});
        return;
      }
      if (!alive) return;
      if (snap.state === 'done') {
        el.remove();
        following.delete(id);
        if (!quiet && snap.result) { add(snap.result); if (!snap.result.delayed) speak(snap.result.text, stop); }
        if (quiet && shown && snap.result) add(snap.result);
        collect(id, snap.result);
        ctx.poll();
        return;
      }
      if (snap.state === 'error') {
        el.remove();
        following.delete(id);
        collect(id, null);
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
    const shopping = !!a.shopping;
    const queries = acts.map((x) => (x.urls && x.urls.length ? x.urls.join(', ') : x.query)).filter(Boolean);
    const row = h('div', { class: 'row' });
    const card = h('div', { class: shopping ? 'consent catalogue-consent' : 'consent', role: 'group', 'aria-label': t('chat.r.consentTitle') },
      h('div', { class: 'consent-head' }, icon('globe'), h('strong', { text: shopping ? 'Consultar a KaBuM! agora?' : t('chat.r.consentTitle') })),
      h('p', { text: shopping ? 'A loja receberá apenas “' + queries[0] + '”. Seu orçamento fica aqui. A consulta não faz compras.' :
        t('chat.r.consentText', { q: queries.join(' · ') }) }),
      !shopping && !a.urls?.length ? h('button', {type:'button',class:'web-more',onclick:webSettings},
        icon('globe'), pt ? 'Escolher fontes' : 'Choose sources') : null, row);
    const lock = (on) => row.querySelectorAll('button').forEach((b) => { b.disabled = on; });
    const go = async (always) => {
      lock(true);
      try {
        const r = await post('/api/research/start', { token: a.token, always, thread });
        card.remove();
        if (always) { setWebMode({internet:'allow'}); toast(t('chat.r.allowed'), 'good', 7000); }
        followGroup(r.research || [], a.reason === 'investigation');
      } catch (e) {
        if (e && e.status === 404) { card.remove(); toast(t('chat.r.expired'), 'warning', 7000); return; }
        lock(false);
        toast(errorText(e), 'warning');
      }
    };
    const no = async () => {
      lock(true);
      try { const r = await runJob('/api/research/decline', { token: a.token, lang: lang(), thread }); card.remove(); add(r); } catch (e) {
        card.remove();
        if (!(e && e.status === 404)) toast(errorText(e), 'warning');
      }
    };
    row.append(
      h('button', { class: 'btn primary small', type: 'button', onclick: () => go(false) }, icon('search'), h('span', { text: shopping ? 'Comparar preços' : t('chat.r.now') })),
      ...(shopping || a.reason === 'proposal' ? [] : [h('button', { class: 'btn small', type: 'button', onclick: () => go(true) }, icon('check'), h('span', { text: t('chat.r.always') }))]),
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
      setTimeout(() => followGroup(acts.filter(x => x.research_id).map(x => ({ id: x.research_id, query: x.query })),
        a.reason === 'investigation', !live), 0);
      return null;
    }
    if (a.status === 'denied') return h('p', { class: 'muted', text: t('chat.r.denied') });
    return null;
  }

  function offlineVote(m) {
    const host = h('div', { class: 'row offline-feedback' });
    const button = (label, helpful) => h('button', { type: 'button', class: 'btn small', onclick: async () => {
      try {
        const r = await runJob('/api/library', { action: 'vote', id: m.references[0].id, query: m.vote_query, helpful });
        if (r.status !== 'voted') throw Error('Referência indisponível');
        mount(host, h('small', { text: helpful ? (pt ? 'Referência priorizada.' : 'Reference preferred.')
          : (pt ? 'Referência despriorizada para esta consulta.' : 'Lower priority for this query.') }));
      } catch (e) { toast(errorText(e), 'warning'); }
    } }, label);
    return mount(host, button(pt ? 'Ajudou' : 'Helpful', true), button(pt ? 'Não era isso' : 'Wrong result', false));
  }

  function fileGroup(files) {
    const card = file => {
      const source = h('pre', { class: 'file-source', tabindex: 0, text: file.content });
      source.hidden = true;
      const toggle = h('button', { type: 'button', class: 'btn small ghost',
        text: pt ? 'Ver conteúdo' : 'Preview', 'aria-expanded': 'false', onclick: () => {
          source.hidden = !source.hidden;
          toggle.setAttribute('aria-expanded', String(!source.hidden));
          toggle.textContent = source.hidden ? (pt ? 'Ver conteúdo' : 'Preview') : (pt ? 'Ocultar' : 'Hide');
          if (!source.hidden) source.scrollIntoView({ block: 'nearest' });
        } });
      const download = () => {
        // Only builder-controlled base names are downloadable. Never render an HTML preview.
        if (!/^[A-Za-z0-9-]+\.(?:html|py|js|ps1|txt|rs)$/.test(file.name)) return;
        const url = URL.createObjectURL(new Blob([file.content], { type: 'application/octet-stream' }));
        const a = h('a', { href: url, download: file.name });
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 30000);
      };
      return h('section', { class: 'file-card', 'aria-label': file.name },
        h('div', { class: 'file-head' },
          h('span', { class: 'file-tag', text: file.name.split('.').pop().toUpperCase() }),
          h('strong', { class: 'file-name', text: file.name }),
          h('div', { class: 'file-actions' }, toggle,
            h('button', { type: 'button', class: 'btn small ghost', text: 'Canvas',
              onclick: () => canvas.open({ title: file.name, text: file.content }) }),
            h('button', { type: 'button', class: 'btn small ghost', text: t('common.copy'),
              onclick: () => copyText(file.content) }),
            h('button', { type: 'button', class: 'btn small primary', text: pt ? 'Baixar' : 'Download',
              'aria-label': (pt ? 'Baixar ' : 'Download ') + file.name, onclick: download }))), source);
    };
    return h('div', { class: 'file-group' },
      h('div', { class: 'file-caption', text: pt ? 'Arquivos para revisão · Nenhum código foi executado' :
        'Files for review · No code was run' }), files.map(card));
  }

  function guideList(refs) {
    const checked = refs.some(r => typeof r.matched === 'boolean');
    return h('div', { class: 'doc-checks' },
      !checked ? h('span', { class: 'file-caption', text: pt ? 'Referências sugeridas · sem verificação ao vivo neste rascunho' :
        'Suggested references · no live check in this draft' }) : null,
      refs.map(ref => h('div', { class: 'doc-check' }, extLink(ref.url, ref.title + ' ↗'),
        checked ? h('small', { class: ref.matched ? 'matched' : null,
          text: ref.matched ? '✓ ' + ref.terms : (pt ? 'Não confirmado' : 'Unconfirmed') }) : null)));
  }

  async function feedback(m, correct, event) {
    const button = event.currentTarget;
    const row = button.closest('.chat-feedback');
    button.disabled = true;
    try {
      const body = { episode_id: m.details.episode_id, correct, thread };
      if (window.crypto?.randomUUID) body.event_id = crypto.randomUUID();
      await runJob('/api/feedback', body);
      row.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
      toast(pt ? 'Avaliação registrada.' : 'Feedback recorded.', 'good');
    } catch (e) { toast(errorText(e), 'warning'); }
    finally { button.disabled = false; }
  }

  function compareTime(m) {
    const e = m.evidence;
    const field = h('input', { type: 'datetime-local', required: true, step: 60,
      'aria-label': pt ? 'Horário da mudança' : 'Change time' });
    const form = h('form', { class: 'watch-compare', onsubmit: ev => {
      ev.preventDefault();
      if (!busy && field.value && field.checkValidity()) {
        send((pt ? 'Mudança em ' : 'Change at ') + field.value.replace('T', ' '), true);
      }
    } }, h('label', { class: 'profile-field' },
      (pt ? 'Quando a mudança entrou em vigor?' : 'When did the change take effect?') + ' · ' + e.zone, field),
      h('button', { type: 'submit', class: 'btn small', text: pt ? 'Comparar horários' : 'Compare times' }));
    return form;
  }

  const brl = cents => (cents / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  function productList(c) {
    return h('div', { class: 'prices' },
      h('p', { text: c.intro }),
      h('section', { class: 'price-list', 'aria-label': 'Produtos por preço' },
        h('div', { class: 'price-head' }, h('strong', { text: c.heading }), h('small', { text: 'KaBuM! · por preço' })),
        c.items.map((row, i) => h('div', { class: 'price-item' },
          h('span', { class: 'price-n', text: String(i + 1) }),
          h('div', { class: 'price-title' }, extLink(row.url, row.title),
            row.features?.length ? h('small', { text: row.features.join(' · ') }) : null),
          h('div', { class: 'price-amount' }, h('strong', { text: brl(row.cents) }),
            h('small', { text: row.cents === c.items[0].cents ? 'Menor preço' : '+ ' + brl(row.cents - c.items[0].cents) }))))),
      c.pick ? h('p', { class: 'tradeoff', text: c.pick }) : null,
      h('p', { text: c.tip }), h('small', { text: c.note }));
  }

  async function editMessage(original) {
    const field = h('textarea', { rows: 5, maxlength: 4000, class: 'rewrite-box',
      'aria-label': pt ? 'Texto da mensagem' : 'Message text', value: original });
    const ok = await openDialog({ title: pt ? 'Editar mensagem' : 'Edit message',
      body: h('div', { class: 'stack' }, field, h('small', { text: pt ?
        'A revisão será enviada como uma nova mensagem. O texto original continuará no histórico.' :
        'This sends a new message and keeps the original in your history.' })),
      actions: [{ label: t('common.cancel'), value: '' },
        { label: pt ? 'Enviar revisão' : 'Send revision', value: 'send', primary: true }] });
    if (ok === 'send' && alive && field.value.trim()) {
      if (busy) return toast(pt ? 'Aguarde a resposta atual.' : 'Wait for the current reply.', 'warning');
      await send(field.value, true);
    }
  }

  function bubble(m, live, original = null) {
    const mine = m.role === 'user';
    if (mine) {
      const label = pt ? 'Editar mensagem' : 'Edit message';
      return h('div', { class: 'msg user' }, h('div', { class: 'bubble' }, h('p', { text: m.text })),
        h('button', { class: 'tool-copy edit-message', type: 'button', title: label,
          'aria-label': label, onclick: () => editMessage(m.text) }, icon('edit')));
    }
    const job = m.actions?.length === 1 && m.actions[0];
    if (m.intent?.name === 'research' && job && !job.shopping && job.reason !== 'investigation' &&
        ['running','consent'].includes(job.status)) {
      const row = researchRow(m,live);
      if (row) return h('div', {class:'msg atlas ask-web'}, h('div',{class:'avatar'},mark(32)),h('div',{class:'bubble'},row));
      if (job.status === 'running' || !live) return h('div',{class:'msg auto-launch',hidden:true});
    }
    const missedWeb = !live && !m.web_activity && ['research_none','research_failed'].includes(m.intent?.name);
    const oldFailure = !live && original && (missedWeb || (m.intent?.name === 'unknown' && m.text?.includes('Não entendi esse pedido')));
    if (oldFailure) return h('div', { class: 'msg atlas past-miss' },
      h('div', { class: 'avatar' }, mark(32)), h('div', { class: 'bubble' },
        h('p', { text: missedWeb ? (pt ? 'A busca anterior ficou sem resposta.' : 'The earlier search was inconclusive.') :
          'Essa pergunta ficou sem resposta na versão anterior. Quer tentar outra vez?' }),
        missedWeb ? h('button', {type:'button', class:'btn small primary repeat-search',
          onclick:()=>send(original,true)},icon('globe'),pt ? 'Pesquisar novamente' : 'Search again') : null,
        h('button', { type: 'button', class: 'btn small retry-original', onclick: () => editMessage(original) },
          icon('refresh'), pt ? 'Revisar e tentar de novo' : 'Edit and retry'),
        h('details', { class: 'old-answer' }, h('summary', { text: pt ? 'Ver resposta anterior' : 'Show earlier answer' }), h('p', { text: m.text }))));
    const lines = m.lesson ? String(m.note || '').split('\n').filter(Boolean) : String(m.text || '').split('\n');
    const body = h('div', { class: ['bubble', m.goal && 'goal-summary', m.lesson && 'has-lesson', m.files?.length && 'with-files'] },
      m.saved && m.card ? h('p', { text: pt ? 'Objetivo salvo.' : 'Goal saved.' }) : null,
      m.card ? goalView(m.card, pt, true) : m.comparison ? productList(m.comparison) :
        m.web_brief ? webReport(m.web_brief) :
        m.note_draft ? h('section', { class: 'letter' }, h('small', { text: m.note_draft }), h('p', { text: m.text })) :
        lines.map((line) => h('p', { class: line.startsWith('• ') ? 'li' : null, text: line })),
      live && m.evidence?.limit_at && !m.evidence.reported ? compareTime(m) : null,
      m.more_changes ? h('button', { type: 'button', class: 'btn small',
        onclick: () => send((pt ? 'Mostre a meta ' : 'Show goal ') + m.goal.id),
        text: pt ? 'Carregar mais mudanças' : 'Load more changes' }) : null,
      m.delayed ? h('small', { text: (pt ? 'Pesquisa do pedido ' : 'Research for request ') + m.in_reply_to }) : null,
      m.lesson ? lessonCard(m) : null,
      m.web_activity ? webActivity(m) : null,
      m.review ? h('details', { class: 'cv-research' },
        h('summary', { text: pt ? 'Conferir trechos e fontes' : 'Check passages and sources' }),
        h('p', { text: m.review }),
        h('button', { type: 'button', class: 'btn small', text: pt ? 'Revisar no Canvas' : 'Review in Canvas',
          onclick: () => canvas.open({ title: m.lesson.title, text: m.review }) })) : null,
      m.files?.length ? fileGroup(m.files) : null,
      m.guides?.length ? guideList(m.guides) : null,
      m.references ? h('div', { class: 'offline-cites' }, m.references.map(r =>
        h('a', { href: 'https://pt.wikipedia.org/?curid=' + Number(r.id), target: '_blank',
          rel: 'noopener noreferrer' }, icon('book'), r.title + ' ↗')),
        h('a', { href: 'https://creativecommons.org/licenses/by-sa/4.0/', target: '_blank',
          rel: 'noopener noreferrer', text: 'CC BY-SA 4.0 ↗' })) : null,
      m.review && !m.lesson ? h('a', { class: 'btn small', href: '#/library', text: pt ? 'Resolver na Biblioteca' : 'Review in Library' }) : null,
      m.vote_query && m.references?.length ? offlineVote(m) : null,
      researchRow(m, live),
      m.lesson ? howLearned(m) : null,
      m.lesson && !m.delayed ? lessonFeedback() : null,
      m.program ? codeBlock(m.program) : null,
      m.explanation ? h('p', { class: 'chat-expl', text: m.explanation }) : null,
      m.catalogue?.length ? chips(m.catalogue, 'chat-options', (_, i) =>
        send((pt ? 'Grupo #' : 'Group #') + (i + 1) + (pt ? ' da resposta #' : ' from answer #') + m.answer_id)) :
        chips(m.options, m.intent && m.intent.name === 'lesson_error' ? 'chat-reasons' : 'chat-options',
          s => m.goal || m.intent?.name === 'clarify' ? insert(s) : send(s)),
      actionRow(m),
      m.feedback && m.details?.episode_id ? h('div', { class: 'row chat-feedback' },
        h('button', { class: 'btn small', type: 'button', onclick: e => feedback(m, true, e) }, icon('check'), t('chat.right')),
        h('button', { class: 'btn small', type: 'button', onclick: e => feedback(m, false, e) }, icon('x'), t('chat.wrong'))) : null,
      chips(m.suggestions, 'chat-suggestions', (s) => {
        if (m.intent?.name === 'shopping' || m.intent?.name === 'draft') return send(s, true);
        insert(s);
      }),
      m.has_answer && m.answer_id ? chips([pt ? 'Por quê?' : 'Why?'], 'chat-options', async () => {
        try {
          const r = await runJob('/api/chat', { answer_id: m.answer_id, thread, lang: lang() });
          if (alive) await openDialog({ title: pt ? 'Prova' : 'Proof', body: h('div', { class: 'chat-expl', text: r.text }),
            actions: [{ label: t('common.close'), value: '' }] });
        } catch (e) { toast(errorText(e), 'warning'); }
      }) : null,
      details(m),
      h('div', { class: 'message-tools' },
        m.text && !m.files?.length && !m.actions?.length && m.intent?.name !== 'unknown' ? h('button', { type: 'button', class: 'tool-copy', title: pt ? 'Editar no Canvas' : 'Edit in Canvas',
          onclick: () => canvas.open({ text: m.text, title: m.lesson?.title || '' }) }, icon('edit'), 'Canvas') : null,
        h('button', { class: 'tool-copy', type: 'button', title: pt ? 'Copiar resposta' : 'Copy answer',
          'aria-label': pt ? 'Copiar resposta' : 'Copy answer', onclick: async () => {
            try { await navigator.clipboard.writeText(m.text || ''); toast(pt ? 'Resposta copiada' : 'Answer copied', 'good'); }
            catch (e) { toast(errorText(e), 'warning'); }
          } }, icon('copy')),
        original && !m.actions?.length ? h('button', { class: 'tool-copy', type: 'button',
          title: pt ? 'Revisar pedido' : 'Revise request', 'aria-label': pt ? 'Revisar pedido' : 'Revise request',
          onclick: () => editMessage(original) }, icon('refresh')) : null,
        m.intent?.rule ? h('details', { class: 'trace-note' },
          h('summary', { title: pt ? 'Como o Atlas interpretou' : 'How Atlas interpreted this', 'aria-label': pt ? 'Detalhes da resposta' : 'Response details' },
            icon('info')), understood(m)) : null));
    return h('div', { class: 'msg atlas' }, h('div', { class: 'avatar' }, mark(32)), body);
  }

  function add(m) {
    if (!alive) return;
    if (m.role === 'user') list.querySelectorAll('.catalogue-consent').forEach(el => el.remove());
    if (m.lesson && !m.delayed) list.querySelectorAll('.lesson-feedback').forEach((el) => el.remove());
    list.querySelectorAll('.watch-compare').forEach(el => el.remove());
    const item = bubble(m, true, m.role !== 'user' && !m.delayed ? sent[sent.length - 1] : null);
    const nearEnd = list.scrollHeight - list.clientHeight - list.scrollTop < 120;
    list.append(item);
    starters.hidden = true;
    root.classList.remove('is-empty');
    if (m.role === 'user' || nearEnd || !m.delayed) {
      scrollDown();
      if (m.role !== 'user') {
        const gap = item.getBoundingClientRect().top - list.getBoundingClientRect().top;
        if (gap < 12) list.scrollTop += gap - 12;
      }
    }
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
      if (a.kind === 'navigate') setTimeout(() => { if (alive) ctx.go(a.target); }, 700);
      if (a.kind === 'consolidate') {
        try {
          await post('/api/consolidate', {});
          toast(t('chat.consolidating'), 'info');
          ctx.poll();
        } catch (e) { toast(errorText(e), 'warning'); }
      }
    }
  }

  async function send(text, keepDraft = false) {
    text = String(text || '').trim();
    if (!text || busy || !alive) return;
    busy = true;
    sendBtn.disabled = true;
    if (!keepDraft) {
      input.value = '';
      try { if (draftKey) sessionStorage.removeItem(draftKey); } catch (_) { /* storage off */ }
      autosize();
    }
    sent.push(text);
    recall = -1;
    add({ role: 'user', text });
    const wait = thinking(t('chat.thinking'));
    try {
      const reply = await runJob('/api/chat', { message: text, lang: lang(), thread });
      wait.remove();
      if (!alive) return;
      add(reply);
      if (reply.goal || reply.goals) notices();
      speak(reply.text, stop);
      await clientActions(reply);
      ctx.refreshChats();
    } catch (e) {
      wait.remove();
      add({ role: 'atlas', text: errorText(e), intent: { name: 'error' } });
    } finally {
      busy = false;
      sendBtn.disabled = false;
      if (alive && !document.activeElement?.closest('.find-chat,dialog')) input.focus();
      ctx.poll();
    }
  }

  // -------------------------------------------------------------- dialogs
  async function toolsMenu() {
    const options = pt ? [
      ['Página HTML', 'Crie um portfólio em HTML com o título "Meus projetos", tema escuro e contato.'],
      ['Script para Intune', 'Crie um script de manutenção do Windows 11 para remediação no Intune.'],
      ['Plano de estudos', 'Faça um plano de estudos sobre fotossíntese em 3 dias offline.'],
      ['Conversor em Python', 'Crie um script em Python para converter CSV em JSON sem linhas duplicadas.'],
    ] : [
      ['HTML page', 'Build an HTML portfolio titled "My work" with a dark theme and contact.'],
      ['Intune script', 'Create a Windows 11 maintenance script for Intune remediation.'],
      ['Study plan', 'Make an offline study plan about fotossíntese in 3 days.'],
      ['Python converter', 'Create a Python script to convert CSV to JSON without duplicates.'],
    ];
    const topics = pt ? ['Qual é a tecnologia?', 'Quais são os limites?', 'Que alternativas existem?'] :
      ['What is the technology?', 'What are its limits?', 'Which alternatives exist?'];
    const inputs = topics.map((label, i) => h('input', { type: 'text', maxlength: 180,
      placeholder: label, 'aria-label': (pt ? 'Consulta ' : 'Question ') + (i + 1) }));
    const title = pt ? 'Pesquisa avançada' : 'Advanced research';
    const body = h('div', { class: 'cv-history' },
      h('p', { text: pt ? 'Escreva até três consultas públicas. Revise o plano no chat antes de enviar para pesquisa na web.' :
        'Enter up to three public queries. Review the plan in chat before submitting for web research.' }),
      inputs.map((el, i) => h('label', { class: 'profile-field' }, (pt ? 'Consulta ' : 'Question ') + (i+1), el)),
      h('strong', { text: pt ? 'Outros exemplos para o chat' : 'More examples for chat' }),
      h('div', { class: 'cv-row cv-apply' }, options.map(([label], i) =>
        h('button', { class: 'btn small', type: 'button', text: label,
          onclick: e => e.target.closest('dialog').close('ex' + i) }))));
    const choice = await openDialog({ title, body, actions: [
      { label: t('common.cancel'), value: '' },
      { label: pt ? 'Montar plano' : 'Build plan', value: 'plan', primary: true }] });
    if (!choice || !alive) return;
    const list = inputs.map(el => el.value.trim()).filter(Boolean);
    if (choice === 'plan' && !list.length) {
      toast(pt ? 'Digite pelo menos uma consulta.' : 'Enter at least one question.', 'warning');
      return;
    }
    const prompt = choice === 'plan' ? (pt ? 'investigar: ' : 'investigate: ') + list.join(' | ') : options[Number(choice.slice(2))][1];
    if (!input.value.trim() || await confirmDialog({ title, text: pt ? 'Substituir a mensagem em edição?' : 'Replace the current message?',
      confirm: pt ? 'Substituir' : 'Replace' })) insert(prompt);
  }

  async function showSkills() {
    let data;
    try { data = await get('/api/chat/skills?thread=' + thread); } catch (e) { toast(errorText(e), 'warning'); return; }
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

  async function showGoals(startNew = false) {
    const title = pt ? 'Objetivos' : 'Goals';
    const body = h('div', { class: 'stack goal-list', 'aria-live': 'polite' });
    const create = h('button', { class: 'btn primary', type: 'button', onclick: async () => {
      const target = h('input', { type: 'text', maxlength: 100, required: true });
      const deadline = h('input', { type: 'time', required: true });
      const minutes = h('input', { type: 'number', min: 1, max: 9999, value: 120 });
      const result = await openDialog({ title: pt ? 'Novo objetivo' : 'New goal',
        body: h('div', { class: 'stack' },
          h('label', { class: 'profile-field' }, pt ? 'Grupo de equipamentos' : 'Device group', target),
          h('label', { class: 'profile-field' }, pt ? 'Prazo de hoje' : 'Deadline today', deadline),
          h('label', { class: 'profile-field' }, pt ? 'Minutos sem sincronizar' : 'Minutes without sync', minutes),
          h('p', { class: 'muted', text: pt ? 'Somente leitura. É preciso ter uma fonte autorizada.' :
            'Read only. An authorised source is required.' })),
        actions: [{ label: t('common.cancel'), value: '' }, { label: t('chat.save'), value: 'save', primary: true }] });
      if (result !== 'save') return;
      const group = target.value.trim();
      if (!group || !deadline.value || !minutes.value || !minutes.checkValidity() || /[?!.,;]/.test(group)) {
        toast(pt ? 'Revise o grupo, o prazo e a duração.' : 'Check the group, deadline and duration.', 'warning');
        return;
      }
      body.closest('dialog').close();
      await send(pt ? 'Acompanhe o grupo ' + group + ' até ' + deadline.value +
        '. Avise após ' + minutes.value + ' minutos sem sincronizar. Somente leitura.' :
        'Monitor group ' + group + ' until ' + deadline.value + '. Alert after ' +
        minutes.value + ' minutes without syncing. Read only.');
    } }, icon('target'), pt ? 'Novo objetivo' : 'New goal');
    let filter = 'all';
    const area = h('div', { class: 'stack goal-results' });
    const query = h('input', { type: 'search', 'aria-label': pt ? 'Filtrar objetivos' : 'Filter goals',
      placeholder: pt ? 'Buscar por grupo ou número' : 'Find group or number' });
    const bar = h('div', { class: 'goal-tools' }, query, create);
    const tabs = h('div', { class: 'watch-tabs', role: 'group', 'aria-label': pt ? 'Exibição' : 'View' });
    mount(body, bar, tabs, area);
    const loadGoals = async (params = {}) => {
      try {
        const data = await runJob('/api/goals', { ...params, lang: lang() });
        if (!alive) return;
        notices();
        const cards = data.goals.map((g) => {
          const button = (label, action) => h('button', { class: 'btn small', type: 'button',
            onclick: async (event) => {
              const control = event.currentTarget;
              const args = { action, id: g.id, revision: g.revision };
              if (action === 'cancel' && !await confirmDialog({ title, text: pt ?
                'Cancelar o acompanhamento?' : 'Cancel monitoring?', confirm: pt ? 'Cancelar meta' : 'Cancel goal', danger: true })) return;
              if (action === 'edit') {
                const deadline = h('input', { type: 'text', placeholder: '18:30', maxlength: 60 });
                const duration = h('input', { type: 'number', min: 1, max: 525600 });
                const edited = await openDialog({ title: label, body: h('div', { class: 'stack' },
                  h('label', { class: 'profile-field' }, (pt ? 'Prazo em ' : 'Deadline in ') + g.zone, deadline),
                  h('label', { class: 'profile-field' }, pt ? 'Limite em minutos' : 'Threshold in minutes', duration)),
                  actions: [{ label: t('common.cancel'), value: '' }, { label: t('chat.save'), value: 'ok', primary: true }] });
                if (!edited) return;
                args.deadline = deadline.value.trim();
                if (duration.value) args.seconds = Number(duration.value) * 60;
              }
              control.disabled = true;
              await loadGoals(args);
              if (control?.isConnected) control.disabled = false;
            } }, label);
          const closed = ['completed', 'expired', 'cancelled'].includes(g.state);
          const card = h('article', { class: 'goal-entry' },
            goalView(g.card, pt),
            !closed && h('div', { class: 'row watch-actions' },
              g.state === 'active' ? button(pt ? 'Pausar' : 'Pause', 'pause') : null,
              ['blocked', 'paused', 'failed'].includes(g.state) ? button(pt ? 'Retomar' : 'Resume', 'resume') : null,
              !closed ? button(pt ? 'Editar' : 'Edit', 'edit') : null,
              button(pt ? 'Cancelar meta' : 'Cancel goal', 'cancel')));
          return { card, closed, name: '#' + g.id + ' ' + g.card.target + ' ' + term(g.state, pt) };
        });
        const fold = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
        const apply = () => {
          const q = fold(query.value.trim());
          const visible = cards.filter(c => (filter === 'all' || c.closed === (filter === 'past')) && fold(c.name).includes(q));
          for (const tab of tabs.children) tab.setAttribute('aria-pressed', String(tab.value === filter));
          const none = cards.length ? (pt ? 'Nenhum resultado.' : 'No matches.') :
            (pt ? 'Crie um objetivo para acompanhar um grupo. Informe o prazo e o tempo sem sincronizar que deve gerar um alerta.' :
              'Create a goal to track a group. Enter a deadline and the sync delay that should trigger an alert.');
          mount(area, visible.length ? visible.map(c => c.card) : h('p', { class: 'muted watch-empty', text: none }));
        };
        const tab = (key, label) => h('button', { type: 'button', value: key, text: label,
          onclick: () => { filter = key; apply(); } });
        query.oninput = apply;
        query.hidden = tabs.hidden = !cards.length;
        mount(tabs, tab('all', pt ? 'Todos' : 'All'), tab('open', pt ? 'Em aberto' : 'Open'),
          tab('past', pt ? 'Encerrados' : 'Closed'));
        apply();
      } catch (e) {
        toast(errorText(e), 'warning');
        if (params.action) await loadGoals();
      }
    };
    await loadGoals();
    if (!alive) return;
    const dialog = openDialog({ title, body, actions: [{ label: t('common.close'), value: '' }] });
    if (startNew === true) create.click();
    await dialog;
  }

  async function showSettings() {
    let cfg;
    try { cfg = (await get('/api/brain')).profile; } catch (e) { toast(errorText(e), 'warning'); return; }
    const select = (id, values) => h('select', { id, value: cfg[id] },
      values.map(([key, a, b]) => h('option', { value: key, text: pt ? a : b })));
    const name = h('input', { value: cfg.name || '', maxlength: 40 });
    const formality = select('formality', [['neutral','Neutro','Neutral'],['formal','Formal','Formal'],['informal','Informal','Informal']]);
    const channel = select('channel', [['lab','Atlas Lab','Atlas Lab'],['silent','Silencioso','Silent']]);
    const interruptions = select('interruptions', [['changes','Mudanças','Changes'],['alerts','Só alertas','Alerts only'],['none','Nenhuma','None']]);
    const quiet = h('input', { value: cfg.quiet || '', placeholder: '22:00-07:00', maxlength: 11 });
    const zone = h('input', { value: cfg.zone || 'America/Sao_Paulo', maxlength: 64 });
    const tone = select('voice', [['direct','Direto','Direct'],['teacher','Didático','Teacher'],['analyst','Analista','Analyst'],
      ['playful','Bem-humorado','Playful'],['grumpy','Ranzinza','Grumpy']]);
    const level = select('level', [['auto','Automático','Auto'],['beginner','Iniciante','Beginner'],['expert','Especialista','Expert']]);
    const format = select('format', [['auto','Automático','Auto'],['short','Resumido','Brief'],['steps','Passos primeiro','Steps first']]);
    const interests = h('input', { type: 'text', value: cfg.interests, id: 'interests', maxlength: 300,
      placeholder: pt ? 'Ex. infraestrutura, automação' : 'e.g. infrastructure, automation' });
    const speech = h('input', { type: 'checkbox', role: 'switch', checked: voiceOn() });
    const voices = 'speechSynthesis' in window ? speechSynthesis.getVoices()
      .filter(v => v.localService && v.lang.startsWith(pt ? 'pt' : 'en')) : [];
    let currentVoice = '';
    try { currentVoice = localStorage.getItem('atlas-local-voice-id') || ''; } catch (_) { /* optional */ }
    const speaker = h('select', { value: currentVoice },
      h('option', { value: '', text: pt ? 'Automática no dispositivo' : 'Automatic on device' }),
      voices.map(v => h('option', { value: v.voiceURI, text: v.name + ' · ' + v.lang })));
    const reset = h('input', { type: 'checkbox' });
    const topics = h('input', { type: 'checkbox', role: 'switch', checked: cfg.topic_learning !== false });
    const evidence = h('input', { type: 'checkbox', role: 'switch', checked: !!cfg.evidence_cache, disabled: !topics.checked });
    topics.addEventListener('change', () => { evidence.disabled = !topics.checked; if (!topics.checked) evidence.checked = false; });
    const field = (el, title) => h('label', { class: 'profile-field' }, title, el);
    const body = h('div', { class: 'stack' },
      h('div', { class: 'grid-2' }, field(tone, pt ? 'Personalidade' : 'Personality'),
        field(level, pt ? 'Nível técnico' : 'Technical level')),
      field(format, pt ? 'Formato da resposta' : 'Response format'),
      h('div', { class: 'grid-2' }, field(name, pt ? 'Nome preferido' : 'Preferred name'),
        field(formality, pt ? 'Formalidade' : 'Formality'), field(channel, pt ? 'Canal' : 'Channel'),
        field(interruptions, pt ? 'Interrupções' : 'Interruptions'),
        field(quiet, pt ? 'Horário de silêncio' : 'Quiet hours'), field(zone, pt ? 'Fuso dos novos objetivos' : 'New goal time zone')),
      h('button', { class: 'btn small', type: 'button', onclick: () => {
        const url = URL.createObjectURL(new Blob([JSON.stringify(cfg, null, 2)], { type: 'application/json' }));
        h('a', { href: url, download: 'atlas-preferences.json' }).click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } }, pt ? 'Exportar preferências salvas' : 'Export saved preferences'),
      field(interests, pt ? 'Interesses separados por vírgula' : 'Interests separated by commas'),
      h('p', { class: 'muted', text: pt
        ? 'O Atlas prioriza esses temas. No modo automático, diga “sou iniciante” ou “prefiro respostas curtas” para ajustar o estilo.'
        : 'Atlas prioritizes these topics. In auto mode, say “I am a beginner” or “I prefer short answers” to adjust the style.' }),
      h('label', { class: 'switch' }, topics, pt ? 'Aprender temas das minhas conversas' : 'Learn topics from my conversations'),
      h('label', { class: 'switch' }, evidence, pt ? 'Guardar trechos de fontes públicas relevantes (30 dias)' : 'Keep relevant public source excerpts (30 days)'),
      h('p', { class: 'muted', text: pt ? 'Desligar a memória seletiva apaga os trechos guardados. Não inclua dados confidenciais. Desligar temas também apaga as pontuações.' : 'Disabling selective memory deletes saved excerpts. Do not include confidential data. Disabling topic learning also clears scores.' }),
      h('label', { class: 'switch' }, speech, t('chat.voiceLabel')),
      field(speaker, pt ? 'Voz local' : 'Local voice'),
      !voices.length ? h('p', { class: 'muted', text: pt ? 'Sem voz local disponível. O texto continua ativo.' : 'No local voice available. Text remains available.' }) : null,
      h('label', { class: 'switch' }, reset, pt ? 'Esquecer preferências aprendidas' : 'Reset learned preferences'));
    const value = await openDialog({ title: t('chat.settings'), body, actions: [
      { label: t('common.cancel'), value: 'cancel' }, { label: t('chat.save'), value: 'save', primary: true }] });
    if (value !== 'save') return;
    try {
      await runJob('/api/profile', { voice: tone.value, level: level.value, format: format.value,
        name: name.value, formality: formality.value, channel: channel.value, quiet: quiet.value,
        zone: zone.value, interruptions: interruptions.value, interests: interests.value, topic_learning: topics.checked, evidence_cache: evidence.checked, reset: reset.checked });
      if (!speech.checked) stopAudio();
      try { localStorage.setItem('atlas-local-voice-id', speaker.value); localStorage.setItem(VOICE_KEY, speech.checked ? '1' : '0'); } catch (_) { /* optional */ }
      toast(t('chat.saved'), 'good');
    } catch (e) { toast(errorText(e), 'warning', 7000); }
  }

  async function clearChat() {
    if (!(await confirmDialog({ title: t('chat.clear'), text: t('chat.clearText'), confirm: t('chat.clear'), danger: true }))) return;
    try {
      await runJob('/api/chat/clear', { thread });
      canvas.clear(session);
      sent.length = 0;
      input.value = '';
      try { if (draftKey) sessionStorage.removeItem(draftKey); } catch (_) { /* storage off */ }
      root.classList.add('is-empty');
      ctx.refreshChats(true);
      mount(list);
      starters.hidden = false;
    } catch (e) { toast(errorText(e), 'warning'); }
  }

  // --------------------------------------------------------------- layout
  const action = (i, label, onClick, full = false) => h('button', { class: 'action-link', type: 'button',
    onclick: onClick, title: label, 'aria-label': label }, icon(i), full && h('span', { text: label }));
  const trigger = action('edit', 'Canvas', canvas.toggle, true);
  trigger.classList.add('canvas-trigger');
  mount(actions, trigger, action('target', pt ? 'Objetivos' : 'Goals', showGoals, true), action('layers', t('chat.skillsButton'), showSkills),
    action('archive', t('chat.clear'), clearChat), action('user', t('chat.settings'), showSettings, true));
  const picks = pt ? [
    ['edit', 'Abrir Canvas', 'Escrever e revisar um documento', () => canvas.open(null, 'review')],
    ['gate', 'Comparar opções', 'Testar pesos e critérios', () => canvas.open(null, 'compare')],
    ['cpu', 'Desenvolver em Rust', 'Gerar estruturas com JSON', () => canvas.open(null, 'rust')],
    ['spark', 'Escrever e-mail', 'Ajustar o tom e o tamanho', 'Escreva um e-mail pedindo orçamento para 12 notebooks'],
    ['search', 'Comparar preços', 'Pesquisar modelos e ofertas', 'Quais TVs 4K de 50 polegadas têm bom custo-benefício?'],
    ['book', 'Dossiê local', 'Cruzar notas e referências', () => canvas.open(null, 'dossier')]
  ] : [
    ['edit', 'Open Canvas', 'Write and review a document', () => canvas.open(null, 'review')],
    ['gate', 'Compare options', 'Test weights and criteria', () => canvas.open(null, 'compare')],
    ['cpu', 'Develop in Rust', 'Generate structs from JSON', () => canvas.open(null, 'rust')],
    ['target', 'Monitor a group', 'Set a deadline and sync alerts', null],
    ['spark', 'Teach a rule', 'Explore facts and see the proof', 'logic: Every project requires a licence.'],
    ['book', 'Local dossier', 'Cross-check notes and references', () => canvas.open(null, 'dossier')]
  ];
  const insert = text => {
    input.value = text;
    input.dispatchEvent(new Event('input'));
    input.focus();
  };
  mount(starters, h('div', { class: 'welcome-hero' },
    mark(60),
    h('h2', { text: pt ? 'O que vamos explorar?' : 'What shall we explore?' }),
    h('p', { text: pt ? 'Investigue uma ideia, compare alternativas ou trabalhe em um texto no Canvas.' : 'Investigate an idea, compare options or work on a draft in Canvas.' })),
    h('div', { class: 'picks' }, picks.map(([i,title,desc,example]) =>
      h('button', { type: 'button', class: 'pick', onclick: typeof example === 'function' ? example : () => example ? insert(example) : showGoals(true) },
        h('span', { class: 'pick-icon' }, icon(i)), h('span', null, h('strong', { text: title }), h('small', { text: desc }))))));
  const mode = (i, label, prefix) => h('button', { class: 'mode', type: 'button', onclick: () =>
    insert(prefix + input.value.replace(/^(?:offline: |pesquise |research |lógica: |logic: )/i, '')) }, icon(i), label);
  mount(inputModes, mode('book', 'Offline', 'offline: '), mode('globe', pt ? 'Pesquisar' : 'Research', pt ? 'Pesquise ' : 'Research '),
    mode('cpu', pt ? 'Lógica' : 'Logic', pt ? 'lógica: ' : 'logic: '),
    h('button', { class: 'mode', type: 'button', onclick: toolsMenu,
      title: pt ? 'Pesquisa avançada e exemplos' : 'Advanced research and examples' },
      icon('layers'), pt ? 'Ferramentas' : 'Tools'), voice, stop);
  root.classList.add('is-empty');
  const pulse = h('button', { class: 'watch-pulse', type: 'button', hidden: true, onclick: showGoals });
  mount(root, h('section', { class: 'card chat' }, pulse, list, starters,
    h('div', { class: 'composer-area' },
      h('div', { class: 'composer' }, input, h('div', { class: 'compose-bottom' }, inputModes, sendBtn)),
      h('div', { class: 'chat-foot web-options' }, webMode, h('span',{text:pt ?
        'Memória local  ·  Enter envia  ·  Shift + Enter quebra a linha' :
        'Local memory  ·  Enter to send  ·  Shift + Enter for a new line'})))), canvas.panel);
  get('/api/research/settings').then(setWebMode).catch(()=>{});
  (async () => {
    try {
      const data = await get('/api/chat/history?limit=300&thread=' + thread);
      if (!alive) return;
      session = data.ui_session;
      notices();
      if (session) {
        draftKey = 'atlas-chat-draft-' + session + '-' + thread;
        try { if (!input.value) input.value = sessionStorage.getItem(draftKey) || ''; } catch (_) { /* optional */ }
        autosize();
      }
      const msgs = data.messages || [];
      const lastLesson = msgs.map((m) => !!m.lesson).lastIndexOf(true);
      const questions = new Map(msgs.filter(m=>m.role === 'user' && m.turn != null).map(m=>[m.turn,m.text]));
      msgs.forEach((m, i) => {
        const previous = msgs[i - 1];
        const el = bubble(m, false, questions.get(m.in_reply_to) || (previous?.role === 'user' ? previous.text : null));
        if (i !== lastLesson) el.querySelectorAll('.lesson-feedback').forEach((x) => x.remove());
        list.append(el);
        sent.push(m.role === 'user' ? m.text : null);
      });
      for (let i = sent.length - 1; i >= 0; i -= 1) if (sent[i] === null) sent.splice(i, 1);
      starters.hidden = msgs.length > 0;
      root.classList.toggle('is-empty', !msgs.length && !sent.length);
      scrollDown();
      ctx.reveal?.();
    } catch (e) {
      toast(errorText(e), 'warning');
    }
  })();
  autosize();
  input.focus();

  let checking = false, refreshAgain = false;
  const notices = async () => {
    if (!alive || !session || document.hidden) return;
    if (checking) { refreshAgain = true; return; }
    checking = true;
    try {
      const query = noticesBySession.has(session) ? 'after=' + noticesBySession.get(session) : 'boot=1';
      const events = await get('/api/notifications?' + query);
      if (!alive || events.ui_session !== session) return;
      const s = events.overview;
      if (s) {
        pulse.hidden = !(s.active || s.pending || s.paused);
        const parts = [];
        if (s.active) parts.push((pt ? 'Ativos ' : 'Active ') + s.active);
        if (s.paused) parts.push((pt ? 'Em pausa ' : 'Paused ') + s.paused);
        if (s.pending) parts.push((pt ? 'Atenção ' : 'Check ') + s.pending);
        if (s.alerts) parts.push((pt ? 'Alertas ' : 'Alerts ') + s.alerts);
        mount(pulse, icon(s.alerts || s.pending ? 'alert' : 'target'), h('strong', { text: parts.join('  ·  ') }),
          s.next ? h('span', { text: (pt ? 'Próxima coleta ' : 'Next check ') + localTime(s.next, s.zone, pt) }) : null,
          icon('chevron'));
      }
      if (events.items.length && noticesBySession.has(session)) {
        const latest = events.items[events.items.length - 1];
        const label = { alert: 'Alerta', recovery: 'Recuperação', completed: 'Concluído', expired: 'Expirado' };
        const count = events.items.length;
        const prefix = count > 1 ? count + (pt ? ' mudanças · ' : ' changes · ') : '';
        toast(prefix + '#' + latest.goal + ' · ' + (pt && label[latest.kind] || term(latest.kind, pt)) +
          ' ' + (latest.device || '') + (pt ? ' · Ver Objetivos' : ' · See Goals'), 'info');
      }
      noticesBySession.set(session, events.cursor);
    } catch (_) {
      if (alive && !pulse.hidden) mount(pulse, icon('alert'), pt ? 'Sem atualização. Ver objetivos' : 'Update unavailable. View goals');
    } finally {
      checking = false;
      if (refreshAgain) { refreshAgain = false; notices(); }
    }
  };
  document.addEventListener('visibilitychange', notices);
  const timer = setInterval(notices, 30000);
  return () => { alive = false; canvas.destroy(); stopAudio(); clearInterval(timer); document.removeEventListener('visibilitychange', notices); root.classList.remove('is-empty'); };
}
