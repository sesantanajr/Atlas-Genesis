// A working copy stays in memory. Only Save sends a revision to SQLite.
import { get, post, runJob } from '../api.js';
import { h, icon, mount, confirmDialog, openDialog, copyText, toast, errorText } from '../ui.js';

const drafts = new Map();
export const hasCanvasDraft = () => drafts.size > 0;
const LIMIT = 16000;
const supported = /\.(?:txt|md|rs|json|csv|py|js|ts|html|css|ps1)$/i;
window.addEventListener('beforeunload', e => {
  if (drafts.size) { e.preventDefault(); e.returnValue = ''; }
});

function preview(text, code) {
  if (code) return h('pre', { text });
  return text.split('\n').map(line => {
    const head = line.match(/^(#{1,3}) (.*)/);
    if (head) return h('h' + (head[1].length + 1), { text: head[2] });
    return h('p', { text: line.replace(/^[-*] /, '• ') || '\u00a0' });
  });
}

// A single changed range makes the cost linear, even for two large drafts.
function difference(from, to) {
  const a = from.split('\n'), b = to.split('\n');
  let start = 0;
  while (start < a.length && a[start] === b[start]) start++;
  let endA = a.length, endB = b.length;
  while (endA > start && endB > start && a[endA-1] === b[endB-1]) { endA--; endB--; }
  return h('div', { class: 'cv-diff' },
    endA > start && h('del', { text: a.slice(start, endA).join('\n') }),
    endB > start && h('ins', { text: b.slice(start, endB).join('\n') }));
}

export function createCanvas(root, ctx, thread, pt) {
  const L = (a, b) => pt ? a : b;
  const btn = (name, label, click, cls = 'ghost', compact = false) =>
    h('button', { type: 'button', class: ['btn small', cls, compact && 'cv-icon'], title: label,
      'aria-label': label, onclick: click }, name && icon(name), !compact && label);
  const modes = {
    review: L('Revisão crítica', 'Critical review'), brief: L('Resumir', 'Summarize'),
    dossier: L('Dossiê local', 'Local dossier'), compare: L('Comparar opções', 'Compare options'),
    rust: 'JSON → Rust', remix: L('Variação criativa', 'Creative variation'),
  };
  const example = {
    review: L('O piloto custa 120 reais por mês. A equipe garante que o serviço nunca para.\n---\nO piloto custa 150 reais por mês. O resultado depende da região.',
      'The pilot costs 120 per month. The team says the service never stops.\n---\nThe pilot costs 150 per month. The result depends on the region.'),
    compare: L('Opção;Rapidez;Economia;Suporte\nPesos;5;3;2\nPlano A;90;40;80\nPlano B;60;95;70\nPlano C;75;65;60',
      'Option;Speed;Savings;Support\nWeights;5;3;2\nPlan A;90;40;80\nPlan B;60;95;70\nPlan C;75;65;60'),
    rust: '[\n  {"id": 1, "name": "Luna", "active": true},\n  {"id": 2, "name": "Sol"}\n]',
    remix: L('À noite a lua ilumina a praça. De dia o sol ilumina a cidade.',
      'At night the moon lights the garden. By day the sun lights the city.'),
  };
  const help = {
    review: L('Separe textos com --- em uma linha. Procure números divergentes e generalizações.',
      'Separate texts with --- on its own line. Check conflicting numbers and generalizations.'),
    brief: L('Extraia até três trechos do documento ou da seleção.', 'Extract up to three passages from the document or selection.'),
    dossier: L('Cruze o texto com as notas e a biblioteca offline. Digite o tema abaixo.',
      'Cross-check the text with your notes and offline library. Enter a topic below.'),
    compare: L('Uma linha por opção. Separe com ponto e vírgula. Use pesos de 1 a 100 e notas de 0 a 100.',
      'One row per option. Separate with semicolons. Use weights from 1 to 100 and ratings from 0 to 100.'),
    rust: L('Cole um objeto ou uma lista de objetos JSON. O código gerado não é executado.',
      'Paste a JSON object or an array of objects. Generated code is never run.'),
    remix: L('Experimento por caracteres. Use frases com expressões em comum. Revise antes de usar.',
      'Character experiment. Use phrases with shared expressions. Review before using.'),
  };
  let alive = true, loaded = false, pending = false, generation = 0, updating = false;
  let revision = 0, versions = [], key = '', seed = 0;
  let remote = false, presentation = null;
  const panel = h('section', { class: 'cv', hidden: true, 'aria-label': 'Canvas' });
  const title = h('input', { class: 'cv-title', maxlength: 80, placeholder: L('Sem título', 'Untitled'),
    'aria-label': L('Nome do documento', 'Document name'), autocomplete: 'off' });
  const editor = h('textarea', { class: 'cv-paper', maxlength: LIMIT, 'aria-label': L('Editor do Canvas', 'Canvas editor'),
    placeholder: L('Escreva aqui, importe um arquivo ou abra uma resposta do Atlas…',
      'Start writing, import a file or open a reply from Atlas…') });
  const render = h('article', { class: 'cv-paper cv-preview', tabindex: 0, hidden: true });
  const status = h('span', { class: 'cv-state', role: 'status' });
  const count = h('span', { class: 'cv-count' });
  const result = h('div', { class: 'cv-result', hidden: true });
  const mode = h('select', { 'aria-label': L('Ferramenta', 'Tool'), onchange: changeMode },
    Object.entries(modes).map(([value, label]) => h('option', { value, text: label })));
  const query = h('input', { class: 'cv-query', type: 'search', maxlength: 180, autocomplete: 'off',
    'aria-label': L('Foco da pesquisa local', 'Local research focus') });
  const hint = h('span');
  const sample = btn(null, L('Usar exemplo', 'Load example'), async () => {
    if (mode.value === 'dossier') { query.value = 'fotossíntese'; query.focus(); return; }
    await replace({ text: example[mode.value] || example.review, title: modes[mode.value] });
  }, 'cv-sample');
  const run = btn('spark', L('Analisar', 'Analyze'), analyze, 'primary');
  const save = btn('check', L('Salvar versão', 'Save version'), () => persist('save'), 'primary');
  const history = btn('clock', L('Versões', 'Versions'), showVersions);
  const view = btn('book', L('Prévia', 'Preview'), () => viewMode(render.hidden));
  const upload = h('input', { type: 'file', hidden: true, accept: '.txt,.md,.rs,.json,.csv,.py,.js,.ts,.html,.css,.ps1' });
  const closeLabel = L('Fechar Canvas', 'Close Canvas');
  const hide = () => {
    panel.hidden = true;
    root.classList.remove('with-canvas', 'wide-canvas');
    document.querySelector('.canvas-trigger')?.focus();
  };
  const expand = btn('layers', L('Alternar tela ampla', 'Toggle full width'), () => {
    expand.setAttribute('aria-pressed', String(root.classList.toggle('wide-canvas')));
  }, 'ghost cv-expand', true);

  function viewMode(on) {
    editor.hidden = on;
    render.hidden = !on;
    view.setAttribute('aria-pressed', String(on));
    if (on) mount(render, preview(editor.value, isCode()));
    else editor.focus();
    updateCount();
  }
  function isCode() { return supported.test(title.value) && !/\.(md|txt)$/i.test(title.value); }
  function current() { return { title: title.value.trim(), text: editor.value }; }
  function updateCount() {
    const n = editor.hidden ? 0 : editor.selectionEnd - editor.selectionStart;
    count.textContent = n ? n + L(' selecionados', ' selected') : editor.value.length + ' / ' + LIMIT;
  }
  function resetResult() { generation++; result.hidden = true; mount(result); run.disabled = false; }
  function changed(event) {
    const doc = current(), base = versions[0] || { text: '', title: '' };
    const dirty = doc.text !== base.text || doc.title !== base.title;
    if (dirty) drafts.set(key, { ...doc, revision });
    else drafts.delete(key);
    editor.classList.toggle('cv-code', isCode());
    editor.spellcheck = !isCode();
    status.textContent = dirty ? L('Não salvo', 'Unsaved') : versions.length ? 'v' + revision + L(' · Salvo', ' · Saved') : L('Local', 'Local');
    save.disabled = !dirty || updating;
    history.disabled = !versions.length;
    updateCount();
    if (event !== 'saved') resetResult();
  }
  function setDocument(doc) {
    title.value = (doc?.title || '').slice(0, 80);
    editor.value = doc?.text || '';
    changed();
    viewMode(false);
  }
  const tooLong = () => toast(L('O Canvas aceita até 16 mil caracteres.', 'Canvas accepts up to 16,000 characters.'), 'warning');
  async function replace(doc) {
    if (doc.text.length > LIMIT) { tooLong(); return; }
    if ((editor.value || title.value) && !(await confirmDialog({ title: L('Substituir o rascunho?', 'Replace this draft?'),
      text: L('As mudanças sem salvar serão perdidas. As versões salvas permanecem.', 'Unsaved changes will be lost. Saved versions stay.'),
      confirm: L('Substituir', 'Replace') }))) return;
    if (alive && !updating) setDocument(doc);
  }
  async function open(doc, tool) {
    if (pending || !alive) return;
    pending = true;
    try {
      if (!loaded) {
        const data = await get('/api/canvas?thread=' + thread);
        if (!alive) return;
        revision = data.revision;
        remote = data.presenter;
        versions = data.versions;
        key = data.session + '/' + thread;
        const draft = drafts.get(key);
        if (draft && draft.revision !== revision) {
          toast(L('A versão salva mudou. Baixe o rascunho antes de recarregar.', 'Saved version changed. Download your draft before reloading.'), 'warning');
          revision = draft.revision;
        }
        loaded = true;
        setDocument(draft || versions[0]);
      }
      root.classList.add('with-canvas');
      panel.hidden = false;
      if (tool || doc) { mode.value = tool || 'review'; query.value = ''; changeMode(); }
      if (doc && !updating) await replace(doc);
      if (mode.value === 'dossier') query.focus();
      else if (!editor.hidden) editor.focus();
    } catch (e) { toast(errorText(e), 'warning'); }
    finally { pending = false; }
  }
  function changeMode() {
    resetResult();
    const tool = mode.value;
    hint.textContent = help[tool];
    query.hidden = !['brief', 'review', 'dossier'].includes(tool);
    query.placeholder = tool === 'dossier' ? L('Tema da pesquisa local', 'Local research topic') : L('Foco opcional', 'Optional focus');
    sample.hidden = tool === 'brief';
    run.lastChild.textContent = ({ remix: L('Gerar', 'Generate'), rust: L('Gerar', 'Generate'),
      brief: L('Resumir', 'Summarize'), compare: L('Comparar', 'Compare'), dossier: L('Pesquisar', 'Search') })[tool] || L('Analisar', 'Analyze');
  }
  async function persist(action) {
    if (updating || !loaded || (action === 'save' && save.disabled)) return;
    const doc = current();
    updating = save.disabled = true;
    try {
      const answer = await runJob('/api/canvas', { thread, action, revision, ...(action === 'save' ? doc : {}) });
      if (!alive) return;
      if (answer.status === 'conflict') {
        if (await confirmDialog({ title: L('Outra janela alterou o Canvas', 'Another window changed Canvas'),
          text: L('Recarregar descarta seu rascunho. Cancele para baixá-lo primeiro.', 'Reloading discards your draft. Cancel to download it first.'),
          confirm: L('Recarregar', 'Reload') })) {
          drafts.delete(key); loaded = false; await open();
        }
        return;
      }
      if (answer.status !== 'saved') {
        toast(answer.status === 'private' ? L('Remova possíveis dados sensíveis antes de salvar.', 'Remove possible sensitive data before saving.') :
          L('Não foi possível salvar.', 'Could not save.'), 'warning');
        return;
      }
      revision = answer.revision;
      if (action === 'delete') {
        versions = [];
        if (doc.text === editor.value && doc.title === title.value.trim()) setDocument();
      } else versions = [{ ...doc, revision, at: Date.now()/1000 }, ...versions].slice(0, 10);
      ctx.refreshChats();
    } catch (e) { toast(errorText(e), 'warning'); }
    finally { updating = false; if (alive && loaded) changed('saved'); }
  }
  async function showVersions() {
    const select = h('select', { 'aria-label': L('Versão salva', 'Saved revision') },
      versions.map((v, i) => h('option', { value: i, text: 'v' + v.revision + '  ·  ' +
        new Date(v.at * 1000).toLocaleString(pt ? 'pt-BR' : 'en') + '  ·  ' + v.title })));
    const diff = h('div');
    function update() {
      const v = versions[Number(select.value)];
      mount(diff, h('p', { text: L('Ao restaurar esta versão', 'Restoring this revision') }),
        editor.value === v.text ? h('p', { text: L('Texto idêntico.', 'Identical text.') }) : difference(editor.value, v.text));
    }
    select.onchange = update;
    update();
    const choice = await openDialog({ title: L('Últimas 10 versões', 'Last 10 revisions'),
      body: h('div', { class: 'cv-history' }, select, diff), actions: [
        { label: L('Apagar tudo', 'Delete all'), value: 'delete', danger: true },
        { label: L('Restaurar no editor', 'Restore to editor'), value: 'restore', primary: true }] });
    if (!alive || updating) return;
    if (choice === 'restore') setDocument(versions[Number(select.value)]);
    if (choice === 'delete' && await confirmDialog({ title: L('Apagar o Canvas?', 'Delete Canvas?'),
      text: L('Remove o rascunho e todas as versões desta conversa.', 'Removes this draft and every version in this chat.'),
      confirm: L('Apagar', 'Delete'), danger: true })) await persist('delete');
  }
  async function present() {
    const pages = editor.value.split(/^[ \t]*---[ \t]*$/m).map(s => s.trim()).filter(Boolean);
    if (!pages.length || pages.length > 100) {
      toast(L('Use de 1 a 100 páginas separadas por --- em uma linha.', 'Use 1–100 pages separated by --- on its own line.'), 'warning');
      return;
    }
    let pos = 1, owner = '', timer = null, busy = false;
    const label = L('Apresentar', 'Present');
    const screen = h('article', { class: 'cv-slide', tabindex: 0 });
    const index = h('strong', { 'aria-live': 'polite' });
    const prev = btn(null, L('Voltar', 'Previous'), () => move('back'), '');
    const next = btn(null, L('Avançar', 'Next'), () => move('next'), 'primary');
    const state = h('small', { text: remote ? L('Controle remoto', 'Remote control') : 'Local' });
    const dlg = h('dialog', { class: 'cv-deck', 'aria-label': label },
      h('div', { class: 'cv-row' }, icon('layers'), h('strong', { text: title.value || 'Canvas' }),
        h('span', { class: 'cv-grow' }), state, btn('x', L('Encerrar', 'End'), () => dlg.close(), 'ghost', true)),
      screen, h('div', { class: 'cv-row' }, prev, index, next));
    const signal = (action, count) => post('/api/canvas/present', { action, count, key: owner });
    function draw() {
      mount(screen, preview(pages[pos-1], isCode()));
      screen.scrollTop = 0;
      index.textContent = pos + ' / ' + pages.length;
      prev.disabled = pos === 1;
      next.disabled = pos === pages.length;
    }
    async function move(action) {
      if (busy || !dlg.open) return;
      busy = true;
      const current = pos;
      try {
        if (owner) pos = (await signal(action)).slide;
        else pos = Math.min(pages.length, Math.max(1, pos + (action === 'next' ? 1 : -1)));
        if (pos !== current) draw();
      } catch (_) {
        owner = '';
        clearInterval(timer);
        state.textContent = L('Controle desconectado · local', 'Remote disconnected · local');
      } finally { busy = false; }
    }
    dlg.onkeydown = e => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault(); move(e.key === 'ArrowRight' ? 'next' : 'back');
      }
    };
    dlg.onclose = () => {
      clearInterval(timer);
      if (owner) signal('stop').catch(() => {});
      dlg.remove();
      presentation = null;
    };
    presentation = dlg;
    document.body.append(dlg); dlg.showModal(); draw();
    if (remote) {
      busy = true;
      try {
        owner = (await signal('start', pages.length)).key;
        if (!dlg.open) { await signal('stop'); return; }
        timer = setInterval(() => move('poll'), 650);
      } catch (_) { state.textContent = L('Controle indisponível', 'Remote unavailable'); }
      finally { busy = false; }
    }
  }
  async function analyze() {
    if (run.disabled) return;
    const tool = mode.value, focus = query.hidden ? '' : query.value.trim();
    const a = editor.selectionStart, b = editor.selectionEnd;
    const selected = !editor.hidden && b > a;
    const text = selected ? editor.value.slice(a, b) : editor.value;
    if (selected && /[\uD800-\uDBFF]$|^[\uDC00-\uDFFF]/.test(text)) {
      toast(L('Selecione o caractere inteiro.', 'Select the complete character.'), 'warning'); return;
    }
    if (tool === 'dossier' ? !focus : !text.trim()) {
      toast(tool === 'dossier' ? L('Digite o tema.', 'Enter a topic.') : L('Adicione texto primeiro.', 'Add text first.'), 'warning');
      return;
    }
    const ticket = ++generation;
    run.disabled = true;
    mount(result, h('span', { text: L('Analisando localmente…', 'Analyzing locally…') }));
    result.hidden = false;
    try {
      const out = await runJob('/api/canvas/analyze', { thread, text, mode: tool, query: focus,
        lang: pt ? 'pt-BR' : 'en', seed: ++seed });
      if (generation !== ticket || !alive) return;
      async function adjust() {
        const { weights, criteria } = out.matrix;
        const inputs = weights.map((value, i) => h('input', { type: 'range', min: 1, max: 100,
          'aria-label': criteria[i], value }));
        const body = h('div', { class: 'cv-history' },
          h('p', { text: L('Altere a importância de cada critério. As notas permanecem iguais.',
            'Change the importance of each criterion. The ratings will stay the same.') }),
          inputs.map((input, i) => {
            const value = h('output', { text: input.value });
            input.oninput = () => { value.textContent = input.value; };
            return h('label', { class: 'cv-weight' }, criteria[i], input, value);
          }));
        const choice = await openDialog({ title: L('Ajustar pesos', 'Adjust weights'), body, actions: [
          { label: L('Cancelar', 'Cancel'), value: '' },
          { label: L('Atualizar e comparar', 'Update and compare'), value: 'apply', primary: true }] });
        if (!choice || ticket !== generation || !alive) return;
        const lines = text.split('\n');
        const row = lines.map((s, i) => s.trim() ? i : -1).filter(i => i !== -1)[1];
        lines[row] = [lines[row].split(';')[0], ...inputs.map(el => el.value)].join(';');
        const next = lines.join('\n');
        const start = selected ? a : 0, end = selected ? b : editor.value.length;
        if (editor.value.length - end + start + next.length > LIMIT) return tooLong();
        editor.setRangeText(next, start, end, selected ? 'select' : 'end');
        viewMode(false); changed(); analyze();
      }
      function chart() {
        return h('section', { class: 'cv-chart' },
          h('div', { class: 'cv-row' }, h('strong', { text: out.text.split('\n')[0] }),
            btn(null, L('Ajustar pesos', 'Adjust weights'), adjust, '')),
          out.matrix.scores.map(({ name, score }) => h('div', { class: 'cv-score' },
            h('span', { text: name }), h('meter', { value: score, min: 0, max: 100, 'aria-label': name }),
            h('strong', { text: score.toLocaleString(pt ? 'pt-BR' : 'en', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }))),
          h('p', { text: out.matrix.sensitivity }),
          h('details', null, h('summary', { text: L('Ver cálculos', 'View calculations') }),
            h('p', { text: out.text.split('\n').slice(1, out.matrix.scores.length+1).join('\n') })));
      }
      const apply = append => {
        const start = append ? editor.value.length : selected ? a : 0;
        const end = append ? start : selected ? b : editor.value.length;
        const insert = (append && start ? '\n\n' : '') + out.output;
        if (editor.value.length - end + start + insert.length > LIMIT) return tooLong();
        editor.setRangeText(insert, start, end, 'select');
        if (out.filename && !append && !selected) title.value = out.filename;
        viewMode(false); changed();
      };
      mount(result, h('div', { class: 'cv-row' }, icon('spark'),
        h('strong', { text: modes[tool] }), h('small', { text: out.engine }), h('span', { class: 'cv-grow' }),
        btn('x', L('Fechar resultado', 'Close result'), resetResult, 'ghost', true)),
        h('div', { class: 'cv-readout', tabindex: 0 }, out.matrix ? chart() : h('p', { text: out.text }),
          out.filename && h('pre', { text: out.output })),
        out.output && h('div', { class: 'cv-row cv-apply' },
          btn('copy', L('Copiar', 'Copy'), () => copyText(out.output)),
          btn(null, L('Acrescentar', 'Append'), () => apply(true), ''),
          btn(null, selected ? L('Substituir seleção', 'Replace selection') : L('Substituir texto', 'Replace text'), () => apply(false), 'primary')));
    } catch (e) {
      if (ticket === generation) { resetResult(); toast(errorText(e), 'warning'); }
    } finally { if (ticket === generation) run.disabled = false; }
  }
  function download() {
    let name = title.value.trim().replace(/[^A-Za-z0-9._-]+/g, '-').slice(0, 80) || 'atlas';
    if (!supported.test(name)) name += '.md';
    const url = URL.createObjectURL(new Blob([editor.value], { type: 'application/octet-stream' }));
    const a = h('a', { href: url, download: name });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  upload.onchange = async () => {
    const file = upload.files[0];
    upload.value = '';
    if (!file) return;
    if (file.size > LIMIT*4) return tooLong();
    try {
      if (!supported.test(file.name)) throw Error();
      const text = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
      if (text.includes('\0')) throw Error();
      await replace({ title: file.name.slice(0, 80), text });
    } catch (_) { toast(L('Use um arquivo de texto UTF-8 compatível.', 'Choose a supported UTF-8 text file.'), 'warning'); }
  };
  editor.oninput = title.oninput = changed;
  query.oninput = resetResult;
  query.onkeydown = e => { if (e.key === 'Enter') analyze(); };
  editor.onselect = editor.onkeyup = editor.onclick = updateCount;
  panel.onkeydown = e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); persist('save'); }
    if (e.key === 'Escape') { if (!result.hidden) resetResult(); else hide(); }
  };
  panel.append(
    h('div', { class: 'cv-row cv-head' }, icon('edit'), h('strong', { text: 'Canvas' }), status,
      h('span', { class: 'cv-grow' }), history, expand, btn('x', closeLabel, hide, 'ghost', true)),
    h('div', { class: 'cv-row cv-tools' }, title, view, upload,
      btn('play', L('Apresentar', 'Present'), present, 'ghost', true),
      btn('archive', L('Importar texto', 'Import text'), () => upload.click(), 'ghost', true),
      btn('download', L('Baixar arquivo', 'Download file'), download, 'ghost', true)),
    editor, render,
    h('div', { class: 'cv-row cv-footer' }, count, h('span', { class: 'cv-grow' }),
      btn('copy', L('Copiar', 'Copy'), () => copyText(editor.value)), save),
    result,
    h('div', { class: 'cv-assist' }, h('div', { class: 'cv-row cv-prompt' }, hint, sample),
      h('div', { class: 'cv-row cv-controls' }, mode, query, run)));
  changeMode();
  return { panel, open, toggle: () => panel.hidden ? open() : hide(),
    clear(session) { drafts.delete(key || session + '/' + thread); loaded = false; versions = []; revision = 0; editor.value = title.value = query.value = ''; resetResult(); hide(); },
    destroy() { alive = false; generation++; presentation?.close(); root.classList.remove('with-canvas', 'wide-canvas'); } };
}
