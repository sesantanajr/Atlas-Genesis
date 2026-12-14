// Evolution: what continual learning has done so far - indicators, the
// consolidation phase (manual or automatic), effort over time, where the
// solutions come from, calibration of confidence, and library changes.
import { get, runJob } from '../api.js';
import { t, num, pct, secs, ago } from '../i18n.js';
import { h, icon, badge, mount, spinner, emptyState, toast, errorText, meter, pulseChanged } from '../ui.js';
import { effortChart, strategyChart, reliabilityChart } from '../charts.js';

let lastReport = null;   // the latest finished consolidation, kept across visits

function bucketFor(n) {
  if (n <= 60) return 10;
  if (n <= 480) return 20;
  return Math.ceil(n / 24 / 10) * 10;
}

function cardHead(iconName, title, ...extra) {
  return h('div', { class: 'card-head' }, h('h2', null, icon(iconName), title), extra.length ? h('div', { class: 'row' }, extra) : null);
}

function kpi(iconName, label, value, sub) {
  return h('div', { class: 'kpi' }, h('div', { class: 'k' }, icon(iconName), label),
    h('div', { class: 'v' }, value), sub ? h('div', { class: 's', text: sub }) : null);
}

export function render(root, ctx, actions) {
  let alive = true;
  let charts = [];
  let lastLoad = 0;
  let pending = null;
  const live = { btn: null, state: null };
  const body = h('div', { class: 'stack' }, h('div', { class: 'thinking' }, spinner(), h('span', { text: t('common.loading') })));
  root.append(body);
  actions.append(h('button', { class: 'btn small', type: 'button', onclick: () => load() }, icon('refresh'), t('common.refresh')));

  async function latestConsolidation() {
    const { jobs } = await get('/api/jobs?limit=80');
    const j = jobs.find((x) => x.kind === 'consolidate' && x.state === 'done');
    if (!j || (lastReport && lastReport.id === j.id)) return;
    const { job } = await get(`/api/jobs/${j.id}?since=999999999`);
    lastReport = { id: j.id, result: job.result, origin: job.origin, finished: job.finished };
  }

  async function load() {
    lastLoad = Date.now();
    try {
      const [ov, tl] = await Promise.all([get('/api/overview'), get('/api/timeline'), latestConsolidation()]);
      if (alive) draw(ov, tl);
    } catch (err) {
      if (alive) mount(body, h('section', { class: 'card' }, emptyState('alert', t('err.loadTitle'), errorText(err))));
    }
  }

  function draw(ov, tl) {
    charts.forEach((c) => c.destroy());
    charts = [];
    const head = kpis(ov);
    const cons = consolidationCard(ov);
    if (!tl.points.length) {
      mount(body, head, h('div', { class: 'grid-2' }, cons, h('section', { class: 'card' },
        emptyState('evolution', t('evo.emptyTitle'), t('evo.emptyText'),
          h('a', { class: 'btn primary', href: '#/lab' }, icon('lab'), t('evo.goLab')),
          h('a', { class: 'btn', href: '#/training' }, icon('training'), t('evo.goTrain'))))));
      return;
    }
    const bucket = bucketFor(tl.points.length);
    const eff = effortChart(tl.points, tl.events);
    const share = strategyChart(tl.points, bucket);
    const cal = ov.calibration.reliability.length ? reliabilityChart(ov.calibration.reliability) : null;
    charts.push(eff, share);
    if (cal) charts.push(cal);
    mount(body,
      head,
      h('div', { class: 'grid-2' }, cons, calibrationCard(ov, cal)),
      h('section', { class: 'card' }, cardHead('evolution', t('evo.effortTitle')),
        h('p', { class: 'lead', text: t('evo.effortLead') }), eff.el,
        h('p', { class: 'note', text: t('evo.effortNote') })),
      h('div', { class: 'grid-2' },
        h('section', { class: 'card' }, cardHead('chart', t('evo.shareTitle')),
          h('p', { class: 'lead', text: t('evo.shareLead', { n: bucket }) }), share.el),
        libraryCard(tl.events)));
  }

  function kpis(ov) {
    const e = ov.episodes;
    const c = ov.calibration;
    const lib = ov.library;
    const calibrated = c.judged >= 10 && c.ece != null;
    return h('div', { class: 'kpis' },
      kpi('memory', t('kpi.episodes'), num(e.total), t('kpi.episodesSub', { n: num(e.solved) })),
      kpi('check-circle', t('kpi.recentRate'), pct(e.recent_rate), t('kpi.recentRateSub', { n: e.window })),
      kpi('zap', t('kpi.effort'), e.median_candidates_recent != null ? num(e.median_candidates_recent) : '—',
        e.median_candidates_recent == null ? t('kpi.noData')
          : e.total >= 2 * e.window && e.median_candidates_first != null
            ? t('kpi.effortSub', { first: num(e.median_candidates_first), n: e.window })
            : t('kpi.effortSubEarly', { m: 2 * e.window })),
      kpi('layers', t('kpi.fromMemory'), pct(e.recent_from_memory), t('kpi.fromMemorySub', { n: e.window })),
      kpi('spark', t('kpi.abstractions'), num(lib.active_abstractions), t('kpi.abstractionsSub', { v: lib.version, n: lib.versions })),
      kpi('target', t('kpi.calibration'), calibrated ? num(c.ece, 3) : '—',
        calibrated ? t('kpi.calibrationSub', { brier: num(c.brier, 3), n: c.judged }) : t('kpi.calibrationWait', { n: c.judged })),
      kpi('safety', t('kpi.audit'), ov.audit_valid ? badge('good', t('kpi.auditOk')) : badge('critical', t('kpi.auditBroken')),
        t('kpi.auditSub', { n: num(ov.stats.audit_entries) })));
  }

  function consolidationCard(ov) {
    const w = (ctx.status && ctx.status.worker) || ov.worker;
    const ap = w.autopilot;
    const cons = ov.consolidation;
    const sw = h('input', { type: 'checkbox', role: 'switch', checked: ap.enabled });
    sw.addEventListener('change', async () => {
      sw.disabled = true;
      try {
        await runJob('/api/autopilot', { enabled: sw.checked });
        toast(sw.checked ? t('evo.autoOnToast') : t('evo.autoOffToast'), 'good');
        ctx.poll();
      } catch (err) {
        sw.checked = !sw.checked;
        toast(errorText(err), 'critical');
      }
      sw.disabled = false;
    });
    live.btn = h('button', { class: 'btn primary', type: 'button', onclick: consolidate }, icon('layers'), t('evo.consolidateNow'));
    live.state = h('span', { class: 'row muted small' });
    updateLive();
    return h('section', { class: 'card' },
      cardHead('layers', t('evo.consolidationTitle')),
      h('p', { class: 'lead', text: t('evo.consolidationLead', { n: cons.min_new }) }),
      h('div', { class: 'stack-sm' },
        h('div', { class: 'row' }, h('span', { text: t('evo.newSolved', { k: cons.new_solved, n: cons.min_new }) }),
          h('span', { class: 'spacer' }), cons.new_solved >= cons.min_new ? badge('info', t('evo.due')) : null),
        meter(cons.new_solved / Math.max(1, cons.min_new)),
        h('label', { class: 'switch' }, sw, h('span', null, h('strong', { text: t('evo.autopilot') }),
          h('span', { text: t('evo.autopilotHint', { s: num(ap.idle_seconds) }) }))),
        h('div', { class: 'row' }, live.btn, live.state)),
      lastReport ? report(lastReport) : null);
  }

  function report(rep) {
    const r = rep.result || {};
    const promoted = r.promoted || [];
    const rejected = r.rejected || [];
    return h('div', { class: 'report' },
      h('div', { class: 'row' },
        r.changed ? badge('good', t('evo.reportChanged', { n: promoted.length })) : badge('neutral', t('evo.reportUnchanged')),
        h('span', { class: 'muted small', text: `${rep.origin === 'autopilot' ? t('origin.autopilot') : t('origin.user')} · ${ago(rep.finished)}` })),
      promoted.length ? h('ul', null, promoted.map((p) => h('li', null, h('code', { text: `${p.name} := ${p.body}` }),
        h('span', { class: 'muted small', text: `  ${t('evo.mdlGain', { g: num(p.mdl_gain, 1) })}` })))) : null,
      h('p', { class: 'muted small', text: t('evo.reportMeta', {
        proposed: r.proposed || 0, rejected: rejected.length, val: r.validation_tasks || 0,
        gate: num(r.gate_candidates || 0), time: secs(r.wall_s || 0),
      }) }),
      rejected.length ? h('details', null, h('summary', { class: 'small', text: t('evo.rejectedReasons') }),
        h('ul', { class: 'small' }, rejected.slice(0, 10).map((p) => h('li', null, h('code', { text: p.body || p.name || '?' }),
          h('span', { class: 'muted', text: ` · ${(p.gate && p.gate.reason) || p.reason || ''}` }))))) : null,
      r.revisited ? h('p', { class: 'muted small', text: t('evo.revisited', { n: r.revisited, k: r.revisited_solved }) }) : null);
  }

  function updateLive() {
    if (!live.btn) return;
    const w = ctx.status && ctx.status.worker;
    const job = w && w.background && w.background.kind === 'consolidate' ? w.background : null;
    const busyOther = w && w.background && !job;
    live.btn.disabled = !!job || !!busyOther;
    if (job) mount(live.state, spinner(true), h('span', { text: job.origin === 'autopilot' ? t('evo.autoRunning') : t('evo.consolidating') }));
    else if (busyOther) mount(live.state, h('span', { text: t('evo.waitBusy') }));
    else mount(live.state);
  }

  async function consolidate() {
    live.btn.disabled = true;
    mount(live.state, spinner(true), h('span', { text: t('evo.consolidating') }));
    try {
      const result = await runJob('/api/consolidate', {});
      toast(result.changed ? t('evo.promotedToast', { n: result.promoted.length }) : t('evo.nothingToast'), result.changed ? 'good' : 'info');
    } catch (err) {
      toast(errorText(err), 'critical');
    }
    if (alive) load();
  }

  function calibrationCard(ov, chart) {
    const c = ov.calibration;
    return h('section', { class: 'card' }, cardHead('target', t('evo.calibrationTitle')),
      h('p', { class: 'lead', text: t('evo.calibrationLead') }),
      chart ? [chart.el, h('p', { class: 'note', text: t('evo.calibrationNote', { ece: num(c.ece, 3), brier: num(c.brier, 3), n: c.judged, u: c.updates }) })]
        : emptyState('target', t('evo.calibrationEmpty'), t('evo.calibrationEmptyText', { n: c.judged })));
  }

  function libraryCard(events) {
    const list = [...events].reverse().slice(0, 25);
    return h('section', { class: 'card' }, cardHead('branch', t('evo.libraryTitle'), h('a', { class: 'small', href: '#/memory', text: t('evo.openMemory') })),
      list.length ? h('div', { class: 'events' }, list.map((ev) => h('div', { class: 'event' },
        icon(ev.kind === 'add_abstraction' ? 'spark' : 'archive'),
        h('div', null,
          h('div', null, h('strong', { class: 'mono', text: ev.name || '' }), ' ',
            h('span', { class: 'muted', text: ev.kind === 'add_abstraction' ? t('evo.added') : t('evo.archived') })),
          ev.body ? h('div', { class: 'body', text: ev.body }) : null),
        h('span', { class: 'when', text: ago(ev.t) }))))
        : emptyState('spark', t('evo.libraryEmpty'), t('evo.libraryEmptyText')));
  }

  const off = ctx.onStatus((st, prev) => {
    updateLive();
    if (!pulseChanged(st, prev)) return;
    clearTimeout(pending);
    pending = setTimeout(() => { if (alive) load(); }, Math.max(0, 4000 - (Date.now() - lastLoad)));
  });
  load();
  return () => {
    alive = false;
    off();
    clearTimeout(pending);
    charts.forEach((c) => c.destroy());
  };
}
