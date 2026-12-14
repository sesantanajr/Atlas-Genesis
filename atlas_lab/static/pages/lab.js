// Lab: teach a task by example, inspect the program Atlas produced, answer
// its question when the examples are ambiguous, judge the answer, and run
// the program on new inputs.
import { runJob } from '../api.js';
import { t, num, pct, secs } from '../i18n.js';
import { h, icon, badge, mount, codeBlock, meter, toast, errorText, spinner, emptyState } from '../ui.js';

// Every preset was checked to have one solution under the default profile.
const PRESETS = [
  { key: 'reverse', text: '[1, 2, 3] -> [3, 2, 1]\n[4, 5] -> [5, 4]\n[7, 1, 9, 2] -> [2, 9, 1, 7]' },
  { key: 'upper', text: '"abc" -> "ABC"\n"hello" -> "HELLO"\n"Atlas" -> "ATLAS"' },
  { key: 'sortUnique', text: '[3, 1, 3, 2] -> [1, 2, 3]\n[5, 5, 4] -> [4, 5]\n[9] -> [9]' },
  { key: 'sumEven', text: '[1, 2, 3, 4] -> 6\n[2, 5, 2] -> 4\n[7] -> 0\n[4, 1, 6] -> 10' },
  { key: 'range', text: '[3, 9, 4] -> 6\n[5] -> 0\n[10, 2, 7] -> 8' },
  { key: 'take', text: '2, [5, 6, 7, 8] -> [5, 6]\n3, [1, 2, 3, 4, 5] -> [1, 2, 3]\n0, [4] -> []' },
  { key: 'addN', text: '3, [1, 2] -> [4, 5]\n10, [0, 5] -> [10, 15]\n1, [] -> []' },
  { key: 'transpose', text: '[[1, 2], [3, 4]] -> [[1, 3], [2, 4]]\n[[5, 6, 7], [8, 9, 0]] -> [[5, 8], [6, 9], [7, 0]]' },
  { key: 'ambiguous', text: '[1, 2] -> [2, 1]' },
];

const HISTORY_KEY = 'atlas-lab-history';
const PREFILL_KEY = 'atlas-lab-prefill';
// Survives navigation between pages (not reloads).
const session = { examples: null, learn: true, result: null, feedback: null, error: null, runInputs: '', runRows: null };

function loadHistory() {
  try { return JSON.parse(sessionStorage.getItem(HISTORY_KEY)) || []; } catch (_) { return []; }
}
function saveHistory(items) {
  try { sessionStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, 15))); } catch (_) { /* storage full or off */ }
}

