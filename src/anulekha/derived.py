"""Derived glyphs: a glyph that is another one with more written on (Grantha aa from a, a ligature whose last
stroke runs on round), written as its base is, the extra ink where it joins.

Each glyph's analysis knows nothing of the others, so a derived glyph's cheapest walk often starts at the free
tip of what was added, the place the pen should finish. A derived glyph is linked to its base in the editor:
confirmed in the Derived tab (`find`, every glyph of the font, each with its `proposal`), or by hand (Derived from…,
with suggestions from `suggest`); it is then written by `derive`:

1. the base's centreline is laid on the glyph's (`fit`: shifted, then scaled within SCALE, as a designer may
   redraw the base narrower), and the base's pen path, as it is written now, with it;
2. where a stroke of the base starts or ends inside a line of the glyph that runs on through more of the base,
   the line is parted there (a `lift`), as the base lifts the pen there; where it runs on into ink the base
   doesn't have, it is left whole: the stroke runs on into it;
3. each stroke of the base is followed along the glyph's lines (`follow`: at each node the line that best
   explains the next stretch of the stroke);
4. the lines left over (what was added) are written where they join: run on from the end of a stroke, or
   written into its start, or as a loop where a stroke passes, else as strokes of their own after the stroke
   they touch.

The result is a fix ({graph?, path}), checked to be a walk that covers every line; else the guess that,
with the added ink left out, draws most like the base (a note says so)."""
import os
import unicodedata

import numpy as np
from scipy.spatial import cKDTree

from .composites import _points, _box, place, _seq, _dtw, TOL, NEAR, run_on

SCALE = (0.6, 1.5)      # the base's size in the glyph, each way
MATCH = 0.55            # share of the base's points that must lie on the glyph (after the fit) to suggest it
EXTRA = 0.02            # and of the glyph's points beyond the base, at least
END = 0.75              # stroke widths: a stroke's end this close to a node is at the node


def _base_fields(e):
    return dict(e, **e["base"]) if "base" in e else e


def fit(P, Q, w, start=None):
    """(share, s, t): Q (the base's points) laid on P (the glyph's) by x -> s·x + t (s: a scale each way, within
    SCALE), share = Q's points within TOL·w of P. Started from each corner and the centre of the two boxes
    lined up, and from composites.place's shift, each refined (nearest points, least squares each way).
    start: a shift to start from in place of the boxes' corners and centres."""
    tree, tol = cKDTree(P), TOL * w
    pb, qb = _box(P), _box(Q)
    _, off = place(tree, pb, Q, qb, tol)
    starts = [np.asarray(off, float)] + ([np.asarray(start, float)] if start is not None else [])
    for fx in (() if start is not None else (0, 0.5, 1)):
        for fy in (0, 0.5, 1):
            starts.append(np.array([pb[0] + fx * (pb[2] - pb[0]) - (qb[0] + fx * (qb[2] - qb[0])),
                                    pb[1] + fy * (pb[3] - pb[1]) - (qb[1] + fy * (qb[3] - qb[1]))]))
    c = Q.mean(0)
    best = None
    for t0 in starts:
        s, t = np.ones(2), t0.copy()                      # x -> (x - c)·s + c + t
        k60 = (len(Q) - 1) * 0.6; lo = int(k60); fr = k60 - lo
        for _ in range(15):
            X = (Q - c) * s + c + t
            d, i = tree.query(X)
            part = np.partition(d, (lo, min(lo + 1, len(d) - 1)))                 # (the 60th percentile)
            near = d < max(3 * tol, part[lo] + fr * (part[min(lo + 1, len(d) - 1)] - part[lo]))
            if near.sum() < 6: break
            Y, U = P[i[near]] - c, Q[near] - c
            um, ym = U.mean(0), Y.mean(0)                                         # least squares each way
            du = U - um
            vu = (du * du).sum(0)
            sk = np.where(vu > 0, (du * (Y - ym)).sum(0) / np.where(vu > 0, vu, 1), 1.0)
            s_old, t_old = s, t
            s = np.where(vu > 0, sk, s)
            t = np.where(vu > 0, ym - s * um, t)          # (fitted with the unclipped scale, as before)
            s = np.clip(s, *SCALE)
            if np.abs(s - s_old).max() < 1e-4 and np.abs(t - t_old).max() < 1e-3 * w: break
        X = (Q - c) * s + c + t
        d = tree.query(X)[0]
        sh = float((d < tol).mean())
        key = (round(sh, 3), -float(np.mean(np.minimum(d, 3 * tol))))
        if best is None or key > best[0]: best = (key, sh, s.copy(), t.copy())
    _, sh, s, t = best
    return sh, s, t - c * s + c       # x -> s·x + t'


