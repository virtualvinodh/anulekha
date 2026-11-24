"""
Build the demo's data: python3 demo/build_demo.py FONT DUCTUS_JSON
  FONT         the font file the page shows (the same one the ductus was built from)
  DUCTUS_JSON  its ductus.json (e.g. Ikshu's tools/ductus.json)
Writes demo/out/font.<ext> and demo/out/data.json (demo/out/ is not in the repository).
Then serve the repository root (python3 -m http.server 8790) and open /demo/.
"""
import json
import os
import shutil
import sys

from anulekha import page_data

HERE = os.path.dirname(os.path.abspath(__file__))

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
font_path, ductus_path = sys.argv[1:]
out = os.path.join(HERE, "out")
os.makedirs(out, exist_ok=True)
ext = os.path.splitext(font_path)[1].lower() or ".ttf"
shutil.copyfile(font_path, os.path.join(out, "font" + ext))
with open(ductus_path, encoding="utf-8") as f:
    d = json.load(f)
data = page_data(font_path, d)
# the characters the page may write: every one that has a pen path
cps = sorted({g["cp"] for g in d["glyphs"].values() if g.get("cp") and g["cp"] > 0x7F})
script = "".join("\\u{%X}" % cp for cp in cps)
letters = "".join(chr(cp) for cp in cps)
with open(os.path.join(out, "data.json"), "w", encoding="utf-8") as f:
    json.dump(dict(data, fontFile="font" + ext, script=script, letters=letters), f, ensure_ascii=False, separators=(",", ":"))
print(f"{len(data['glyphs'])} glyphs, {len(data['units'])} joined units -> demo/out/")
