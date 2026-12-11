"""
What the editor needs to run its Python in a browser: Pyodide (Python compiled to WebAssembly) with numpy, scipy and
fontTools, the UFO packages (pure Python wheels from PyPI), and Anulekha's own package as a zip. `anulekha serve`
serves them at lib/pyodide/, lib/wheels/ and lib/anulekha.zip; scripts/build_site.py copies them into a static site.

Downloaded once, into the cache folder (ANULEKHA_PYODIDE, else ~/.cache/anulekha/pyodide-VERSION; about 30 MB), each
file checked against its sha256 (Pyodide's lock file, PyPI's digests). After that nothing comes from the internet.
"""
import hashlib
import io
import json
import os
import urllib.request
import zipfile

VERSION = "314.0.8"           # Pyodide (Python 3.14): numpy 2.4.6, scipy 1.18.0, fonttools 4.62.1
CDN = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"
CORE = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
WANT = ["numpy", "scipy", "fonttools", "attrs", "pyclipper", "lxml"]
# pure Python, from PyPI: reading UFOs (ufoLib2) and compiling them for HarfBuzz (ufo2ft and what it needs, but
# cffsubr, a program: web/py/cffsubr.py stands in for it)
WHEELS = [
    ("ufolib2-0.19.1-py3-none-any.whl", "https://files.pythonhosted.org/packages/37/1f/26f79ba4d104e3588859b35566442c1945a3bb2802846ea10f5a16920d05/ufolib2-0.19.1-py3-none-any.whl", "6486ea31d3b6c9ba4b2d9829baabff83920dbec81e73c88af6880f63f9e4ef27"),
    ("ufo2ft-3.11.0-py3-none-any.whl", "https://files.pythonhosted.org/packages/70/ea/b6bcfa8b221f778d89265883ba3f3b4595ec507b547f128a8558e8c33609/ufo2ft-3.11.0-py3-none-any.whl", "2797f4128f29e04e3881593be5da3b99b003748b7c5c3d5321c94f08fc82dd4e"),
    ("booleanoperations-0.10.0-py3-none-any.whl", "https://files.pythonhosted.org/packages/52/50/9293f0e97f0029773c4b85c5058417aff8a19266f34a140c014b5e1bd887/booleanoperations-0.10.0-py3-none-any.whl", "7d2537ec0c3763214bcfa2981a2a70995eb7bec2f76c9fb9eacac30545ba5808"),
    ("fontmath-0.11.0-py3-none-any.whl", "https://files.pythonhosted.org/packages/50/d8/f910a42c4ec14764eaf957d2875d0878d7c14dc98eadaf97cb6d5e0f618d/fontmath-0.11.0-py3-none-any.whl", "6d2546e91490758788ff36c3617d3bef576cc7ee0ddf999e4a3099257e62a6a4"),
]
PKG = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {"__pycache__", "help"}       # (the help page's pictures: not Python's)


def bundle_dir():
    return os.environ.get("ANULEKHA_PYODIDE") or os.path.join(os.path.expanduser("~"), ".cache", "anulekha", f"pyodide-{VERSION}")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _get(url, dest, sha, say):
    if os.path.exists(dest) and (sha is None or sha256(dest) == sha):
        return
    say(f"  {os.path.basename(dest)}")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(url, timeout=180) as r, open(dest + ".part", "wb") as f:
        f.write(r.read())
    if sha and sha256(dest + ".part") != sha:
        os.remove(dest + ".part")
        raise RuntimeError(f"{os.path.basename(dest)}: the checksum does not match")
    os.replace(dest + ".part", dest)


def _needed(packages):
    """The packages wanted and everything they depend on, dependencies first."""
    seen, order = set(), []

    def walk(n):
        if n in seen:
            return
        seen.add(n)
        for d in packages[n].get("depends", []):
            walk(d)
        order.append(n)
    for w in WANT:
        walk(w)
    return order


def files():
    """{served name: path} of the bundle (lib/pyodide/NAME, lib/wheels/NAME), as far as it is there."""
    d = bundle_dir()
    out = {}
    if os.path.isdir(d):
        for n in os.listdir(d):
            if not n.endswith(".part") and n != "complete" and os.path.isfile(os.path.join(d, n)):
                out["pyodide/" + n] = os.path.join(d, n)
        w = os.path.join(d, "wheels")
        if os.path.isdir(w):
            for n in os.listdir(w):
                if n.endswith(".whl"):
                    out["wheels/" + n] = os.path.join(w, n)
    return out


def ready():
    d = bundle_dir()
    return all(os.path.isfile(os.path.join(d, n)) for n in CORE) and all(os.path.isfile(os.path.join(d, "wheels", w[0])) for w in WHEELS) \
        and os.path.isfile(os.path.join(d, "complete"))


def ensure(say=print):
    """Download what is missing (once); returns the folder."""
    d = bundle_dir()
    if ready():
        return d
    say(f"Python for the browser (Pyodide {VERSION}), once, into {d}:")
    for n in CORE:
        _get(CDN + n, os.path.join(d, n), None, say)
    with open(os.path.join(d, "pyodide-lock.json"), encoding="utf-8") as f:
        lock = json.load(f)["packages"]
    for n in _needed(lock):
        _get(CDN + lock[n]["file_name"], os.path.join(d, lock[n]["file_name"]), lock[n].get("sha256"), say)
    for name, url, sha in WHEELS:
        _get(url, os.path.join(d, "wheels", name), sha, say)
    with open(os.path.join(d, "complete"), "w") as f:
        f.write(VERSION)
    return d


MAX_WORKERS = 8       # the pool's workers at most (each a Python of its own, a few hundred MB)


def heavy_version(harfbuzz_dir=None):
    """What the service worker (web/sw.js) keeps the bundle under: changes when the bundle (Pyodide's version, the
    packages, the wheels) or HarfBuzz does, and only then."""
    import hashlib
    h = hashlib.sha1(json.dumps([VERSION, list(WANT), [w[0] for w in WHEELS]]).encode())
    if harfbuzz_dir and os.path.isdir(harfbuzz_dir):
        for n in sorted(os.listdir(harfbuzz_dir)):
            h.update(f"{n}:{os.path.getsize(os.path.join(harfbuzz_dir, n))}".encode())
    return VERSION + "-" + h.hexdigest()[:10]


def manifest():
    """lib/web/bundle.json: what the workers load (Pyodide's packages by name, the wheels from lib/wheels/)."""
    return dict(version=VERSION, packages=list(WANT), wheels=[w[0] for w in WHEELS], maxWorkers=MAX_WORKERS)


_zip = {}


def source_zip():
    """The anulekha package (its Python and data, as installed) as anulekha/… in a zip, with web/py/*.py at the top
    (the browser's stand-ins: uharfbuzz, cffsubr). Made again when a file changes."""
    items = []
    for d, dirs, fs in os.walk(PKG):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in sorted(fs):
            if f.endswith((".pyc", ".webp", ".png")):
                continue
            p = os.path.join(d, f)
            items.append((p, os.stat(p).st_mtime_ns))
    key = tuple(items)
    if _zip.get("key") != key:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for p, _ in items:
                rel = os.path.relpath(p, PKG)
                if rel.startswith(os.path.join("web", "py") + os.sep):
                    z.write(p, os.path.basename(p))
                else:
                    z.write(p, os.path.join("anulekha", rel))
        _zip.update(key=key, data=buf.getvalue())
    return _zip["data"]
