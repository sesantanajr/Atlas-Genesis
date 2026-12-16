// This view is also served by the read-only companion. Keep it free of Lab imports,
// network calls, privileged actions and HTML strings.
const words = {
  active: ['ativo', 'active'], paused: ['pausado', 'paused'], failed: ['falha', 'failed'],
  clarifying: ['a confirmar', 'needs input'], blocked: ['bloqueado', 'blocked'],
  completed: ['concluído', 'completed'], cancelled: ['cancelado', 'cancelled'], expired: ['expirado', 'expired'],
  created: ['Objetivo criado', 'Goal created'], clarify: ['Dados confirmados', 'Details confirmed'],
  edit: ['Configuração alterada', 'Settings updated'], cancel: ['Objetivo cancelado', 'Goal cancelled'],
  resume: ['Retomado', 'Resumed'], pause: ['Em pausa', 'Paused'],
  alert: ['Limite ultrapassado', 'Threshold exceeded'], recovery: ['Sincronização recuperada', 'Sync recovered'],
  unavailable: ['Coleta indisponível', 'Collection unavailable'], denied: ['Acesso negado', 'Access denied'],
  incomplete: ['Coleta incompleta', 'Incomplete data'], conflict: ['Dados contraditórios', 'Conflicting data'],
  invalid: ['Leitura inválida', 'Invalid sample'], stale: ['Leitura desatualizada', 'Outdated sample'],
  no_connector: ['Falta um conector autorizado.', 'An authorised connector is required.'],
  no_verifier: ['Sem fonte para verificar a condição.', 'No source to verify this condition.'],
  target: ['Qual grupo?', 'Which group?'], condition: ['Quanto tempo sem sincronizar?', 'How long without syncing?'],
  time: ['Confirme o prazo com data e hora.', 'Confirm the date and time.']
};
export const term = (key, pt) => words[key]?.[pt ? 0 : 1] || key;
const el = (tag, cls, text) => {
  const item = document.createElement(tag);
  item.className = cls;
  if (text !== undefined) item.textContent = text;
  return item;
};
export function localTime(timestamp, zone, pt, date = false) {
  if (!timestamp) return '—';
  const options = { timeZone: zone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' };
  if (date) Object.assign(options, { day: '2-digit', month: 'short' });
  try { return new Intl.DateTimeFormat(pt ? 'pt-BR' : 'en-GB', options).format(timestamp * 1000); }
  catch (_) { return new Date(timestamp * 1000).toISOString(); }
}

export function goalView(g, pt, chat = false) {
  const tr = (a, b) => pt ? a : b;
  const fmt = (ts, date = false) => localTime(ts, g.zone, pt, date);
  const closed = ['completed', 'cancelled', 'expired'].includes(g.state);
  const panel = el('section', 'watch-panel');
  const header = el('div', 'watch-head');
  const title = el('h3', '', g.target || tr('Grupo a definir', 'Choose group'));
  title.prepend(el('span', 'watch-id', '#' + g.id));
  header.append(title, el('span', 'watch-state state-' + g.state, term(g.state, pt)));
  panel.append(header);
  const parts = [g.count == null ? '' : g.count + ' ' + tr('equipamentos', 'devices'),
    g.platform, g.source, tr('Somente leitura', 'Read only')];
  panel.append(el('div', 'watch-meta', parts.filter(Boolean).join(' · ')));
  if (g.state === 'clarifying' || (!closed && (g.issue || g.reason))) {
    panel.append(el('div', 'watch-note', term(g.issue || g.reason, pt)));
  }
  if (g.coverage === 'incomplete') {
    panel.append(el('div', 'watch-note', tr('Sem leitura válida perto do prazo. Estado final desconhecido.',
      'No valid reading near the deadline. Final status unknown.')));
  }
  if (g.open) panel.append(el('div', 'watch-note', tr('Sem recuperação confirmada', 'Recovery unconfirmed') + ' · ' + g.open));
  if (g.seconds || g.deadline) {
    const time = g.seconds % 3600 === 0 ? g.seconds / 3600 + ' h' :
      (g.seconds % 60 === 0 ? g.seconds / 60 + ' min' : g.seconds + ' s');
    panel.append(el('div', 'watch-rule', [g.seconds && (time + tr(' sem sincronizar', ' without syncing')),
      g.deadline && (tr('Até ', 'Until ') + fmt(g.deadline, true))].filter(Boolean).join('   ·   ')));
  }
  if (!chat || g.opened || g.gaps || closed) {
    const stats = el('dl', 'watch-stats');
    for (const [label, value] of [[tr('Alertas', 'Alerts'), g.opened], [tr('Recuperações', 'Recoveries'), g.recovered],
      [tr('Lacunas', 'Gaps'), g.gaps]]) {
      const cell = el('div', 'watch-stat');
      cell.append(el('dt', '', label), el('dd', '', value));
      stats.append(cell);
    }
    panel.append(stats);
  }
  const changes = g.changes.filter(e => !chat || !['created', 'clarify', 'edit', 'resume', 'pause', 'cancel'].includes(e.kind));
  if (changes.length) {
    const timeline = el('ol', 'watch-line');
    timeline.setAttribute('aria-label', tr('Mudanças recentes', 'Recent changes'));
    // Rows are ordered by collection. A recovery's actual sync may predate that check.
    for (const event of changes) {
      const row = el('li', 'event-' + event.kind);
      const stamp = el('time', '', fmt(event.at));
      stamp.dateTime = new Date(event.at * 1000).toISOString();
      stamp.title = fmt(event.at, true) + ' · ' + g.zone;
      const caption = el('span', '', term(event.kind, pt));
      if (event.device) caption.append(el('strong', '', ' · ' + event.device));
      if (event.kind === 'recovery' && event.sync) caption.append(' (' + fmt(event.sync) + ')');
      row.append(stamp, caption);
      timeline.append(row);
    }
    if (changes.length > 6) {
      const older = el('details', 'watch-older');
      const past = el('ol', 'watch-line');
      while (timeline.children.length > 5) past.append(timeline.firstChild);
      older.append(el('summary', '', tr('Mudanças anteriores', 'Earlier changes') + ' · ' + past.children.length), past);
      panel.append(older);
    }
    panel.append(timeline);
  }
  const footer = el('div', 'watch-meta watch-foot');
  if (g.valid) footer.append(tr('Última leitura válida ', 'Last valid sample ') + fmt(g.valid, true) + ' · ');
  if (g.state === 'active' && g.due < g.deadline) footer.append(tr('Próxima coleta ', 'Next check ') + fmt(g.due) + ' · ');
  footer.append(g.zone);
  panel.append(footer);
  return panel;
}
