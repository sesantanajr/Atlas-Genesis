// SVG charts for Atlas Lab, drawn without a library.
// Colour encodes the solving strategy, always in the same order
// (recall = slot 1, reuse = slot 2, search = slot 3, unsolved = neutral grey);
// every chart has a legend or direct labels, a hover tooltip and a table view.
import { h, s, mount, clear, icon, dataTable, strategyClass } from './ui.js';
import { t, num, pct, compact } from './i18n.js';

const STRATS = ['recall', 'reuse', 'search'];

function median(xs) {
  const v = [...xs].sort((a, b) => a - b);
  if (!v.length) return null;
  const m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
}

function legendEl(items) {
  return h('ul', { class: 'legend' }, items.map((it) => h('li', null, h('span', { class: ['sw', it.cls] }), it.label)));
}

/** Frame shared by all charts: legend, plot, tooltip, table toggle, resize. */
function makeChart({ label, legend, height, draw, table }) {
  const plot = h('div', { class: 'chart-plot', role: 'img', 'aria-label': label });
  const tip = h('div', { class: 'tooltip', hidden: true });
  const tableBox = h('div', { class: 'chart-table', hidden: true });
  let showingTable = false;
  const toggle = table ? h('button', {
    class: 'btn ghost small', type: 'button', 'aria-pressed': 'false',
    onclick: () => {
      showingTable = !showingTable;
      toggle.setAttribute('aria-pressed', String(showingTable));
      mount(toggle, icon(showingTable ? 'chart' : 'table'), showingTable ? t('chart.showChart') : t('chart.showTable'));
      if (showingTable && !tableBox.firstChild) tableBox.append(table());
      tableBox.hidden = !showingTable;
      area.hidden = showingTable;
    },
  }, icon('table'), t('chart.showTable')) : null;
  const area = h('div', { class: 'chart-area' }, plot, tip);
  const el = h('figure', { class: 'chart' }, legend ? legendEl(legend) : null, area, tableBox,
    toggle ? h('div', { class: 'chart-foot' }, h('span'), toggle) : null);

  const tooltip = {
    show(x, y, title, rows) {
      mount(tip, h('div', { class: 't', text: title }),
        rows.map(([k, v]) => h('div', { class: 'r' }, h('span', { text: k }), h('span', { text: v }))));
      tip.hidden = false;
      const pw = plot.clientWidth;
      const tw = tip.offsetWidth;
      const left = x + 16 + tw > pw ? x - 16 - tw : x + 16;
      tip.style.left = `${Math.max(0, left)}px`;
      tip.style.top = `${Math.max(0, y - 12)}px`;
    },
    hide() { tip.hidden = true; },
  };

  let width = 0;
  const redraw = () => {
    clear(plot);
    tooltip.hide();
    if (width > 0) plot.append(draw({ width, height, tooltip }));
  };
  const ro = new ResizeObserver(() => {
    const w = Math.floor(plot.clientWidth);
    if (w > 0 && w !== width) { width = w; redraw(); }
  });
  ro.observe(plot);
  return { el, destroy: () => ro.disconnect() };
}

