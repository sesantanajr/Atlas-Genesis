// Windows updates are opt-in. Polling reads local state, never a release URL.
import { post } from './api.js';
import { lang } from './i18n.js';
import { h, icon, mount, openDialog } from './ui.js';
import { hasCanvasDraft } from './pages/canvas.js';

const release = 'https://github.com/sesantanajr/Atlas-Genesis/releases/latest';
const L = (pt, en) => lang() === 'pt-BR' ? pt : en;
const mb = bytes => Math.ceil((bytes || 0) / 1000000) + ' MB';
const panel = document.getElementById('updater');
let data = {state: 'idle'};
let busy = false;
let revision = 0;
let notice = '';
let dialog;
let previous = '';

export const updateRevision = () => revision;
export const updating = () => ['checking', 'downloading'].includes(data.state);

export function syncUpdater(status, requestedAt) {
  panel.hidden = !status?.updater;
  if (panel.hidden) return;
  if (status.update && !busy && requestedAt === revision) data = status.update;
  render();
}

async function action(step) {
  if (busy || updating() || data.state === 'closing') return;
  notice = '';
  if (step === 'install' && (hasCanvasDraft() || document.getElementById('chat-input')?.value.trim())) {
    notice = L('Salve o Canvas e guarde ou envie o texto da conversa antes de instalar.',
      'Save your Canvas and keep or send the text in the composer before installing.');
    render();
    return;
  }
  const body = step === 'check' ? {lang: lang() === 'pt-BR' ? 'pt-BR' : 'en-US'} :
    step === 'install' ? {confirmed: true} : {};
  busy = true;
  revision++;
  render();
  try {
    data = await post('/api/update/' + step, body);
    if (step === 'install' && data.state === 'ready') {
      notice = L('Instalação cancelada. O arquivo continua disponível.', 'Setup cancelled. Your download is still available.');
    }
  } catch (e) {
    notice = e.code === 'busy'
      ? L('Espere o Atlas terminar as tarefas em andamento.', 'Wait for Atlas to finish its current tasks.')
      : L('Não foi possível concluir esta etapa. Verifique a conexão e tente de novo.',
          'This step could not finish. Check your connection and try again.');
  } finally {
    busy = false;
    revision++;
    render();
  }
}

function open() {
  if (dialog) return;
  dialog = h('div', {class: 'update-details'});
  render(true);
  openDialog({title: L('Atualização do Atlas', 'Atlas update'), body: dialog, narrow: true})
    .then(() => { dialog = null; notice = ''; render(); });
  if (['idle', 'current', 'updated', 'interrupted', 'error'].includes(data.state)) action('check');
}

function describe(u) {
  const version = 'v' + u.version;
  const size = mb(u.size);
  switch (u.state) {
    case 'checking':
      return [L('Consultando o GitHub…', 'Checking GitHub…'), L('Buscando a versão estável mais recente.', 'Looking for the latest stable release.')];
    case 'available':
      return [L('Atualização disponível', 'Update available'),
        L('Baixe o instalador completo. Você pode continuar trabalhando enquanto o Atlas verifica o arquivo.',
          'Download the full installer. Keep working while Atlas checks the file.'),
        L('Baixar ', 'Download ') + version + ' · ' + size, 'download'];
    case 'downloading': {
      const percent = Math.min(100, Math.floor(100 * (u.downloaded || 0) / (u.size || 1)));
      return [percent === 100 ? L('Verificando SHA-256…', 'Verifying SHA-256…') : L('Baixando ', 'Downloading ') + percent + '%',
        mb(u.downloaded) + ' / ' + size + L(' · Mantenha o Atlas aberto.', ' · Keep Atlas open.')];
    }
    case 'ready':
      return [L('Pronto para instalar', 'Ready to install'), L(
        'SHA-256 verificado. Salve seu trabalho. O Atlas será fechado após a confirmação. Conclua o assistente do Windows e reabra o Atlas pelo menu Iniciar.',
        'SHA-256 verified. Save your work. Atlas will close after confirmation. Finish Windows Setup and reopen Atlas from Start.'),
        L('Instalar ', 'Install ') + version, 'install'];
    case 'closing':
      return [L('Abrindo o instalador…', 'Opening setup…'), L('Reabra o Atlas após a instalação.', 'Reopen Atlas after setup.')];
    case 'updated':
      return [L('Atualização concluída', 'Update complete'), L('O Atlas já abriu na nova versão.', 'Atlas is running the new version.')];
    case 'interrupted':
      return [L('Instalação pendente', 'Setup unfinished'), L('A instalação anterior não foi concluída.', 'The previous setup did not finish.')];
    case 'current':
      return [L('Versão atualizada', 'Up to date'), L('A última versão estável já está instalada.', 'The latest stable release is already installed.')];
    case 'error': {
      const messages = {
        storage: L('Confira o espaço livre e a permissão para salvar o arquivo.', 'Check disk space and write access.'),
        verification: L('O arquivo não passou na verificação. A instalação foi bloqueada.', 'File verification failed. Setup was blocked.'),
        network: L('Confira a conexão com o GitHub e tente de novo.', 'Check your connection to GitHub and try again.'),
        stale: L('O GitHub ainda mostra uma versão anterior. Tente novamente em alguns minutos.', 'GitHub still shows an older release. Try again in a few minutes.'),
      };
      return [u.error === 'stale' ? L('Versão ainda não confirmada', 'Version unconfirmed')
        : L('Falha na atualização', 'Update failed'), messages[u.error] ||
        L('O GitHub não confirmou os arquivos desta versão.', 'GitHub could not confirm the release files.'),
        L('Tentar novamente', 'Try again'), 'check'];
    }
    default:
      return [L('Verificar atualização', 'Check for updates'), ''];
  }
}

