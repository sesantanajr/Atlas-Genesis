// Training: curriculum training with a teacher (the benchmark protocol), the
// learning test (current memory vs an empty one on unseen tasks), and the
// list of recent jobs.
import { get, post, runJob, attachJob } from '../api.js';
import { t, num, pct, secs, ago, signed } from '../i18n.js';
import { h, icon, badge, mount, spinner, emptyState, toast, errorText, progressBar, dataTable, pulseChanged } from '../ui.js';

const DOMAINS = ['list', 'string', 'integer', 'grid'];
const saved = {
  train: { rounds: 3, per_domain: 4, seed: 1, domains: [...DOMAINS] },
  exp: { per_domain: 5, seed: 1 },
  trainResult: null,
  expResult: null,
};

const clamp = (v, lo, hi, d) => (Number.isFinite(v) ? Math.max(lo, Math.min(hi, Math.round(v))) : d);

function cardHead(iconName, title, ...extra) {
  return h('div', { class: 'card-head' }, h('h2', null, icon(iconName), title), extra.length ? h('div', { class: 'row' }, extra) : null);
}

function numberField(label, hint, value, lo, hi) {
  const input = h('input', { type: 'number', min: lo, max: hi, step: 1, value: String(value), inputmode: 'numeric' });
  const field = h('label', { class: 'field' }, h('span', { text: label }), input, hint ? h('span', { class: 'hint', text: hint }) : null);
  return { field, input };
}

function seedField(value, onChange) {
  const { field, input } = numberField(t('train.seed'), t('train.seedHint'), value, 0, 1000000);
  const dice = h('button', {
    class: 'btn icon', type: 'button', title: t('train.randomSeed'), 'aria-label': t('train.randomSeed'),
    onclick: () => { input.value = String(Math.floor(Math.random() * 1000000)); onChange(); },
  }, icon('dice'));
  input.addEventListener('input', onChange);
  field.insertBefore(h('span', { class: 'input-group' }, input, dice), field.children[1] || null);
  return { field, input };
}

function stateBadge(job) {
  const map = { queued: 'neutral', running: 'info', done: 'good', error: 'critical', cancelled: 'warning' };
  const b = badge(map[job.state] || 'neutral', t(`state.${job.state}`));
  if (job.error) b.title = job.error;
  return b;
}

function verdict(ci, better) {
  if (!ci) return { kind: 'neutral', label: t('exp.noData') };
  const [lo, hi] = ci;
  const up = better === 'higher';
  if (lo > 0) return up ? { kind: 'good', label: t('exp.moreCorrect') } : { kind: 'serious', label: t('exp.moreEffort') };
  if (hi < 0) return up ? { kind: 'serious', label: t('exp.fewerCorrect') } : { kind: 'good', label: t('exp.lessEffort') };
  return { kind: 'neutral', label: up ? t('exp.noDifference') : t('exp.sameEffort') };
}