function svgRoot(W, H) {
  return s('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}` });
}

function pointer(svg, ev) {
  const r = svg.getBoundingClientRect();
  return [ev.clientX - r.left, ev.clientY - r.top];
}

function niceIndexTicks(n, max) {
  if (n <= 1) return [0];
  const raw = (n - 1) / Math.max(1, max);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = Math.max(1, [1, 2, 5, 10].map((k) => k * mag).find((k) => k >= raw) || 10 * mag);
  const out = [];
  for (let v = 0; v <= n - 1; v += step) out.push(Math.round(v));
  return out;
}

// ------------------------------------------------------------ effort scatter
/** Effort per episode over time, log scale, coloured by strategy, with a
 *  rolling median of solved episodes and a dashed line at each promotion. */
export function effortChart(points, events) {
  const n = points.length;
  const legend = [
    ...STRATS.map((k) => ({ cls: k, label: t(`strategy.${k}`) })),
    { cls: 'none', label: t('strategy.none') },
    { cls: 'line', label: t('chart.rollingMedian') },
    { cls: 'dash', label: t('chart.newAbstraction') },
  ];
  const adds = events.filter((e) => e.kind === 'add_abstraction').map((ev) => {
    let i = points.findIndex((p) => p.t >= ev.t);
    if (i < 0) i = n;
    return { ev, i };
  });

  return makeChart({
    label: t('chart.effortLabel'), legend, height: 290,
    table: () => dataTable([
      { key: 'id', label: '#', num: true },
      { key: 'task', label: t('col.task'), mono: true, truncate: true },
      { key: 'domain', label: t('col.domain') },
      { label: t('col.strategy'), render: (p) => t(`strategy.${strategyClass(p)}`) },
      { label: t('col.candidates'), num: true, render: (p) => num(p.candidates) },
      { label: t('col.confidence'), num: true, render: (p) => pct(p.confidence) },
    ], points.slice(-300).reverse()),
    draw({ width: W, height: H, tooltip }) {
      const m = { l: 52, r: 18, t: 24, b: 40 };
      const pw = W - m.l - m.r;
      const ph = H - m.t - m.b;
      const maxC = Math.max(10, ...points.map((p) => p.candidates || 1));
      const top = Math.max(2, Math.ceil(Math.log10(maxC)));
      const x = (i) => m.l + (n <= 1 ? pw / 2 : (i / (n - 1)) * pw);
      const y = (c) => m.t + ph - (Math.log10(Math.max(1, c)) / top) * ph;
      const svg = svgRoot(W, H);

      for (let k = 0; k <= top; k += 1) {
        const yy = Math.round(y(10 ** k)) + 0.5;
        svg.append(s('line', { class: 'gridline', x1: m.l, x2: W - m.r, y1: yy, y2: yy }));
        svg.append(s('text', { class: 'tick', x: m.l - 8, y: yy + 4, 'text-anchor': 'end' }, compact(10 ** k)));
      }
      const base = Math.round(m.t + ph) + 0.5;
      svg.append(s('line', { class: 'axisline', x1: m.l, x2: W - m.r, y1: base, y2: base }));
      for (const i of niceIndexTicks(n, Math.max(2, Math.floor(pw / 80)))) {
        svg.append(s('text', { class: 'tick', x: x(i), y: base + 17, 'text-anchor': 'middle' }, String(i + 1)));
      }
      svg.append(s('text', { class: 'axis-title', x: W - m.r, y: H - 4, 'text-anchor': 'end' }, t('chart.episodeAxis')));
      svg.append(s('text', { class: 'axis-title', x: 0, y: 11 }, t('chart.candidatesAxis')));

      const labelled = adds.length <= 10;
      for (const { ev, i } of adds) {
        const xx = Math.round(n <= 1 ? x(0) : x(Math.max(0, Math.min(n - 1, i - 0.5)))) + 0.5;
        svg.append(s('line', { class: 'ref', x1: xx, x2: xx, y1: m.t, y2: base }));
        if (labelled) svg.append(s('text', { class: 'ref-label', x: xx + 4, y: m.t + 9 }, ev.name || ''));
      }

      const r = n > 600 ? 3 : 4;
      const marks = s('g');
      points.forEach((p, i) => {
        marks.append(s('circle', { class: `mark fill-${strategyClass(p)}`, cx: x(i).toFixed(1), cy: y(p.candidates).toFixed(1), r }));
      });
      svg.append(marks);

      const solved = [];
      points.forEach((p, i) => { if (p.solved) solved.push([i, p.candidates]); });
      if (solved.length >= 8) {
        const w = Math.max(5, Math.min(25, Math.round(solved.length / 6)));
        const d = solved.map(([i], k) => {
          const lo = Math.max(0, k - Math.floor(w / 2));
          const hi = Math.min(solved.length, lo + w);
          const med = median(solved.slice(lo, hi).map((e) => e[1]));
          return `${x(i).toFixed(1)},${y(med).toFixed(1)}`;
        });
        svg.append(s('path', { class: 'trend', d: `M${d.join('L')}` }));
      }

      const hot = s('circle', { class: 'hot', r: r + 2, cx: -20, cy: -20, fill: 'none' });
      svg.append(hot);
      const overlay = s('rect', { x: m.l - 6, y: m.t - 6, width: pw + 12, height: ph + 12, fill: 'none', 'pointer-events': 'all' });
      overlay.addEventListener('pointermove', (ev) => {
        const [mx, my] = pointer(svg, ev);
        let best = -1;
        let bd = Infinity;
        for (let i = 0; i < n; i += 1) {
          const dx = x(i) - mx;
          const dy = y(points[i].candidates) - my;
          const dd = dx * dx + dy * dy;
          if (dd < bd) { bd = dd; best = i; }
        }
        if (best < 0 || bd > 28 * 28) { tooltip.hide(); hot.setAttribute('cx', -20); return; }
        const p = points[best];
        hot.setAttribute('cx', x(best));
        hot.setAttribute('cy', y(p.candidates));
        tooltip.show(x(best), y(p.candidates), `#${p.id} · ${p.task}`, [
          [t('col.strategy'), t(`strategy.${strategyClass(p)}`)],
          [t('col.candidates'), num(p.candidates)],
          [t('col.confidence'), pct(p.confidence)],
          [t('col.domain'), p.domain || '—'],
          [t('col.feedback'), p.correct === 1 ? t('feedback.correct') : p.correct === 0 ? t('feedback.incorrect') : '—'],
        ]);
      });
      overlay.addEventListener('pointerleave', () => { tooltip.hide(); hot.setAttribute('cx', -20); });
      svg.append(overlay);
      return svg;
    },
  });
}

// --------------------------------------------------- strategy share columns
function roundTop(x, y, w, hgt, r) {
  const rr = Math.max(0, Math.min(r, hgt, w / 2));
  return `M${x},${y + hgt}V${y + rr}Q${x},${y} ${x + rr},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y + hgt}Z`;
}

/** Share of episodes per strategy, in consecutive blocks of `bucket`. */
export function strategyChart(points, bucket = 20) {
  const groups = [];
  for (let i = 0; i < points.length; i += bucket) groups.push(points.slice(i, i + bucket));
  const kept = groups.slice(-24);
  const offset = (groups.length - kept.length) * bucket;
  const order = [...STRATS, 'none'];
  const data = kept.map((g, k) => {
    const c = { recall: 0, reuse: 0, search: 0, none: 0 };
    for (const p of g) c[strategyClass(p)] += 1;
    return { from: offset + k * bucket + 1, to: offset + k * bucket + g.length, n: g.length, c };
  });
  const legend = order.map((k) => ({ cls: k, label: t(`strategy.${k}`) }));

  return makeChart({
    label: t('chart.shareLabel'), legend, height: 250,
    table: () => dataTable([
      { label: t('col.episodes'), render: (d) => `${d.from}–${d.to}` },
      ...order.map((k) => ({ label: t(`strategy.${k}`), num: true, render: (d) => `${d.c[k]} (${pct(d.c[k] / d.n)})` })),
    ], data),
    draw({ width: W, height: H, tooltip }) {
      const m = { l: 44, r: 12, t: 12, b: 36 };
      const pw = W - m.l - m.r;
      const ph = H - m.t - m.b;
      const band = pw / Math.max(1, data.length);
      const bw = Math.max(6, Math.min(24, band * 0.62));
      const svg = svgRoot(W, H);
      for (const v of [0, 0.25, 0.5, 0.75, 1]) {
        const yy = Math.round(m.t + ph - v * ph) + 0.5;
        svg.append(s('line', { class: v === 0 ? 'axisline' : 'gridline', x1: m.l, x2: W - m.r, y1: yy, y2: yy }));
        svg.append(s('text', { class: 'tick', x: m.l - 8, y: yy + 4, 'text-anchor': 'end' }, pct(v)));
      }
      const every = Math.max(1, Math.ceil(data.length / Math.max(1, Math.floor(pw / 64))));
      data.forEach((d, k) => {
        const cx = m.l + band * k + band / 2;
        const x0 = cx - bw / 2;
        let yBase = m.t + ph;
        const segs = order.filter((key) => d.c[key] > 0);
        segs.forEach((key, idx) => {
          const hgt = (d.c[key] / d.n) * ph;
          const last = idx === segs.length - 1;
          const gap = last ? 0 : 2;
          const yTop = yBase - hgt;
          const shown = Math.max(0, hgt - gap);
          if (last) svg.append(s('path', { class: `fill-${key}`, d: roundTop(x0, yTop + gap, bw, shown, 4) }));
          else svg.append(s('rect', { class: `fill-${key}`, x: x0, y: yTop + gap, width: bw, height: shown }));
          yBase = yTop;
        });
        if (k % every === 0) {
          svg.append(s('text', { class: 'tick', x: cx, y: m.t + ph + 17, 'text-anchor': 'middle' }, `${d.from}–${d.to}`));
        }
        const hit = s('rect', { class: 'band-hover', x: m.l + band * k, y: m.t, width: band, height: ph });
        hit.addEventListener('pointerenter', () => {
          hit.classList.add('on');
          tooltip.show(cx, m.t + 8, t('chart.episodesRange', { from: d.from, to: d.to }),
            order.map((key) => [t(`strategy.${key}`), `${d.c[key]} · ${pct(d.c[key] / d.n)}`]));
        });
        hit.addEventListener('pointerleave', () => { hit.classList.remove('on'); tooltip.hide(); });
        svg.append(hit);
      });
      svg.append(s('text', { class: 'axis-title', x: W - m.r, y: H - 3, 'text-anchor': 'end' }, t('chart.episodeBlocks', { n: bucket })));
      return svg;
    },
  });
}

// ------------------------------------------------------------- calibration
/** Reliability diagram: declared confidence vs observed accuracy, per bin. */
export function reliabilityChart(rows) {
  return makeChart({
    label: t('chart.calibrationLabel'), height: 260,
    legend: [{ cls: 'acc', label: t('chart.accuracyAxis') }, { cls: 'dash', label: t('chart.perfect') }],
    table: () => dataTable([
      { key: 'bin', label: t('col.bin') },
      { key: 'n', label: 'n', num: true },
      { label: t('col.meanConfidence'), num: true, render: (r) => pct(r.confidence) },
      { label: t('col.accuracy'), num: true, render: (r) => pct(r.accuracy) },
    ], rows),
    draw({ width: W, height: H, tooltip }) {
      const m = { l: 44, r: 16, t: 28, b: 40 };
      const pw = W - m.l - m.r;
      const ph = H - m.t - m.b;
      const x = (v) => m.l + v * pw;
      const y = (v) => m.t + ph - v * ph;
      const svg = svgRoot(W, H);
      for (const v of [0, 0.25, 0.5, 0.75, 1]) {
        const yy = Math.round(y(v)) + 0.5;
        svg.append(s('line', { class: v === 0 ? 'axisline' : 'gridline', x1: m.l, x2: W - m.r, y1: yy, y2: yy }));
        svg.append(s('text', { class: 'tick', x: m.l - 8, y: yy + 4, 'text-anchor': 'end' }, pct(v)));
        svg.append(s('text', { class: 'tick', x: x(v), y: m.t + ph + 17, 'text-anchor': 'middle' }, pct(v)));
      }
      svg.append(s('line', { class: 'ref', x1: x(0), y1: y(0), x2: x(1), y2: y(1) }));
      svg.append(s('text', { class: 'axis-title', x: W - m.r, y: H - 3, 'text-anchor': 'end' }, t('chart.confidenceAxis')));
      svg.append(s('text', { class: 'axis-title', x: 0, y: 10 }, t('chart.accuracyAxis')));
      if (rows.length > 1) {
        svg.append(s('path', { class: 'series', d: `M${rows.map((r) => `${x(r.confidence).toFixed(1)},${y(r.accuracy).toFixed(1)}`).join('L')}` }));
      }
      rows.forEach((r) => {
        const c = s('circle', { class: 'mark fill-s1', cx: x(r.confidence), cy: y(r.accuracy), r: 5 });
        svg.append(c);
      });
      const overlay = s('rect', { x: m.l - 8, y: m.t - 8, width: pw + 16, height: ph + 16, fill: 'none', 'pointer-events': 'all' });
      overlay.addEventListener('pointermove', (ev) => {
        const [mx, my] = pointer(svg, ev);
        let best = null;
        let bd = Infinity;
        for (const r of rows) {
          const dd = (x(r.confidence) - mx) ** 2 + (y(r.accuracy) - my) ** 2;
          if (dd < bd) { bd = dd; best = r; }
        }
        if (!best || bd > 30 * 30) { tooltip.hide(); return; }
        tooltip.show(x(best.confidence), y(best.accuracy), t('chart.binTitle', { bin: best.bin }), [
          ['n', num(best.n)],
          [t('col.meanConfidence'), pct(best.confidence)],
          [t('col.accuracy'), pct(best.accuracy)],
        ]);
      });
      overlay.addEventListener('pointerleave', () => tooltip.hide());
      svg.append(overlay);
      return svg;
    },
  });
}
