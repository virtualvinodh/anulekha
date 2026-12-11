// One of the pool's workers (server.js's Pool): its own Python, running the calls the server's process pools send
// (pickled: anulekha.webrun.pool_call), with the projects folder's files as the server had them when the pool opened.
import { loadPyodide } from '../pyodide/pyodide.mjs';

const LIB = new URL('../', import.meta.url);
let W;

self.onmessage = async e => {
  const m = e.data;
  if (m.type === 'boot') {
    try {
      const B = await (await fetch(new URL('web/bundle.json', LIB))).json();
      const py = await loadPyodide({ indexURL: new URL('pyodide/', LIB).href });
      await py.loadPackage([...B.packages, ...B.wheels.map(w => new URL('wheels/' + w, LIB).href)], { messageCallback: () => { } });
      const src = await (await fetch(new URL('anulekha.zip', LIB), { cache: 'no-cache' })).arrayBuffer();
      py.unpackArchive(src, 'zip', { extractDir: '/anulekha-src' });
      py.runPython("import sys; sys.path.insert(0, '/anulekha-src')");
      W = py.pyimport('anulekha.webrun');
      postMessage({ ready: true });
    } catch (err) { postMessage({ failed: String(err && err.message || err) }); }
    return;
  }
  if (m.type === 'run') {
    try {
      if (m.files) W.pool_files(m.files);
      if (m.init) W.pool_init(m.init);
      const out = W.pool_call(m.data);
      postMessage({ id: m.id, jobId: m.jobId, ok: true, data: out }, [out.buffer]);
    } catch (err) {
      postMessage({ id: m.id, jobId: m.jobId, ok: false, error: String(err && err.message || err).slice(-3000) });
    }
  }
};
