"""
Reading a font for the editor: every glyph with its outline as an SVG path (font units, y up),
advance width, bounds and the characters mapped to it. No analysis: this is the grid.

    open_glyphset(path) -> (glyphset, order, unicodes_of, widths) for a TTF / OTF or a UFO folder
    read_glyphs(path)   -> [{"name", "unicodes", "d", "width", "bounds", "empty"}, ...] in glyph order

A glyphset maps a glyph name to an object with .draw(pen); components are resolved through it
(fontTools pens), so composite glyphs come out whole. UFOs need ufoLib2.
"""
import os

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen


def is_ufo(path):
    return os.path.isdir(path) and path.rstrip("/").lower().endswith(".ufo")


def open_glyphset(path):
    if is_ufo(path):
        import ufoLib2
        font = ufoLib2.Font.open(path)
        order = list(font.glyphOrder) or sorted(font.keys())
        order += [n for n in sorted(font.keys()) if n not in set(order)]
        order = [n for n in order if n in font]
        unicodes_of = {n: list(font[n].unicodes) for n in order}
        widths = {n: font[n].width for n in order}
        return font, order, unicodes_of, widths
    from fontTools.ttLib import TTFont
    font = TTFont(path, lazy=True)
    gs = font.getGlyphSet()
    order = font.getGlyphOrder()
    unicodes_of = {n: [] for n in order}
    for cp, n in sorted(font.getBestCmap().items()):
        unicodes_of.setdefault(n, []).append(cp)
    widths = {n: font["hmtx"][n][0] for n in order}
    return gs, order, unicodes_of, widths


def read_glyphs(path):
    gs, order, unicodes_of, widths = open_glyphset(path)
    out = []
    for n in order:
        pen = SVGPathPen(gs)
        bp = BoundsPen(gs)
        try:
            gs[n].draw(pen)
            gs[n].draw(bp)
        except Exception:                    # a broken glyph shows as empty rather than stopping the font
            pen, bp = SVGPathPen(gs), BoundsPen(gs)
        d = pen.getCommands()
        b = bp.bounds
        out.append(dict(name=n, unicodes=unicodes_of.get(n, []), d=d, width=widths.get(n, 0),
                        bounds=[round(v) for v in b] if b else None, empty=not d))
    return out
