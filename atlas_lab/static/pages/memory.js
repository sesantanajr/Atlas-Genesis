// Memory: the learned abstractions, every episode, the versioned library
// (with rollback) and the evolution gate's decisions.
import { get, runJob } from '../api.js';
import { t, num, pct, secs, when, ago } from '../i18n.js';
import { h, icon, badge, mount, spinner, emptyState, toast, errorText, codeBlock, dataTable, openDialog, confirmDialog, strategyClass, pulseChanged } from '../ui.js';

const TABS = [['abstractions', 'spark'], ['episodes', 'memory'], ['versions', 'branch'], ['gate', 'gate']];
const DOMAIN_FILTERS = ['', 'list', 'string', 'integer', 'grid', 'general'];
const state = { tab: 'abstractions', q: '', solved: '', domain: '', archived: false };

function loading() {
  return h('div', { class: 'thinking' }, spinner(), h('span', { text: t('common.loading') }));
}

function feedbackCell(correct) {
  if (correct === 1) return h('span', { class: 'cell-icon ok', title: t('feedback.correct') }, icon('check-circle'), t('feedback.correct'));
  if (correct === 0) return h('span', { class: 'cell-icon ko', title: t('feedback.incorrect') }, icon('x-circle'), t('feedback.incorrect'));
  return h('span', { class: 'muted', text: '—' });
}

function strategyCell(e) {
  const k = strategyClass(e);
  return h('span', { class: 'cell-icon' }, h('span', { class: ['dot', k] }), t(`strategy.${k}`));
}

function changeText(change) {
  const c = change || {};
  if (c.kind === 'genesis') return t('ver.genesis');
  if (c.kind === 'add_abstraction') return t('ver.add', { name: c.name, body: c.body });
  if (c.kind === 'archive_abstraction') return t('ver.archive', { name: c.name });
  return c.kind || '—';
}

function versionBadge(status) {
  if (status === 'active') return badge('good', t('ver.active'));
  if (status === 'rolled_back') return badge('warning', t('ver.rolledBack'));
  return badge('neutral', t('ver.superseded'));
}

