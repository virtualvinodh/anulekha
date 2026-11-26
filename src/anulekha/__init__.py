"""
Anulekha: font ductus. Reconstruct the pen path of a font's glyphs from their outlines, rank
the ways to write them by effort and the script's habits (a Profile), apply hand fixes, and
join glyphs placed together (a base and its marks) into one path.

    from anulekha import analyse, finalize, INDIC
    res = analyse(font.getGlyphSet(), "ka", [("ka", IDENT)], hint=None, profile=INDIC)
    chosen, strokes, flags = finalize(res, fix=None, profile=INDIC)

Modules: geometry (outline -> centreline graph), paths (ranking, fixes, segmentation),
graph (split points, joining graphs), compact (the page format), profile (writing habits).
writer.js (package data, see writer_js()) writes text stroke by stroke in a web page;
elements.js wraps it as custom elements (<anulekha-text>, <anulekha-controls>, <anulekha-font>).
Needs numpy, scipy and fontTools; nothing here knows about a particular script or font.
"""
from importlib import resources

from .geometry import (IDENT, PX, build_graph, fill, outline, outline_hash, plen,
                       t_apply, t_close, t_compose, t_inverse)
from .paths import (REVIEW_FLAGS, analyse, as_graph, finalize, path_geometry, rank, rdp,
                    resample, segment)
from .graph import join, rewrite, split
from .compact import compact, compact_units, entry, page_data
from .profile import INDIC, PRESETS, Profile

ALGO = 10         # bump when the analysis changes: a cache keyed on it is then invalid


def writer_js(elements=True):
    """The writer script (writer.js) as text, for inlining into a page; with elements, followed by
    the custom elements (elements.js: <anulekha-font>, <anulekha-text>, <anulekha-controls>)."""
    pkg = resources.files(__package__)
    js = pkg.joinpath("writer.js").read_text(encoding="utf-8")
    if elements:
        js += "\n" + pkg.joinpath("elements.js").read_text(encoding="utf-8")
    return js
