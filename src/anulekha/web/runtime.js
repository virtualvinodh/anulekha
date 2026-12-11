// Anulekha's Python in the browser, for the page: loaded first by the editor, Try it and Teach. It starts the server
// worker (server.js) and sends it the page's requests to api/ (fetch, sendBeacon, links to downloads), so the pages
// are the same whether their Python runs here or in `anulekha serve --native` (which sets ANULEKHA_NATIVE: then this
// stands aside).
//
// Where the projects are kept:
//   served by `anulekha serve`: its projects folder (through its /fs/)
//   any other server (a static copy, github.io): the browser's own storage, or a folder picked on this computer
//   (Chrome, Edge: AnulekhaRuntime.useFolder()), remembered
// A browser without WebAssembly JSPI (Safari before 27) can't run it: served by `anulekha serve`, the pages then use its
// own Python; elsewhere they say so.
(function () {
  'use strict';
  if (window.ANULEKHA_NATIVE) return;
  const ME = document.currentScript.src;
  const SITE = new URL('../../', ME).href, API = SITE + 'api/';
  const realFetch = window.fetch.bind(window), realBeacon = navigator.sendBeacon && navigator.sendBeacon.bind(navigator);
  const canRun = typeof WebAssembly === 'object' && typeof WebAssembly.Suspending === 'function';
  const DB = 'anulekha-runtime';
  let mode = null, worker = null, seq = 0, storage = null, info = null;
  const waiting = new Map();

  // ---- remembered storage choice (IndexedDB: a folder handle can be kept there)
  function idb(op, value) {
    return new Promise((ok, bad) => {
      const r = indexedDB.open(DB, 1);
      r.onupgradeneeded = () => r.result.createObjectStore('kv');
      r.onerror = () => bad(r.error);
      r.onsuccess = () => {
        const t = r.result.transaction('kv', op === 'get' ? 'readonly' : 'readwrite').objectStore('kv');
        const q = op === 'get' ? t.get('folder') : op === 'put' ? t.put(value, 'folder') : t.delete('folder');
        q.onsuccess = () => ok(q.result); q.onerror = () => bad(q.error);
      };
    });
  }
  async function browserStorage() {
    let h = null;
    try { h = await idb('get'); } catch (e) { }
    if (h) {
      let p = await h.queryPermission({ mode: 'readwrite' });
      if (p !== 'granted') p = await askAgain(h);
      if (p === 'granted') return { kind: 'handle', handle: h, name: h.name, picked: true };
    }
    const root = await navigator.storage.getDirectory();
    try { await navigator.storage.persist(); } catch (e) { }
    return { kind: 'handle', handle: await root.getDirectoryHandle('anulekha-projects', { create: true }), name: 'this browser', picked: false };
  }
  // a folder picked on an earlier visit: the browser asks again, after a click
  function askAgain(h) {
    return new Promise(done => {
      const box = note(`<b>Anulekha keeps your projects in the folder “${esc(h.name)}”.</b> The browser needs your permission again to open it.
        <span style="display:flex;gap:8px;margin-top:8px"><button data-k="yes">Open “${esc(h.name)}”</button><button data-k="no">Use this browser's storage</button></span>`, true);
      box.addEventListener('click', async e => {
        const k = e.target.dataset && e.target.dataset.k;
        if (!k) return;
        let p = 'denied';
        if (k === 'yes') { try { p = await h.requestPermission({ mode: 'readwrite' }); } catch (err) { } }
        else { try { await idb('del'); } catch (err) { } }
        box.remove(); done(p);
      });
    });
  }

  // ---- starting
  const ready = (async () => {
    // served by anulekha serve (it says so in lib/web/bundle.json; a static copy doesn't): its folder
    let hello = null;
    try {
      const b = await (await realFetch(new URL('bundle.json', ME), { cache: 'no-store' })).json();
      if (b.folder) hello = await (await realFetch(SITE + 'fs/hello', { cache: 'no-store' })).json();
    } catch (e) { }
    if (!canRun) {
      if (hello) { mode = 'native'; return; }
      throw new Error('This browser cannot run Anulekha’s Python: it needs WebAssembly JSPI (Chrome or Edge 137+, Firefox 153+, Safari 27+).');
    }
    storage = hello ? { kind: 'folder', site: SITE, name: hello.root } : await browserStorage();
    let starting = null;
    const slow = setTimeout(() => { if (!info) starting = note('Starting Python in your browser…'); }, 700);
    worker = new Worker(new URL('server.js', ME), { type: 'module' });
    const up = new Promise((ok, bad) => {
      worker.onmessage = e => {
        const m = e.data;
        if (m.type === 'ready') ok(m);
        else if (m.type === 'failed') bad(new Error(m.error));
        else if (m.type === 'response') { const w = waiting.get(m.id); waiting.delete(m.id); if (w) w(m); }
      };
      worker.onerror = e => bad(new Error(e.message || 'the Python worker failed to start'));
    });
    const { handle, ...shown } = storage;
    worker.postMessage({ type: 'boot', cores: navigator.hardwareConcurrency || 4, memory: navigator.deviceMemory || 0, store: storage.kind === 'folder' ? { kind: 'folder', site: SITE } : { kind: 'handle', handle } });
    try { info = await up; } finally { clearTimeout(slow); if (starting) starting.remove(); }
    mode = 'browser';
    info.storage = shown;
  })();
  ready.catch(e => note(`<b>Anulekha could not start.</b> ${esc(e.message || e)}`, true));

  function call(method, url, headers, body) {
    const id = ++seq;
    return new Promise(ok => {
      waiting.set(id, ok);
      worker.postMessage({ type: 'request', id, method, url, headers, body }, body ? [body] : []);
    });
  }
  async function viaPython(url, method, headers, body) {
    const r = await call(method, url.slice(SITE.length - 1), headers, body);
    const nobody = r.status === 204 || r.status === 304 || method === 'HEAD';
    return new Response(nobody ? null : r.body, { status: r.status, headers: r.headers });
  }

  // ---- the page's requests
  window.fetch = async function (input, init) {
    const req = input instanceof Request ? input : null;
    const url = new URL(req ? req.url : String(input), document.baseURI).href;
    if (!url.startsWith(API)) return realFetch(input, init);
    await ready;
    if (mode === 'native') return realFetch(input, init);
    const method = ((init && init.method) || (req && req.method) || 'GET').toUpperCase();
    const headers = {};
    new Headers((init && init.headers) || (req && req.headers) || {}).forEach((v, k) => { headers[k] = v; });
    let body = init && init.body != null ? init.body : null;
    if (body == null && req && method !== 'GET' && method !== 'HEAD') body = await req.arrayBuffer();
    if (body != null) body = await new Response(body).arrayBuffer();
    return viaPython(url, method, headers, body);
  };
  if (realBeacon) navigator.sendBeacon = function (url, data) {
    const u = new URL(String(url), document.baseURI).href;
    if (!u.startsWith(API) || mode === 'native') return realBeacon(url, data);
    if (mode !== 'browser') return false;
    // the worker goes with the page: send it now, and say it isn't sent yet, so the page asks before leaving
    new Response(data).arrayBuffer().then(b => call('POST', u.slice(SITE.length - 1), { 'content-type': 'application/json' }, b));
    return false;
  };
  // links to what the server makes (the site kit, a package): fetched here, then saved
  document.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a || mode === 'native') return;
    const u = new URL(a.getAttribute('href'), document.baseURI).href;
    if (!u.startsWith(API)) return;
    e.preventDefault();
    window.fetch(u).then(async r => {
      if (!r.ok) { let m = r.status; try { m = (await r.json()).error || m; } catch (err) { } throw new Error(m); }
      const cd = r.headers.get('Content-Disposition') || '', fromServer = (cd.match(/filename="([^"]+)"/) || [])[1];
      const b = URL.createObjectURL(await r.blob());
      const t = document.createElement('a');
      t.href = b; t.download = a.getAttribute('download') || fromServer || 'download';
      document.body.appendChild(t); t.click(); t.remove();
      setTimeout(() => URL.revokeObjectURL(b), 60000);
    }).catch(err => note(`Could not make it: ${esc(err.message || err)}`, true));
  }, true);

  // ---- a small note at the bottom of the page
  function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
  function note(html, close) {
    const d = document.createElement('div');
    d.className = 'anulekha-runtime-note';
    d.setAttribute('role', 'status');
    d.style.cssText = 'position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:2147483000;max-width:min(560px,92vw);'
      + 'background:Canvas;color:CanvasText;border:1px solid color-mix(in srgb, CanvasText 30%, transparent);border-radius:8px;'
      + 'padding:10px 14px;font:13px/1.45 system-ui,sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.18)';
    d.innerHTML = html + (close ? ' <button data-x style="margin-left:6px" aria-label="Close">×</button>' : '');
    d.addEventListener('click', e => { if (e.target.dataset && 'x' in e.target.dataset) d.remove(); });
    (document.body || document.documentElement).appendChild(d);
    return d;
  }

  window.AnulekhaRuntime = {
    ready,
    get mode() { return mode; },                 // 'browser' | 'native' (null while starting)
    get info() { return info; },                 // {python, ms, storage: {kind, name, picked?}}
    canPickFolder: typeof window.showDirectoryPicker === 'function',
    // keep the projects in a folder on this computer from now on (a click's handler: the browser asks)
    async useFolder() {
      const h = await window.showDirectoryPicker({ id: 'anulekha-projects', mode: 'readwrite' });
      await idb('put', h);
      location.reload();
    },
    async useBrowser() { await idb('del'); location.reload(); },
  };
})();
