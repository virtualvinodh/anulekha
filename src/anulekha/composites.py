"""
Composites: glyphs drawn as one piece of ink but written in two or more pen strokes, each the font's
own glyph: a consonant and its vowel sign touching (Grantha ki, mi), a consonant and a sign beside it.
Their centrelines join where the parts touch, so the analysis, which sees one piece, writes them in one
stroke going from the sign into the consonant and back. Here each part's lines are found in the glyph
and written as that part is (its own pen path), one part after the other, the pen lifted in between.

    find(glyphs, ligatures=None, components=None) -> [{"glyph", "parts": [names, "*" = the rest], "cover", "rest", "touching"}]
        glyphs: ductus.json's {name: entry}. A composite is a glyph without a character of its own (or one
        in a private use area: precomposed syllables) with a letter's centreline inside it, moved but not
        scaled (at least COVER of the letter's points within TOL of the glyph's centreline), and more ink
        beside it (at least REST of the glyph). The rest is matched to the font's marks (vowel signs) the
        same way (at least one must be found: a letter with ink beside it that no mark explains is too weak to
        say: Latin h holds n); what no mark covers is "*", the rest, written last with its own guess. ligatures (from
        the font's GSUB: {glyph: [components]}) name the parts where the font says them: placed the same
        way, kept if they lie in it. Order: a sign that lies before the letter (to its left) first, then
        the letter, then the others. components (the font's own: {glyph: [component glyphs]}, `components`):
        a glyph the font builds from two or more drawn glyphs is made of them, the largest first (Telugu katelu =
        kaalttelu + hattelu, the talakattu; Latin é = e + acute), found first (`comp`). Then the parts those use
        after their first (the talakattu, the signs, the accents) are looked for where they are drawn in, not built
        from components (Telugu nnatelu: its talakattu part of its outline): laid on the glyph as above (at least
        DRAWN of the part on it), where it sits in the glyphs built from it (its centre within PLACE of the box,
        as a share of it), joined to the rest at JOINS places at most: the rest first, then them (`drawn`). A person confirms them (the editor's Composites tab).
    compose(e, parts, profile) -> (fix, note)
        e: the composite's entry as found; parts: [(name, its final entry) or ("*", None)], in writing order.
        Each line of e goes to the part it lies along (cut with a "lift" edit where it passes from one part
        to another), then each part's lines are written as the part's own pen path draws (of their guesses,
        the one that draws most like it, as a sequence: order and direction), the parts one after the other.

Measured (2026-12-05, the owner's Grantha project, a PUA font without GSUB): 332 glyphs contain a
consonant and more, 193 of them touching (one piece); with pen lifts allowed (readily) the analysis split
none of those as consonant | sign, so the parts must be told.
"""
import unicodedata

import numpy as np
from scipy.spatial import cKDTree

TOL = 0.75          # stroke widths: a part's point lies on the glyph's centreline within this
COVER = 0.9         # share of a letter's points that must lie on the glyph
ONE = 0.8           # a ligature of whose parts only one is drawn as itself: that one, at least this much on it
REST = 0.12         # share of the glyph's points beyond the letter, at least
SIGN = 0.6          # a mark: the smaller of (its points on the rest, the rest covered by it)
NEAR = 1.2          # stroke widths: a glyph's point belongs to a part within this
RUN = 1.5           # stroke widths: a part's stretch along a line shorter than this is the line's neighbour's
MAX_PARTS = 4
DRAWN = 0.85        # a part drawn into a glyph (not one of its components): this much of it on the glyph
PLACE = 0.3         # … its centre where it sits in the glyphs built from it, within this share of the box each way
JOINS = 1           # … and joined to the rest at no more places than this (a talakattu, an accent: one or none; a curve of
                    # the letter that looks like a sign runs on at both ends)
RUN_ON = 3.0        # stroke widths: a part (or what a derived glyph adds) that starts this close to the pen, back along the
                    # lines already written, is written on from there in the same stroke (2026-12-11, the owner: ளு's sign
                    # starts 2.5 back up the stem; Grantha mi's 10.5 away keeps its lift)


