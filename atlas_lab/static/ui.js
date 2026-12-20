// Small DOM helpers. Text always goes in through textContent: nothing that
// comes from the server or the user is ever parsed as HTML.
import { t } from './i18n.js';

const SVG_NS = 'http://www.w3.org/2000/svg';

function setAttrs(el, attrs) {
  if (!attrs) return;
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === 'class') el.setAttribute('class', Array.isArray(value) ? value.filter(Boolean).join(' ') : value);
    else if (key === 'text') el.textContent = value;
    else if (key === 'dataset') Object.assign(el.dataset, value);
    else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2), value);
    else if (key === 'style') throw new Error('inline style attributes are blocked by the CSP');
    else if (key === 'value' || key === 'checked') { /* set after children */ }
    else el.setAttribute(key, value === true ? '' : String(value));
  }
}

function addChildren(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false || child === true) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
}

/** Create an HTML element: h('button', {class: 'btn', onclick}, 'Label'). */
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  setAttrs(el, attrs);
  addChildren(el, children);
  if (attrs && attrs.value !== undefined && attrs.value !== null) el.value = attrs.value;
  if (attrs && 'checked' in attrs) el.checked = !!attrs.checked;
  return el;
}

/** Create an SVG element. */
export function s(tag, attrs, ...children) {
  const el = document.createElementNS(SVG_NS, tag);
  setAttrs(el, attrs);
  addChildren(el, children);
  return el;
}

export function clear(el) {
  while (el.firstChild) el.firstChild.remove();
  return el;
}

export function mount(el, ...children) {
  clear(el);
  addChildren(el, children);
  return el;
}

