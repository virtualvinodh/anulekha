"""
The script of every glyph, for the editor's grid: a glyph with a character of its own takes that
character's Unicode script; the rest (conjuncts, sign forms, alternates) the scripts whose characters
the font's substitutions turn into them, as text is shaped (fontTools' subsetter closure, all
features). Digits and punctuation: "Common"; a glyph no character reaches: "Internal".

    glyph_info(font_path) -> {"scripts": {glyph: [script, ...]}, "names": {glyph: [Unicode name, ...]},
                              "groups": [[script, count], ...]}   (largest first, Common and Internal last)
    cached_info(font_path, out_dir) -> the same, kept in out_dir/glyphinfo.json while the font file is the same
"""
import collections
import io
import json
import logging
import os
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


def cached_info(font_path, out_dir):
    """glyph_info, kept in out_dir/glyphinfo.json (with "key": the font file's mtime and size) while the font is the
    same (a compiled font for a UFO: compile it first)."""
    gi, key = os.path.join(out_dir, "glyphinfo.json"), [1, os.path.getmtime(font_path), os.path.getsize(font_path)]
    if os.path.exists(gi):
        try:
            with open(gi, encoding="utf-8") as fh: old = json.load(fh)
            if old.get("key") == key: return old
        except ValueError:
            pass
    info = dict(glyph_info(font_path), key=key)
    os.makedirs(out_dir, exist_ok=True)
    with open(gi + ".tmp", "w", encoding="utf-8") as fh: json.dump(info, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(gi + ".tmp", gi)
    return info