def run_on(edges, path, bounds, w, turn=()):
    """path with the pen lifts before the strokes at bounds (indices into path: where a part or what is added begins)
    joined where the next stroke starts within RUN_ON·w of the pen, back along the lines already written: the pen goes
    back over them (a retrace) and on. turn: those of bounds whose stroke may be written the other way round to start
    there (the rest of a composite, what a derived glyph adds; a part keeps its own way). Returns a new path."""
    import heapq
    def ends(ref):
        e = edges[ref[:-1]]
        return (e["a"], e["b"]) if ref[-1] == "+" else (e["b"], e["a"])
    def length(k):
        P = np.asarray(edges[k]["points"], float)
        return float(np.sum(np.hypot(*np.diff(P, axis=0).T))) if len(P) > 1 else 0.0
    def back(written, a, targets):                     # the shortest way from a to one of targets over written lines
        adj = {}
        for k in written:
            L = length(k)
            adj.setdefault(edges[k]["a"], []).append((edges[k]["b"], k + "+", L))
            adj.setdefault(edges[k]["b"], []).append((edges[k]["a"], k + "-", L))
        best, q = {a: 0.0}, [(0.0, 0, a, [])]
        tick = 0
        while q:
            d, _, n, refs = heapq.heappop(q)
            if d > RUN_ON * w: return None
            if n in targets: return d, refs, n
            if d > best.get(n, 1e18): continue
            for m, r, L in adj.get(n, []):
                if d + L < best.get(m, 1e18):
                    best[m] = d + L; tick += 1; heapq.heappush(q, (d + L, tick, m, refs + [r]))
        return None
    flip = lambda st: [r[:-1] + ("-" if r[-1] == "+" else "+") for r in reversed(st)]
    out = []
    for i, st in enumerate(path):
        st = list(st)
        if out and i in bounds and st and out[-1]:
            written = {r[:-1] for s in out for r in s}
            pen, s0, s1 = ends(out[-1][-1])[1], ends(st[0])[0], ends(st[-1])[1]
            got = back(written, pen, {s0, s1} if i in turn else {s0})
            if got is not None:
                _, refs, at = got
                out[-1] = out[-1] + refs + (st if at == s0 else flip(st))
                continue
        out.append(st)
    return out


def _points(e, step):
    """Points along e's centreline (as found), about step apart, and the edge each lies on."""
    g = e.get("base") or e
    pts, ids = [], []
    for k, ed in g["edges"].items():
        P = np.asarray(ed["points"], float)
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, int(np.hypot(*(b - a)) / step))
            for i in range(n):
                pts.append(a + (b - a) * i / n); ids.append(k)
        pts.append(P[-1]); ids.append(k)
    return (np.array(pts) if pts else np.zeros((0, 2))), ids


def _cat(e):
    cp = e.get("cp")
    return unicodedata.category(chr(cp)) if cp is not None else None


def _script(e):
    from fontTools import unicodedata as fu
    return fu.script(chr(e["cp"])) if e.get("cp") is not None else None


# characters a ligature lists that are not drawn as parts: joiners, conjoiners, variation selectors (a ligature
# of one letter and a variation selector is that letter's alternate; ba + conjoiner + ba is a conjunct of two ba)
UNSEEN = ("VARIATION SELECTOR", "CONJOINER", "INVISIBLE STACKER", "ZERO WIDTH", "JOINER", "COMBINING GRAPHEME")


def _unseen(e):
    cp = e.get("cp") if e else None
    if cp is None:
        return False
    c = chr(cp)
    return unicodedata.category(c) == "Cf" or any(k in unicodedata.name(c, "") for k in UNSEEN)


def _plain(e):
    """A character that is not itself made of others (an accented letter is not a part)."""
    return not unicodedata.decomposition(chr(e["cp"]))


def place(tree, big_box, P, small_box, tol):
    """The shift that lays P (a part's points) best on the glyph (tree over its points): (share of P
    within tol, [dx, dy]). Tried from the boxes' corners and centres, each refined by the mean offset of
    the points near."""
    if not len(P):
        return 0.0, [0.0, 0.0]
    starts = {(0.0, 0.0)}
    for ax in (0, 2, None):
        for ay in (1, 3, None):
            dx = 0.0 if ax is None else big_box[ax] - small_box[ax]
            dy = 0.0 if ay is None else big_box[ay] - small_box[ay]
            starts.add((dx, dy))
    starts.add(((big_box[0] + big_box[2] - small_box[0] - small_box[2]) / 2, (big_box[1] + big_box[3] - small_box[1] - small_box[3]) / 2))
    best = (0.0, [0.0, 0.0])
    for dx, dy in starts:
        off = np.array([dx, dy])
        for _ in range(4):
            d, i = tree.query(P + off)
            near = d < 2.5 * tol
            if near.sum() < 5: break
            off = off + (tree.data[i[near]] - (P[near] + off)).mean(0)
        d, _ = tree.query(P + off)
        share = float((d < tol).mean())
        if share > best[0]:
            best = (share, [float(off[0]), float(off[1])])
    return best


