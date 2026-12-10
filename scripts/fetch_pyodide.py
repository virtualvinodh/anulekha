"""
Fetch Pyodide (Python compiled to WebAssembly) and the packages Anulekha's analysis needs, so the in-browser
version (wasm/) runs with nothing from the internet.

    python3 scripts/fetch_pyodide.py

Downloads once, into wasm/pyodide/ (not in git; about 30 MB): Pyodide's core (pyodide.mjs, pyodide.asm.mjs,
pyodide.asm.wasm, python_stdlib.zip, pyodide-lock.json) and the wheels of numpy, scipy and fonttools with what they
depend on, each checked against the lock file's sha256. Then, every run, packs src/anulekha/*.py into
wasm/pyodide/anulekha.zip (the worker unpacks it), so run it again after changing the Python.
"""
import hashlib
import json
import os
import sys
import urllib.request
import zipfile

VERSION = "314.0.8"           # Pyodide (Python 3.14): numpy 2.4.6, scipy 1.18.0, fonttools 4.62.1
CDN = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"
CORE = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
WANT = ["numpy", "scipy", "fonttools"]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "wasm", "pyodide")
SRC = os.path.join(ROOT, "src", "anulekha")


def get(name, sha=None):
    dest = os.path.join(OUT, name)
    if os.path.exists(dest) and (sha is None or sha256(dest) == sha):
        return dest
    print(f"  {name}", flush=True)
    with urllib.request.urlopen(CDN + name, timeout=120) as r, open(dest + ".part", "wb") as f:
        f.write(r.read())
    if sha and sha256(dest + ".part") != sha:
        os.remove(dest + ".part")
        raise SystemExit(f"{name}: checksum does not match the lock file")
    os.replace(dest + ".part", dest)
    return dest


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def needed(packages):
    """The packages asked for and everything they depend on, dependencies first."""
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


def pack_source():
    """src/anulekha/*.py (the package's Python, nothing else) as anulekha/… in a zip."""
    dest = os.path.join(OUT, "anulekha.zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(SRC)):
            if n.endswith(".py"):
                z.write(os.path.join(SRC, n), "anulekha/" + n)
    return dest


def main():
    os.makedirs(OUT, exist_ok=True)
    print(f"Pyodide {VERSION} into {OUT}")
    for n in CORE:
        get(n)
    with open(os.path.join(OUT, "pyodide-lock.json"), encoding="utf-8") as f:
        lock = json.load(f)
    for n in needed(lock["packages"]):
        p = lock["packages"][n]
        get(p["file_name"], p.get("sha256"))
    src = pack_source()
    total = sum(os.path.getsize(os.path.join(OUT, n)) for n in os.listdir(OUT))
    print(f"ready: {total / 1e6:.1f} MB; anulekha.zip {os.path.getsize(src) // 1024} KB")


if __name__ == "__main__":
    sys.exit(main())
