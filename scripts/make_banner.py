"""
Make the editor's start-page banner: "Anulekha" in Shantell Sans, written by Anulekha itself.

    python3 scripts/make_banner.py

Reads the internal project banner/Banner (in this repository; computed first when its pen paths are
missing or older than its font, fixes or habits): Shantell Sans (Arrow Type, OFL, no Reserved Font Name,
so a cut-down copy may keep its name) at its default instance (weight 300, the other axes 0), made static
with fontTools' instancer, then cut down to the 34 glyphs that "Anulekha" shapes into, with their
contextual alternates (A.alt2, u.alt1, l.alt2, k.alt1, h.alt2 in the word). Writing habits: lifts readily,
the Latin preset's. Fixes: A and A.alt1 guess #2 (legs and arch in one stroke, then the bar); A.alt2 and
A.alt3 traced by hand through a Node at the top of the arch (down the left leg, back up, down the right).

To correct a letter: anulekha serve banner --port 8793, open the project Banner, fix, Save, then run this
again. Writes into src/anulekha/app/:
    banner.anulekha   a mini package (anulekha.package.mini): the font, the pen paths of the word
    banner-OFL.txt    the font's licence, which goes with any copy of it
The page writes it in font form; on a click, in the hand below.
"""
import json
import os

from fontTools.ttLib import TTFont

from anulekha import package
from anulekha.build import compute
from anulekha.fontfile import read_glyphs
from anulekha.server import Store

LINES = [  # (package file, project in banner/, the word, CSS family)
    ("banner.anulekha", "Banner", "Anulekha", "Anulekha Banner"),
]
# written on opening in font form at Fluent's speed (the library's preset: tempo 150, quick lifts and
# pauses); a click writes it in Flowing: the model draws the letters, a little slanted (more flow, 0.85 / 0.55,
# collapsed a two-storey a and left a blob before e in Nunito)
# the start page names the hand it writes in (anulekha-font hand="Quick"); a click switches to Flowing
HANDS = [{"name": "Quick", "settings": {"tempo": 150, "cutDeg": 70, "lift": 0.6, "pauses": 0.6}},
         {"name": "Flowing", "settings": {"free": True, "tempo": 170, "slant": 8, "lift": 0.6, "pauses": 0.6}}]
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..", "src", "anulekha", "app")
PROJECTS = os.path.join(HERE, "..", "banner")


def ofl_text():
    """The OFL 1.1 text, from fontTools' own licence file (it quotes it in full)."""
    from importlib.metadata import distribution
    d = distribution("fonttools")
    for n in ("licenses/LICENSE.external", "LICENSE.external"):
        t = d.read_text(n)
        if t and "SIL OPEN FONT LICENSE Version 1.1" in t:
            a = t.index("SIL OPEN FONT LICENSE Version 1.1")
            b = t.index("OTHER DEALINGS IN THE FONT SOFTWARE.", a) + len("OTHER DEALINGS IN THE FONT SOFTWARE.")
            return t[a:b] + "\n"
    raise SystemExit("the OFL text was not found (fontTools' LICENSE.external)")


def ductus_of(store, pid):
    """(font entry, ductus.json) of the project's first font, computed when missing or out of date."""
    font = store.meta(pid)["fonts"][0]
    fid, path, bd = font["id"], store.fpath(pid, font["id"]), store.bdir(pid, font["id"])
    dp = os.path.join(bd, "ductus.json")
    sources = [path, os.path.join(store.pdir(pid), "anulekha.json"),
               os.path.join(store.pdir(pid), "fixes", fid + ".json")]
    if not os.path.exists(dp) or os.path.getmtime(dp) < max(os.path.getmtime(p) for p in sources if os.path.exists(p)):
        os.makedirs(bd, exist_ok=True)
        glyphs = read_glyphs(path)
        with open(os.path.join(bd, "glyphs.json"), "w", encoding="utf-8") as f:
            json.dump(glyphs, f, ensure_ascii=False, separators=(",", ":"))
        r = compute(path, glyphs, bd, store.doc(pid, fid), store.profile(pid), texts=[t["text"] for t in store.texts(pid)])
        print(f"computed {pid}: {r['glyphs']} glyphs, {r['fixed']} fixed" + (f", errors {r['errors']}" if r["errors"] else ""))
    with open(dp, encoding="utf-8") as f:
        return font, json.load(f)


def main():
    store = Store(PROJECTS)
    notices = []
    for out_name, pid, word, family in LINES:
        font, ductus = ductus_of(store, pid)
        path = store.fpath(pid, font["id"])
        out = os.path.join(APP, out_name)
        m = package.mini(path, ductus, word, out, hands=HANDS,
                         name=out_name.rsplit(".", 1)[0], family=family)
        name = TTFont(path)["name"]
        notices.append(f"{name.getDebugName(4)}, {name.getDebugName(5)}: {name.getDebugName(0)}\n"
                       f"  cut down to the glyphs that write {word} ({out_name})")
        print(f"{out}: {m['glyphs']} glyphs, {os.path.getsize(out)} bytes, letters {m['letters']}")
    with open(os.path.join(APP, "banner-OFL.txt"), "w", encoding="utf-8") as f:
        f.write("The font of Anulekha's start page:\n\n" + "\n".join(notices) +
                "\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\n"
                "This license is copied below, and is also available with a FAQ at: https://openfontlicense.org\n\n" + ofl_text())


if __name__ == "__main__":
    main()