def place_all(P, parts, w, tol):
    """Each part (its points) laid on the glyph's points P, the largest first, each later one on the ink the
    ones before have not covered (else a sign could land on the consonant's own curve, or a part written twice,
    ja + ja, on the first): [(share, offset)] in the order given."""
    order = sorted(range(len(parts)), key=lambda i: -len(parts[i]))
    out, free = [None] * len(parts), np.ones(len(P), bool)
    for i in order:
        Q = parts[i]
        R = P[free] if free.sum() >= 5 else P
        share, off = place(cKDTree(R), _box(R), Q, _box(Q), tol)
        out[i] = (share, off)
        if share > 0:
            free &= cKDTree(Q + off).query(P)[0] > NEAR * w
    return out


def _box(P):
    return [P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max()]


def _pieces(e):
    g = e.get("base") or e
    par = {n: n for n in g["nodes"]}
    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for ed in g["edges"].values():
        par[f(ed["a"])] = f(ed["b"])
    return len({f(n) for n in g["nodes"]})


def _joins(e, cloud, w):
    """The places where e's centreline passes between the ink near cloud (a part laid on it) and the rest: along a
    line (runs shorter than RUN widths ignored), or at a node where lines of both meet."""
    g = e.get("base") or e
    tree, n, at = cKDTree(cloud), 0, {}
    for k, ed in g["edges"].items():
        P = np.asarray(ed["points"], float)
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            m = max(1, int(np.hypot(*(b - a)) / (w / 4)))
            Q += [a + (b - a) * i / m for i in range(1, m + 1)]
        Q = np.array(Q)
        lab = (tree.query(Q)[0] < NEAR * w).astype(int)
        runs, _ = _runs(Q, lab, w)
        n += len(runs) - 1
        at.setdefault(ed["a"], set()).add(runs[0][0]); at.setdefault(ed["b"], set()).add(runs[-1][0])
    return n + sum(1 for v in at.values() if len(v) == 2)


