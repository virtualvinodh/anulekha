"""
Build the demo's package: python3 demo/build_demo.py FONT DUCTUS_JSON [--hands HANDS_JSON]
  FONT         the font file the page shows (the same one the ductus was built from)
  DUCTUS_JSON  its ductus.json (e.g. Ikshu's tools/ductus.json)
  HANDS_JSON   hands for the page's hand menu: the editor's Export hands file (optional)
Writes demo/out/demo.anulekha (anulekha.package: the font, its pen paths and hands in one zip;
demo/out/ is not in the repository). The editor's Export package gives the same kind of file.
Then serve the repository root (python3 -m http.server 8790) and open /demo/.
"""
import json
import os
import sys

from anulekha import package

HERE = os.path.dirname(os.path.abspath(__file__))

args = sys.argv[1:]
hands_path = None
if "--hands" in args:
    i = args.index("--hands")
    if i + 1 >= len(args):
        raise SystemExit(__doc__)
    hands_path = args[i + 1]
    del args[i:i + 2]
if len(args) != 2:
    raise SystemExit(__doc__)
font_path, ductus_path = args
out = os.path.join(HERE, "out")
os.makedirs(out, exist_ok=True)
with open(ductus_path, encoding="utf-8") as f:
    d = json.load(f)
hands = []
if hands_path:
    with open(hands_path, encoding="utf-8") as f:
        hands = json.load(f)
m = package.build(font_path, d, os.path.join(out, "demo.anulekha"), hands=hands, name="demo")
for old in ("data.json", "hands.json") + tuple(n for n in os.listdir(out) if n.startswith("font.")):
    p = os.path.join(out, old)
    if os.path.exists(p):
        os.remove(p)                              # the package replaces them
print(f"{m['glyphs']} glyphs, {m['units']} joined units, {len(m['hands'])} hands -> demo/out/demo.anulekha")
