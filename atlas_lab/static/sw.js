// Atlas Lab service worker: lets supporting browsers install the app as a
// window. Network first for the app's own files, so an update is picked up on
// the next load; the cache is only a fallback. The API is never cached.
const CACHE_PREFIX = 'atlas-genesis-v';
const CACHE = CACHE_PREFIX + '0.9.3';
const SHELL = [
  '/static/canvas.css', '/static/pages/canvas.js', '/static/updater.js',
  '/', '/static/app.css', '/static/app.js', '/static/api.js', '/static/i18n.js', '/static/ui.js',
  '/static/goal-view.js', '/static/charts.js', '/static/pages/chat.js', '/static/pages/library.js', '/static/pages/knowledge.js', '/static/pages/lab.js', '/static/pages/evolution.js', '/static/pages/training.js',
  '/static/pages/memory.js', '/static/pages/safety.js', '/static/icons/atlas.png', '/static/icons/atlas-hero.jpg', '/static/genesis.css', '/manifest.webmanifest',
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX) && k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  // Only our bundled shell assets are cached; never API, query or unknown URLs.
  if (event.request.method !== 'GET' || url.origin !== self.location.origin ||
      url.search || !SHELL.includes(url.pathname)) return;
  event.respondWith((async () => {
    let response;
    try {
      response = await fetch(event.request);
    } catch {
      try {
        const cache = await caches.open(CACHE);
        return (await cache.match(event.request)) || Response.error();
      } catch {
        return Response.error();
      }
    }
    if (response.ok) {
      try {
        const cache = await caches.open(CACHE);
        await cache.put(event.request, response.clone());
      } catch {
        // A quota or storage failure cannot break a successful network response.
      }
    }
    return response;
  })());
});
