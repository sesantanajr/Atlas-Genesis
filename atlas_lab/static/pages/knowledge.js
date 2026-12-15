// Knowledge: what research taught Atlas Genesis, how much it trusts each
// source, the mistakes the user pointed out and what it learned from them,
// the corrections it was taught, the study queue, how its way of choosing
// changed, and the internet switch (the only feature that goes online).
import { get, post } from '../api.js';
import { t, num, pct, when, lang } from '../i18n.js';
import { h, icon, badge, mount, spinner, emptyState, errorText, dataTable, toast, meter, pulseChanged } from '../ui.js';

const SAFE_URL = /^https?:\/\/[^\s]+$/i;
const FEATURES = ['bm25', 'heading', 'trust', 'kind', 'lang', 'fresh', 'user', 'feedback'];

function extLink(url, text) {
  const u = String(url || '');
  if (!SAFE_URL.test(u)) return h('span', { text: text || u });
  return h('a', { href: u, target: '_blank', rel: 'noopener noreferrer', text: text || u });
}

function cardHead(iconName, title, ...extra) {
  return h('div', { class: 'card-head' }, h('h2', null, icon(iconName), title), extra.length ? h('div', { class: 'row' }, extra) : null);
}

function metric(iconName, label, value, help, sub) {
  return h('div', { class: 'kpi', title: help || null },
    h('div', { class: 'k' }, icon(iconName), h('span', { text: label })), h('div', { class: 'v', text: value }),
    sub ? h('div', { class: 's', text: sub }) : null);
}