// ------------------------------------------------------------------ icons
// Simple 24x24 line icons drawn for Atlas Lab.
const ICONS = {
  download: [['path', { d: 'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4' }]],
  lab: [['path', { d: 'M9 3h6M10 3v6l-5.4 9.3A1.8 1.8 0 0 0 6.2 21h11.6a1.8 1.8 0 0 0 1.6-2.7L14 9V3M7.4 15h9.2' }]],
  evolution: [['polyline', { points: '3 17 9 11 13 15 21 7' }], ['polyline', { points: '15 7 21 7 21 13' }]],
  training: [['path', { d: 'M17 2l3 3-3 3M4 11V9a4 4 0 0 1 4-4h12M7 22l-3-3 3-3M20 13v2a4 4 0 0 1-4 4H4' }]],
  memory: [['ellipse', { cx: 12, cy: 5, rx: 8, ry: 3 }], ['path', { d: 'M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5' }], ['path', { d: 'M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3' }]],
  safety: [['path', { d: 'M12 3l8 3v6c0 4.8-3.4 8.4-8 9.6C7.4 20.4 4 16.8 4 12V6z' }], ['polyline', { points: '9 12 11.2 14.2 15.5 9.8' }]],
  sun: [['circle', { cx: 12, cy: 12, r: 4 }], ['path', { d: 'M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4' }]],
  moon: [['path', { d: 'M20.5 14.2A8.5 8.5 0 1 1 9.8 3.5a6.6 6.6 0 0 0 10.7 10.7z' }]],
  auto: [['circle', { cx: 12, cy: 12, r: 9 }], ['path', { d: 'M12 3a9 9 0 0 1 0 18z', fill: 'currentColor', stroke: 'none' }]],
  play: [['polygon', { points: '7 4.5 19 12 7 19.5', fill: 'currentColor', stroke: 'none' }]],
  stop: [['rect', { x: 6, y: 6, width: 12, height: 12, rx: 2, fill: 'currentColor', stroke: 'none' }]],
  check: [['polyline', { points: '5 12.5 10 17.5 19 7' }]],
  x: [['path', { d: 'M6 6l12 12M18 6L6 18' }]],
  copy: [['rect', { x: 9, y: 9, width: 11, height: 11, rx: 2 }], ['path', { d: 'M5 15h-.5A1.5 1.5 0 0 1 3 13.5v-9A1.5 1.5 0 0 1 4.5 3h9A1.5 1.5 0 0 1 15 4.5V5' }]],
  help: [['circle', { cx: 12, cy: 12, r: 9 }], ['path', { d: 'M9.6 9.2a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.5M12 17h.01' }]],
  spark: [['path', { d: 'M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z' }]],
  rollback: [['path', { d: 'M3.5 12a8.5 8.5 0 1 0 2.5-6' }], ['polyline', { points: '3 4 3 9 8 9' }]],
  clock: [['circle', { cx: 12, cy: 12, r: 9 }], ['polyline', { points: '12 7 12 12 15.5 14' }]],
  zap: [['polygon', { points: '13 2 4 14 11 14 10 22 20 10 13 10 13 2' }]],
  layers: [['polygon', { points: '12 3 21 8 12 13 3 8 12 3' }], ['polyline', { points: '3 12.5 12 17.5 21 12.5' }], ['polyline', { points: '3 17 12 22 21 17' }]],
  branch: [['circle', { cx: 6, cy: 6, r: 2.5 }], ['circle', { cx: 6, cy: 18, r: 2.5 }], ['circle', { cx: 18, cy: 7, r: 2.5 }], ['path', { d: 'M6 8.5v7M18 9.5c0 4-3.4 5.6-9.4 6.9' }]],
  gate: [['path', { d: 'M12 4v16M7 20h10M5 7h14M12 4L5 7M12 4l7 3M2 14a3 3 0 0 0 6 0L5 7zM16 14a3 3 0 0 0 6 0l-3-7z' }]],
  info: [['circle', { cx: 12, cy: 12, r: 9 }], ['path', { d: 'M12 11v6M12 7.5h.01' }]],
  alert: [['path', { d: 'M10.3 4.2L2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0z' }], ['path', { d: 'M12 9.5v4M12 17h.01' }]],
  octagon: [['polygon', { points: '8 2.5 16 2.5 21.5 8 21.5 16 16 21.5 8 21.5 2.5 16 2.5 8' }], ['path', { d: 'M12 7.5v5M12 16h.01' }]],
  'check-circle': [['circle', { cx: 12, cy: 12, r: 9 }], ['polyline', { points: '8 12.5 11 15.5 16.5 9.5' }]],
  'x-circle': [['circle', { cx: 12, cy: 12, r: 9 }], ['path', { d: 'M9 9l6 6M15 9l-6 6' }]],
  lock: [['rect', { x: 5, y: 10.5, width: 14, height: 10.5, rx: 2 }], ['path', { d: 'M8 10.5V7.5a4 4 0 0 1 8 0v3' }]],
  search: [['circle', { cx: 11, cy: 11, r: 7 }], ['path', { d: 'M20 20l-4-4' }]],
  table: [['rect', { x: 3, y: 4, width: 18, height: 16, rx: 2 }], ['path', { d: 'M3 9.5h18M3 15h18M9 4v16' }]],
  chart: [['path', { d: 'M4 20V11M10 20V5M16 20v-6M3 20h18' }]],
  chevron: [['polyline', { points: '9 6 15 12 9 18' }]],
  arrow: [['path', { d: 'M5 12h14M13 6l6 6-6 6' }]],
  cpu: [['rect', { x: 6, y: 6, width: 12, height: 12, rx: 2 }], ['rect', { x: 9.5, y: 9.5, width: 5, height: 5, rx: 0.5 }], ['path', { d: 'M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3' }]],
  target: [['circle', { cx: 12, cy: 12, r: 9 }], ['circle', { cx: 12, cy: 12, r: 5 }], ['circle', { cx: 12, cy: 12, r: 1, fill: 'currentColor' }]],
  refresh: [['path', { d: 'M20 11a8 8 0 0 0-14.6-4.5M4 4v4h4M4 13a8 8 0 0 0 14.6 4.5M20 20v-4h-4' }]],
  dice: [['rect', { x: 3.5, y: 3.5, width: 17, height: 17, rx: 4 }], ['path', { d: 'M8.5 8.5h.01M15.5 15.5h.01M12 12h.01M15.5 8.5h.01M8.5 15.5h.01', 'stroke-width': 2.8 }]],
  archive: [['rect', { x: 3, y: 4, width: 18, height: 4, rx: 1 }], ['path', { d: 'M5 8v11a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8M10 12h4' }]],
  user: [['circle', { cx: 12, cy: 8, r: 4 }], ['path', { d: 'M4 21a8 8 0 0 1 16 0' }]],
  bot: [['rect', { x: 4, y: 8, width: 16, height: 12, rx: 3 }], ['path', { d: 'M12 4v4M9 13h.01M15 13h.01M9 17h6' }]],
  chat: [['path', { d: 'M20 12.5a7.5 7.5 0 0 1-11 6.6L4 20.5l1.4-4.6A7.5 7.5 0 1 1 20 12.5z' }], ['path', { d: 'M9 12.5h.01M12.5 12.5h.01M16 12.5h.01', 'stroke-width': 2.6 }]],
  send: [['path', { d: 'M4 12l16-8-6 16-2.5-6.5z' }], ['path', { d: 'M11.5 13.5L20 4' }]],
  globe: [['circle', { cx: 12, cy: 12, r: 9 }], ['path', { d: 'M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z' }]],
  book: [['path', { d: 'M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z' }], ['path', { d: 'M4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5M8 7.5h8M8 11h6' }]],
  list: [['path', { d: 'M9 6h11M9 12h11M9 18h11' }], ['path', { d: 'M4.5 6h.01M4.5 12h.01M4.5 18h.01', 'stroke-width': 2.6 }]],
  link: [['path', { d: 'M10 14a4.5 4.5 0 0 0 6.4 0l3.2-3.2a4.5 4.5 0 0 0-6.4-6.4l-1.1 1.1' }], ['path', { d: 'M14 10a4.5 4.5 0 0 0-6.4 0l-3.2 3.2a4.5 4.5 0 0 0 6.4 6.4l1.1-1.1' }]],
  edit: [['path', { d: 'M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z' }], ['path', { d: 'M13.5 6.5l4 4' }]],
};
ICONS.library = ICONS.book;
ICONS.knowledge = ICONS.globe;

