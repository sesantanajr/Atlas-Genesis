// Safety: the audit chain, the policy that the running system cannot change,
// the resource profile, the interpreter's sandbox limits, and what this app
// can and cannot do.
import { get } from '../api.js';
import { t, num, when } from '../i18n.js';
import { h, icon, badge, mount, spinner, emptyState, errorText, dataTable, pulseChanged } from '../ui.js';

function cardHead(iconName, title, ...extra) {
  return h('div', { class: 'card-head' }, h('h2', null, icon(iconName), title), extra.length ? h('div', { class: 'row' }, extra) : null);
}

function kv(rows) {
  return dataTable([
    { label: t('col.item'), render: (r) => r[0] },
    { label: t('col.value'), num: true, render: (r) => r[1] },
  ], rows);
}

function no(label) {
  return [label, h('span', { class: 'cell-icon' }, icon('lock'), t('safety.no'))];
}

function compactDetail(detail) {
  if (detail == null) return '';
  const text = typeof detail === 'string' ? detail : JSON.stringify(detail);
  return text.length > 140 ? `${text.slice(0, 140)}…` : text;
}

export function render(root, ctx) {
  let alive = true;
  const body = h('div', { class: 'stack' }, h('div', { class: 'thinking' }, spinner(), h('span', { text: t('common.loading') })));
  root.append(body);

  async function load() {
    try {
      const [safety, audit] = await Promise.all([get('/api/safety'), get('/api/audit?limit=120')]);
      if (alive) draw(safety, audit);
    } catch (err) {
      if (alive) mount(body, h('section', { class: 'card' }, emptyState('alert', t('err.loadTitle'), errorText(err))));
    }
  }

  function draw(sf, audit) {
    const p = sf.policy;
    const prof = sf.profile;
    mount(body,
      h('section', { class: 'card' },
        cardHead('safety', t('safety.auditTitle'),
          audit.valid ? badge('good', t('safety.chainOk')) : badge('critical', t('safety.chainBroken'))),
        h('p', { class: 'lead', text: t('safety.auditLead', { n: num(audit.total) }) }),
        dataTable([
          { key: 'seq', label: '#', num: true },
          { label: t('col.when'), nowrap: true, render: (e) => when(e.ts) },
          { label: t('col.actor'), render: (e) => h('span', { class: 'cell-icon' }, icon(e.actor === 'operator' ? 'user' : e.actor === 'lab' ? 'lab' : 'bot'), e.actor) },
          { key: 'action', label: t('col.action'), mono: true },
          { label: t('col.detail'), mono: true, truncate: true, render: (e) => compactDetail(e.detail) },
          { label: t('col.hash'), mono: true, render: (e) => (e.hash || '').slice(0, 12) },
        ], audit.entries)),
      h('div', { class: 'grid-2' },
        h('section', { class: 'card' },
          cardHead('lock', t('safety.policyTitle')),
          h('p', { class: 'lead', text: t('safety.policyLead') }),
          kv([
            [t('safety.fingerprint'), h('span', { class: 'mono', text: p.fingerprint })],
            no(t('safety.network')),
            no(t('safety.hostCode')),
            no(t('safety.replication')),
            no(t('safety.infrastructure')),
            [t('safety.maxCandidates'), num(p.max_candidates_per_task)],
            [t('safety.maxCpu'), `${num(p.max_cpu_seconds_per_task)} s`],
            [t('safety.autoApprove'), t(`risk.${p.auto_approve_max_risk}`)],
          ]),
          h('div', { class: 'section-label', text: t('safety.protected') }),
          h('div', { class: 'chips' }, p.protected.map((x) => h('span', { class: 'tag' }, icon('lock'), x)))),
        h('section', { class: 'card' },
          cardHead('cpu', t('safety.profileTitle', { name: prof.name })),
          h('p', { class: 'lead', text: t('safety.profileLead') }),
          kv([
            [t('safety.ram'), `${num(prof.ram_gb)} GB`],
            [t('safety.vcpus'), num(prof.vcpus)],
            [t('safety.tiers'), prof.tiers.map((x) => num(x)).join(' · ')],
            [t('safety.maxCost'), num(prof.max_cost)],
            [t('safety.maxEntries'), num(prof.max_entries)],
            [t('safety.cpuPerTask'), `${num(prof.cpu_seconds_per_task)} s`],
            [t('safety.corpus'), num(prof.consolidation_corpus)],
          ]),
          h('div', { class: 'section-label', text: t('safety.sandbox') }),
          kv([
            [t('safety.maxInt'), num(sf.sandbox.max_int)],
            [t('safety.maxLen'), num(sf.sandbox.max_len)],
            [t('safety.maxRange'), num(sf.sandbox.max_range)],
          ]))),
      h('section', { class: 'card' },
        cardHead('info', t('safety.appTitle')),
        h('div', { class: 'grid-2' },
          h('div', null, h('div', { class: 'section-label', text: t('safety.can') }),
            h('ul', { class: 'help-list' }, ['can1', 'can2', 'can3', 'can4'].map((k) => h('li', { text: t(`safety.${k}`) })))),
          h('div', null, h('div', { class: 'section-label', text: t('safety.cannot') }),
            h('ul', { class: 'help-list' }, ['cannot1', 'cannot2', 'cannot3', 'cannot4', 'cannot5'].map((k) => h('li', { text: t(`safety.${k}`) })))))));
  }

  const off = ctx.onStatus((st, prev) => { if (pulseChanged(st, prev)) load(); });
  load();
  return () => { alive = false; off(); };
}
