// Reference edition and the user's notebook have separate lifecycles.
import { get, post, runJob } from '../api.js';
import { lang } from '../i18n.js';
import { h, icon, mount, spinner, errorText, toast, confirmDialog } from '../ui.js';

export function render(root) {
  let alive = true, revision = 0;
  const pt = lang() === 'pt-BR';
  const tr = (a,b) => pt ? a : b;
  const fmt = n => n.toLocaleString(lang());
  const label = (text, cls='') => h('span', { class: cls, text });
  const button = (text, fn, cls='btn small') => h('button', { type: 'button', class: cls, onclick: fn }, text);
  const link = (url, text) => h('a', { href: url, target: '_blank', rel: 'noopener noreferrer', text });
  const query = h('input', { id: 'library-query', type: 'search', autocomplete: 'off', maxlength: 180,
    'aria-label': tr('Buscar na biblioteca','Find a reference'),
    placeholder: tr('Busque um tema ou uma lembrança pessoal','Find a topic or personal note') });
  const info = h('div', { class: 'lib-metadata' });
  const state = h('div', { class: 'lib-metrics' });
  const results = h('div', { class: 'lib-results', 'aria-live': 'polite' });
  const notes = h('div', { class: 'lib-notes' });
  const metrics = h('div', { class: 'lib-policy' });
  const title = h('input', { id:'note-title', type:'text', required:true, maxlength:160, autocomplete:'off',
    placeholder:tr('Ex. Banco do projeto Atlas','Example: Atlas database') });
  const value = h('textarea', { id:'note-value', rows:4, required:true, maxlength:3600,
    placeholder:tr('O que o Atlas deve lembrar?', 'What should Atlas remember?') });
  const retention = h('select', {id:'note-mode'},
    h('option', {value:'observe', text:tr('Observar e avaliar com o tempo','Observe over time')}),
    h('option', {value:'pin', text:tr('Fixar sem vencimento','Pin without expiration')}));
  const inputFile = h('input', { type:'file', accept:'.txt,.md,text/plain,text/markdown', id:'note-file',
    'aria-label':tr('Selecionar arquivo de texto','Select text file'), onchange: async () => {
      const file = inputFile.files[0];
      if (!file) return;
      try {
        if (file.size > 14400 || !/\.(txt|md)$/i.test(file.name)) throw Error(tr('Use TXT ou MD de até 3.600 caracteres.', 'Use TXT or MD up to 3,600 characters.'));
        const v = await file.text();
        if (!v.trim() || v.length>3600 || v.includes('\0')) throw Error(tr('Use texto com 1 a 3.600 caracteres.', 'Use 1–3,600 text characters.'));
        title.value = file.name.replace(/\.[^.]+$/, '').slice(0,160);
        value.value = v;
        value.focus();
      } catch(e) { toast(e.message,'warning'); inputFile.value=''; }
    }});
  const actions = { trial:tr('Provisória','Tentative'), learned:tr('Consolidada','Consolidated'),
    pinned:tr('Fixada','Pinned'), review:tr('Em conflito','Conflicting') };
  const reasons = { recent:tr('Observação recente','Recent observation'), interest:tr('Afinidade com seus interesses','Matches your interests'),
    spaced:tr('Confirmações em momentos distintos','Spaced confirmations'), explicit:tr('Você pediu para guardar','Explicit instruction'),
    conflict:tr('Aguardando sua decisão','Awaiting your decision'), verified:tr('Confirmada por você','Confirmed by you') };

  async function write(body) {
    try {
      const r = await runJob('/api/library',body);
      if (!alive) return false;
      const response = {invalid:tr('Revise o título e o texto. Evite dados sensíveis.','Check the title and content. Avoid sensitive data.'),
        stale:tr('A lembrança mudou. Revise a versão atual.','The note changed. Check its latest version.'),
        review:tr('Encontrei um conflito. Escolha uma versão.','Conflict found. Choose a version.'),
        capacity:tr('Fila provisória cheia.','Temporary memory is full.')};
      const ok = !response[r.status];
      toast(response[r.status] || tr('Memória atualizada.', 'Memory updated.'),ok?'good':'warning');
      if (body.action==='pin'||body.action==='observe') query.value='';
      await refresh();
      return ok;
    } catch(e) { toast(errorText(e),'warning'); return false; }
  }

  function noteCard(n) {
    const choose = action => write({action, id:n.id, revision:n.revision});
    const until = n.valid_until ? new Date(n.valid_until*1000).toLocaleDateString(lang()) : null;
    const conflict = n.alternative!==null;
    const badge = conflict?'review':n.state;
    return h('article', {class:'lib-note '+badge},
      h('div', {class:'row'}, label(actions[badge],'lib-status'), h('strong',{text:n.title})),
      h('p', {text:n.value}), conflict? h('div', {class:'lib-alternative'},
        h('strong',{text:tr('Nova versão','New version')}), h('p',{text:n.alternative})):null,
      h('small',{text: [reasons[n.reason], tr('Relatos ', 'Reports ')+n.reports, tr('Consultas ', 'Reads ')+n.reads,
        until ? tr('Até ','Until ')+until : conflict?tr('Uso suspenso','On hold'):tr('Sem vencimento','No expiry')].join(' · ')}),
      h('div',{class:'row'},
        conflict? button(tr('Manter anterior','Keep original'),()=>choose('keep')):null,
        conflict? button(tr('Usar nova','Use new'),()=>choose('replace'),'btn primary small'):null,
        !conflict && n.state!=='pinned'?button(tr('Fixar','Pin'),()=>choose('keep')):null,
        !conflict?button(tr('Editar','Edit'),()=>{title.value=n.title;value.value=n.value;retention.value='pin';value.focus();}):null,
        button(tr('Excluir','Delete'),async()=>{
          if (await confirmDialog({title:tr('Excluir lembrança?','Delete this note?'),text:tr('O histórico das conversas é separado.','Chat history is separate.'),
            confirm:tr('Excluir','Delete'),danger:true})) await choose('delete');
        },'btn small ghost')));
  }

  function article(r,i,used) {
    const vote = helpful => write({action:'vote',query:used,id:r.id,helpful});
    return h('details',{class:'lib-result',open:i===0},
      h('summary',null,h('strong',{text:r.title}),icon('chevron')),
      h('p',{text:r.body}),
      h('small',null,link('https://pt.wikipedia.org/?curid='+Number(r.id),'Wikipédia ↗'),
        tr(' · 01/11/2023 · trecho adaptado · ',' · 2023-11-01 · adapted excerpt · '),
        link('https://creativecommons.org/licenses/by-sa/4.0/', 'CC BY-SA 4.0 ↗')),
      h('div',{class:'row'},button(tr('Priorizar para esta busca','Prefer this result'),()=>vote(true)),
        button(tr('Não era isso','Wrong result'),()=>vote(false))));
  }

  async function refresh() {
    const current = ++revision;
    const used = query.value.trim();
    mount(results,spinner());
    try {
      const d = used ? await post('/api/library/search',{query:used}) : await get('/api/library');
      if (!alive || current!==revision) return;
      const ed = d.edition, c=d.counts;
      mount(info, label(ed.entries ? fmt(ed.entries)+tr(' verbetes em português',' Portuguese entries') : tr('Sem coleção instalada','Collection unavailable')),
        ed.entries ? label(tr('Wikipédia · nov. de 2023','Wikipedia · Nov 2023')) : null,
        ed.entries ? label(fmt(Math.round(ed.bytes/1e6))+' MB') : null);
      mount(state, ...[[tr('Provisórias','Tentative'),c.trial],[tr('Consolidadas','Consolidated'),c.learned],
        [tr('Fixadas','Pinned'),c.pinned],[tr('Em revisão','Review'),c.review]].map(([name,count])=>
          h('div',null,h('strong',{text:fmt(count||0)}),label(name))));
      mount(results,used ? h('div',{class:'lib-subhead'},h('strong',{text:tr('Referências locais','Offline references')}),
        button(tr('Limpar busca','Clear search'),()=>{query.value='';refresh();},'btn small ghost')):null,
        used && !d.results.length ? h('p',{class:'muted',text:tr('Nenhum verbete local encontrado.','No matching articles.')}):null,
        d.results.map((item,i)=>article(item,i,used)));
      mount(notes,h('h2',{text:used?tr('Lembranças encontradas','Matching notes'):tr('Lembranças recentes','Recent notes')}),
        d.notes.length ? d.notes.map(noteCard) :
        h('p',{class:'muted',text:used?tr('Nenhuma lembrança para esta busca.','No matching notes.'):
          tr('Suas anotações e os ensinamentos do chat aparecerão aqui.','Your notes and chat teachings will appear here.')}));
      mount(metrics, h('p',{text:tr('Uma observação dura 7 dias, ou 14 quando combina com seus interesses. Confirme o mesmo conteúdo após 24 horas para consolidar por 120 dias. Uma leitura não conta como confirmação.',
        'Observations last 7 days, or 14 for matching interests. Repeat the same information after 24 hours to consolidate for 120 days. Reading is not confirmation.')}),
        h('span',{text:fmt(d.votes)+tr(' avaliações de referências',' reference ratings')}),
        d.votes?button(tr('Zerar avaliações','Clear ratings'),async()=>{
          if(await confirmDialog({title:tr('Zerar avaliações?', 'Clear ratings?'),text:tr('A ordem original da busca será restaurada.', 'Restore original result ranking.'),
            confirm:tr('Zerar','Clear'),danger:true}))await write({action:'clear_votes'});
        },'btn small ghost'):null);
    } catch(e) { if (alive && current===revision) mount(results,h('p',{text:errorText(e)})); }
  }

  const save = h('button',{type:'submit',class:'btn primary',text:tr('Salvar lembrança','Save note')});
  const form = h('form',{class:'lib-form',onsubmit:async e=>{
    e.preventDefault();save.disabled=true;
    const ok = await write({action:retention.value,title:title.value,value:value.value});
    if (ok) form.reset();
    save.disabled=false;
  }},h('h2',null, icon('edit'),tr('Ensinar ao Atlas','Teach Atlas')),
  h('label',{class:'field'},tr('Título ou pergunta','Title or question'),title),
  h('label',{class:'field'},tr('Informação','Information'),value),
  h('details',null,h('summary',{text:tr('Carregar texto · TXT ou MD','Load text · TXT or MD')}),inputFile,
    h('small',{text:tr('Até 3.600 caracteres. Revise antes de salvar.','Up to 3,600 characters. Review before saving.')})),
  h('label',{class:'field'},tr('Retenção','Retention'),retention),save,metrics);

  mount(root,h('div',{class:'lib-page'},
    h('section',{class:'lib-hero'},h('div',{class:'lib-cap'},icon('book'),tr('Acervo offline','Offline collection')),
      info,h('form',{class:'lib-search',onsubmit:e=>{e.preventDefault();refresh();}},icon('search'),query,
        h('button',{class:'btn primary',type:'submit',text:tr('Buscar','Search')})),
      h('div',{class:'lib-examples'},['Fotossíntese','Sistema solar','SQLite','Brasil'].map(s=>button(s,()=>{query.value=s;refresh();},'lib-example')))),
    h('div',{class:'lib-grid'},h('div',{class:'lib-main'},results,
      h('section',{class:'card lib-personal'},h('h2',{text:tr('Memória pessoal','Personal memory')}),state,notes)),
      h('aside',{class:'card lib-aside'},form))));
  refresh();
  return () => {alive=false;};
}