export function render(root, ctx) {
  let alive = true;
  const ac = new AbortController();
  const trainCard = h('section', { class: 'card', 'aria-labelledby': 'train-h' });
  const expCard = h('section', { class: 'card', 'aria-labelledby': 'exp-h' });
  const jobsCard = h('section', { class: 'card' });
  root.append(h('div', { class: 'stack' }, h('div', { class: 'grid-2' }, trainCard, expCard), jobsCard));

  // ------------------------------------------------------------ training
  const tr = { running: false, startBtn: null, liveBox: h('div'), resultBox: h('div') };

  function drawTrainCard() {
    const f = saved.train;
    const rounds = numberField(t('train.rounds'), t('train.roundsHint'), f.rounds, 1, 10);
    const per = numberField(t('train.perDomain'), t('train.perDomainHint'), f.per_domain, 1, 20);
    const estimate = h('p', { class: 'muted small' });
    const update = () => {
      f.rounds = clamp(Number(rounds.input.value), 1, 10, 3);
      f.per_domain = clamp(Number(per.input.value), 1, 20, 4);
      f.seed = clamp(Number(seed.input.value), 0, 1000000, 1);
      estimate.textContent = t('train.estimate', { n: f.rounds * f.per_domain * f.domains.length });
      tr.startBtn.disabled = tr.running || !f.domains.length;
    };
    const seed = seedField(f.seed, () => update());
    rounds.input.addEventListener('input', update);
    per.input.addEventListener('input', update);
    const chips = h('div', { class: 'chips', role: 'group', 'aria-label': t('train.domains') }, DOMAINS.map((d) => h('button', {
      class: 'chip', type: 'button', 'aria-pressed': String(f.domains.includes(d)),
      onclick: (e) => {
        const on = f.domains.includes(d);
        f.domains = on ? f.domains.filter((x) => x !== d) : DOMAINS.filter((x) => x === d || f.domains.includes(x));
        e.currentTarget.setAttribute('aria-pressed', String(!on));
        update();
      },
    }, t(`domain.${d}`))));
    tr.startBtn = h('button', { class: 'btn primary', type: 'button', onclick: () => startTraining() }, icon('play'), t('train.start'));
    mount(trainCard,
      cardHead('training', t('train.title')),
      h('p', { class: 'lead', text: t('train.lead') }),
      h('div', { class: 'form-row' }, rounds.field, per.field, seed.field),
      h('div', { class: 'field' }, h('span', { text: t('train.domains') }), chips),
      h('div', { class: 'row' }, tr.startBtn, estimate),
      tr.liveBox, tr.resultBox);
    update();
    if (saved.trainResult) drawTrainResult(saved.trainResult);
  }

  function liveTraining() {
    const phase = h('strong');
    const counts = h('span', { class: 'muted small' });
    const bar = progressBar(0);
    const cancel = h('button', { class: 'btn small danger', type: 'button' }, icon('stop'), t('common.cancel'));
    const roundsBox = h('div');
    const feed = h('div', { class: 'feed', role: 'log', 'aria-label': t('train.feed') });
    const rounds = [];
    let jobId = null;
    cancel.addEventListener('click', async () => {
      if (!jobId) return;
      cancel.disabled = true;
      try { await post(`/api/jobs/${jobId}/cancel`, {}); } catch (err) { toast(errorText(err), 'critical'); }
    });
    mount(tr.liveBox, h('div', { class: 'live' },
      h('div', { class: 'live-head' }, h('div', null, phase, ' ', counts), cancel), bar.el, roundsBox, feed));
    return (job, entries) => {
      jobId = job.id;
      const p = job.progress || {};
      phase.textContent = job.state === 'queued' ? t('state.queued')
        : p.phase === 'consolidating' ? t('train.phaseConsolidating', { r: p.round, R: p.rounds })
          : t('train.phaseTraining', { r: p.round || 1, R: p.rounds || saved.train.rounds });
      counts.textContent = p.total ? t('train.counts', { done: p.done, total: p.total, solved: p.solved, correct: p.correct }) : '';
      bar.set(p.total ? p.done / p.total : 0);
      for (const e of entries) {
        if (e.type === 'task') feed.prepend(taskRow(e));
        if (e.type === 'round') {
          rounds.push(e);
          feed.prepend(h('div', { class: 'item round', text: t('train.roundDone', { r: e.round, c: e.correct, n: e.tasks, p: e.consolidation.promoted.length }) }));
          mount(roundsBox, roundsTable(rounds));
        }
      }
      while (feed.children.length > 250) feed.lastChild.remove();
      cancel.hidden = !(job.state === 'queued' || job.state === 'running');
    };
  }

  function taskRow(e) {
    const ok = e.correct;
    const label = ok ? t('train.correct') : e.solved ? t('train.wrong') : t('train.unsolved');
    const strat = e.solved ? e.strategy : 'none';
    return h('div', { class: 'item' },
      h('span', { class: ok ? 'ok' : 'ko', role: 'img', 'aria-label': label, title: label }, icon(ok ? 'check-circle' : 'x-circle')),
      h('span', { class: 'mono truncate', text: e.task, title: e.task }),
      h('span', { class: 'cell-icon' }, h('span', { class: ['dot', strat] }), h('span', { text: t(`strategy.${strat}`) })),
      h('span', { class: 'num', text: num(e.candidates) }),
      h('span', { class: 'mono truncate muted', text: e.program || '—', title: e.program || '' }));
  }

  function roundsTable(rows) {
    return dataTable([
      { label: t('col.round'), render: (r) => String(r.round) },
      { label: t('col.correct'), num: true, render: (r) => `${r.correct}/${r.tasks}` },
      { label: t('col.medianEffort'), num: true, render: (r) => (r.median_candidates_correct != null ? num(r.median_candidates_correct) : '—') },
      { label: t('col.promoted'), num: true, render: (r) => String(r.consolidation.promoted.length) },
      { label: t('col.rejected'), num: true, render: (r) => String(r.consolidation.rejected.length) },
      { label: t('col.gateCost'), num: true, render: (r) => num(r.consolidation.gate_candidates) },
    ], rows);
  }

  function drawTrainResult(res) {
    mount(tr.resultBox, h('div', { class: 'verdict' },
      h('div', { class: 'row' }, badge('good', t('train.finished')),
        h('span', { text: t('train.summary', { c: res.correct, n: res.tasks, a: res.active_abstractions, v: res.library_version }) })),
      h('p', { class: 'muted small' }, t('train.next'), ' ', h('a', { href: '#/evolution', text: t('train.seeEvolution') }))));
  }

  async function followTraining(start) {
    tr.running = true;
    tr.startBtn.disabled = true;
    mount(tr.resultBox);
    const update = liveTraining();
    try {
      const res = await start(update);
      saved.trainResult = res;
      if (alive) drawTrainResult(res);
      toast(t('train.doneToast', { c: res.correct, n: res.tasks }), 'good');
    } catch (err) {
      if (err.code === 'aborted') return;
      toast(errorText(err), err.code === 'cancelled' ? 'warning' : 'critical');
    }
    tr.running = false;
    if (alive) { tr.startBtn.disabled = !saved.train.domains.length; drawJobs(); }
  }

  function startTraining() {
    const f = saved.train;
    return followTraining((onUpdate) => runJob('/api/train', {
      rounds: f.rounds, per_domain: f.per_domain, seed: f.seed, domains: f.domains,
    }, { onUpdate, signal: ac.signal }));
  }

  // ------------------------------------------------------- learning test
  const ex = { running: false, runBtn: null, liveBox: h('div'), resultBox: h('div') };

  function drawExpCard() {
    const f = saved.exp;
    const per = numberField(t('exp.perDomain'), t('exp.perDomainHint'), f.per_domain, 1, 25);
    const estimate = h('p', { class: 'muted small' });
    const update = () => {
      f.per_domain = clamp(Number(per.input.value), 1, 25, 5);
      f.seed = clamp(Number(seed.input.value), 0, 1000000, 1);
      estimate.textContent = t('exp.estimate', { n: f.per_domain * DOMAINS.length });
    };
    const seed = seedField(f.seed, () => update());
    per.input.addEventListener('input', update);
    ex.runBtn = h('button', { class: 'btn primary', type: 'button', onclick: () => startExperiment() }, icon('target'), t('exp.run'));
    mount(expCard,
      cardHead('target', t('exp.title')),
      h('p', { class: 'lead', text: t('exp.lead') }),
      h('div', { class: 'form-row' }, per.field, seed.field),
      h('div', { class: 'row' }, ex.runBtn, estimate),
      ex.liveBox, ex.resultBox);
    update();
    ex.runBtn.disabled = ex.running;
    if (saved.expResult) drawExpResult(saved.expResult);
  }

  function liveExperiment() {
    const label = h('strong', { text: t('exp.running') });
    const counts = h('span', { class: 'muted small' });
    const bar = progressBar(0);
    const cancel = h('button', { class: 'btn small danger', type: 'button' }, icon('stop'), t('common.cancel'));
    let jobId = null;
    cancel.addEventListener('click', async () => {
      if (!jobId) return;
      cancel.disabled = true;
      try { await post(`/api/jobs/${jobId}/cancel`, {}); } catch (err) { toast(errorText(err), 'critical'); }
    });
    mount(ex.liveBox, h('div', { class: 'live' }, h('div', { class: 'live-head' }, h('div', null, label, ' ', counts), cancel), bar.el));
    return (job) => {
      jobId = job.id;
      const p = job.progress || {};
      if (job.state === 'queued') label.textContent = t('state.queued');
      else label.textContent = t('exp.running');
      counts.textContent = p.total ? t('exp.counts', { done: p.done, total: p.total }) : '';
      bar.set(p.total ? p.done / p.total : 0);
      cancel.hidden = !(job.state === 'queued' || job.state === 'running');
    };
  }

  function barRow(label, value, text, cls) {
    const fill = h('span', { class: ['fill', cls] });
    fill.style.width = `${Math.max(0, Math.min(1, value || 0)) * 100}%`;
    return h('div', { class: 'bar-row' }, h('span', { text: label }), h('div', { class: 'track' }, fill), h('span', { class: 'val', text }));
  }

  const pp = (x) => (x == null ? '—' : t('unit.pp', { v: signed(x * 100, 1) }));

  function drawExpResult(res) {
    const s = res.summary;
    const acc = verdict(s.delta_rate_ci95, 'higher');
    const eff = s.both_correct >= 3 ? verdict(s.delta_log10_ci95, 'lower') : null;
    const strategies = ['recall', 'reuse', 'search'].map((k) => `${t(`strategy.${k}`)} ${s.by_strategy[k] || 0}`).join(' · ');
    let showTable = false;
    const tableBox = h('div', { hidden: true });
    const toggle = h('button', { class: 'btn ghost small', type: 'button', 'aria-pressed': 'false' }, icon('table'), t('exp.showTasks'));
    toggle.addEventListener('click', () => {
      showTable = !showTable;
      toggle.setAttribute('aria-pressed', String(showTable));
      if (showTable && !tableBox.firstChild) {
        tableBox.append(dataTable([
          { key: 'task', label: t('col.task'), mono: true, truncate: true },
          { key: 'domain', label: t('col.domain') },
          { label: t('exp.current'), render: (r) => cellResult(r.current) },
          { label: t('exp.empty'), render: (r) => cellResult(r.empty) },
        ], res.rows));
      }
      tableBox.hidden = !showTable;
    });
    mount(ex.resultBox, h('div', { class: 'stack-sm' },
      h('div', { class: 'section-label', text: t('exp.resultTitle', { n: s.tasks, seed: res.seed }) }),
      h('div', { class: 'compare' },
        barRow(t('exp.current'), s.rate_current, `${s.correct_current}/${s.tasks} · ${pct(s.rate_current)}`, 'current'),
        barRow(t('exp.empty'), s.rate_empty, `${s.correct_empty}/${s.tasks} · ${pct(s.rate_empty)}`, 'empty')),
      h('div', { class: 'verdict' },
        h('div', { class: 'row' }, badge(acc.kind, acc.label),
          h('span', { text: t('exp.deltaRate', { d: pp(s.delta_rate), lo: pp(s.delta_rate_ci95 && s.delta_rate_ci95[0]), hi: pp(s.delta_rate_ci95 && s.delta_rate_ci95[1]) }) })),
        eff ? h('div', { class: 'row' }, badge(eff.kind, eff.label),
          h('span', { text: t('exp.deltaEffort', {
            cur: num(s.median_candidates_current), emp: num(s.median_candidates_empty), n: s.both_correct,
            d: signed(s.delta_log10_candidates, 2), lo: signed(s.delta_log10_ci95[0], 2), hi: signed(s.delta_log10_ci95[1], 2),
          }) }))
          : h('p', { class: 'muted small', text: t('exp.fewBoth', { n: s.both_correct }) }),
        h('p', { class: 'muted small', text: t('exp.byStrategy', { list: strategies }) }),
        s.tasks < 40 ? h('p', { class: 'muted small', text: t('exp.smallSample', { n: s.tasks }) }) : null,
        h('p', { class: 'muted small', text: t('exp.reproducible', { v: res.library_version }) })),
      h('div', null, toggle), tableBox));
  }

  function cellResult(c) {
    const label = c.correct ? t('train.correct') : c.solved ? t('train.wrong') : t('train.unsolved');
    return h('span', { class: ['cell-icon', c.correct ? 'ok' : 'ko'], title: c.program || '' },
      icon(c.correct ? 'check-circle' : 'x-circle'), h('span', { text: `${label} · ${num(c.candidates)}` }));
  }

  async function followExperiment(start) {
    ex.running = true;
    ex.runBtn.disabled = true;
    mount(ex.resultBox);
    const update = liveExperiment();
    try {
      const res = await start(update);
      saved.expResult = res;
      if (alive) { mount(ex.liveBox); drawExpResult(res); }
    } catch (err) {
      if (err.code === 'aborted') return;
      toast(errorText(err), err.code === 'cancelled' ? 'warning' : 'critical');
    }
    ex.running = false;
    if (alive) { ex.runBtn.disabled = false; drawJobs(); }
  }

  function startExperiment() {
    const f = saved.exp;
    return followExperiment((onUpdate) => runJob('/api/experiment', { per_domain: f.per_domain, seed: f.seed }, { onUpdate, signal: ac.signal }));
  }

  // ---------------------------------------------------------------- jobs
  async function drawJobs() {
    let jobs = [];
    try { ({ jobs } = await get('/api/jobs?limit=25')); } catch (_) { return; }
    if (!alive) return;
    mount(jobsCard, cardHead('clock', t('jobs.title')), h('p', { class: 'lead', text: t('jobs.lead') }),
      dataTable([
        { label: t('col.when'), nowrap: true, render: (j) => ago(j.created) },
        { label: t('col.job'), render: (j) => h('span', null, h('strong', { text: t(`job.${j.kind}`) }), j.label ? h('span', { class: 'muted', text: ` · ${j.label}` }) : null) },
        { label: t('col.origin'), render: (j) => h('span', { class: 'cell-icon' }, icon(j.origin === 'autopilot' ? 'bot' : 'user'), t(`origin.${j.origin}`)) },
        { label: t('col.state'), render: (j) => stateBadge(j) },
        { label: t('col.duration'), num: true, render: (j) => (j.started ? secs((j.finished || Date.now() / 1000) - j.started) : '—') },
      ], jobs, { empty: emptyState('clock', t('jobs.empty'), t('jobs.emptyText')) }));
  }

  // --------------------------------------------------------------- start
  drawTrainCard();
  drawExpCard();
  drawJobs();
  get('/api/jobs?limit=50').then(({ jobs }) => {
    if (!alive) return;
    const active = (kind) => jobs.find((j) => j.kind === kind && (j.state === 'running' || j.state === 'queued'));
    const train = active('train');
    const exp = active('experiment');
    if (train) followTraining((onUpdate) => attachJob(train.id, { onUpdate, signal: ac.signal }));
    if (exp) followExperiment((onUpdate) => attachJob(exp.id, { onUpdate, signal: ac.signal }));
  }).catch(() => {});

  let lastJobs = 0;
  const off = ctx.onStatus((st, prev) => {
    if (pulseChanged(st, prev) && Date.now() - lastJobs > 3000) { lastJobs = Date.now(); drawJobs(); }
  });
  return () => { alive = false; ac.abort(); off(); };
}
