"""
Miniatures: glyphs whose centreline is another glyph's, smaller (a subjoined consonant, a small
form). Found from the structure alone, the computed centrelines, never from names or components:
a font's miniatures may be scaled copies (Ikshu: components at 0.863) or redrawn with their own
stroke weight (Grantha: about 0.65, a little wider), which the centreline does not mind.

    find(glyphs) -> [{"mini", "base", "d", "scale": [sx, sy], "shift": [tx, ty], "same"}, ...]
        glyphs: ductus.json's {name: entry} (an edited entry's "base", the centreline as found, is
        used). Each glyph is spread out as points along its centreline, normalised to its own box;
        likely pairs come from a coarse picture of it (12 x 12), then the two point sets are
        compared both ways (mean nearest distance, in box units: d). A pair is a miniature when
        the smaller is under MAX_SCALE of the bigger (by area), their proportions within ASPECT and
        d under MAX_D. scale / shift take the bigger's centreline onto the smaller's (box to box);
        same: the two skeletons have as many edges and the same node degrees (a path can be carried
        over edge for edge). Each glyph gets its closest bigger match, if any.
    clouds(glyphs, strict) -> {name: cloud}: the centrelines as compared (strict: without the ones too
        simple to tell apart, as find uses them; else every glyph with a centreline, for pairs by hand)
    measure(big, small) -> the same fields for any two clouds (a pair made by hand)
    suggest(C, name, k) -> the k glyphs most like this one and bigger, closest first, whatever d

Measured (2026-11-30): Ikshu, against its own components (541 single scaled components, the
answer key): 505 of the 507 it can see (the rest are too simple), 39 more pairs (some real:
a conjunct's miniature, digit forms); right pairs d median 0.007, the others 0.031. Grantha: 42
miniatures among its subjoined forms (U+E170-E1FF, ~0.65), capitals -> small letters, a few
look-alikes ("9" -> sign i): a person confirms them (the editor's Miniatures tab).
"""
import collections

import numpy as np
from scipy.spatial import cKDTree

POINTS = 160          # points per centreline
SHORTLIST = 8         # closest pictures compared closely
MAX_SCALE = 0.9       # the smaller's size (square root of its box area) under this x the bigger's
MAX_AXIS = 0.97       # and no wider or taller than this x (a variant of the same size is not a miniature)
ASPECT = (0.6, 1 / 0.6)
MAX_D = 0.035         # mean nearest distance, in box units
CLOSE_D = 0.015       # under this: a close match (the editor says so)


def _cloud(e, strict=True):
    """(points normalised to their box, box low corner, box size, edges, degrees) or None for a
    centreline too simple to tell apart (a dot, a bar, a speck; strict) or with none at all."""
    g = e.get("base") or e
    segs = []
    for ed in g["edges"].values():
        P = np.asarray(ed["points"], float)
        for a, b in zip(P[:-1], P[1:]):
            segs.append((a, b, float(np.hypot(*(b - a)))))
    L = sum(s[2] for s in segs)
    w = e["strokeWidth"]
    if L <= 0 or (strict and (L < 6 * w or len(g["edges"]) < 2)):
        return None
    pts = []
    for a, b, l in segs:
        k = max(1, int(round(POINTS * l / L)))
        for t in (np.arange(k) + 0.5) / k:
            pts.append(a + t * (b - a))
    P = np.array(pts)
    lo, hi = P.min(0), P.max(0)
    size = hi - lo
    if strict and min(size) < 2 * w:
        return None
    size = np.maximum(size, 1e-6)
    deg = collections.Counter(x for ed in g["edges"].values() for x in (ed["a"], ed["b"]))
    return (P - lo) / size, lo, size, len(g["edges"]), tuple(sorted(deg.values()))


def _picture(N, bins=12):
    h = np.histogram2d(N[:, 0], N[:, 1], bins=bins, range=[[0, 1], [0, 1]])[0].ravel()
    return h / (np.linalg.norm(h) + 1e-9)


def clouds(glyphs, strict=True):
    return {n: c for n, c in ((n, _cloud(e, strict)) for n, e in glyphs.items()) if c is not None}


def _d(A, B):
    return float(0.5 * (cKDTree(A).query(B)[0].mean() + cKDTree(B).query(A)[0].mean()))


def measure(big, small, d=None):
    """A pair's fields (as find gives them) for two clouds: big's centreline onto small's."""
    Na, la, sa, ea, da = big
    Nb, lb, sb, eb, db = small
    d = float(_d(Na, Nb) if d is None else d)
    s = sb / sa
    return dict(d=round(d, 4), scale=[round(float(v), 4) for v in s], shift=[round(float(v), 1) for v in lb - s * la],
                same=(ea == eb and da == db), close=d < CLOSE_D)


def suggest(C, name, k=8):
    """The glyphs most like `name` and bigger than it (by area), closest first, with their fields."""
    if name not in C:
        return []
    Nb, _, sb, _, _ = C[name]
    tb = cKDTree(Nb)
    out = []
    for a, ca in C.items():
        if a == name:
            continue
        Na, _, sa, _, _ = ca
        if np.prod(sb) >= np.prod(sa):
            continue
        out.append((0.5 * (tb.query(Na)[0].mean() + cKDTree(Na).query(Nb)[0].mean()), a))
    out.sort()
    return [dict(base=a, **measure(C[a], C[name], d)) for d, a in out[:k]]


def find(glyphs, C=None):
    C = clouds(glyphs) if C is None else C
    names = list(C)
    if len(names) < 2:
        return []
    V = np.array([_picture(C[n][0]) for n in names])
    sim = V @ V.T
    trees = {}
    tree = lambda n: trees.setdefault(n, cKDTree(C[n][0]))
    best = {}
    for i, a in enumerate(names):
        Na, _, sa, ea, da = C[a]
        for j in np.argsort(-sim[i])[1:SHORTLIST]:
            b = names[j]
            Nb, _, sb, eb, db = C[b]
            r = float(np.sqrt(np.prod(sb) / np.prod(sa)))           # b's size against a's
            if r > MAX_SCALE or max(sb[0] / sa[0], sb[1] / sa[1]) > MAX_AXIS:
                continue
            aspect = float((sb[0] / sb[1]) / (sa[0] / sa[1]))
            if not ASPECT[0] < aspect < ASPECT[1]:
                continue
            d = 0.5 * (tree(a).query(Nb)[0].mean() + tree(b).query(Na)[0].mean())
            if d < MAX_D and (b not in best or d < best[b][1]):
                best[b] = (a, float(d))
    return [dict(mini=b, base=a, **measure(C[a], C[b], d)) for b, (a, d) in sorted(best.items(), key=lambda kv: kv[1][1])]
