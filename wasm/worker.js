// Anulekha in the browser: one worker = one Python (Pyodide, WebAssembly) running the analysis Compute runs per glyph
// (build._work: centreline, every walk, ranked), on a font given as bytes. Everything is loaded from ./pyodide/
// (scripts/fetch_pyodide.py): nothing from the internet. Copyright (C) 2026 Vinodh Rajan Sampath. GPL-3.0-or-later.
//
// Messages in:  {init: {font: ArrayBuffer, ext, profile, list}}  -> {ready, ms, names?}
//               {run: [glyph names]}                              -> {done: [{name, secs, err, res, strokes}]} (JSON strings)
import { loadPyodide } from './pyodide/pyodide.mjs';

let py = null;

const PY_SETUP = `
import json, sys, time
sys.path.insert(0, '/anulekha-src')
from anulekha import build
from anulekha.paths import finalize
from anulekha.profile import INDIC, LATIN
from anulekha.fontfile import read_glyphs

def setup(path, profile):
    global P
    P = LATIN if profile == 'latin' else INDIC
    build._init(path, P)

def names(path):
    return json.dumps([g['name'] for g in read_glyphs(path) if not g['empty']])

def run(names_json):
    out = []
    for n in json.loads(names_json):
        name, res, err, secs = build._work(n)          # exactly what Compute does for one glyph
        strokes = None
        if res:
            try:
                chosen, st, flags = finalize(res, None, profile=P)
                strokes = [[p['points'] for p in s['primitives']] for s in st]
            except Exception as e:
                err = err or f'finalize: {type(e).__name__}: {e}'
        out.append(dict(name=name, secs=secs, err=err, res=res, strokes=strokes))
    return json.dumps(out, separators=(',', ':'))
`;

self.onmessage = async ({ data }) => {
  try {
    if (data.init) {
      const t0 = performance.now();
      const { font, ext, profile, list } = data.init;
      py = await loadPyodide({ indexURL: new URL('./pyodide/', import.meta.url).href });
      await py.loadPackage(['numpy', 'scipy', 'fonttools'], { messageCallback: () => {} });
      const src = await (await fetch(new URL('./pyodide/anulekha.zip', import.meta.url))).arrayBuffer();
      py.unpackArchive(src, 'zip', { extractDir: '/anulekha-src' });
      const path = '/tmp/font.' + (ext || 'ttf');
      py.FS.writeFile(path, new Uint8Array(font));
      await py.runPythonAsync(PY_SETUP);
      py.globals.get('setup')(path, profile);
      const names = list ? JSON.parse(py.globals.get('names')(path)) : null;
      self.postMessage({ ready: true, ms: performance.now() - t0, names, python: py.runPython('import sys; sys.version.split()[0]') });
    } else if (data.run) {
      const out = py.globals.get('run')(JSON.stringify(data.run));
      self.postMessage({ done: out });
    }
  } catch (e) {
    self.postMessage({ error: String(e && e.message || e) });
  }
};
