"""
The script of every glyph, for the editor's grid: a glyph with a character of its own takes that
character's Unicode script; the rest (conjuncts, sign forms, alternates) the scripts whose characters
the font's substitutions turn into them, as text is shaped (fontTools' subsetter closure, all
features). Digits and punctuation: "Common"; a glyph no character reaches: "Internal".

    glyph_info(font_path) -> {"scripts": {glyph: [script, ...]}, "names": {glyph: [Unicode name, ...]},
                              "groups": [[script, count], ...]}   (largest first, Common and Internal last)
"""
import collections
import io
import logging
import unicodedata

from fontTools import subset
from fontTools import unicodedata as ud
from fontTools.ttLib import TTFont

COMMON, INTERNAL = "Common", "Internal"


def _script(cp):
    sc = ud.script(chr(cp))
    return COMMON if sc in ("Zyyy", "Zinh", "Zzzz") else ud.script_name(sc)


def _closure(data, cps):
    """The glyphs the characters cps can become (and their components), by the font's rules."""
    opt = subset.Options()
    opt.layout_features = ["*"]; opt.glyph_names = True; opt.notdef_glyph = False; opt.name_IDs = []; opt.hinting = False
    opt.drop_tables += ["DSIG"]
    sub = subset.Subsetter(opt)
    sub.populate(unicodes=cps)
    f = TTFont(io.BytesIO(data))
    sub.subset(f)
    return set(f.getGlyphOrder())


def glyph_info(font_path):
    with open(font_path, "rb") as fh:
        data = fh.read()
    font = TTFont(io.BytesIO(data), lazy=True)
    order, cmap = font.getGlyphOrder(), font.getBestCmap()
    by = collections.defaultdict(set)
    for cp in cmap: by[_script(cp)].add(cp)
    common = by.pop(COMMON, set())
    own = collections.defaultdict(set)                         # a glyph's own characters' scripts
    for cp, g in cmap.items(): own[g].add(_script(cp))
    level = logging.getLogger("fontTools").level
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    try:
        reach_common = _closure(data, common) if common else set()
        reach = {s: _closure(data, cps | common) for s, cps in by.items()}
    finally:
        logging.getLogger("fontTools").setLevel(level)
    scripts = {}
    for g in order:
        s = sorted(own[g] - {COMMON}) if own.get(g) else []
        if not s and own.get(g): s = [COMMON]
        if not s and g in reach_common: s = [COMMON]
        if not s: s = sorted(k for k, R in reach.items() if g in R)
        scripts[g] = s or [INTERNAL]
    size = collections.Counter(x for s in scripts.values() for x in s)
    last = lambda k: k in (COMMON, INTERNAL)
    key = lambda k: (last(k), k == INTERNAL, -size[k], k)
    for g in scripts: scripts[g].sort(key=key)
    names = {}
    for cp, g in cmap.items():
        try: names.setdefault(g, []).append(unicodedata.name(chr(cp)))
        except ValueError: pass
    return dict(scripts=scripts, names=names, groups=[[k, size[k]] for k in sorted(size, key=key)])