export function icon(name, cls) {
  const spec = ICONS[name] || ICONS.info;
  return s('svg', {
    viewBox: '0 0 24 24', width: 20, height: 20, fill: 'none', stroke: 'currentColor',
    'stroke-width': 1.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round',
    'aria-hidden': 'true', focusable: 'false', class: cls,
  }, spec.map(([tag, attrs]) => s(tag, attrs)));
}

// ------------------------------------------------------------- components
const STATUS_ICON = { good: 'check-circle', warning: 'alert', serious: 'alert', critical: 'octagon', info: 'info', neutral: 'info' };

/** Status is never colour alone: icon + label, the icon in the status colour. */
export function badge(kind, label, iconName) {
  return h('span', { class: ['badge', kind] }, icon(iconName || STATUS_ICON[kind] || 'info'), h('span', { text: label }));
}

export function spinner(small) {
  return h('span', { class: ['spinner', small && 'small'], role: 'presentation' });
}

export function emptyState(iconName, title, text, ...actions) {
  return h('div', { class: 'empty' }, icon(iconName), h('strong', { text: title }), text ? h('p', { text }) : null,
    actions.length ? h('div', { class: 'row' }, actions) : null);
}

export function meter(value) {
  const bar = h('span');
  bar.style.width = `${Math.max(0, Math.min(1, value || 0)) * 100}%`;
  return h('div', { class: 'meter', role: 'presentation' }, bar);
}

export function progressBar(value) {
  const bar = h('span');
  const el = h('div', { class: 'progress', role: 'progressbar', 'aria-valuemin': 0, 'aria-valuemax': 100 }, bar);
  const set = (v) => {
    const p = Math.max(0, Math.min(1, v || 0));
    bar.style.width = `${p * 100}%`;
    el.setAttribute('aria-valuenow', String(Math.round(p * 100)));
  };
  set(value);
  return { el, set };
}

export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast(t('common.copied'), 'good', 1800);
  } catch (_) {
    toast(t('common.copyFailed'), 'warning');
  }
}