export function render(root) {
  let busy = false;
  let alive = true;
  const prefill = sessionStorage.getItem(PREFILL_KEY);
  if (prefill) {
    sessionStorage.removeItem(PREFILL_KEY);
    Object.assign(session, { examples: prefill, result: null, error: null, feedback: null, runRows: null });
  }

  const ta = h('textarea', {
    id: 'examples', spellcheck: 'false', autocomplete: 'off', autocapitalize: 'off', rows: 7,
    placeholder: '[1, 2, 3] -> [3, 2, 1]',
  });
  ta.value = session.examples != null ? session.examples : PRESETS[0].text;
  ta.addEventListener('input', () => { session.examples = ta.value; });
  ta.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); solve(); }
  });

  const learn = h('input', { type: 'checkbox', role: 'switch', checked: session.learn });
  learn.addEventListener('change', () => { session.learn = learn.checked; });

  const solveBtn = h('button', { class: 'btn primary', type: 'button', onclick: () => solve() },
    icon('play'), h('span', { text: t('lab.solve') }), h('span', { class: 'kbd', text: 'Ctrl+Enter' }));

  const presets = h('div', { class: 'presets' },
    h('div', { class: 'label', text: t('lab.presets') }),
    h('div', { class: 'chips' }, PRESETS.map((p) => h('button', {
      class: 'chip', type: 'button', title: p.text.replace(/\n/g, '   '),
      onclick: () => { ta.value = p.text; session.examples = p.text; ta.focus(); },
    }, t(`preset.${p.key}`)))));

  const teach = h('section', { class: 'card', 'aria-labelledby': 'teach-h' },
    h('div', { class: 'card-head' }, h('h2', { id: 'teach-h' }, icon('lab'), t('lab.teach'))),
    h('p', { class: 'lead', text: t('lab.teachLead') }),
    presets,
    h('label', { class: 'field', for: 'examples' }, t('lab.examplesLabel')),
    ta,
    h('ul', { class: 'help-list' },
      h('li', null, t('lab.help1')),
      h('li', null, t('lab.help2'), ' ', h('code', { text: '2, [5, 6, 7] -> [5, 6]' })),
      h('li', null, t('lab.help3'))),
    h('div', { class: 'lab-actions' },
      h('label', { class: 'switch' }, learn,
        h('span', null, h('strong', { text: t('lab.learn') }), h('span', { text: t('lab.learnHint') }))),
      solveBtn));

  const resultCard = h('section', { class: 'card result-card', 'aria-labelledby': 'result-h' });
  const historyBox = h('div');
  root.append(h('div', { class: 'stack' }, h('div', { class: 'grid-lab' }, teach, resultCard), historyBox));

  function resultShell(...children) {
    mount(resultCard,
      h('div', { class: 'card-head' }, h('h2', { id: 'result-h' }, icon('spark'), t('lab.result'))),
      h('div', { 'aria-live': 'polite' }, children));
  }

  function setBusy(on) {
    busy = on;
    solveBtn.disabled = on;
    ta.setAttribute('aria-busy', String(on));
  }

  async function solve() {
    if (busy) return;
    const text = ta.value.trim();
    if (!text) { ta.focus(); return; }
    session.examples = ta.value;
    setBusy(true);
    resultShell(h('div', { class: 'thinking' }, spinner(), h('span', { text: t('lab.thinking') })));
    try {
      const result = await runJob('/api/solve', { examples: text, learn: learn.checked });
      Object.assign(session, { result, error: null, feedback: null, runRows: null, runInputs: '' });
      const history = loadHistory();
      history.unshift({
        examples: text, solved: result.solved, program: result.program, strategy: result.strategy,
        candidates: result.candidates, ts: Date.now(),
      });
      saveHistory(history);
    } catch (err) {
      Object.assign(session, { result: null, error: errorText(err) });
    } finally {
      setBusy(false);
    }
    if (alive) { drawResult(); drawHistory(); }
  }

  function appendExample(query, answer) {
    ta.value = `${ta.value.trimEnd()}\n${query} -> ${answer}`;
    session.examples = ta.value;
  }

  // ---------------------------------------------------------------- result
  function drawResult() {
    const r = session.result;
    if (session.error) {
      resultShell(h('div', { class: 'stack-sm' }, badge('critical', t('lab.error')), h('p', { text: session.error })));
      return;
    }
    if (!r) {
      resultShell(emptyState('spark', t('lab.emptyTitle'), t('lab.emptyText')));
      return;
    }
    const head = h('div', { class: 'result-head' },
      r.solved ? badge('good', t('lab.solved')) : badge('critical', t('lab.unsolved')),
      h('span', { class: 'muted small', text: t('lab.effortLine', { cand: num(r.candidates), time: secs(r.wall_s) }) }));
    const body = [head, pipeline(r)];
    if (r.solved) {
      body.push(h('div', { class: 'section-label', text: t('lab.program') }), codeBlock(r.program));
      if (r.explanation) {
        body.push(h('div', { class: 'explain' }, h('span', { class: 'muted', text: t('lab.explanation') }), h('span', { text: r.explanation })));
      }
      body.push(facts(r), abstractions(r));
      if (r.query) body.push(ambiguity(r));
      body.push(feedback(r), tryIt(r));
    } else {
      body.push(h('p', { class: 'limitation', text: r.limitation || t('lab.noProgram') }));
      if (r.partial) {
        body.push(h('div', { class: 'section-label', text: t('lab.partial', { k: r.partial.matched, n: r.partial.total }) }),
          codeBlock(r.partial.program));
      }
      body.push(h('ul', { class: 'tips' }, h('li', { text: t('lab.tip1') }), h('li', { text: t('lab.tip2') }), h('li', { text: t('lab.tip3') })));
    }
    resultShell(body);
  }

  function pipeline(r) {
    const steps = ['recall', 'reuse', 'search'];
    const used = steps.indexOf(r.strategy);
    return h('div', null,
      h('div', { class: 'pipeline', role: 'list', 'aria-label': t('lab.pipeline') }, steps.map((st, i) => [
        i ? icon('chevron', 'arrow') : null,
        h('span', {
          role: 'listitem', title: t(`strategy.${st}.help`),
          class: ['step', i === used ? 'used' : (used < 0 || i < used) ? 'tried' : 'skipped'],
        }, h('span', { class: ['dot', st] }), t(`strategy.${st}`)),
      ])),
      h('p', { class: 'pipeline-note', text: t(`lab.via.${used >= 0 ? r.strategy : 'none'}`) }));
  }

  function fact(iconName, label, value, sub, extra) {
    return h('div', { class: 'fact' }, h('div', { class: 'k' }, icon(iconName), label),
      h('div', { class: 'v', text: value }), extra || null, sub ? h('div', { class: 's', text: sub }) : null);
  }

  function facts(r) {
    const tierSub = r.tier >= 0 && r.tiers && r.tiers[r.tier] != null
      ? t('lab.tierHint', { tier: r.tier + 1, n: r.tiers.length, budget: num(r.tiers[r.tier]) })
      : t('lab.noSearch');
    return h('div', { class: 'facts' },
      fact('target', t('lab.confidence'), pct(r.confidence), t('lab.confidenceHint'), meter(r.confidence)),
      fact('zap', t('lab.effort'), num(r.candidates), t('lab.candidatesHint')),
      fact('clock', t('lab.cpu'), secs(r.cpu_s), t('lab.wallHint', { wall: secs(r.wall_s) })),
      fact('layers', t('lab.size'), r.size != null ? num(r.size) : '—', tierSub));
  }

  function abstractions(r) {
    if (!r.abstractions_used || !r.abstractions_used.length) return null;
    return h('div', null, h('div', { class: 'section-label', text: t('lab.abstractionsUsed') }),
      h('div', { class: 'chips' }, r.abstractions_used.map((name) => h('span', { class: 'tag' }, icon('spark'), name))));
  }

  function ambiguity(r) {
    const custom = h('input', { type: 'text', placeholder: t('lab.customAnswer'), 'aria-label': t('lab.customAnswer'), spellcheck: 'false' });
    const answer = (value) => {
      if (!value) return;
      appendExample(r.query, value);
      solve();
    };
    custom.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); answer(custom.value.trim()); } });
    return h('div', { class: 'callout', role: 'group', 'aria-labelledby': 'amb-h' },
      h('h3', { id: 'amb-h' }, icon('help'), t('lab.ambiguityTitle')),
      h('p', { text: t('lab.ambiguityText', { n: r.behaviours }) }),
      h('div', { class: 'query', text: `${r.query}  →  ?` }),
      r.query_options.length ? h('div', { class: 'options' }, r.query_options.map((o) => h('button', {
        class: 'chip option', type: 'button', onclick: () => answer(o),
      }, o))) : null,
      h('div', { class: 'row' }, custom, h('button', {
        class: 'btn small', type: 'button', onclick: () => answer(custom.value.trim()),
      }, t('lab.addAndSolve'))),
      h('p', { class: 'muted small', text: t('lab.ambiguityNote') }));
  }

  function feedback(r) {
    if (r.episode_id == null) {
      return h('p', { class: 'note-box' }, icon('info'), h('span', { text: t('lab.notLearned') }));
    }
    const box = h('div', { class: 'feedback' });
    const draw = () => mount(box,
      h('span', { class: 'label', text: t('lab.isCorrect') }),
      session.feedback == null ? [
        h('button', { class: 'btn small', type: 'button', onclick: () => send(true) }, icon('check'), t('lab.correct')),
        h('button', { class: 'btn small', type: 'button', onclick: () => send(false) }, icon('x'), t('lab.incorrect')),
      ] : badge(session.feedback ? 'good' : 'serious', session.feedback ? t('lab.markedCorrect') : t('lab.markedIncorrect')),
      h('span', { class: 'muted', text: t('lab.feedbackHelp') }));
    async function send(ok) {
      for (const b of box.querySelectorAll('button')) b.disabled = true;
      try {
        await runJob('/api/feedback', { episode_id: r.episode_id, correct: ok });
        session.feedback = ok;
        toast(t('lab.feedbackSaved'), 'good');
      } catch (err) {
        toast(errorText(err), 'critical');
      }
      draw();
    }
    draw();
    return box;
  }

  function tryIt(r) {
    const first = r.task && r.task.examples && r.task.examples[0] ? r.task.examples[0][0] : '';
    const inputs = h('textarea', {
      class: 'short', rows: 3, spellcheck: 'false', 'aria-label': t('lab.tryLabel'),
      placeholder: t('lab.tryPlaceholder', { example: first }),
    });
    inputs.value = session.runInputs || '';
    inputs.addEventListener('input', () => { session.runInputs = inputs.value; });
    const out = h('div');
    const runBtn = h('button', { class: 'btn small', type: 'button', onclick: run }, icon('play'), t('lab.run'));
    inputs.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); run(); }
    });
    const drawRows = () => {
      if (!session.runRows) { mount(out); return; }
      mount(out, h('div', { class: 'table-wrap' }, h('table', { class: 'data' },
        h('thead', null, h('tr', null, h('th', { text: t('col.input') }), h('th', { text: t('col.output') }))),
        h('tbody', null, session.runRows.map((row) => h('tr', null,
          h('td', { class: 'mono', text: row.input }),
          h('td', { class: 'mono' }, row.error != null ? h('span', { class: 'cell-icon ko' }, icon('x-circle'), row.error) : row.output)))))));
    };
    async function run() {
      if (!inputs.value.trim()) { inputs.focus(); return; }
      runBtn.disabled = true;
      try {
        const res = await runJob('/api/run', { program: r.program, inputs: inputs.value, type: r.task.type });
        session.runRows = res.rows;
      } catch (err) {
        session.runRows = null;
        toast(errorText(err), 'critical');
      }
      runBtn.disabled = false;
      drawRows();
    }
    drawRows();
    return h('div', { class: 'try' }, h('h3', { text: t('lab.tryTitle') }),
      h('p', { class: 'muted small', text: t('lab.tryLead') }), inputs, h('div', { class: 'row' }, runBtn), out);
  }

  // --------------------------------------------------------------- history
  function drawHistory() {
    const items = loadHistory();
    if (!items.length) { mount(historyBox); return; }
    mount(historyBox, h('section', { class: 'card', 'aria-labelledby': 'hist-h' },
      h('div', { class: 'card-head' }, h('h2', { id: 'hist-h' }, icon('clock'), t('lab.history')),
        h('button', { class: 'btn ghost small', type: 'button', onclick: () => { saveHistory([]); drawHistory(); } }, t('lab.clearHistory'))),
      h('div', { class: 'history' }, items.map((item) => h('button', {
        class: 'history-item', type: 'button', title: item.examples,
        onclick: () => {
          ta.value = item.examples;
          session.examples = item.examples;
          ta.focus();
          window.scrollTo({ top: 0, behavior: 'smooth' });
        },
      },
      h('span', { class: ['dot', item.solved ? item.strategy : 'none'] }),
      h('span', { class: 'mono truncate', text: item.examples.split('\n').join('  ·  ') }),
      h('span', { class: 'mono truncate muted', text: item.program || t('lab.unsolvedShort') }),
      h('span', { class: 'num', text: t('lab.candidatesShort', { n: num(item.candidates) }) }))))));
  }

  drawResult();
  drawHistory();
  return () => { alive = false; };
}
