"""
Anulekha as a static site: the editor, Try it, Teach, the help and explainer pages, the library, and the Python that
runs them in the browser (Pyodide with its packages, Anulekha's own package), for any static host (github.io).

    python3 scripts/build_site.py OUT_DIR

Every file is what `anulekha serve` serves at that address (asked of its own Handler, in memory), so the site and the
local editor are the same pages; the projects are kept in the browser's database, as there. Needs the Python bundle
(downloaded once: anulekha.webbundle). GitHub Pages builds it from master: .github/workflows/site.yml.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from anulekha import webbundle  # noqa: E402
from anulekha.server import PAGES, Store, answer, make_handler  # noqa: E402

PKG = webbundle.PKG
NOTICE = """Anulekha: GPL-3.0-or-later (LICENSE)

Included, each under its own licence:
  lib/pyodide/        Pyodide (MPL-2.0) and CPython's standard library (PSF licence): https://pyodide.org
  lib/pyodide/*.whl   numpy, scipy (BSD-3-Clause), fontTools (MIT), attrs (MIT), pyclipper (MIT), lxml (BSD-3-Clause),
                      six (MIT): their licences are inside each wheel (*.dist-info)
  lib/wheels/         ufoLib2 (Apache-2.0), ufo2ft (MIT), booleanOperations (MIT), fontMath (MIT): inside each wheel
  lib/harfbuzz/       harfbuzzjs (MIT-style: lib/harfbuzz/LICENSE)
  lib/banner.anulekha Shantell Sans, cut down (OFL: lib/banner-OFL.txt)
"""


def paths():
    out = [p for p in PAGES if p != "/"] + ["/sw.js"]
    out += [f"/help/{n}" for n in sorted(os.listdir(os.path.join(PKG, "app", "help")))]
    out += ["/lib/writer.js", "/lib/elements.js", "/lib/controls.js", "/lib/pen-demo.js", "/lib/settings.json",
            "/lib/banner.anulekha", "/lib/banner-OFL.txt", "/lib/anulekha.zip", "/lib/web/bundle.json"]
    out += [f"/lib/harfbuzz/{n}" for n in ("index.mjs", "harfbuzz.js", "harfbuzz.wasm")]
    out += [f"/lib/web/{n}" for n in sorted(os.listdir(os.path.join(PKG, "web"))) if n.endswith(".js")]
    out += [f"/lib/{k}" for k in sorted(webbundle.files())]
    return out


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    dest = os.path.abspath(sys.argv[1])
    webbundle.ensure()
    H = make_handler(Store(tempfile.mkdtemp(prefix="anulekha-site-")))
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    total = 0
    for p in paths():
        status, _, body = answer(H, "GET", p)
        if status != 200:
            raise SystemExit(f"{p}: {status} {body[:200]!r}")
        f = os.path.join(dest, p.lstrip("/"))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "wb") as fh:
            fh.write(body)
        total += len(body)
    shutil.copy(os.path.join(HERE, "..", "LICENSE"), os.path.join(dest, "LICENSE"))
    shutil.copy(os.path.join(PKG, "vendor", "harfbuzzjs", "LICENSE"), os.path.join(dest, "lib", "harfbuzz", "LICENSE"))
    with open(os.path.join(dest, "NOTICE.txt"), "w", encoding="utf-8") as fh:
        fh.write(NOTICE)
    open(os.path.join(dest, ".nojekyll"), "w").close()        # (github.io: serve every file as it is)
    print(f"{dest}: {len(paths())} files, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