export function render(root, ctx) {
  let alive = true;
  let token = 0;
  const panel = h('div', { id: 'mem-panel', role: 'tabpanel' });
  const buttons = TABS.map(([key, ic]) => h('button', {
    role: 'tab', type: 'button', id: `mem-tab-${key}`, 'aria-controls': 'mem-panel',
    'aria-selected': String(state.tab === key), tabindex: state.tab === key ? 0 : -1,
    onclick: () => select(key),
  }, icon(ic), t(`mem.tab.${key}`)));
  const bar = h('div', { class: 'tabs', role: 'tablist', 'aria-label': t('mem.tabs') }, buttons);
  bar.addEventListener('keydown', (e) => {
    const i = TABS.findIndex(([k]) => k === state.tab);
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault();
      const next = TABS[(i + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length][0];
      select(next);
      document.getElementById(`mem-tab-${next}`).focus();
    }
  });
  root.append(h('section', { class: 'card' }, bar, panel));

  function select(key) {
    state.tab = key;
    buttons.forEach((b, i) => {
      const on = TABS[i][0] === key;
      b.setAttribute('aria-selected', String(on));
      b.tabIndex = on ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', `mem-tab-${key}`);
    load();
  }

  async function load(quiet) {
    const my = ++token;
    if (!quiet) mount(panel, loading());
    try {
      const view = await ({ abstractions, episodes, versions, gate })[state.tab]();
      if (alive && my === token) mount(panel, view);
    } catch (err) {
      if (alive && my === token) mount(panel, emptyState('alert', t('err.loadTitle'), errorText(err)));
    }
  }

  // ---------------------------------------------------------- abstractions
  async function abstractions() {
    const { abstractions: list } = await get('/api/abstractions');
    const shown = list.filter((a) => state.archived || !a.archived);
    const archivedCount = list.length - list.filter((a) => !a.archived).length;
    const toggle = h('label', { class: 'switch' },
      h('input', { type: 'checkbox', role: 'switch', checked: state.archived, onchange: (e) => { state.archived = e.target.checked; load(true); } }),
      h('span', null, h('strong', { text: t('mem.showArchived', { n: archivedCount }) })));
    if (!list.length) return emptyState('spark', t('mem.noAbstractions'), t('mem.noAbstractionsText'));
    return h('div', { class: 'stack-sm' },
      h('div', { class: 'row' }, h('p', { class: 'lead', text: t('mem.abstractionsLead') }), h('span', { class: 'spacer' }), archivedCount ? toggle : null),
      h('div', { class: 'grid-cards' }, shown.map((a) => h('article', { class: 'abs-card' },
        h('div', { class: 'name' }, icon('spark'), a.name, a.archived ? badge('neutral', t('mem.archived'), 'archive') : null),
        h('div', { class: 'sig', text: a.signature }),
        codeBlock(a.body),
        h('p', { class: 'desc', text: a.description }),
        h('div', { class: 'meta' },
          h('span', { text: t('mem.uses', { n: num(a.uses) }) }),
          a.mdl_gain != null ? h('span', { text: t('mem.gain', { g: num(a.mdl_gain, 1) }) }) : null,
          a.round != null ? h('span', { text: t('mem.round', { r: a.round }) }) : null,
          h('span', { text: t('mem.derived', { n: a.derived_from }) }))))));
  }

  // -------------------------------------------------------------- episodes
  async function episodes() {
    const params = new URLSearchParams({ limit: '300' });
    if (state.solved) params.set('solved', state.solved);
    if (state.domain) params.set('domain', state.domain);
    if (state.q) params.set('q', state.q);
    const { episodes: rows } = await get(`/api/episodes?${params}`);
    const search = h('input', { type: 'search', value: state.q, placeholder: t('mem.search'), 'aria-label': t('mem.search') });
    let timer = null;
    search.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(() => { state.q = search.value.trim(); load(true).then(() => restoreFocus()); }, 300);
    });
    const solved = h('select', { 'aria-label': t('mem.filterSolved'), onchange: (e) => { state.solved = e.target.value; load(true); } },
      [['', t('mem.all')], ['1', t('mem.solvedOnly')], ['0', t('mem.unsolvedOnly')]].map(([v, l]) => h('option', { value: v, selected: state.solved === v }, l)));
    const domain = h('select', { 'aria-label': t('mem.filterDomain'), onchange: (e) => { state.domain = e.target.value; load(true); } },
      DOMAIN_FILTERS.map((d) => h('option', { value: d, selected: state.domain === d }, d ? t(`domain.${d}`) : t('mem.allDomains'))));
    function restoreFocus() {
      const el = panel.querySelector('input[type="search"]');
      if (el) { el.focus(); el.setSelectionRange(el.value.length, el.value.length); }
    }
    return h('div', null,
      h('div', { class: 'filters' }, search, solved, domain, h('span', { class: 'muted small', text: t('mem.count', { n: rows.length }) })),
      dataTable([
        { key: 'id', label: '#', num: true },
        { label: t('col.when'), nowrap: true, render: (e) => ago(e.t) },
        { key: 'task', label: t('col.task'), mono: true, truncate: true },
        { label: t('col.domain'), render: (e) => t(`domain.${e.domain}`) },
        { label: t('col.strategy'), render: strategyCell },
        { label: t('col.candidates'), num: true, render: (e) => num(e.candidates) },
        { label: t('col.confidence'), num: true, render: (e) => (e.solved ? pct(e.confidence) : '—') },
        { label: t('col.feedback'), render: (e) => feedbackCell(e.correct) },
      ], rows, { onRowClick: (e) => openEpisode(e.id), empty: emptyState('memory', t('mem.noEpisodes'), t('mem.noEpisodesText')) }));
  }

  async function openEpisode(id) {
    let e;
    try { ({ episode: e } = await get(`/api/episodes/${id}`)); } catch (err) { toast(errorText(err), 'critical'); return; }
    const examplesText = e.examples.map(([ins, out]) => `${ins} -> ${out}`).join('\n');
    const body = h('div', { class: 'stack-sm' },
      h('div', { class: 'facts' },
        fact(t('col.domain'), t(`domain.${e.domain}`)),
        fact(t('col.strategy'), t(`strategy.${strategyClass(e)}`)),
        fact(t('col.candidates'), num(e.candidates)),
        fact(t('lab.cpu'), secs(e.cpu_s)),
        fact(t('col.confidence'), e.solved ? pct(e.confidence) : '—'),
        fact(t('col.when'), when(e.t))),
      h('div', { class: 'section-label', text: t('mem.examples', { type: e.type }) }),
      dataTable([
        { label: t('col.input'), mono: true, render: (r) => r[0] },
        { label: t('col.output'), mono: true, render: (r) => r[1] },
      ], e.examples),
      e.program ? [h('div', { class: 'section-label', text: t('lab.program') }), codeBlock(e.program)] : null,
      e.explanation ? h('div', { class: 'explain' }, h('span', { class: 'muted', text: t('lab.explanation') }), h('span', { text: e.explanation })) : null,
      h('p', { class: 'muted small', text: t('mem.episodeVersion', { v: e.version, task: e.task }) }));
    const choice = await openDialog({
      title: t('mem.episodeTitle', { id: e.id }),
      titleExtra: [e.solved ? badge('good', t('lab.solved')) : badge('critical', t('lab.unsolved')), e.correct != null ? feedbackCell(e.correct) : null],
      body,
      actions: [{ label: t('common.close'), value: 'close' }, { label: t('mem.openInLab'), value: 'lab', primary: true, icon: 'lab' }],
    });
    if (choice === 'lab') {
      sessionStorage.setItem('atlas-lab-prefill', examplesText);
      ctx.go('lab');
    }
  }

  function fact(label, value) {
    return h('div', { class: 'fact' }, h('div', { class: 'k', text: label }), h('div', { class: 'v', text: value }));
  }

  // -------------------------------------------------------------- versions
  async function versions() {
    const { versions: list } = await get('/api/versions');
    if (!list.length) return emptyState('branch', t('mem.noVersions'));
    return h('div', null, h('p', { class: 'lead', text: t('mem.versionsLead') }),
      h('div', { class: 'timeline' }, list.map((v) => h('div', { class: ['version', v.status === 'active' && 'active'] },
        h('span', { class: 'node' }),
        h('div', null,
          h('div', { class: 'title' }, h('span', { class: 'mono', text: v.version }), versionBadge(v.status),
            h('span', { class: 'muted small', text: `${when(v.created_at)} · ${t('mem.activeCount', { n: v.active_abstractions })}` })),
          h('div', { class: 'detail', text: changeText(v.change) }),
          v.gate ? h('div', { class: 'detail', text: t('mem.gateLine', {
            d: t(`gate.${v.gate.decision}`), c: v.gate.current_correct, k: v.gate.candidate_correct, n: v.gate.n_tasks,
            r: v.gate.effort_ratio != null ? num(v.gate.effort_ratio, 3) : '—',
          }) }) : null),
        v.status !== 'active' ? h('button', { class: 'btn small', type: 'button', onclick: () => rollback(v) }, icon('rollback'), t('mem.restore')) : h('span')))));
  }

  async function rollback(v) {
    const ok = await confirmDialog({
      title: t('mem.restoreTitle', { v: v.version }),
      text: t('mem.restoreText'),
      confirm: t('mem.restore'),
      danger: true,
    });
    if (!ok) return;
    try {
      await runJob('/api/rollback', { version: v.version });
      toast(t('mem.restored', { v: v.version }), 'good');
      ctx.poll();
    } catch (err) {
      toast(errorText(err), 'critical');
    }
    if (alive) load(true);
  }

  // ------------------------------------------------------------------ gate
  async function gate() {
    const { proposals } = await get('/api/proposals');
    return h('div', null, h('p', { class: 'lead', text: t('mem.gateLead') }),
      dataTable([
        { label: t('col.when'), nowrap: true, render: (p) => ago(p.created_at) },
        { key: 'body', label: t('col.proposal'), mono: true, truncate: true },
        { label: t('col.decision'), render: (p) => (p.status === 'promoted' ? badge('good', t('gate.promoted')) : p.status === 'rejected' ? badge('serious', t('gate.rejected')) : badge('neutral', t(`gate.${p.status}`))) },
        { label: t('col.correctChange'), num: true, render: (p) => (p.n_tasks ? `${p.current_correct} → ${p.candidate_correct} / ${p.n_tasks}` : '—') },
        { label: t('col.effortRatio'), num: true, render: (p) => (p.effort_ratio != null ? `×${num(p.effort_ratio, 3)}` : '—') },
        { label: t('col.regressions'), num: true, render: (p) => String(p.regressions) },
        { key: 'reason', label: t('col.reason'), truncate: true },
      ], proposals, { empty: emptyState('gate', t('mem.noProposals'), t('mem.noProposalsText')) }));
  }

  const off = ctx.onStatus((st, prev) => {
    if (pulseChanged(st, prev) && state.tab !== 'episodes') load(true);
  });
  select(state.tab);
  return () => { alive = false; off(); };
}
