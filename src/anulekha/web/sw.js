// Anulekha's service worker (2026-12-11): keeps what the pages load in the browser's Cache Storage, so a second visit
// starts without the network and the pages work offline. Served at the site's root (sw.js, its scope the whole site) by
// anulekha serve and the static site, with HEAVY filled in (server.py: the bundle's version).
//
// - The Python bundle and HarfBuzz (lib/pyodide/, lib/wheels/, lib/harfbuzz/; ~37 MB): cache first, kept under HEAVY,
//   which changes only when the bundle does. (github.io sends every file with max-age=600 and a new ETag at every
//   deploy, so without this each push made every visitor download all of it again.)
// - Everything else of the site (pages, the library, Anulekha's own Python, pictures): the network first, so a change
//   shows at the next load; the copy kept is used when the network is not there.
// - api/ is never touched: the page's own runtime answers it (web/runtime.js), or the server with --native.
const HEAVY = '__HEAVY__';
const HEAVY_CACHE = 'anulekha-bundle-' + HEAVY, PAGES_CACHE = 'anulekha-pages';
const HEAVY_PATHS = ['lib/pyodide/', 'lib/wheels/', 'lib/harfbuzz/'];
const BASE = new URL('./', self.location).href;
// the site's pages and library, kept at the first visit (small: ~1 MB), so each opens offline without having been opened
const PAGES = ['', 'index.html', 'try.html', 'teach.html', 'help.html', 'motion.html', 'playground.html',
               'lib/writer.js', 'lib/elements.js', 'lib/controls.js', 'lib/pen-demo.js', 'lib/settings.json',
               'lib/banner.anulekha', 'lib/anulekha.zip', 'lib/web/bundle.json', 'lib/web/runtime.js', 'lib/web/server.js',
               'lib/web/pool.js', 'lib/web/storage.js', ...__EXTRA__];      // (and the help page's pictures)

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(PAGES_CACHE).then(c => Promise.all(PAGES.map(p =>
    fetch(BASE + p).then(r => r.ok && c.put(BASE + p, r)).catch(() => { })))));    // (one missing: not kept, nothing more)
});
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys())                  // an older bundle's copy goes
    if (k.startsWith('anulekha-bundle-') && k !== HEAVY_CACHE) await caches.delete(k);
  await self.clients.claim();
})()));

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || !r.url.startsWith(BASE)) return;
  const rel = r.url.slice(BASE.length);
  if (rel.startsWith('api/') || rel.startsWith('sw.js')) return;
  if (HEAVY_PATHS.some(p => rel.startsWith(p))) e.respondWith(cacheFirst(r));
  else e.respondWith(networkFirst(r));
});

async function cacheFirst(r) {
  const c = await caches.open(HEAVY_CACHE);
  const hit = await c.match(r, { ignoreSearch: true });
  if (hit) return hit;
  const res = await fetch(r);
  if (res.ok && res.status === 200) c.put(r, res.clone()).catch(() => { });
  return res;
}
async function networkFirst(r) {
  const c = await caches.open(PAGES_CACHE);
  try {
    const res = await fetch(r);
    if (res.ok && res.status === 200 && res.type === 'basic') c.put(r, res.clone()).catch(() => { });
    return res;
  } catch (err) {                                        // offline: the copy kept (a page with another query too)
    const hit = await c.match(r) || await c.match(r, { ignoreSearch: true });
    if (hit) return hit;
    throw err;
  }
}
