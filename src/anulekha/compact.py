"""
ductus.json compacted for a page: edge points delta-encoded, no outlines and no strokes (a page
segments a path with the same rule as paths.segment).

    entry(name, g, cut=True)             -> one glyph's compact entry
    compact(d, key_of, cut=True)         -> {key: entry} for every glyph key_of(name, glyph) gives a key for
    compact_units(d, part_key, cut=True) -> {unit name: entry} for the joined units, with where each part sits
    page_data(font, d)                   -> what writer.js loads for one font: {upem, asc, desc, glyphs, units, apart}, by glyph id

Entry fields: n (name), cp, w (stroke width), b (bounds), nd (nodes: id -> [x, y]),
e (edges: id -> [from, to, level, [x0, y0, dx1, dy1, ...]], a dot's radius 5th: a tap, not a line), k (guesses: [cost, path, extra
travel, turning, direction], and a 6th, the model, on the letter as taught: first; a path made for it has cost, turning and
direction null: taught.py), p (chosen path), s ("fix" when a hand fix chose it), x (why a
hand fix was ignored), f (flags), bf (built from: chain of names), sp (split points), tm (the letter's own timing at some joins: [{at, dir, nth, flow}],
writer.js timedJoins), ti (a unit: the part of it that is its glyphs'), fo / ff / fn (the big glyph
a miniature follows, the fix it was given, why its path was not carried; a composite: its parts, "a + b", and co,
the parts as a list), ge (how many
hand edits of the centreline the entry has), gx (those edits' problems), cn (the nodes that are
corners, or junctions marked sharp: the line turns sharply there, a movement of the hand ends), tg / tx (the letter
written as taught, or a model none of its ways came close to: taught.py), hd (a font with a headline: the path in three
parts, [body, head, above]: the letter without its headline, the headline left to right, what lies above it; writer.js
writes them apart in a hand that says so; headline.py) and ha (the lines found as headline by themselves, when some were
marked on or off by hand: hd's head is the lines as marked), sc (cut=False only, for the editor: {edge: control points}
of the lines that are splines, from the Writing habits' Lines or a spline edit).
"""
from .graph import split, rewrite


def entry(name, g, cut=True):
    """cut=True: the edges cut at the chosen fix's split points (what the path uses);
    cut=False: as found, with the split points in sp (the glyph viewer cuts them itself)."""
    sp = g["chosen"].get("splits")
    if sp and cut:
        nodes, edges_, parts, _ = split(g["nodes"], g["edges"], sp, g["strokeWidth"])
        g = dict(g, nodes=nodes, edges=edges_,
                 candidates=[dict(c, path=rewrite(c["path"], parts)) for c in g["candidates"]])
    edges = {}
    for eid, e in g["edges"].items():
        flat, px, py = [], 0, 0
        for x, y in e["points"]:
            flat += [x - px, y - py]; px, py = x, y
        edges[eid] = [e["a"], e["b"], e["level"], flat] + ([e["dot"]] if e.get("dot") else [])
    out = dict(n=name, w=g["strokeWidth"], b=[round(v) for v in g["bounds"]],
               nd={nid: [nd["x"], nd["y"]] for nid, nd in g["nodes"].items()}, e=edges,
               k=[[c["cost"], c["path"], c["length"], c["turning_deg"], c["direction"]] + ([c["taught"]] if c.get("taught") else [])
                  for c in g["candidates"]],
               p=g["chosen"]["path"], f=g["flags"])
    if g.get("cp"): out["cp"] = g["cp"]
    if g.get("taught"): out["tg"] = g["taught"]                 # {model, letter, off}: written as taught
    elif g.get("taughtMiss"): out["tx"] = g["taughtMiss"]       # a model, but no way of writing it came close
    if g["chosen"]["source"] == "fix": out["s"] = "fix"
    if g["chosen"].get("fixError"): out["x"] = g["chosen"]["fixError"]
    if g.get("builtFrom"): out["bf"] = g["builtFrom"]
    if sp: out["sp"] = sp
    if not cut:                                # the editor's Line tool: each line's spline (spline.py), where it has one
        sc = {k: e["ctrl"] for k, e in g["edges"].items() if e.get("ctrl")}
        if sc: out["sc"] = sc
    if g["chosen"].get("timing"): out["tm"] = g["chosen"]["timing"]
    if g.get("partsTiming"): out["ti"] = g["partsTiming"]
    if g.get("graphEdits"): out["ge"] = g["graphEdits"]
    if g.get("graphProblems"): out["gx"] = g["graphProblems"]
    if g.get("follows"):                       # a miniature following its big glyph (build.follow)
        out["fo"] = g["follows"]
        if g.get("followFix"): out["ff"] = g["followFix"]
        if g.get("followNote"): out["fn"] = g["followNote"]
        if g.get("composedOf"): out["co"] = g["composedOf"]     # a composite: its parts, in writing order
        if g.get("derivedFrom"): out["dv"] = g["derivedFrom"]   # derived: the glyph it is written as, then more
    cn = [nid for nid, nd in g["nodes"].items() if nd.get("kind") == "corner" or nd.get("sharp")]
    if cn: out["cn"] = cn
    h = g.get("headline")
    if h:
        out["hd"] = [h["body"], h["head"], h["above"]]
        if h.get("marked"): out["ha"] = h["auto"]
    sn = [nid for nid, nd in g["nodes"].items() if nd.get("stop")]         # nodes made by hand where the pen may turn (graph._node)
    if sn: out["sn"] = sn
    return out


def compact(d, key_of, cut=True):
    out = {}
    for name, g in d["glyphs"].items():
        k = key_of(name, g)
        if k is not None:
            out[k] = entry(name, g, cut)
    return out


def compact_units(d, part_key, cut=True):
    """The joined units (generate_ductus.build_units) compacted like glyph entries, keyed by unit
    name ("base+sign" UFO names, or the syllable itself), plus pt (parts: [[part_key(part), dx,
    dy], ...], the first at 0, 0), kd ("rule" | "syllable"), t (the syllable), j (joints: [x, y]
    or null per joined part) and ex (an example syllable). Units with a part part_key gives no
    key for are left out."""
    out = {}
    for name, u in d.get("units", {}).items():
        keys = [part_key(p) for p in u["parts"]]
        if None in keys: continue
        e = entry(name, u, cut)
        e.update(pt=[[k, p["dx"], p["dy"]] for k, p in zip(keys, u["parts"])], kd=u["kind"],
                 j=[jt["at"] if jt else None for jt in u["joints"]], ex=u["example"])
        if u.get("text"): e["t"] = u["text"]
        out[name] = e
    return out


def page_data(font, d):
    """Everything the writer (writer.js) needs for one font, keyed by glyph id in that font file:
    {upem, asc, desc, glyphs, units, apart}. font: a fontTools TTFont or a path to the font
    file the page uses; d: the ductus.json content (glyph entries carry "glyph", the glyph's
    name in that font)."""
    from fontTools.ttLib import TTFont
    if not hasattr(font, "getGlyphOrder"):
        font = TTFont(font)
    gid = {n: i for i, n in enumerate(font.getGlyphOrder())}
    key_of = lambda name, g: str(gid[g["glyph"]]) if g.get("glyph") in gid else None
    return dict(upem=font["head"].unitsPerEm, asc=font["hhea"].ascent, desc=-font["hhea"].descent,
                glyphs=compact(d, key_of),
                units=compact_units(d, lambda p: str(gid[p["glyph"]]) if p["glyph"] in gid else None),
                apart=d.get("apart", []))
