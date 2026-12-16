// Optional browser integration test. Run from repo root with Playwright on NODE_PATH.
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const { createInterface } = require('node:readline');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

async function main() {
  const out = process.argv[2] || 'screenshots';
  fs.mkdirSync(out, { recursive: true });
  const sim = spawn('python', ['-m', 'examples.monitor_lab', '--port', '0'],
    { windowsHide: true, stdio: ['pipe', 'pipe', 'inherit'], env: { ...process.env, PYTHONUTF8: '1' } });
  const lines = createInterface({ input: sim.stdout })[Symbol.asyncIterator]();
  const advance = async (s = '') => {
    sim.stdin.write(s + '\n');
    const result = (await lines.next()).value;
    assert.match(result, /etapa/);
  };
  let browser;
  const errors = [];
  try {
    const first = (await lines.next()).value;
    const url = first.match(/http:\/\/127\.0\.0\.1:\d+\//)[0];
    browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH || undefined,
      args: ['--disable-background-networking'] });
    const makePage = async (width, height) => {
      const page = await browser.newPage({ locale: 'pt-BR', viewport: { width, height }, serviceWorkers: 'block' });
      page.setDefaultTimeout(7000);
      page.on('pageerror', err => errors.push(err.message));
      await page.route('**/*', route => route.request().url().startsWith(url) ? route.continue() : route.abort());
      await page.goto(url + '#/chat');
      await page.locator('#chat-input').waitFor();
      await page.waitForLoadState('networkidle').catch(() => {});
      return page;
    };
    const send = async (page, text, expected) => {
      const input = page.locator('#chat-input');
      await input.fill(text);
      await input.press('Enter');
      const result = page.locator('.msg.atlas .bubble').last();
      await page.waitForFunction(wanted => {
        const items = document.querySelectorAll('.msg.atlas .bubble');
        return items.length && items[items.length-1].innerText.includes(wanted);
      }, expected).catch(async e => { throw Error(text + ' => ' + await result.innerText() + '\n' + e); });
      console.log(text, 'OK');
    };
    const capture = async (page, name) => {
      await page.screenshot({ path: path.join(out, name + '.png') });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    };
    const pc = await makePage(1366, 840);
    await pc.getByRole('button', { name: /Acompanhar grupo/ }).waitFor();
    await capture(pc, '00-start');
    await pc.getByRole('button', { name: /Acompanhar grupo/ }).click();
    await pc.getByLabel('Grupo de equipamentos').waitFor();
    await pc.keyboard.press('Escape');
    await pc.keyboard.press('Escape');
    await send(pc, 'Atlas, acompanhe o piloto até as 16h. Avise se algum computador passar duas horas sem sincronizar. Não altere nada', 'Qual grupo?');
    await send(pc, 'Os 24 notebooks com Windows 11', 'Objetivo salvo');
    await pc.locator('.watch-pulse').filter({hasText: 'Ativos 1'}).waitFor();
    await capture(pc, '01-desktop');
    await send(pc, 'Quanto é 2+2?', '= 4');
    await pc.close();
    await advance('restart');
    await advance();
    await advance();
    const phone = await makePage(390, 844);
    await send(phone, 'Retome o piloto. O que mudou?', 'PC-01');
    await capture(phone, '02-mobile');
    await send(phone, 'Foi a política nova, certo?', 'hipótese');
    await phone.getByLabel('Horário da mudança').fill('2026-11-09T14:08');
    await capture(phone, '07-investigation');
    await phone.getByRole('button', {name: 'Comparar horários'}).click();
    await phone.locator('.msg.atlas').last().filter({hasText:'depois do limite'}).waitFor();
    await advance();
    await send(phone, 'Retome o piloto', 'recuperada');
    await advance();
    await advance();
    await phone.getByRole('button', { name: 'Objetivos', exact: true }).click();
    await phone.locator('.goal-entry').filter({ hasText: 'concluído' }).waitFor();
    await phone.getByRole('button', {name: 'Em aberto'}).click();
    await phone.getByText('Nenhum resultado.').waitFor();
    await phone.getByRole('button', {name: 'Encerrados', exact: true}).click();
    await phone.getByLabel('Filtrar objetivos').fill('zzzz');
    await phone.getByText('Nenhum resultado.').waitFor();
    await phone.getByLabel('Filtrar objetivos').fill('piloto');
    await phone.locator('.watch-line .event-recovery').last().waitFor();
    await phone.getByLabel('Filtrar objetivos').blur();
    await capture(phone, '03-summary');
    await phone.getByLabel('Filtrar objetivos').fill('');
    await phone.getByRole('button', {name: 'Todos', exact: true}).click();
    await phone.getByRole('button', { name: 'Novo objetivo' }).click();
    await phone.getByLabel('Grupo de equipamentos').fill('Piloto móvel');
    await phone.getByLabel('Prazo de hoje').fill('17:00');
    await phone.getByLabel('Minutos sem sincronizar').fill('90');
    await phone.locator('dialog').last().locator('.dialog-foot .primary').click();
    await phone.locator('.msg.atlas').last().filter({ hasText: '90 min' }).waitFor();
    await phone.getByRole('button', { name: 'Objetivos', exact: true }).click();
    await phone.getByRole('button', { name: 'Pausar' }).click();
    await phone.locator('.goal-entry').filter({ hasText: 'pausado' }).waitFor();
    await phone.getByRole('button', { name: 'Retomar' }).click();
    await phone.getByRole('button', { name: 'Pausar' }).waitFor();
    await phone.getByRole('button', { name: 'Cancelar meta' }).click();
    await phone.locator('dialog').last().getByRole('button', { name: 'Cancelar meta' }).click();
    await phone.locator('.goal-entry').filter({ hasText: 'cancelado' }).waitFor();
    await phone.keyboard.press('Escape');
    await send(phone, 'lógica: srv-db1 é um servidor de produção.', 'srv-db1');
    await send(phone, 'lógica: Todo servidor de produção é crítico.', 'critico(?x)');
    await send(phone, 'lógica: srv-db1 é crítico?', 'Sim.');
    await send(phone, 'Quanto é 11+3?', '14');
    await send(phone, 'Por quê?', 'somei');
    await phone.getByRole('button', { name: 'Por quê?', exact: true }).last().click();
    await phone.getByRole('dialog').filter({ hasText: 'srv-db1' }).waitFor();
    await phone.keyboard.press('Escape');
    const dictate = phone.getByRole('button', { name: 'Ditar localmente' });
    await phone.evaluate(() => {
      Object.defineProperty(window, 'SpeechRecognition', { value: class {}, configurable: true });
    });
    await dictate.click();
    await phone.getByText('Ditado local indisponível. Digite sua mensagem.').waitFor();
    const dictated = 'Não altere os 24 notebooks de Joana até 16h.';
    await phone.evaluate(text => {
      class MockLocal {
        static async available(q) { return q.processLocally && q.langs[0] === 'pt-BR' ? 'available' : 'unavailable'; }
        start() {
          if (!this.processLocally || this.continuous) throw Error('local only');
          this.onresult({ results: [[{ transcript: text }]] });
          this.onend();
        }
      }
      MockLocal.prototype.processLocally = false;
      Object.defineProperty(window, 'SpeechRecognition', { value: MockLocal, configurable: true });
    }, dictated);
    const count = await phone.locator('.msg.atlas').count();
    await dictate.click();
    assert.equal(await phone.getByLabel('Transcrição').inputValue(), dictated);
    await phone.keyboard.press('Escape');
    assert.equal(await phone.locator('#chat-input').inputValue(), '');
    await dictate.click();
    await phone.getByLabel('Transcrição').fill(dictated.replace('16h', '17h'));
    await phone.getByRole('button', { name: 'Inserir', exact: true }).click();
    await phone.waitForFunction(text => document.querySelector('#chat-input').value === text, dictated.replace('16h', '17h'));
    assert.equal(await phone.locator('.msg.atlas').count(), count);
    console.log('Dictation UI OK (mock, no microphone)');
    await phone.emulateMedia({colorScheme:'dark'});
    await phone.getByRole('button', {name:'Objetivos', exact:true}).click();
    await phone.getByLabel('Filtrar objetivos').fill('#1');
    await phone.locator('.goal-entry .event-recovery').waitFor();
    await phone.getByLabel('Filtrar objetivos').blur();
    await capture(phone, '05-dark');
    await phone.keyboard.press('Escape');
    await phone.close();
    const en = await makePage(1216, 800);
    await en.locator('#prefs button[lang="en"]').click();
    await en.getByRole('button', {name:'Goals', exact:true}).click();
    await en.getByRole('button', {name:'Closed', exact:true}).click();
    await en.getByLabel('Filter goals').fill('#1');
    await en.locator('.goal-entry').filter({hasText:'Sync recovered'}).waitFor();
    await en.getByLabel('Filter goals').blur();
    await capture(en, '06-english');
    await en.close();
    if (process.argv.includes('--companion')) await companion(browser, out, send, errors);
    assert.deepEqual(errors, []);
    console.log('UI OK', browser.version());
  } finally {
    if (browser) await browser.close();
    sim.stdin.end('quit\n');
  }
}
// Exercise the real client, JS, cookies and Python WSGI app. Never contact a remote host.
async function companion(browser, out, send, errors) {
  const sim = spawn('python', ['-m', 'docs.tools.companion_fixture'],
    { windowsHide: true, stdio: ['pipe', 'pipe', 'inherit'], env: { ...process.env, PYTHONUTF8: '1' } });
  const lines = createInterface({ input: sim.stdout })[Symbol.asyncIterator]();
  const read = async () => JSON.parse((await lines.next()).value);
  let tail = Promise.resolve();
  const ask = row => {
    tail = tail.then(() => { sim.stdin.write(JSON.stringify(row) + '\n'); return read(); });
    return tail;
  };
  try {
    const { url, code } = await read();
    const pc = await browser.newPage({ locale: 'pt-BR', serviceWorkers: 'block' });
    await pc.route('**/*', route => route.request().url().startsWith(url) ? route.continue() : route.abort());
    await pc.goto(url + '#/chat');
    await pc.waitForLoadState('networkidle');
    await send(pc, 'Acompanhe o piloto até 16h. Avise após duas horas sem sincronizar. Não altere nada.', 'Qual grupo?');
    await pc.getByRole('button', { name: /Piloto móvel.*24.*Windows 11/ }).click();
    await pc.locator('.msg.atlas').last().filter({hasText:'Objetivo salvo'}).waitFor();
    await send(pc, 'Quanto é 5+4?', '= 9');
    await pc.close();
    await ask({ restart: true });
    await ask({});
    await ask({});
    const mobile = await browser.newPage({ locale: 'pt-BR', viewport: { width: 390, height: 844 }, serviceWorkers: 'block' });
    mobile.on('pageerror', e => errors.push(e.message));
    mobile.setDefaultTimeout(6000);
    const origin = 'https://atlas.test.ts.net/';
    await mobile.route('**/*', async route => {
      const req = route.request();
      if (!req.url().startsWith(origin)) return route.abort();
      const reply = await ask({ url: req.url(), headers: await req.allHeaders(), method: req.method(), body: req.postData() || '' });
      await route.fulfill({ ...reply, body: Buffer.from(reply.body, 'base64') });
    });
    await mobile.goto(origin);
    await mobile.locator('[name="device"]').fill('synthetic-phone');
    await mobile.locator('[name="code"]').fill(code);
    await mobile.getByRole('button', { name: /Conectar/ }).click();
    await mobile.locator('#goals').filter({ hasText: 'PC-01' }).waitFor();
    const query = async (text, part) => {
      await mobile.locator('[name="text"]').fill(text);
      const response = mobile.waitForResponse(r => r.url() === origin + 'access');
      await mobile.getByRole('button', { name: /Consultar/ }).click();
      const result = await response;
      assert.equal(result.status(), 200);
      await mobile.locator('#view').filter({ hasText: part }).waitFor();
    };
    await query('Retome o piloto. O que mudou?', 'indisponível');
    await query('Foi a política nova, certo?', 'hipótese');
    assert.equal(await mobile.evaluate(() => document.cookie), '');
    await ask({});
    await query('Retome o piloto', 'recuperada');
    await ask({});
    await ask({});
    await query('Retome o piloto', 'concluído');
    const summary = await mobile.locator('#goals').innerText();
    assert.equal((summary.match(/recuperada/g) || []).length, 1);
    assert.match(summary, /Somente leitura/);
    assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    await mobile.screenshot({ path: path.join(out, '04-companion.png') });
    await mobile.getByRole('button', { name: /Sair/ }).click();
    await mobile.locator('#access').waitFor();
    assert.equal(await mobile.locator('#goals').innerText(), '');
    await mobile.close();
    console.log('Companion UI OK (WSGI bridge, isolated browser)');
  } finally { sim.stdin.end(); }
}
main().catch(e => { console.error(e); process.exitCode = 1; });