def find(glyphs, ligatures=None, components=None):
    have = {n: e for n, e in glyphs.items() if (e.get("base") or e).get("edges")}
    if not have:
        return []
    W = float(np.median([e["strokeWidth"] for e in have.values()]))
    step = W / 3
    pts = {n: _points(e, step)[0] for n, e in have.items()}
    boxes = {n: _box(P) for n, P in pts.items() if len(P)}
    # the parts: the letters and marks of the font's own script(s) (Latin only in a font of Latin alone), not
    # made of others; the composites: glyphs without a character, or with a private one (precomposed syllables)
    kind = {n: _cat(e) or "" for n, e in have.items()}
    scr = {n: _script(e) for n, e in have.items() if kind[n][:1] in ("L", "M")}
    own = {s for s in scr.values() if s not in ("Zyyy", "Zinh", "Zzzz", "Latn")} or {"Latn"}
    ok = lambda n: n in boxes and _plain(have[n]) and (scr.get(n) in own or (kind[n][:1] == "M" and scr.get(n) in ("Zinh", "Zyyy")))
    letters = [n for n in have if kind[n].startswith("L") and ok(n)]
    marks = [n for n in have if kind[n].startswith("M") and ok(n)]
    # (a font with ligature rules says which of its glyphs without a character are made of others: the rest of
    # those are its alternates and positional forms; only its private-use glyphs are looked into then)
    whole = lambda n: not n.startswith(".") and (kind[n] == "Co" or (kind[n] == "" and (not ligatures or n in ligatures)))
    out, done = [], set()
    # the font's own components: a glyph built from two or more drawn glyphs is made of them, the largest first
    where, bodies = {}, set()                    # a part after the first -> [its centre in the glyph's box, as shares]; the firsts
    for n, cs in (components or {}).items():
        if n not in boxes: continue
        named = [m for m in cs if m in boxes and m != n]
        if len(named) < 2: continue
        named.sort(key=lambda m: -len(pts[m]))           # (the body first: the font's order is not the writing order)
        P, w = pts[n], have[n]["strokeWidth"]
        got = place_all(P, [pts[m] for m in named], w, TOL * w)
        if any(share < SIGN for share, _ in got): continue
        placed = [(m, off, share) for m, (share, off) in zip(named, got)]
        bodies.add(named[0])
        d = np.full(len(P), np.inf)
        for m, off, _ in placed: d = np.minimum(d, cKDTree(pts[m] + off).query(P)[0])
        rest = d > NEAR * w
        bb = boxes[n]
        for m, off, _ in placed[1:]:
            mb = boxes[m]
            where.setdefault(m, []).append((((mb[0] + mb[2]) / 2 + off[0] - bb[0]) / max(bb[2] - bb[0], 1),
                                            ((mb[1] + mb[3]) / 2 + off[1] - bb[1]) / max(bb[3] - bb[1], 1)))
        L = (rest.sum() * step) / w
        out.append(dict(glyph=n, parts=named + (["*"] if L >= 2 else []), cover=round(placed[0][2], 3), rest=round(float(rest.mean()), 3),
                        touching=_pieces(have[n]) == 1, gsub=False, comp=True, scores={m: round(sh, 3) for m, _, sh in placed}))
        done.add(n)
    for n in have:
        if n not in boxes or not whole(n) or n in done: continue
        P, tol = pts[n], TOL * have[n]["strokeWidth"]
        tree, bb = cKDTree(P), boxes[n]
        size = lambda m: (boxes[m][2] - boxes[m][0], boxes[m][3] - boxes[m][1])
        fits = lambda m: size(m)[0] <= bb[2] - bb[0] + 2 * W and size(m)[1] <= bb[3] - bb[1] + 2 * W and len(pts[m]) < 0.95 * len(P)
        # a ligature: the font says what it is made of; only those are looked for (not what its shape resembles).
        # Of one drawn character (the rest unseen: a variation selector, a conjoiner): an alternate, not a composite
        comps = [m for m in (ligatures or {}).get(n, []) if not _unseen(have.get(m) or glyphs.get(m))]
        if n in (ligatures or {}) and len(comps) < 2: continue
        named = [m for m in comps if m in boxes and m != n and fits(m)]
        if n in (ligatures or {}) and not named: continue
        if named:
            got = place_all(P, [pts[m] for m in named], have[n]["strokeWidth"], tol)
            placed = [(m, off, share) for m, (share, off) in zip(named, got) if share >= SIGN]
            # (a form the rules make, its parts not drawn in it: a subjoined form; only its first part, a letter,
            # drawn and the rest another shape, as a virama joined on: that letter, then the rest)
            if len(placed) < 2 and not (placed and placed[0][0] == named[0] and placed[0][2] >= ONE
                                        and kind[named[0]].startswith("L")): continue
        if not named:
            best = None
            for m in letters:
                if m == n or not fits(m): continue
                share, off = place(tree, bb, pts[m], boxes[m], tol)
                if share >= COVER and (best is None or (len(pts[m]), share) > (len(pts[best[0]]), best[2])):
                    best = (m, off, share)
            if best is None: continue
            placed = [best]
        # the rest: the glyph's points beyond the parts placed so far
        def rest_of(placed):
            d = np.full(len(P), np.inf)
            for m, off, _ in placed:
                d = np.minimum(d, cKDTree(pts[m] + off).query(P)[0])
            return d > NEAR * have[n]["strokeWidth"]
        rest = rest_of(placed)
        if not named and rest.mean() < REST: continue
        if not named:
            while len(placed) < MAX_PARTS and rest.sum() >= 6:
                R = P[rest]
                tr, rb, best = cKDTree(R), _box(R), None
                for m in marks:
                    if any(m == q[0] for q in placed) or not fits(m): continue
                    share, off = place(tree, bb, pts[m], boxes[m], tol)
                    if share < SIGN: continue
                    on_rest = float((tr.query(pts[m] + off)[0] < NEAR * W).mean())
                    covered = float((cKDTree(pts[m] + off).query(R)[0] < NEAR * W).mean())
                    s = min(on_rest, covered)
                    if s >= SIGN and (best is None or s > best[2]): best = (m, off, s)
                if best is None: break
                placed.append(best)
                rest = rest_of(placed)
        # the order: marks that lie before the first letter (to its left) first
        first = placed[0]
        fx = boxes[first[0]][0] + first[1][0]
        before = [q for q in placed[1:] if boxes[q[0]][2] + q[1][0] < fx + 0.25 * (boxes[first[0]][2] - boxes[first[0]][0])]
        order = before + [first] + [q for q in placed[1:] if q not in before] if not named else placed
        if not named and len(placed) < 2: continue    # a letter and ink no mark explains: too weak to say (h holds n)
        L = (rest.sum() * step) / have[n]["strokeWidth"]
        parts = [q[0] for q in order] + (["*"] if L >= 2 else [])
        if len(parts) < 2: continue
        out.append(dict(glyph=n, parts=parts, cover=round(placed[0][2], 3), rest=round(float(rest.mean()), 3),
                        touching=_pieces(have[n]) == 1, gsub=bool(named),
                        scores={q[0]: round(q[2], 3) for q in placed}))
    done |= {f["glyph"] for f in out}
    # the parts the components show (a talakattu, a sign, an accent), where they are drawn in: the rest, then them
    used = {m for cs in (components or {}).values() for m in cs}
    pool = {m: np.mean(v, axis=0) for m, v in where.items() if len(v) >= 2 and m not in bodies}
    for n in have:
        if n in done or n not in boxes or n in used or not pool: continue
        P, w, bb = pts[n], have[n]["strokeWidth"], boxes[n]
        tree, placed, free = cKDTree(P), [], np.ones(len(P), bool)
        for _ in range(MAX_PARTS - 1):
            best = None
            for m, (cx, cy) in pool.items():
                if any(m == q[0] for q in placed) or len(pts[m]) > 0.6 * free.sum(): continue
                mb = boxes[m]
                if mb[2] - mb[0] > bb[2] - bb[0] + w or mb[3] - mb[1] > bb[3] - bb[1] + w: continue
                share, off = place(tree, bb, pts[m], mb, TOL * w)
                if share < DRAWN: continue
                rx = ((mb[0] + mb[2]) / 2 + off[0] - bb[0]) / max(bb[2] - bb[0], 1)
                ry = ((mb[1] + mb[3]) / 2 + off[1] - bb[1]) / max(bb[3] - bb[1], 1)
                if abs(rx - cx) > PLACE or abs(ry - cy) > PLACE: continue
                on = cKDTree(pts[m] + off).query(P)[0] < NEAR * w
                if (on & ~free).mean() > 0.5 * on.mean(): continue          # (mostly on a part placed already)
                if _joins(have[n], pts[m] + off, w) > JOINS: continue
                if best is None or share > best[2]: best = (m, off, share, on)
            if best is None: break
            placed.append(best[:3]); free &= ~best[3]
        if not placed or free.mean() < REST: continue
        out.append(dict(glyph=n, parts=["*"] + [q[0] for q in placed], cover=round(placed[0][2], 3), rest=round(float(free.mean()), 3),
                        touching=_pieces(have[n]) == 1, gsub=False, drawn=True, scores={q[0]: round(q[2], 3) for q in placed}))
    out.sort(key=lambda f: (not f["touching"], f["glyph"]))
    return out