function render(force = false) {
  const key = JSON.stringify([data, lang(), busy, notice]);
  if (!force && previous === key) return;
  previous = key;
  const u = data;
  const [title, help, label, step] = describe(u);
  const checking = busy && step !== 'install' && step !== 'download';
  const button = panel.querySelector('button') || h('button', {type: 'button', class: 'btn', onclick: open});
  if (!button.isConnected) mount(panel, h('div', {class: 'worker'}, button));
  button.classList.toggle('update-available', ['available', 'ready'].includes(u.state));
  button.setAttribute('aria-haspopup', 'dialog');
  button.textContent = u.state === 'available' ? L('Atualizar para ', 'Update to ') + 'v' + u.version
    : u.state === 'ready' ? label : u.state === 'current' ? L('Verificar atualização', 'Check for updates') : title;
  if (!dialog) return;
  const focus = dialog.querySelector('.primary') === document.activeElement;
  const phases = [
    L('Verificar', 'Check'), L('Baixar', 'Download'), L('Instalar', 'Install'),
  ];
  const index = ['available', 'downloading'].includes(u.state) ? 1 : ['ready', 'closing'].includes(u.state) ? 2 : 0;
  const active = u.state === 'downloading';
  const next = label ? h('button', {type: 'button', class: 'btn primary', disabled: busy, onclick: () => action(step)},
    icon(step === 'download' ? 'download' : step === 'install' ? 'check' : 'refresh'),
    busy && step === 'install' ? L('Aguardando confirmação…', 'Awaiting confirmation…') : label) : null;
  mount(dialog,
    h('ol', {class: 'update-steps'}, phases.map((text, i) => h('li', {
      'aria-current': i === index ? 'step' : null, text: (i + 1) + '  ' + text}))),
    h('div', {class: 'update-summary'},
      h('h3', {role: 'status', text: checking ? L('Consultando o GitHub…', 'Checking GitHub…') : title}),
      h('p', {class: 'update-version'}, 'Atlas Genesis ' + (u.installed || '') +
        (u.version && u.version !== u.installed ? ' → ' + u.version : '') + (u.language ? ' · ' + u.language : '')),
      active ? h('progress', {max: u.size || 1, value: u.downloaded || 0, 'aria-label': title}) : null,
      help && !checking ? h('p', {text: help}) : null),
    notice ? h('p', {role: 'alert', text: notice}) : null,
    next,
    ['available', 'ready'].includes(u.state) ? h('small', {text: L('O MSI não tem assinatura digital. O Windows pode pedir permissão de administrador.',
        'This MSI is unsigned. Windows may require administrator permission.')}) : null,
    h('div', {class: 'update-links'},
      h('a', {href: release, target: '_blank', rel: 'noopener noreferrer', text: L('Versão no GitHub ↗', 'Release on GitHub ↗')}),
      h('button', {type: 'button', class: 'btn ghost small', onclick: () => dialog.closest('dialog').close(),
        text: active ? L('Em segundo plano', 'Run in background') : L('Fechar', 'Close')})));
  if (focus && next && !busy) next.focus();
}
