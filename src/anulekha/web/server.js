// Anulekha's server in a browser worker: Python (Pyodide) running server.py's Store and requests (anulekha.webrun),
// the projects in memory and written back to the browser's database (storage.js), a pool of workers for Compute and the finders
// (pool.js). Started by runtime.js, which sends it the page's requests.
import { loadPyodide } from '../pyodide/pyodide.mjs';
import { dbStore } from './storage.js';

// (HarfBuzz is imported in boot: its module waits for its WebAssembly, and a message sent meanwhile would be lost)
const LIB = new URL('../', import.meta.url);
self.anulekhaSleep = ms => new Promise(r => setTimeout(r, ms));

let py, W, store, reader = false, stopped = false;
let jobs = 0, flushing = Promise.resolve(), tick = null;

// a thread of the server's (webrun.Thread): run beside the requests; its files written back as it goes and at its end
self.anulekhaSpawn = fn => {
  jobs++;
  if (!tick) tick = setInterval(() => flush(), 3000);
  setTimeout(async () => {
    try { await fn.callPromising(); } catch (e) { console.error('anulekha job:', e); }
    finally { fn.destroy(); jobs--; if (!jobs) { clearInterval(tick); tick = null; } flush(); }
  }, 0);
};

// the files written since the last time, to the database (one write-back at a time, each one transaction)
function flush() {
  flushing = flushing.then(write, write);
  return flushing;
}
async function write() {
  if (reader || stopped) return;                     // (Try it, Teach: only read; a tab another one took over from)
  const c = W.changes();
  if (!c) return;
  try { await store.apply(c); postMessage({ type: 'wrote' }); }
  catch (e) {
    console.error('anulekha: not saved', e);
    W.forget(c.writes.map(w => w[0]));               // written again next time
  }
}

// the pool: workers with Python of their own, for the server's ProcessPoolExecutor (webrun.Executor)
class Pool {
  constructor(max) { this.max = max; this.workers = []; this.queue = []; this.execs = new Map(); this.version = 0; this.files = null; }
  spawn() {
    const st = { w: new Worker(new URL('pool.js', import.meta.url), { type: 'module' }), busy: false, exec: 0, version: 0, up: false };
    st.ready = new Promise((ok, bad) => {
      st.w.onmessage = e => {
        if (e.data.ready) { st.up = true; ok(); this.pump(); }
        else if (e.data.failed) bad(new Error(e.data.failed));
        else this.done(st, e.data);
      };
      st.w.onerror = e => bad(new Error(e.message || 'a pool worker failed to start'));
    });
    st.w.postMessage({ type: 'boot' });
    this.workers.push(st);
  }
  open(id, init, want, version, files) {
    if (files) { this.files = files.slice(); this.version = version; }
    want = Math.max(1, Math.min(this.max, want || this.max));
    this.execs.set(id, { init: init ? init.slice() : null, want, running: 0, results: [], waiters: [] });
    while (this.workers.length < want) this.spawn();
    return Promise.race([this.workers[0].ready, ...this.workers.map(s => s.ready)]).then(() => undefined);
  }
  submit(id, jobId, data) { this.queue.push({ id, jobId, data: data.slice() }); this.pump(); }
  pump() {
    for (const st of this.workers) {
      if (st.busy || !st.up) continue;
      const i = this.queue.findIndex(j => { const ex = this.execs.get(j.id); return ex && ex.running < ex.want; });
      if (i < 0) return;
      const j = this.queue.splice(i, 1)[0], ex = this.execs.get(j.id);
      ex.running++; st.busy = true;
      const m = { type: 'run', id: j.id, jobId: j.jobId, data: j.data };
      if (st.version !== this.version) { m.files = this.files; st.version = this.version; st.exec = 0; }
      if (st.exec !== j.id) { m.init = ex.init; st.exec = j.id; }
      st.w.postMessage(m);
    }
  }
  done(st, m) {
    st.busy = false;
    const ex = this.execs.get(m.id);
    if (ex) {
      ex.running--;
      const w = ex.waiters.shift();
      if (w) w(m); else ex.results.push(m);
    }
    this.pump();
  }
  next(id) {
    const ex = this.execs.get(id);
    if (!ex) return Promise.reject(new Error('no such pool'));
    if (ex.results.length) return Promise.resolve(ex.results.shift());
    return new Promise(r => ex.waiters.push(r));
  }
  cancel(id, jobId) {
    const i = this.queue.findIndex(j => j.id === id && j.jobId === jobId);
    if (i < 0) return false;
    this.queue.splice(i, 1);
    return true;
  }
  close(id) { this.execs.delete(id); this.queue = this.queue.filter(j => j.id !== id); }
}

async function boot(m) {
  const t0 = performance.now();
  const stage = s => { self.anulekhaStage = s; };
  stage('bundle');
  const B = await (await fetch(new URL('web/bundle.json', LIB))).json();
  // the pool: a worker per core but one, at most maxWorkers, and no more than the computer's memory in GB (each is a
  // Python of its own, a few hundred MB; navigator.deviceMemory, where the browser says)
  self.anulekhaPool = new Pool(Math.max(1, Math.min(B.maxWorkers || 8, (m.cores || 4) - 1, m.memory ? Math.max(2, m.memory) : 99)));
  self.anulekhaHB = await import(new URL('harfbuzz/index.mjs', LIB).href);
  stage('pyodide');
  py = await loadPyodide({ indexURL: new URL('pyodide/', LIB).href });
  stage('packages');
  await py.loadPackage([...B.packages, ...B.wheels.map(w => new URL('wheels/' + w, LIB).href)], { messageCallback: () => { } });
  stage('source');
  const src = await (await fetch(new URL('anulekha.zip', LIB), { cache: 'no-cache' })).arrayBuffer();
  py.unpackArchive(src, 'zip', { extractDir: '/anulekha-src' });
  py.runPython("import sys; sys.path.insert(0, '/anulekha-src')");
  stage('webrun');
  W = py.pyimport('anulekha.webrun');
  W.setup(m.cores || 4);
  store = dbStore();
  stage('load');
  await store.load(W);
  stage('start');
  W.start();
  stage('ready');
  return { python: py.version, ms: Math.round(performance.now() - t0) };
}

let booted = null;
self.onmessage = async e => {
  const m = e.data;
  if (m.type === 'stop') {                           // another tab takes over: the last of it written, then nothing more
    try { await booted; await flush(); } catch (err) { }
    stopped = true;
    postMessage({ type: 'stopped' });
    return;
  }
  if (m.type === 'boot') {
    reader = !!m.reader;
    booted = boot(m);
    try { postMessage({ type: 'ready', ...(await booted) }); }
    catch (err) { postMessage({ type: 'failed', error: String(err && err.message || err) }); }
    return;
  }
  if (m.type === 'request') {
    try {
      await booted;
      const r = await W.handle.callPromising(m.method, m.url, m.headers, m.body ? new Uint8Array(m.body) : null);
      const [status, headers, body] = r;
      await flush();
      const buf = body.buffer.byteLength === body.byteLength ? body.buffer : body.slice().buffer;
      postMessage({ type: 'response', id: m.id, status, headers, body: buf }, [buf]);
    } catch (err) {
      const body = new TextEncoder().encode(JSON.stringify({ error: `In the browser's Python: ${String(err && err.message || err).slice(-2000)}` })).buffer;
      postMessage({ type: 'response', id: m.id, status: 500, headers: [['Content-Type', 'application/json']], body }, [body]);
    }
  }
};
