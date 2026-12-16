// Dependency-free runtime checks of the worker's offline cache boundaries.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const version = fs.readFileSync(path.join(__dirname, '../pyproject.toml'), 'utf8').match(/^version = "([0-9.]+)"/m)[1];
const source = fs.readFileSync(path.join(__dirname, '../atlas_lab/static/sw.js'), 'utf8');

function worker({ network = new Response('online'), fail = false, quota = false, hit = null } = {}) {
  const handlers = {}, deleted = [], puts = [], matched = [];
  const cache = {
    addAll: async () => {},
    match: async req => { matched.push(req.url); return hit; },
    put: async req => { puts.push(req.url); if (quota) throw new Error('quota'); },
  };
  vm.runInNewContext(source, {
    self: { location: { origin: 'http://localhost:8765' },
      addEventListener: (name, cb) => { handlers[name] = cb; },
      clients: { claim: async () => {} }, skipWaiting: async () => {} },
    caches: { keys: async () => ['other-app', 'atlas-genesis-v7.3', 'atlas-genesis-v0.7.4', 'atlas-genesis-v' + version],
      delete: async key => { deleted.push(key); }, open: async () => cache },
    Response, URL,
    fetch: async () => { if (fail) throw new Error('offline'); return network.clone(); },
  });
  function request(url, method = 'GET') {
    let result;
    handlers.fetch({request: {url, method}, respondWith: value => { result = value; }});
    return result;
  }
  return { handlers, deleted, puts, matched, request };
}
const base = 'http://localhost:8765';

test('activation only removes prior Atlas caches', async () => {
  const w = worker();
  let complete;
  w.handlers.activate({waitUntil: promise => { complete = promise; }});
  await complete;
  assert.deepEqual(w.deleted, ['atlas-genesis-v7.3', 'atlas-genesis-v0.7.4']);
});
test('API, unknown files, query URLs, POST and other origins are untouched', () => {
  const w = worker();
  for (const url of ['/api/status', '/unknown', '/static/app.js?secret=abc']) {
    assert.equal(w.request(base + url), undefined);
  }
  assert.equal(w.request(base + '/', 'POST'), undefined);
  assert.equal(w.request('https://example.com/'), undefined);
  assert.deepEqual(w.puts, []);
});
test('cache failures do not hide a working server response', async () => {
  const w = worker({quota: true});
  assert.equal(await (await w.request(base + '/static/app.js')).text(), 'online');
  assert.deepEqual(w.puts, [base + '/static/app.js']);
});
test('offline fallback uses current shell cache and handles a miss', async () => {
  const w = worker({fail: true, hit: new Response('cached')});
  assert.equal(await (await w.request(base + '/')).text(), 'cached');
  assert.deepEqual(w.matched, [base + '/']);
  const miss = worker({fail: true});
  assert.equal((await miss.request(base + '/')).type, 'error');
});