export function render(root, ctx, actions) {
  let alive = true;
  const body = h('div', { class: 'stack' }, h('div', { class: 'thinking' }, spinner(), h('span', { text: t('common.loading') })));
  root.append(body);

  async function load() {
    try {
      const data = await get('/api/knowledge');
      if (alive) draw(data);
    } catch (err) {
      if (alive) mount(body, h('section', { class: 'card' }, emptyState('alert', t('err.loadTitle'), errorText(err))));
    }
  }

  function internetCard(settings) {
    const modes = ['ask', 'allow', 'deny'];
    const seg = h('div', { class: 'choice-seg', role: 'radiogroup', 'aria-label': t('knowledge.internet') }, modes.map((mode) => h('button', {
      type: 'button', role: 'radio', 'aria-checked': String(settings.internet === mode), 'aria-pressed': String(settings.internet === mode),
      onclick: () => save({ internet: mode }),
    }, icon(mode === 'deny' ? 'lock' : mode === 'allow' ? 'globe' : 'help'), h('span', { text: t(`knowledge.mode.${mode}`) }))));
    const engines = Object.keys(settings.engines || {}).map((name) => {
      const box = h('input', { type: 'checkbox', role: 'switch', id: `eng-${name}`, checked: !!settings.engines[name] });
      box.addEventListener('change', () => save({ engines: { [name]: box.checked } }));
      return h('label', { class: 'switch', for: `eng-${name}` }, box, h('span', { text: t(`knowledge.engine.${name}`) }));
    });
    const searx = h('input', { type: 'url', id: 'searxng-url', value: settings.searxng_url || '', placeholder: 'https://', spellcheck: 'false' });
    const pages = h('input', { type: 'number', id: 'max-pages', min: 1, max: 8, value: settings.max_pages });
    const follow = h('input', { type: 'number', id: 'follow-links', min: 0, max: 4, value: settings.follow_links });
    const saveBtn = h('button', { class: 'btn small', type: 'button', onclick: () => save({
      searxng_url: searx.value.trim(), max_pages: Number(pages.value) || 4, follow_links: Number(follow.value) || 0,
    }) }, icon('check'), h('span', { text: t('knowledge.save') }));
    return h('section', { class: 'card' }, cardHead('globe', t('knowledge.internet')),
      h('p', { class: 'lead', text: t('knowledge.internetLead') }), h('div', { class: 'row' }, seg),
      h('label', { class: 'switch' }, h('input', { type: 'checkbox', role: 'switch', checked: settings.recycle,
        disabled: settings.internet !== 'allow', onchange: e => save({ recycle: e.target.checked }) }),
        lang() === 'pt-BR' ? 'Revisar fontes durante a ociosidade' : 'Recheck sources while idle'),
      h('p', { class: 'muted', text: lang() === 'pt-BR'
        ? 'Requer permissão contínua. Verifica uma rota recorrente e vencida por vez, no máximo a cada 15 minutos, enquanto o aplicativo estiver aberto.'
        : 'Requires continuous permission. Checks at most one expired, recurring route every 15 minutes while the app is open.' }),
      h('details', { class: 'chat-details' }, h('summary', { text: t('knowledge.advanced') }),
        h('div', { class: 'stack' },
          h('h3', { text: t('knowledge.engines') }), h('div', { class: 'row wrap' }, engines),
          h('label', { class: 'field', for: 'searxng-url', text: t('knowledge.searxngUrl') }), searx,
          h('div', { class: 'row wrap' },
            h('label', { class: 'field', for: 'max-pages', text: t('knowledge.maxPages') }), pages,
            h('label', { class: 'field', for: 'follow-links', text: t('knowledge.follow') }), follow),
          saveBtn)));
  }

  async function save(changes) {
    try {
      await post('/api/research/settings', changes);
      toast(t('knowledge.saved'), 'good');
      load();
    } catch (e) { toast(errorText(e), 'warning', 7000); }
  }

  function brainCard(brain) {
    const pt = lang() === 'pt-BR';
    const c = brain.counts;
    const labels = pt ? ['Conceitos iniciais','Rotas aprendidas','Relações ativas'] : ['Seed concepts','Learned routes','Active relations'];
    const states = pt ? { positive:'reforçada',negative:'evitada',changed:'alterada',unchanged:'sem mudança',unavailable:'indisponível' } : {};
    const predicates = pt ? { supports:'suporta',requires:'exige',renamed:'mudou de nome para' } : {};
    return h('section', { class: 'card' }, cardHead('cpu', pt ? 'Memória adaptativa' : 'Adaptive memory',
      badge('info', brain.engine + ' · SQLite')),
      h('p', { class: 'lead', text: pt
        ? 'O Atlas lê em memória. A repetição, seus interesses e suas avaliações indicam quais caminhos vale guardar.'
        : 'Atlas reads in memory. Recurring topics, interests and feedback determine which routes to keep.' }),
      h('div', { class: 'kpis' }, ['seed','routes','edges'].map((key,i) =>
        metric(['book','globe','layers'][i], labels[i], num(c[key])))),
      h('h3', { text: pt ? 'Temas recorrentes' : 'Recurring topics' }),
      h('p', { class: 'muted', text: pt ? 'Relevância de 1 a 10, com decaimento temporal. Trechos válidos: ' + num(brain.evidence_count || 0) : 'Interest from 1 to 10, with time decay. Valid excerpts: ' + num(brain.evidence_count || 0) }),
      (brain.themes || []).length ? dataTable([
        { label: pt ? 'Tema' : 'Topic', render: r => r.label },
        { label: pt ? 'Relevância' : 'Interest', num: true, render: r => num(r.score,2) + '/10' },
        { label: pt ? 'Dias ativos' : 'Active days', num: true, render: r => num(r.days) }
      ], brain.themes) : h('p', { class: 'muted', text: pt ? 'Os temas aparecem conforme você conversa.' : 'Topics appear as you talk.' }),
      brain.routes.length ? dataTable([
        { label: pt ? 'Tema' : 'Topic', render: r => r.topic },
        { label: pt ? 'Fonte' : 'Source', render: r => extLink(r.url, r.domain) },
        { label: pt ? 'Usos' : 'Uses', render: r => r.uses },
        { label: pt ? 'Peso atual' : 'Weight', render: r => num(r.strength,2) },
        { label: pt ? 'Estado' : 'Status', render: r => states[r.outcome] || r.outcome },
        { label: pt ? 'Vencimento' : 'Due', render: r => when(r.due) }
      ], brain.routes) : null,
      brain.edges.length ? h('ul', { class:'learned-list' }, brain.edges.map(r =>
        h('li', null, [r.subject, r.polarity < 0 ? (pt ? 'não' : 'not') : '', predicates[r.predicate] || r.predicate, r.object].join(' '),
          ' · ', extLink(r.source, pt ? 'Fonte' : 'Source')))) : null);
  }

  function draw(data) {
    const s = data.stats;
    const settings = data.settings || { internet: 'ask', engines: {} };
    if (!s) {
      mount(body, brainCard(data.brain), internetCard(settings), h('section', { class: 'card' },
        emptyState('book', t('knowledge.emptyTitle'), t('knowledge.emptyText'),
          h('button', { class: 'btn primary', type: 'button', onclick: () => ctx.go('chat') }, icon('chat'), h('span', { text: t('knowledge.ask') })))));
      return;
    }
    const rate = s.helpful_rate_recent;
    const metrics = h('div', { class: 'kpis' },
      s.documents ? metric('book', t('knowledge.m.documents'), num(s.documents), null, t('knowledge.m.domains', { n: num(s.domains) })) : null,
      metric('chat', t('knowledge.m.lessons'), num(s.lessons), null, t('knowledge.m.fromMemory', { n: num(s.from_memory) })),
      metric('check-circle', t('knowledge.m.rate'), rate == null ? '—' : pct(rate), t('knowledge.m.rateHelp'),
        s.helpful_rate_before == null ? t('knowledge.m.rated', { h: num(s.helpful), w: num(s.wrong) }) : t('knowledge.m.rateBefore', { p: pct(s.helpful_rate_before) })),
      metric('rollback', t('knowledge.m.errors'), num(s.errors), null, t('knowledge.m.corrections', { n: num(s.fixes + s.corrections) })),
      metric('clock', t('knowledge.m.queue'), num(s.queue), null, t('knowledge.m.updates', { n: num(s.ranker_updates) })));

    const errors = h('section', { class: 'card' }, cardHead('rollback', t('knowledge.errors')),
      data.errors.length ? h('ul', { class: 'learned-list' }, data.errors.map((e) => h('li', null,
        h('div', { class: 'row' }, badge(e.kind === 'step' || e.kind === 'correction' ? 'good' : 'warning', t(`knowledge.kind.${e.kind}`)),
          h('span', { class: 'meta', text: when(e.time) })),
        h('div', { class: 'q', text: `“${e.question}”` }),
        h('div', { text: e.learned }),
        e.action ? h('div', { class: 'meta', text: e.action }) : null)))
        : h('p', { class: 'muted', text: t('knowledge.errorsEmpty') }));

    const corrections = [];
    for (const f of data.fixes) corrections.push(h('li', null, badge('good', t('knowledge.step', { n: f.item + 1 }), 'edit'), ' ',
      h('span', { text: f.text }), h('div', { class: 'meta' }, f.url ? extLink(f.url, f.title) : f.question)));
    for (const n of data.notes) corrections.push(h('li', null, badge('good', t('knowledge.note'), 'user'), ' ',
      h('span', { text: n.text || n.title }), h('div', { class: 'meta', text: when(n.fetched) })));
    const correctionsCard = h('section', { class: 'card' }, cardHead('user', t('knowledge.corrections')),
      corrections.length ? h('ul', { class: 'learned-list' }, corrections) : h('p', { class: 'muted', text: t('knowledge.correctionsEmpty') }));

    const sources = h('section', { class: 'card' }, cardHead('safety', t('knowledge.sources')),
      dataTable([
        { label: t('knowledge.col.site'), render: (r) => h('span', null, r.domain === 'voce' ? t('knowledge.you') : r.domain, r.official ? [' ', badge('info', t('knowledge.official'), 'check')] : null) },
        { label: t('knowledge.col.trust'), render: (r) => h('div', { class: 'row' }, meter(r.trust), h('span', { text: pct(r.trust) })) },
        { label: t('knowledge.col.docs'), num: true, render: (r) => num(r.docs) },
        { label: t('knowledge.col.feedback'), num: true, render: (r) => `+${num(r.helpful, 1)} / −${num(r.wrong, 1)}` },
      ], data.sources, { empty: t('knowledge.sourcesEmpty') }));

    const queue = h('section', { class: 'card' }, cardHead('clock', t('knowledge.queue'),
      data.queue.length ? h('button', { class: 'btn small primary', type: 'button', onclick: studyNow }, icon('search'), h('span', { text: t('knowledge.studyNow') })) : null),
      data.queue.length ? h('ul', { class: 'learned-list' }, data.queue.map((q) => h('li', null,
        h('div', { class: 'q', text: q.question }),
        h('div', { class: 'meta', text: `${when(q.created)}${q.last_error ? ` · ${q.last_error}` : ''}` }))))
        : h('p', { class: 'muted', text: t('knowledge.queueEmpty') }));

    const docs = h('section', { class: 'card' }, cardHead('layers', t('knowledge.docs')),
      dataTable([
        { label: t('knowledge.col.title'), render: (r) => h('span', null, extLink(r.url, r.title), r.status === 'stale' ? [' ', badge('warning', t('knowledge.stale'))] : null) },
        { label: t('knowledge.col.site'), render: (r) => r.domain },
        { label: t('knowledge.col.read'), render: (r) => when(r.fetched) },
        { label: t('knowledge.col.passages'), num: true, render: (r) => num(r.passages) },
      ], data.documents, { empty: t('knowledge.docsEmpty') }));

    const lessons = h('section', { class: 'card' }, cardHead('chat', t('knowledge.lessons')),
      dataTable([
        { label: t('knowledge.col.question'), render: (r) => r.question },
        { label: t('knowledge.col.origin'), render: (r) => t(`knowledge.origin.${r.origin}`) },
        { label: t('knowledge.col.confidence'), num: true, render: (r) => pct(r.confidence) },
        { label: t('knowledge.col.verdict'), render: (r) => r.verdict === 'helpful' ? badge('good', t('knowledge.v.helpful'))
          : r.verdict === 'wrong' ? badge('warning', t('knowledge.v.wrong')) : h('span', { class: 'muted', text: t('knowledge.v.none') }) },
      ], data.lessons, { empty: t('knowledge.lessonsEmpty') }));

    const r = data.ranker;
    const ranker = r ? h('section', { class: 'card' }, cardHead('evolution', t('knowledge.ranker'), h('span', { class: 'meta', text: t('knowledge.m.updates', { n: num(r.updates) }) })),
      h('p', { class: 'lead', text: t('knowledge.rankerLead') }),
      dataTable([
        { label: t('knowledge.col.feature'), render: (f) => t(`knowledge.f.${f}`) },
        { label: t('knowledge.col.weight'), num: true, render: (f) => num(r.weights[f], 2) },
      ], FEATURES.filter((f) => f in r.weights))) : null;

    mount(body, brainCard(data.brain), internetCard(settings), metrics, h('div', { class: 'grid-2' }, errors, correctionsCard),
      h('div', { class: 'grid-2' }, sources, queue), lessons, data.documents.length ? docs : null, ranker);
  }

  async function studyNow() {
    ctx.go('chat');
    setTimeout(() => {
      const input = document.getElementById('chat-input');
      if (input) { input.value = t('knowledge.studyCmd'); input.dispatchEvent(new Event('input')); input.focus(); }
    }, 300);
  }

  mount(actions, h('button', { class: 'btn', type: 'button', onclick: load }, icon('refresh'), h('span', { text: t('common.refresh') })));
  load();
  const off = ctx.onStatus((st, prev) => { if (alive && pulseChanged(st, prev)) load(); });
  return () => { alive = false; off(); };
}