def components(font_path):
    """{glyph: [its component glyphs]} for the glyphs the font builds from two or more (a TrueType font's composite
    glyphs, a UFO's components), or {} (CFF: none)."""
    try:
        if str(font_path).lower().endswith(".ufo") or str(font_path).lower().endswith(".ufoz"):
            import ufoLib2
            f = ufoLib2.Font.open(font_path)
            return {g.name: [c.baseGlyph for c in g.components] for g in f if len(g.components) >= 2}
        from fontTools.ttLib import TTFont
        f = TTFont(font_path, lazy=True)
        if "glyf" not in f: return {}
        G = f["glyf"]
        out = {}
        for n in f.getGlyphOrder():
            g = G[n]
            if g.isComposite() and len(g.components) >= 2:
                out[n] = [c.glyphName for c in g.components]
        return out
    except Exception:
        return {}


def ligatures(font_path):
    """{ligature glyph: [its components]} from the font's GSUB (ligature substitutions), or {} (a UFO, no GSUB)."""
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(font_path, lazy=True)
        if "GSUB" not in f: return {}
        out = {}
        for L in f["GSUB"].table.LookupList.Lookup:
            for st in L.SubTable:
                if L.LookupType == 7: st = st.ExtSubTable
                for first, ls in (getattr(st, "ligatures", None) or {}).items():
                    for l in ls:
                        out.setdefault(l.LigGlyph, [first] + list(l.Component))
        return out
    except Exception:
        return {}