export function codeBlock(text, { copy = true } = {}) {
  return h('div', { class: 'code' }, h('span', { text }),
    copy ? h('button', {
      class: 'btn ghost icon copy', type: 'button', title: t('common.copy'), 'aria-label': t('common.copy'),
      onclick: () => copyText(text),
    }, icon('copy')) : null);
}

export function toast(message, kind = 'info', timeout = 4500) {
  const host = document.getElementById('toasts');
  if (!host) return;
  const el = h('div', { class: ['toast', kind], role: kind === 'critical' ? 'alert' : 'status' },
    icon(STATUS_ICON[kind] || 'info'), h('div', { text: message }));
  host.append(el);
  while (host.children.length > 4) host.firstChild.remove();
  setTimeout(() => el.remove(), timeout);
}

/** A modal dialog. Resolves with the value of the button that closed it. */
export function openDialog({ title, body, actions = [], narrow = false, titleExtra = null }) {
  const dlg = h('dialog', { class: narrow ? 'narrow' : null, 'aria-label': title });
  const closeBtn = h('button', {
    class: 'btn ghost icon', type: 'button', 'aria-label': t('common.close'), onclick: () => dlg.close(''),
  }, icon('x'));
  dlg.append(
    h('div', { class: 'dialog-head' }, h('h2', null, h('span', { text: title }), titleExtra), closeBtn),
    h('div', { class: 'dialog-body' }, body),
    actions.length ? h('div', { class: 'dialog-foot' }, actions.map((a) => h('button', {
      class: ['btn', a.primary && 'primary', a.danger && 'danger'], type: 'button',
      onclick: () => dlg.close(a.value),
    }, a.icon ? icon(a.icon) : null, a.label))) : null,
  );
  document.body.append(dlg);
  return new Promise((resolve) => {
    dlg.addEventListener('close', () => { dlg.remove(); resolve(dlg.returnValue); });
    dlg.showModal();
  });
}

export async function confirmDialog({ title, text, confirm, danger = false }) {
  const value = await openDialog({
    title, narrow: true,
    body: h('p', { text }),
    actions: [
      { label: t('common.cancel'), value: 'cancel' },
      { label: confirm, value: 'ok', primary: !danger, danger, icon: danger ? 'rollback' : null },
    ],
  });
  return value === 'ok';
}

/** A user-facing message for an API or job error. */
export function errorText(err) {
  if (!err) return t('err.unknown');
  if (err.code === 'offline') return t('err.offline');
  if (err.code === 'cancelled') return t('err.cancelled');
  if (err.code === 'bad_examples') return t('err.badExamples', { msg: err.message });
  if (err.status === 503) return t('err.unavailable');
  return err.message || t('err.unknown');
}

export function strategyClass(p) {
  if (!p.solved) return 'none';
  return ['recall', 'reuse', 'search'].includes(p.strategy) ? p.strategy : 'search';
}

/** Build a data table. columns: [{key, label, num, mono, render(row)}]. */
export function dataTable(columns, rows, { onRowClick, empty } = {}) {
  if (!rows.length && empty) return empty;
  return h('div', { class: 'table-wrap' }, h('table', { class: 'data' },
    h('thead', null, h('tr', null, columns.map((c) => h('th', { class: c.num ? 'num' : null, scope: 'col', text: c.label })))),
    h('tbody', null, rows.map((row) => {
      const tr = h('tr', {
        class: onRowClick ? 'clickable' : null,
        tabindex: onRowClick ? 0 : null,
        onclick: onRowClick ? () => onRowClick(row) : null,
        onkeydown: onRowClick ? (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onRowClick(row); } } : null,
      }, columns.map((c) => {
        const v = c.render ? c.render(row) : row[c.key];
        return h('td', { class: [c.num && 'num', c.mono && 'mono', c.truncate && 'truncate', c.nowrap && 'nowrap'], title: c.truncate && typeof v === 'string' ? v : null }, v);
      }));
      return tr;
    }))));
}

/** True when the memory changed between two status polls. */
export function pulseChanged(status, previous) {
  if (!status || !status.pulse || !previous || !previous.pulse) return false;
  const a = status.pulse;
  const b = previous.pulse;
  return a.episodes !== b.episodes || a.judged !== b.judged || a.versions !== b.versions || a.audit !== b.audit;
}
