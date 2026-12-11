// Anulekha's Python in the browser, for the page: loaded first by the editor, Try it and Teach. It starts the server
// worker (server.js) and sends it the page's requests to api/ (fetch, sendBeacon, links to downloads), so the pages
// are the same whether their Python runs here or in `anulekha serve --native` (which sets ANULEKHA_NATIVE: then this
// stands aside).
//
// The projects are kept in this browser's own database (storage.js), wherever the pages are served from (anulekha serve,
// a static copy, github.io). A browser without WebAssembly JSPI (Chrome / Edge before 137, Firefox before 153, Safari
// before 27) can't run the Python: the pages say so (`anulekha serve --native` runs it on the computer instead).
(function () {
  'use strict';
  if (window.ANULEKHA_NATIVE) return;
  const ME = document.currentScript.src;
  const SITE = new URL('../../', ME).href, API = SITE + 'api/';
  const realFetch = window.fetch.bind(window), realBeacon = navigator.sendBeacon && navigator.sendBeacon.bind(navigator);
  const canRun = typeof WebAssembly === 'object' && typeof WebAssembly.Suspending === 'function';
  let mode = null, worker = null, seq = 0, info = null;
  const waiting = new Map();

  // ---- starting
  const ready = (async () => {
    if (!canRun) throw new Error('This browser cannot run Anulekha’s Python: it needs WebAssembly JSPI (Chrome or Edge 137+, Firefox 153+, Safari 27+). Or run <code>anulekha serve --native</code>, which runs it on your computer.');
    try { await navigator.storage.persist(); } catch (e) { }       // (asks the browser not to clear it when space runs low)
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
    worker.postMessage({ type: 'boot', cores: navigator.hardwareConcurrency || 4, memory: navigator.deviceMemory || 0 });
    try { info = await up; } finally { clearTimeout(slow); if (starting) starting.remove(); }
    mode = 'browser';
  })();
  ready.catch(e => note(`<b>Anulekha could not start.</b> ${canRun ? esc(e.message || e) : e.message}`, true));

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
    if (!u.startsWith(API)) return realBeacon(url, data);
    if (mode !== 'browser') return false;
    // the worker goes with the page: send it now, and say it isn't sent yet, so the page asks before leaving
    new Response(data).arrayBuffer().then(b => call('POST', u.slice(SITE.length - 1), { 'content-type': 'application/json' }, b));
    return false;
  };
  // links to what the server makes (the site kit, a package): fetched here, then saved
  document.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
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
    get mode() { return mode; },                 // 'browser' once started (null while starting)
    get info() { return info; },                 // {python, ms}
  };
})();