# ---------------------------------------------------------------- composing a ductus from the parts
def _seq(polys, k_per=None):
    """A pen path's geometry (polylines, one per stroke) as one sequence of points along it."""
    out = []
    for P in polys:
        P = np.asarray(P, float)
        if len(P) < 2:
            out.append(P[:1]); continue
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        k = max(4, int(d[-1] / k_per)) if k_per else 24
        t = np.linspace(0, d[-1], k)
        out.append(np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])])
    return np.concatenate(out) if out else np.zeros((0, 2))


def _dtw(A, B):
    """Mean distance along the best alignment of two point sequences, kept in order."""
    n, m = len(A), len(B)
    if not n or not m:
        return float("inf")
    C = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
    D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0
    L = np.zeros((n + 1, m + 1))
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            opts = ((D[i - 1, j - 1], L[i - 1, j - 1]), (D[i - 1, j], L[i - 1, j]), (D[i, j - 1], L[i, j - 1]))
            d, l = min(opts, key=lambda o: o[0])
            D[i, j], L[i, j] = d + C[i - 1, j - 1], l + 1
    return float(D[n, m] / L[n, m])


def _labels(e, trees, w, rest):
    """Each edge of e's points labelled by the part it lies along: {edge id: [(point, part index)]}."""
    out = {}
    for k, ed in e["edges"].items():
        P = np.asarray(ed["points"], float)
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, int(np.hypot(*(b - a)) / (w / 4)))
            Q += [a + (b - a) * i / n for i in range(1, n + 1)]
        Q = np.array(Q)
        D = np.array([t.query(Q)[0] for t in trees])           # parts x points
        lab = D.argmin(0)
        if rest is not None:
            lab = np.where(D.min(0) > 1.5 * w, rest, lab)
        out[k] = (Q, lab)
    return out


