// Anulekha's Python in the browser, for the page: loaded first by the editor, Try it and Teach. It starts the server
// worker (server.js) and sends it the page's requests to api/ (fetch, sendBeacon, links to downloads), so the pages
// are the same whether their Python runs here or in `anulekha serve --native` (which sets ANULEKHA_NATIVE: then this
// stands aside).
//
// The projects are kept in this browser's own database (storage.js), wherever the pages are served from (anulekha serve,
// a static copy, github.io). A browser without WebAssembly JSPI (Chrome / Edge before 137, Firefox before 153, Safari
// before 27) can't run the Python: the pages say so (`anulekha serve --native` runs it on the computer instead).
//
// One editor tab at a time (2026-12-11): two tabs writing the same database would overwrite each other's work. The
// editor holds a lock (Web Locks, LOCK) for as long as it is open; a second editor tab asks first ("Use this tab"),
// then the first saves what it has, stops its Python and says so, and the second loads the projects. Try it and Teach
// (`data-reader` on this script) only read: their Python writes nothing back, and they offer a reload when the editor
// saves (BroadcastChannel CHANNEL).
(function () {
  'use strict';
  if (window.ANULEKHA_NATIVE) return;
  const ME = document.currentScript.src;
  const SITE = new URL('../../', ME).href, API = SITE + 'api/';
  const READER = document.currentScript.hasAttribute('data-reader');
  const realFetch = window.fetch.bind(window), realBeacon = navigator.sendBeacon && navigator.sendBeacon.bind(navigator);
  const canRun = typeof WebAssembly === 'object' && typeof WebAssembly.Suspending === 'function';
  let mode = null, worker = null, seq = 0, info = null;
  const waiting = new Map();

  // ---- one editor tab at a time
  const LOCK = 'anulekha-editor', TAKEOVER = 'anulekha.takeover', HANDOVER_WAIT = 10000;
  const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('anulekha') : null;
  let release = null, stopped = false, shade = null;
  // the lock, held until release() (or taken by another tab with steal: then lost()); resolves true if got
  function hold(opts) {
    return new Promise(ok => {
      let mine = false;
      navigator.locks.request(LOCK, opts, lock => {
        if (!lock) { ok(false); return; }
        mine = true; ok(true);
        return new Promise(r => { release = r; });
      }).catch(() => { if (mine && release) { release = null; lost(); } else ok(false); });   // taken by force / given up
    });
  }
  async function claim() {
    if (READER || !navigator.locks) return;
    if (await hold({ ifAvailable: true })) return;
    const again = sessionStorage.getItem(TAKEOVER);
    sessionStorage.removeItem(TAKEOVER);
    if (!again) await new Promise(ok => overlay(`<b>Anulekha is open in another tab.</b> Two tabs editing at once can
      overwrite each other's work. Work here and the other tab saves what it has and stops; or close this tab.`,
      [['Use this tab', ok]]));
    overlay('Waiting for the other tab to save and stop…');
    if (channel) channel.postMessage({ type: 'handover' });
    await new Promise(ok => {
      // (taking it by force gives up the request waiting in the queue)
      const ac = new AbortController();
      const late = setTimeout(() => overlay(`<b>The other tab hasn't answered.</b> It may be asleep or busy. Taking
        over anyway loses what it has not saved yet.`, [['Take over anyway', () => { ac.abort(); overlay('Taking over…'); hold({ steal: true }).then(ok); }]]),
        HANDOVER_WAIT);
      hold({ signal: ac.signal }).then(got => { if (got) { clearTimeout(late); ok(); } });
    });
    overlay(null);
  }
  // another tab asks to work: what this page has not saved goes first, then the Python stops and the lock goes
  if (channel) channel.onmessage = async e => {
    const m = e.data || {};
    if (m.type === 'handover' && release && !stopped) {
      overlay('Another tab is taking over: saving…');
      const hook = window.AnulekhaRuntime && window.AnulekhaRuntime.beforeHandover;
      try { if (hook) await Promise.race([hook(), new Promise(r => setTimeout(r, 15000))]); } catch (err) { }
      for (let i = 0; waiting.size && i < 150; i++) await new Promise(r => setTimeout(r, 100));
      await stop(true);
      const r = release; release = null;
      if (r) r();
      showStopped();
    } else if (m.type === 'saved' && READER && mode === 'browser' && !document.querySelector('.anulekha-runtime-note[data-saved]')) {
      const d = note('Changed in the editor since this page opened. <button data-reload>Reload</button>', true);
      d.dataset.saved = '';
      d.querySelector('[data-reload]').onclick = () => location.reload();
    }
  };
  function lost() { stop(false).then(showStopped); }
  async function stop(save) {
    if (stopped) return;
    stopped = true; mode = 'stopped';
    if (worker) {
      if (save) await new Promise(ok => { const t = setTimeout(ok, 15000); worker.addEventListener('message', e => { if (e.data.type === 'stopped') { clearTimeout(t); ok(); } }); worker.postMessage({ type: 'stop' }); });
      worker.terminate();                     // (its pool's workers with it)
    }
    waiting.forEach(w => w({ status: 503, headers: [['Content-Type', 'application/json']], body: new TextEncoder().encode(JSON.stringify({ error: STOPPED })).buffer }));
    waiting.clear();
  }
  const STOPPED = 'This tab has stopped: Anulekha is open in another tab.';
  function showStopped() {
    overlay(`<b>Anulekha is now open in another tab.</b> This tab has stopped, so nothing is overwritten.`,
      [['Use this tab', () => { sessionStorage.setItem(TAKEOVER, '1'); location.reload(); }]]);
  }
  // a stopped tab leaves without the editor's "not saved" question (there is nothing it could save)
  window.addEventListener('beforeunload', e => { if (stopped) e.stopImmediatePropagation(); }, true);

  // ---- the service worker (web/sw.js): keeps the Python bundle and the pages in the browser. On a first visit it is
  // waited for (briefly) until it controls the page, so the Python's own downloads already go through it and are kept.
  async function serviceWorker() {
    if (!('serviceWorker' in navigator)) return;
    try {
      await navigator.serviceWorker.register(SITE + 'sw.js', { scope: SITE });
      if (navigator.serviceWorker.controller) return;
      await Promise.race([new Promise(ok => navigator.serviceWorker.addEventListener('controllerchange', ok, { once: true })),
                          new Promise(ok => setTimeout(ok, 6000))]);   // (it keeps the pages first: ~1 MB)
    } catch (e) { }                              // (none: the browser's own cache, as before)
  }

  // ---- starting
  const ready = (async () => {
    if (!canRun) throw new Error('This browser cannot run Anulekha’s Python: it needs WebAssembly JSPI (Chrome or Edge 137+, Firefox 153+, Safari 27+). Or run <code>anulekha serve --native</code>, which runs it on your computer.');
    await claim();
    try { await navigator.storage.persist(); } catch (e) { }       // (asks the browser not to clear it when space runs low)
    await serviceWorker();
    let starting = null;
    const slow = setTimeout(() => { if (!info) starting = note('Starting Python in your browser…'); }, 700);
    worker = new Worker(new URL('server.js', ME), { type: 'module' });
    const up = new Promise((ok, bad) => {
      worker.onmessage = e => {
        const m = e.data;
        if (m.type === 'ready') ok(m);
        else if (m.type === 'failed') bad(new Error(m.error));
        else if (m.type === 'response') { const w = waiting.get(m.id); waiting.delete(m.id); if (w) w(m); }
        else if (m.type === 'wrote' && channel) channel.postMessage({ type: 'saved' });
      };
      worker.onerror = e => bad(new Error(e.message || 'the Python worker failed to start'));
    });
    worker.postMessage({ type: 'boot', cores: navigator.hardwareConcurrency || 4, memory: navigator.deviceMemory || 0, reader: READER });
    try { info = await up; } finally { clearTimeout(slow); if (starting) starting.remove(); }
    mode = 'browser';
  })();
  ready.catch(e => note(`<b>Anulekha could not start.</b> ${canRun ? esc(e.message || e) : e.message}`, true));

  function call(method, url, headers, body) {
    if (stopped) return Promise.resolve({ status: 503, headers: [['Content-Type', 'application/json']], body: new TextEncoder().encode(JSON.stringify({ error: STOPPED })).buffer });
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

  // ---- over the whole page (null: taken away); buttons [[label, onclick], ...]
  function overlay(html, buttons) {
    if (shade) { shade.remove(); shade = null; }
    if (html == null) return;
    const go = () => {
      shade = document.createElement('div');
      shade.className = 'anulekha-runtime-shade';
      shade.style.cssText = 'position:fixed;inset:0;z-index:2147483001;display:flex;align-items:center;justify-content:center;'
        + 'background:color-mix(in srgb, Canvas 80%, transparent);backdrop-filter:blur(2px)';
      const box = document.createElement('div');
      box.setAttribute('role', 'alertdialog'); box.setAttribute('aria-modal', 'true');
      box.style.cssText = 'max-width:min(460px,90vw);background:Canvas;color:CanvasText;border:1px solid color-mix(in srgb, CanvasText 30%, transparent);'
        + 'border-radius:10px;padding:18px 20px;font:14px/1.5 system-ui,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.2)';
      box.innerHTML = `<div>${html}</div>`;
      if (buttons && buttons.length) {
        const row = document.createElement('div');
        row.style.cssText = 'margin-top:14px;display:flex;gap:8px;justify-content:flex-end';
        buttons.forEach(([label, fn]) => {
          const b = document.createElement('button');
          b.type = 'button'; b.textContent = label; b.style.cssText = 'font:inherit;padding:5px 14px;cursor:pointer';
          b.onclick = fn; row.appendChild(b);
        });
        box.appendChild(row);
      }
      shade.appendChild(box);
      document.body.appendChild(shade);
      const b = box.querySelector('button'); if (b) b.focus();
    };
    if (document.body) go(); else document.addEventListener('DOMContentLoaded', go, { once: true });
  }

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
    get mode() { return mode; },                 // 'browser' once started (null while starting), 'stopped' (another tab took over)
    beforeHandover: null,                        // the page's: async, saves what it has before another tab takes over
    get info() { return info; },                 // {python, ms}
  };
})();