def _apply(X, s, t):
    return np.asarray(X, float) * s + t


def _proj(Pe, x):
    """Distance from x to the polyline Pe and the arc length there."""
    A, B = Pe[:-1], Pe[1:]
    AB = B - A; L2 = (AB ** 2).sum(1); L2[L2 == 0] = 1e-9
    u = np.clip(((x - A) * AB).sum(1) / L2, 0, 1)
    Q = A + AB * u[:, None]
    d = np.hypot(*(Q - x).T)
    k = int(np.argmin(d))
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(Pe, axis=0).T))]
    return float(d[k]), float(seg[k] + u[k] * np.sqrt(L2[k]))


def _resample(P, step):
    P = np.asarray(P, float)
    if len(P) < 2: return P
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] == 0: return P[:1]
    t = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


class _G:
    """The glyph's lines, for following a stroke along them."""
    def __init__(self, nodes, edges):
        self.nodes, self.edges = nodes, edges
        self.pts = {k: np.asarray(v["points"], float) for k, v in edges.items()}
        self.at = {}
        for k, v in edges.items():
            self.at.setdefault(v["a"], []).append((k, "+"))
            self.at.setdefault(v["b"], []).append((k, "-"))
        self.npos = {k: np.array([v["x"], v["y"]], float) for k, v in nodes.items()}

    def line(self, ref):
        P = self.pts[ref[:-1]]
        return P if ref[-1] == "+" else P[::-1]

    def ends(self, ref):
        e = self.edges[ref[:-1]]
        return (e["a"], e["b"]) if ref[-1] == "+" else (e["b"], e["a"])

    def nearest_edge(self, x):
        best = None
        for k, P in self.pts.items():
            d, s = _proj(P, x) if len(P) > 1 else (float(np.hypot(*(P[0] - x))), 0.0)
            if best is None or d < best[0]: best = (d, k, s)
        return best