def _runs(Q, lab, w, rest=None):
    """The stretches of one part along a line, the short ones (< RUN widths) given to a neighbour; then a
    stretch of the rest (label rest) on a line a part runs along, shorter than the part's stretch beside it, is
    that part's (its longer neighbour's): a
    part redrawn longer in the composite than on its own (Grantha gi: the i-sign starts at the junction with
    ga, further left than the sign alone), not a stroke of its own."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    runs = []
    for i, l in enumerate(lab):
        if runs and runs[-1][0] == l: runs[-1][2] = i
        else: runs.append([l, i, i])
    changed = True
    while changed and len(runs) > 1:
        changed = False
        for r in range(len(runs)):
            a, b = runs[r][1], runs[r][2]
            if s[b] - s[a] < RUN * w:
                nb = runs[r - 1] if r > 0 else runs[r + 1]
                runs[r][0] = nb[0]; changed = True
        merged = []
        for r in runs:
            if merged and merged[-1][0] == r[0]: merged[-1][2] = r[2]
            else: merged.append(r)
        if len(merged) == len(runs): break
        runs = merged
    if rest is not None and any(r[0] != rest for r in runs):
        for i, r in enumerate(runs):
            if r[0] != rest: continue
            nb = [x for x in (runs[i - 1] if i else None, runs[i + 1] if i + 1 < len(runs) else None) if x is not None and x[0] != rest]
            nb = max(nb, key=lambda x: s[x[2]] - s[x[1]]) if nb else None
            if nb is not None and s[nb[2]] - s[nb[1]] > s[r[2]] - s[r[1]]:      # (the part has more of the line)
                r[0] = nb[0]
        merged = []
        for r in runs:
            if merged and merged[-1][0] == r[0]: merged[-1][2] = r[2]
            else: merged.append(r)
        runs = merged
    return runs, s


def compose(e, parts, profile):
    """(fix, note) for the composite e (its entry as found, BASE fields) from its parts (in writing order)."""
    from .build import edited
    from .paths import as_graph, path_geometry, rank
    from .profile import Profile
    w = e["strokeWidth"]
    P, _ = _points(e, w / 3)
    if not len(P):
        return None, "no centreline"
    tree, bb, tol = cKDTree(P), _box(P), TOL * w
    placed, rest_i, clouds = [], None, []
    for name, pe in parts:
        if name == "*":
            rest_i = len(placed); placed.append(("*", None, None)); continue
        Q, _ = _points(pe, w / 3)
        if not len(Q):
            return None, f"{name} has no centreline"
        clouds.append((len(placed), name, Q)); placed.append([name, pe, None])
    for (i, name, Q), (share, off) in zip(clouds, place_all(P, [q for _, _, q in clouds], w, tol)):
        if share < SIGN:
            return None, f"{name} not found in it"
        placed[i][2] = np.array(off)
    named = [i for i, q in enumerate(placed) if q[0] != "*"]
    trees = [cKDTree(_points(placed[i][1], w / 4)[0] + placed[i][2]) for i in named]
    rest_l = None if rest_i is None else len(named)                     # the rest's label
    lab = _labels(e, trees, w, rest_l)
    to_part = named + ([rest_i] if rest_i is not None else [])          # label -> index in placed
    # cut where a line passes from one part to another (away from its ends: a node parts them already)
    ops = []
    for k, (Q, l) in lab.items():
        runs, s = _runs(Q, l, w, rest_l)
        for r0, r1 in zip(runs, runs[1:]):
            i = r1[1]
            if s[i] < 0.75 * w or s[-1] - s[i] < 0.75 * w: continue
            ops.append({"op": "lift", "at": [int(round(Q[i][0])), int(round(Q[i][1]))]})
    fix = {"graph": ops} if ops else {}
    res = edited(e, fix, profile) if ops else e
    if res.get("graphProblems"):
        return None, "the lines could not be parted where the parts meet"
    # the edited lines, each to the part most of it lies along
    lab2 = _labels(res, trees, w, rest_l)
    def owner_of(Q, l):                          # the part with the most of the line, the rest's stretches given as above
        runs, s = _runs(Q, l, w, rest_l)
        length = {}
        for r in runs: length[r[0]] = length.get(r[0], 0) + s[r[2]] - s[r[1]] + 1e-9
        return to_part[max(length, key=length.get)]
    owner = {k: owner_of(Q, l) for k, (Q, l) in lab2.items()}
    pro = Profile(**{**profile.__dict__, "top_n": max(12, profile.top_n)})
    path, notes, starts, rests = [], [], [], []
    for i, (name, pe, off) in enumerate(placed):
        sub = {k: v for k, v in res["edges"].items() if owner[k] == i}
        if not sub:
            continue
        nodes = {k: v for k, v in res["nodes"].items() if any(k in (x["a"], x["b"]) for x in sub.values())}
        r = rank(as_graph(dict(nodes=nodes, edges=sub), w), None, profile=pro)
        if not r or not r["candidates"]:
            return None, f"{name if name != '*' else 'the rest'}: its lines can't be written"
        cands = [c["path"] for c in r["candidates"]]
        starts.append(len(path))
        if name == "*":
            rests.append(len(path)); path += cands[0]; continue
        # the part's own pen path, where it lies in the composite: the guess that draws most like it
        from .graph import split
        pedges = pe["edges"]
        if pe["chosen"].get("splits"):
            _, pedges, _, _ = split(pe["nodes"], pe["edges"], pe["chosen"]["splits"], pe["strokeWidth"])
        want = _seq([np.asarray(g, float) + off for g in path_geometry(pedges, pe["chosen"]["path"])], w)
        scored = []
        for c in cands:
            try: scored.append((_dtw(_seq(path_geometry(sub, c), w), want), c))
            except (KeyError, ValueError): pass
        if not scored:
            return None, f"{name}: no guess to compare"
        scored.sort(key=lambda x: x[0])
        if scored[0][0] > 1.5 * w: notes.append(f"{name} drawn only roughly as its own")
        path += scored[0][1]
    # a part that starts close to where the pen is: on from there in the same stroke (the rest may be turned round)
    fix["path"] = run_on(res["edges"], path, set(starts), w, turn=set(rests))
    return fix, ("; ".join(notes) or None)