def follow(G, S, w, used=None, again=0.5, reach=None, first=False, tail=True):
    """The glyph's lines along the stroke S (points, every w/4): a list of refs, or None. used: lines written by
    the strokes before (going over one again costs again·w: a retrace, only where the stroke does; a model
    that means to go back over a line, taught.py, makes it cheap). reach: how near S[0] a node must be to start
    there (END·w); first: where a line ends along S, the first pass near its end, not the nearest (a stroke that
    passes a node twice, out along B's middle bar and back). tail False: a stroke whose rest is shorter than half
    the line it came along doesn't turn back down that line (the last bit of a model laid a little past the end)."""
    used = set() if used is None else used
    if len(S) < 2 or np.hypot(*(S[-1] - S[0])) < 0.5 * w and len(S) < 8:
        # a dot or a speck: the line nearest it
        d, k, _ = G.nearest_edge(S[len(S) // 2])
        return [k + "+"] if d < 2 * w else None
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
    # where it starts: the node nearest S[0] if within END, else the end of the line S[0] lies on behind it
    # (the stroke takes in that part of the line: ink the base doesn't have)
    nid = min(G.npos, key=lambda n: np.hypot(*(G.npos[n] - S[0])))
    if np.hypot(*(G.npos[nid] - S[0])) > (END * w if reach is None else reach):
        d, k, s0 = G.nearest_edge(S[0])
        ahead = S[min(len(S) - 1, int(np.searchsorted(arc, arc[0] + 1.5 * w)))]
        nid = G.edges[k]["a"] if _proj(G.pts[k], ahead)[1] >= s0 else G.edges[k]["b"]
    i, path, node, mine = 0, [], nid, set()
    for _ in range(4 * len(G.edges) + 4):
        rem = arc[-1] - arc[i]
        if rem < END * w:
            break
        best = None
        for k, sign in G.at.get(node, []):
            ref = k + sign
            Pe = G.line(ref)
            Le = float(np.sum(np.hypot(*np.diff(Pe, axis=0).T))) if len(Pe) > 1 else 0.0
            j = int(np.searchsorted(arc, arc[i] + min(Le, rem)))
            win = S[i:max(j, i + 2)]
            score = float(np.mean([_proj(Pe, x)[0] for x in win])) if len(Pe) > 1 else 9 * w
            # a loop (a line from a node back to it): both ways round leave this node and lie on the same points, so
            # the distance can't tell them apart (it was left to rounding: ஆ derived from அ went round a loop the
            # other way about half the time, 2026-12-11); the way the stroke goes round is in its order along the line
            if len(Pe) > 2 and G.edges[k]["a"] == G.edges[k]["b"] and len(win) > 2:
                # which way the stroke enters it: the first half of the stretch (a base that fits the glyph less well
                # may go round only part of it and come back), its points on the loop (not past it)
                pr = np.array([_proj(Pe, x) for x in win[:max(3, len(win) // 2)]])
                Lp = float(np.sum(np.hypot(*np.diff(Pe, axis=0).T)))
                on = pr[:, 0] < 0.75 * w
                steps = np.diff(pr[:, 1])[on[:-1] & on[1:]]
                steps = steps[np.abs(steps) < Lp / 2]          # (not the jump where the loop closes)
                if steps.size and steps.sum() < -0.125 * Lp: score += w
            if k in used or k in mine: score += again * w
            if path and k == path[-1][:-1]: score += again * w
            # where along S the line ends: the nearest point of S from half the line on; a line running on past
            # S's end (into ink the base doesn't have) ends the stroke
            lo = int(np.searchsorted(arc, arc[i] + 0.5 * min(Le, rem)))
            hi = int(np.searchsorted(arc, arc[i] + 1.5 * Le + 2 * w))
            seg = S[lo:max(hi, lo + 1)]
            dd = np.hypot(*(seg - Pe[-1]).T)
            if first and len(seg):
                k2 = lo + int(np.argmax(dd <= dd.min() + w))
            else:
                k2 = lo + int(np.argmin(dd)) if len(seg) else len(S) - 1
            if (not len(seg) or dd.min() > 1.5 * w) and Le >= rem: k2 = len(S) - 1
            if best is None or score < best[0]: best = (score, ref, k2)
        if best is None or best[0] > 1.5 * w:
            return None
        score, ref, k2 = best
        if not tail and path and ref[:-1] == path[-1][:-1] and ref != path[-1]:
            Pb = G.line(path[-1])
            if rem < 0.5 * float(np.sum(np.hypot(*np.diff(Pb, axis=0).T))): break
        path.append(ref); mine.add(ref[:-1])
        node = G.ends(ref)[1]
        i = max(k2, min(len(S) - 1, i + 1))
    return path or None


def derive(e, b, profile):
    """(fix, note) for the glyph e (its entry as found, BASE fields) written as its base b (an entry with its
    chosen path, as written now); fix None when it can't be done."""
    from .build import edited
    from .paths import path_geometry, rank, as_graph
    from .profile import Profile
    w = e["strokeWidth"]
    P, _ = _points(e, w / 3)
    if not len(P): return None, "no centreline"
    try:
        bgeo = path_geometry(b["edges"], b["chosen"]["path"])
    except (KeyError, ValueError) as ex:
        return None, f"its base's path can't be read ({ex})"
    Q = np.concatenate([np.asarray(g, float) for g in bgeo])
    share, s, t = fit(P, _resample(Q, w / 3), w)
    if share < 0.4:
        return None, f"the base is not found in it ({round(100 * share)} % on its lines)"
    strokes = [_resample(_apply(g, s, t), w / 4) for g in bgeo]
    on_base = cKDTree(np.concatenate(strokes))

    def walk(res):
        G = _G(res["nodes"], res["edges"])
        out, used = [], set()
        for S in strokes:
            refs = follow(G, S, w, used)
            if refs is None: return None, G
            out.append(refs); used |= {r[:-1] for r in refs}
        return out, G

    # 2. part the lines where a stroke of the base starts or ends inside a line that runs on through more of the base
    G0 = _G(e["nodes"], e["edges"])
    ops = []
    for S in strokes:
        if len(S) < 2: continue
        for x, inward in ((S[0], S[1] - S[0]), (S[-1], S[-2] - S[-1])):
            if min(np.hypot(*(p - x)) for p in G0.npos.values()) < END * w: continue
            d, k, sx = G0.nearest_edge(x)
            if d > 1.5 * w: continue
            Pe = G0.pts[k]
            # the line's other side from x: on the base (another stroke goes on there) -> part it here
            v = inward / (np.hypot(*inward) or 1)
            beyond = x - v * 1.5 * w
            if on_base.query(beyond)[0] < 0.6 * w:
                ops.append({"op": "lift", "at": [int(round(x[0])), int(round(x[1]))]})
    fix = {"graph": ops} if ops else {}
    res = edited(e, fix, profile) if ops else e
    if res.get("graphProblems"):
        res, fix, ops = e, {}, []
    base_path, G = walk(res)
    note = None
    if base_path is not None:
        path = _attach(G, base_path, w, profile)
        if path is not None:
            # what is added, starting close to where the pen is (back along what is written): on in the same stroke
            added = set(range(len(base_path), len(path)))
            path = run_on(res["edges"], path, added, w, turn=added)
            try:
                path_geometry(res["edges"], path)
                return dict(fix, path=path), None
            except ValueError as ex:
                note = str(ex)
    # 5. else: the guess that writes the base first (the least of the added ink before the base is done), and of those
    # the one that, without the added ink, draws most like the base
    pro = Profile(**{**profile.__dict__, "top_n": max(40, profile.top_n)})
    r = rank(as_graph(dict(nodes=e["nodes"], edges=e["edges"]), w), None, profile=pro)
    want = _seq(strokes, w)
    best = None
    for c in (r or {}).get("candidates", []):
        seq = _seq(path_geometry(e["edges"], c["path"]), w)
        keep = on_base.query(seq)[0] < NEAR * w
        if keep.sum() < 3: continue
        last = np.flatnonzero(keep)[-1]
        early = round(float((~keep[:last]).sum()) / max(1, int((~keep).sum())), 1) if (~keep).any() else 0.0
        dd = _dtw(seq[keep], want)
        if best is None or (early, dd) < best[0]: best = ((early, dd), c["path"])
    if best is None:
        return None, "it could not be written as its base"
    return {"path": best[1]}, "written only roughly as its base" + (f" ({note})" if note else "")


def _attach(G, path, w, profile):
    """The base's strokes on the glyph's lines (path), then the lines left over: always after the whole base (the
    point of a derived glyph: the base written as it is, then what is added; the owner, 2026-12-09). Each piece of them
    runs on from the end of the last stroke where it can, else is its strokes of its own, starting where it touches the
    base if it can; pieces in the order of the base stroke they touch."""
    from .paths import as_graph, rank
    from .profile import Profile
    path = [list(st) for st in path]
    used = {r[:-1] for st in path for r in st}
    left = [k for k in G.edges if k not in used]
    if not left:
        return path
    # the lines left over, in pieces that hang together
    pieces, seen = [], set()
    for k in left:
        if k in seen: continue
        comp, todo = set(), [k]
        while todo:
            x = todo.pop()
            if x in comp: continue
            comp.add(x)
            for n in (G.edges[x]["a"], G.edges[x]["b"]):
                todo += [y for y, _ in G.at.get(n, []) if y in left and y not in comp]
        seen |= comp; pieces.append(comp)
    nb = len(path)
    def first_touch(comp):
        nodes = {G.edges[k][x] for k in comp for x in ("a", "b")}
        return min([i for i in range(nb) if any(n in nodes for ref in path[i] for n in G.ends(ref))] or [nb])
    pieces.sort(key=first_touch)
    pro = Profile(**{**profile.__dict__, "top_n": max(12, profile.top_n)})
    for comp in pieces:
        sub = {k: G.edges[k] for k in comp}
        nodes = {n: G.nodes[n] for k in comp for n in (G.edges[k]["a"], G.edges[k]["b"])}
        r = rank(as_graph(dict(nodes=nodes, edges=sub), w), None, profile=pro)
        cands = [c["path"] for c in (r or {}).get("candidates", [])]
        if not cands: return None
        end = G.ends(path[-1][-1])[1]
        # run on from the end of the last stroke (the pen is there)
        c = next((c[0] for c in cands if len(c) == 1 and G.ends(c[0][0])[0] == end), None)
        if c: path[-1] += c; continue
        # strokes of their own after it, starting where they touch the base if they can
        touch = {G.edges[k][x] for k in comp for x in ("a", "b")} & ({n for st in path for ref in st for n in G.ends(ref)})
        c = next((c for c in cands if G.ends(c[0][0])[0] in touch), cands[0])
        path += [list(st) for st in c]
    return path


def suggest(glyphs, name, limit=12):
    """The glyphs whose shape lies in name's (laid on it, scaled within SCALE each way), best first:
    [{base, share, extra, scale}]. Every glyph with a centreline and less of it, of the same script where both
    have a character, compared coarsely (points a stroke width apart), the best again finely; scored by
    share × (1 − extra) × a cost for being scaled (a base redrawn much narrower ranks lower)."""
    from .composites import _script
    have = {n: _base_fields(e) for n, e in glyphs.items() if (e.get("base") or e).get("edges")}
    if name not in have: return []
    e = have[name]; w = e["strokeWidth"]
    common = ("Zyyy", "Zinh", "Zzzz", None)
    sc = _script(e)

    def measure(P, Q):
        share, s, t = fit(P, Q, w)
        # what is written on: the glyph's points away from the base, or its centreline beyond the base's (a loop
        # added close beside a line lies within NEAR of it)
        extra = max(float((cKDTree(_apply(Q, s, t)).query(P)[0] > NEAR * w).mean()), 1 - len(Q) * float(np.mean(s)) / len(P))
        return share, extra, s, share * (1 - extra) * float(np.exp(-2 * np.abs(np.log(s)).sum()))

    P1, _ = _points(e, w)
    if len(P1) < 4: return []
    bb = _box(P1); W, H = bb[2] - bb[0], bb[3] - bb[1]
    rough = []
    for n, b in have.items():
        if n == name: continue
        if sc not in common and _script(b) not in common and _script(b) != sc: continue
        Q1, _ = _points(b, w)
        if len(Q1) < 3 or len(Q1) > 1.1 * len(P1): continue
        qb = _box(Q1)
        if qb[2] - qb[0] > W / SCALE[0] + w or qb[3] - qb[1] > H / SCALE[0] + w: continue
        share, extra, s, score = measure(P1, Q1)
        if share >= MATCH: rough.append((score, n))
    rough.sort(reverse=True)
    P, _ = _points(e, w / 3)
    out = []
    for _, n in rough[:3 * limit]:
        Q, _ = _points(have[n], w / 3)
        share, extra, s, score = measure(P, Q)
        if share < MATCH or extra < EXTRA: continue                     # (nothing written on: the same shape)
        out.append(dict(base=n, share=round(share, 3), extra=round(extra, 3), scale=[round(float(v), 2) for v in s], score=round(score, 3)))
    out.sort(key=lambda x: (-x["score"], x["base"]))
    return out[:limit]


QUICK = 0.5             # a pair is looked at closely when this share of the base lies on the glyph, only shifted
COVERS = 0.5            # a base found by itself must be at least this share of the glyph (less: a stem in a letter)
FOUND = 0.45            # and score (as suggest's) at least this
KEEP = 8                # pairs fitted per glyph, at most (the best shifted)
ON = 0.9                # found by itself, the base lies on the glyph by this share at least,
SIZE = 1.2              # scaled at most this much either way (searched for by hand: suggest's looser limits)


def find(glyphs, skip=(), progress=None, scripts=None, part=None):
    """Every glyph that is another with more written on, its best base: [{glyph, base, share, extra, scale,
    score, others}], best first. Like suggest, for every glyph at once: each pair first only shifted (the two
    boxes' corners and centres lined up; the glyph's distance from its centreline looked up on a grid, every
    candidate together), up to KEEP pairs per glyph on it by QUICK fitted as suggest fits them, the best three
    of those again finely; kept when the base is COVERS of the glyph and scores FOUND. skip: glyphs not to
    look into (linked already). scripts: {glyph: [its scripts]} (scripts.glyph_info: a glyph without a
    character has those it is reached from), else a glyph's character's; a pair is compared when they share
    one, or either is Common, Inherited, Internal or has none. part: (i, n): only every n-th glyph from the i-th
    (find_all's workers: the same results, shared out). Then `proposal` for each."""
    from scipy.ndimage import distance_transform_edt
    from .composites import _script
    have = {n: _base_fields(e) for n, e in glyphs.items() if (e.get("base") or e).get("edges")}
    if not have: return []
    W = float(np.median([e["strokeWidth"] for e in have.values()]))
    pts = {n: _points(e, W)[0] for n, e in have.items()}
    names = sorted(n for n, P in pts.items() if len(P) >= 4)
    if not names: return []
    cnt = np.array([len(pts[n]) for n in names])
    own = np.repeat(np.arange(len(names)), cnt)
    allQ = np.concatenate([pts[n] for n in names])
    box = np.array([_box(pts[n]) for n in names])
    scr = [set((scripts or {}).get(n) or [_script(have[n])]) for n in names]
    free = np.array([bool(S & {"Zyyy", "Zinh", "Zzzz", None, "Common", "Inherited", "Internal"}) for S in scr])
    allS = sorted({x for S in scr for x in S if x})
    bits = np.array([sum(1 << allS.index(x) for x in S if x) for S in scr], dtype=object)
    bw, bh = box[:, 2] - box[:, 0], box[:, 3] - box[:, 1]
    tol, r = TOL * W, W / 2
    out = []
    for gi, n in enumerate(names):
        if progress: progress(gi, len(names))
        if n in skip or (part and gi % part[1] != part[0]): continue
        P = pts[n]; pb = box[gi]
        ok = (cnt >= 0.35 * cnt[gi]) & (cnt <= 0.97 * cnt[gi])
        ok &= free | free[gi] | np.array([(b & bits[gi]) != 0 for b in bits])
        ok &= (bw <= bw[gi] / SCALE[0] + W) & (bh <= bh[gi] / SCALE[0] + W)
        ok[gi] = False
        if not ok.any(): continue
        # the glyph's distance from its centreline, on a grid r apart reaching 2·tol past its box
        o = pb[:2] - 2 * tol
        shape = np.ceil((pb[2:] - pb[:2] + 4 * tol) / r).astype(int) + 1
        grid = np.ones(shape[::-1], bool)
        ij = np.clip(np.round((P - o) / r).astype(int), 0, shape - 1)
        grid[ij[:, 1], ij[:, 0]] = False
        dist = distance_transform_edt(grid) * r
        sel = ok[own]; Q = allQ[sel]; qo = own[sel]
        quick = np.zeros(len(names)); shift = np.zeros((len(names), 2))
        for fx in (0, 0.5, 1):
            for fy in (0, 0.5, 1):
                T = np.c_[pb[0] + fx * bw[gi] - (box[:, 0] + fx * bw), pb[1] + fy * bh[gi] - (box[:, 1] + fy * bh)]
                X = np.round((Q + T[qo] - o) / r).astype(int)
                inside = (X[:, 0] >= 0) & (X[:, 1] >= 0) & (X[:, 0] < shape[0]) & (X[:, 1] < shape[1])
                near = np.zeros(len(X), bool)
                near[inside] = dist[X[inside, 1], X[inside, 0]] < 1.5 * tol
                q = np.bincount(qo, near, len(names)) / np.maximum(cnt, 1)
                better = q > quick
                quick[better], shift[better] = q[better], T[better]
        quick[~ok] = 0
        cands = [k for k in np.argsort(-quick)[:KEEP] if quick[k] >= QUICK]
        if not cands: continue
        scored = []
        for k in cands:
            m = names[k]
            share, s, t = fit(P, pts[m], W, start=shift[k])
            if share < MATCH: continue
            extra = max(float((cKDTree(_apply(pts[m], s, t)).query(P)[0] > NEAR * W).mean()), 1 - len(pts[m]) * float(np.mean(s)) / len(P))
            score = share * (1 - extra) * float(np.exp(-2 * np.abs(np.log(s)).sum()))
            if extra >= EXTRA and 1 - extra >= COVERS: scored.append((score, m))
        scored.sort(reverse=True)
        if not scored: continue
        w = have[n]["strokeWidth"]; Pf, _ = _points(have[n], w / 3)
        fine = []
        for _, m in scored[:3]:
            Qf, _ = _points(have[m], w / 3)
            share, s, t = fit(Pf, Qf, w)
            extra = max(float((cKDTree(_apply(Qf, s, t)).query(Pf)[0] > NEAR * w).mean()), 1 - len(Qf) * float(np.mean(s)) / len(Pf))
            score = share * (1 - extra) * float(np.exp(-2 * np.abs(np.log(s)).sum()))
            if share >= ON and np.all(np.abs(np.log(s)) <= np.log(SIZE)) and extra >= EXTRA and 1 - extra >= COVERS and score >= FOUND:
                fine.append(dict(base=m, share=round(share, 3), extra=round(extra, 3), scale=[round(float(v), 2) for v in s], score=round(score, 3)))
        if not fine: continue
        fine.sort(key=lambda x: -x["score"])
        out.append(dict(glyph=n, **fine[0], others=[f["base"] for f in fine[1:]]))
    out.sort(key=lambda f: (-f["score"], f["glyph"]))
    return out


def strokes_of(e, path):
    """A path's strokes as point lists (whole numbers, about a quarter stroke width apart), as the editor's
    Derived tab draws them."""
    from .paths import path_geometry
    gap, out = e["strokeWidth"] / 4, []
    for P in path_geometry(e["edges"], path):
        Q = [P[0]]
        for p in P[1:-1]:
            if np.hypot(p[0] - Q[-1][0], p[1] - Q[-1][1]) >= gap: Q.append(p)
        if len(P) > 1: Q.append(P[-1])
        out.append([[round(x), round(y)] for x, y in Q])
    return out


def same_path(A, B, w):
    """Two paths' geometries (stroke point lists) drawn alike: as many strokes, each starting within w of the
    other's and running along it (mean distance in order < w / 2)."""
    if len(A) != len(B): return False
    for P, Q in zip(A, B):
        P, Q = np.asarray(P, float), np.asarray(Q, float)
        if np.hypot(*(P[0] - Q[0])) > w: return False
        if _dtw(_seq([P]), _seq([Q])) > w / 2: return False
    return True


def proposal(glyphs, f, profile):
    """What linking f["glyph"] to f["base"] would write: f with strokes (the derived path's), now (the glyph's
    path as it is), same (drawn alike), note (derive's, or why it could not)."""
    from .build import edited
    from .paths import finalize
    e, b = _base_fields(glyphs[f["glyph"]]), glyphs[f["base"]]
    w = e["strokeWidth"]
    now = glyphs[f["glyph"]]
    out = dict(f, now=strokes_of(now, now["chosen"]["path"]))
    try:
        fix, note = derive(e, b, profile)
        if fix is None: return dict(out, strokes=None, same=False, note=f"not derived: {note}")
        r = edited(dict(e), fix, profile)
        chosen, _, _ = finalize(r, fix, profile=profile)
        S = strokes_of(r, chosen["path"])
    except Exception as ex:
        return dict(out, strokes=None, same=False, note=f"not derived: {type(ex).__name__}: {ex}")
    return dict(out, strokes=S, same=same_path(S, out["now"], w), **({"note": note} if note else {}))


def proposed(glyphs, f, profile):
    """A derived glyph found, with what linking it would write, from the paths as they are (nowPath, basePath: the
    editor asks again for one whose paths have changed since)."""
    f = {k: v for k, v in f.items() if k not in ("strokes", "same", "note", "nowPath", "basePath")}
    return dict({k: v for k, v in proposal(glyphs, f, profile).items() if k != "now"}, nowPath=glyphs[f["glyph"]]["chosen"]["path"],
                basePath=glyphs[f["base"]]["chosen"]["path"])


# ---------------------------------------------------------------- the whole search, shared out over processes
# The Derived tab's search (find, then proposed for each pair found) is the slowest of the three finders: on a font of
# ~1,000 glyphs ~50 s comparing and ~2 min working out ~800 proposals in one process. find_all shares both out over a
# pool of processes: the comparing by every n-th glyph (find's part), the proposals a few pairs at a time.
FIND_WORKERS, PROPOSE_BATCH = 8, 6
_W = {}


def _winit(glyphs, scripts, profile):
    _W.update(glyphs=glyphs, scripts=scripts, profile=profile)


def _wfind(i, n):
    return find(_W["glyphs"], scripts=_W["scripts"], part=(i, n))


def _wpropose(fs):
    return [proposed(_W["glyphs"], f, _W["profile"]) for f in fs]


def _order(out):
    out.sort(key=lambda f: (-f["score"], f["glyph"]))
    return out


def find_all(glyphs, profile, scripts=None, progress=None, workers=None):
    """find and a proposal for each pair found, as the Derived tab shows them, shared out over processes (workers: how
    many; 1: here, one after another). progress(what, done, total): what is "compare" (done / total: glyphs) or
    "propose" (pairs)."""
    import concurrent.futures as cf
    import multiprocessing as mp
    tell = progress or (lambda *a: None)
    workers = workers or max(1, min(FIND_WORKERS, (os.cpu_count() or 2) - 1))
    if workers < 2:
        found = find(glyphs, scripts=scripts, progress=lambda i, n: tell("compare", i, n))
        out = []
        for i, f in enumerate(found):
            tell("propose", i, len(found))
            out.append(proposed(glyphs, f, profile))
        return out
    total = len(glyphs)
    with cf.ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn"), initializer=_winit,
                                initargs=(glyphs, scripts, profile)) as pool:
        n = 4 * workers                               # (more parts than workers: the slow ones even out)
        tell("compare", 0, total)
        found = []
        for k, fu in enumerate(cf.as_completed([pool.submit(_wfind, i, n) for i in range(n)])):
            found += fu.result()
            tell("compare", round(total * (k + 1) / n), total)
        _order(found)
        batches = [found[i:i + PROPOSE_BATCH] for i in range(0, len(found), PROPOSE_BATCH)]
        futs = {pool.submit(_wpropose, b): i for i, b in enumerate(batches)}
        got, done = [None] * len(batches), 0
        tell("propose", 0, len(found))
        for fu in cf.as_completed(futs):
            got[futs[fu]] = fu.result()
            done += len(got[futs[fu]])
            tell("propose", done, len(found))
    return [p for b in got for p in b]


# ---------------------------------------------------------------- related by name: what Confirm all may take
def _cp(glyphs, n):
    e = glyphs.get(n) or glyphs.get(n.split(".")[0]) or {}
    return e.get("cp")


def _stem(word):
    """A letter's name without its inherent vowel (kha -> kh, DDHA -> DDH; a stays a)."""
    w = word.lower()
    return w[:-1] if len(w) > 1 and w.endswith("a") else w


def kin(glyphs, g, b):
    """Is g named as b with more (shapes aside)? The same glyph's forms (ha.flat, ha), a character made of b's and a
    mark (Ï, I), or a name that grows out of b's (aa from a, khii from kha, DDHA from DDA). Shapes alone can match
    different letters (gha in pa); a person should look at those one by one."""
    gs, bs = g.split(".")[0], b.split(".")[0]
    if gs == bs:
        return True
    cg, cb = _cp(glyphs, g), _cp(glyphs, b)
    if cg is not None and cb is not None:
        dec = unicodedata.normalize("NFD", chr(cg))
        if len(dec) > 1 and dec.startswith(unicodedata.normalize("NFD", chr(cb))):
            return True
        ng, nb = unicodedata.name(chr(cg), "").split(), unicodedata.name(chr(cb), "").split()
        if ng and nb and ng[:-1] == nb[:-1]:
            return ng[-1] != nb[-1] and ng[-1].lower().startswith(_stem(nb[-1]))
    return _grows(gs.split("_"), bs.split("_"))


def _grows(tg, tb):
    """Name parts (a_b_gran): b's, then more (sha_virama from sha), or the same but the last grown (khii from kha,
    k_t_vii from k_t_va); a shared ending (the script's tag) left out."""
    while len(tg) > 1 and len(tb) > 1 and tg[-1] == tb[-1]:
        tg, tb = tg[:-1], tb[:-1]
    if len(tb) < len(tg):
        return tg[:len(tb)] == tb
    return (len(tg) == len(tb) and tg[:-1] == tb[:-1] and tg[-1] != tb[-1]
            and tg[-1].lower().startswith(_stem(tb[-1])))
