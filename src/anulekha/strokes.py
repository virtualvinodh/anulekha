"""
A stroke inventory of a font: its letters' pen paths cut into pieces, the pieces grouped by shape (where they are and
how big left out, which way they go kept), so a script's basic strokes show: stems, arches, loops, hooks.

Two settings, both the user's (no single right answer to "what is one stroke"):

- **level** (granularity), each adding cuts to the one before:
    0 pen strokes (cut only where the pen lifts),
    1 turn-backs (also where the pen goes back on itself: a retrace),
    2 corners (also where it turns sharply, CORNER degrees or more over a stroke width each way),
    3 up / down (also where the vertical movement reverses: the thesis's primitives, finalize's `strokes`).
- **threshold**: how alike two pieces must be to share a group: the pieces' shapes are compared as 16 points along
  each, centred and scaled (RMS distance; 0 the same shape, ~1.4 unrelated). Grouping is a tree (average linkage) over
  micro-groups of near-identical pieces, built once per level; a threshold only cuts it, so the browser regroups at once.

Also the **direction check**: a piece whose shape, run the other way, is common (ODD_MIN pieces at least, ODD_RATIO times
as many as run its way) is flagged: "runs the other way from 23 like it". Not an error by itself (a loop may rightly go
either way in different letters): something to look at.

    inventory(glyphs, level) -> {level, pieces, reps, tree, odd, ...}   (JSON-able; see the function)
"""
import math

import numpy as np
from scipy.cluster.hierarchy import linkage
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist

LEVELS = ("pen strokes", "turn-backs", "corners", "up / down")
K = 16                  # points per piece's shape
SHORT = 0.8             # stroke widths: a piece shorter than this joins the one before (or after)
BACK = 150              # degrees: a turn-back
CORNER = 75             # degrees: a corner (the analysis's SHARP_DEG)
MICRO = 0.06            # RMS: pieces this alike are one micro-group (the tree is built over these)
MAX_REPS = 3000         # micro-groups at most (MICRO grows until there are no more)
ODD_NEAR = 0.22         # RMS: "like it", for the direction check
ODD_MIN = 4             # pieces running the other way, at least,
ODD_RATIO = 3           # and this many times as many as run its way


def _strokes_of(e):
    """The pen strokes of an entry's chosen path as point arrays, and each one's up / down cuts (arc lengths)."""
    out = []
    for st in e.get("strokes") or []:
        prims = st.get("primitives") or []
        P, cuts = [], []
        for k, pr in enumerate(prims):
            Q = [list(p) for p in pr["points"]]
            if P and Q and Q[0] == P[-1]: Q = Q[1:]
            if P and k: cuts.append(len(P) - 1)
            P += Q
        if not P: continue
        P = np.asarray(P, float)
        arc = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] if len(P) > 1 else np.zeros(1)
        out.append((P, [float(arc[i]) for i in cuts]))
    return out


def _resample(P, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] == 0: return P[:1], d[:1]
    t = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])], t


def _turn_cuts(P, w, deg):
    """Arc lengths where the line turns deg or more over a stroke width each way (the sharpest of each run)."""
    if len(P) < 3: return []
    Q, t = _resample(P, w / 4)
    k = 4
    if len(Q) < 2 * k + 1: return []
    a = Q[k:-k] - Q[:-2 * k]
    b = Q[2 * k:] - Q[k:-k]
    na, nb = np.hypot(*a.T), np.hypot(*b.T)
    ok = (na > 0) & (nb > 0)
    c = np.full(len(a), 1.0)
    c[ok] = (a[ok] * b[ok]).sum(1) / (na[ok] * nb[ok])
    ang = np.degrees(np.arccos(np.clip(c, -1, 1)))
    out, i = [], 0
    while i < len(ang):
        if ang[i] >= deg:
            j = i
            while j + 1 < len(ang) and ang[j + 1] >= deg: j += 1
            m = i + int(np.argmax(ang[i:j + 1]))
            out.append(float(t[m + k]))
            i = j + 1
        else:
            i += 1
    return out


def cuts(P, updown, w, level, kinds=False):
    """Where a pen stroke is cut at a level (arc lengths, sorted; pieces shorter than SHORT·w joined). kinds: also why
    each cut is there, as [(s, kind)]: 1 a turn-back, 2 a corner, 3 up / down only (a smooth turn); found twice: the
    sharper."""
    L = float(np.hypot(*np.diff(P, axis=0).T).sum()) if len(P) > 1 else 0.0
    cs = []
    if level >= 1: cs += [(c, 1) for c in _turn_cuts(P, w, BACK)]
    if level >= 2: cs += [(c, 2) for c in _turn_cuts(P, w, CORNER)]
    if level >= 3: cs += [(c, 3) for c in updown]
    cs = sorted((c, k) for c, k in cs if 0 < c < L)
    out = []
    for c, k in cs:                                # (the same place found twice; pieces too short)
        if c < SHORT * w: continue
        if out and c - out[-1][0] < SHORT * w:
            out[-1][1] = min(out[-1][1], k)
            continue
        out.append([c, k])
    if out and L - out[-1][0] < SHORT * w: out.pop()
    return [tuple(x) for x in out] if kinds else [c for c, _ in out]


def _piece(P, a, b):
    """The part of the polyline P between arc lengths a and b."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    inside = P[(d > a) & (d < b)]
    at = lambda s: np.array([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])
    return np.vstack([at(a), inside, at(b)])


def shape(Q):
    """A piece's shape: K points along it, centred, scaled to an RMS radius of 1 (a dot: None)."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    if d[-1] == 0: return None
    t = np.linspace(0, d[-1], K)
    X = np.c_[np.interp(t, d, Q[:, 0]), np.interp(t, d, Q[:, 1])]
    X -= X.mean(0)
    r = math.sqrt(float((X ** 2).sum(1).mean())) or 1.0
    return X / r


def pieces(glyphs, level, progress=None):
    """Every piece of every glyph with a pen path: [{g, s (pen stroke), k (piece in it), pts, len, v (shape) or dot}].
    progress(done, total): now and then, by glyphs."""
    out = []
    for gi, (name, e) in enumerate(glyphs.items()):
        if progress and gi % 25 == 0: progress(gi, len(glyphs))
        w = e.get("strokeWidth") or 1
        for si, (P, ud) in enumerate(_strokes_of(e)):
            L = float(np.hypot(*np.diff(P, axis=0).T).sum()) if len(P) > 1 else 0.0
            if L < SHORT * w:                         # a dot (or a speck)
                out.append(dict(g=name, s=si, k=0, pts=[[int(round(P[0][0])), int(round(P[0][1]))]], len=0, w=w, v=None, why=0))
                continue
            ck = cuts(P, ud, w, level, kinds=True)
            cs, why = [0.0] + [c for c, _ in ck] + [L], [0] + [k for _, k in ck]
            for k, (a, b) in enumerate(zip(cs, cs[1:])):
                Q = _piece(P, a, b)
                R, _ = _resample(Q, w / 2)
                out.append(dict(g=name, s=si, k=k, pts=[[int(round(x)), int(round(y))] for x, y in R], len=round(b - a), w=w,
                                v=shape(Q), why=why[k]))
    return out


def inventory(glyphs, level, progress=None):
    """The inventory at a level: {level, pieces: [[glyph, stroke, piece, rep, [x, y, ...] (every half stroke width),
    length / stroke width, why it starts there: 0 a pen stroke's start, 1 a turn-back, 2 a corner, 3 up / down]],
    reps: [the piece standing for each micro-group], weight: [pieces in each], tree: [[a, b,
    distance]] (scipy's linkage over the micro-groups: a and b index micro-groups < n, merges n + i), odd: {piece index:
    [pieces like it running the other way, running its way]}, dots: [piece indices], micro}.
    progress(share 0..1, what): as it goes (the Strokes tab's bar)."""
    say = progress or (lambda f, what: None)
    ps = pieces(glyphs, level, lambda i, n: say(0.6 * i / max(n, 1), f"Cutting the pen paths into pieces: {i:,} of {n:,} letters"))
    say(0.6, f"Grouping {len(ps):,} pieces by shape")
    shapes = [i for i, p in enumerate(ps) if p["v"] is not None]
    dots = [i for i, p in enumerate(ps) if p["v"] is None]
    V = np.array([ps[i]["v"].ravel() for i in shapes]) if shapes else np.zeros((0, 2 * K))
    scale = math.sqrt(K)                              # (Euclidean over the K points = RMS × √K)
    # micro-groups: a piece and every piece within MICRO of it not yet taken (MICRO grows if there are too many)
    micro = MICRO
    tree = cKDTree(V) if len(V) else None
    while True:
        rep_of = np.full(len(V), -1)
        reps = []
        for i in range(len(V)):
            if i % 500 == 0: say(0.6 + 0.15 * i / max(len(V), 1), f"Grouping {len(ps):,} pieces by shape")
            if rep_of[i] >= 0: continue
            near = tree.query_ball_point(V[i], micro * scale)
            r = len(reps); reps.append(i)
            for j in near:
                if rep_of[j] < 0: rep_of[j] = r
        if len(reps) <= MAX_REPS: break
        micro *= 1.3
    weight = np.bincount(rep_of, minlength=len(reps)) if len(V) else np.zeros(0, int)
    R = V[reps] if reps else np.zeros((0, 2 * K))
    say(0.75, f"Comparing {len(reps):,} kinds of piece with each other")
    Z = linkage(pdist(R) / scale, method="average").tolist() if len(R) > 1 else []
    # the direction check: pieces like it running its way and the other way (counted over the micro-groups)
    odd = {}
    say(0.92, "Checking which way each piece runs")
    if len(R):
        rt = cKDTree(R)
        rev = np.array([ps[shapes[i]]["v"][::-1].ravel() for i in reps])
        for r in range(len(R)):
            same = int(sum(weight[j] for j in rt.query_ball_point(R[r], ODD_NEAR * scale)))
            other = int(sum(weight[j] for j in rt.query_ball_point(rev[r], ODD_NEAR * scale)))
            if other >= ODD_MIN and other >= ODD_RATIO * same:
                for i in np.nonzero(rep_of == r)[0]:
                    odd[shapes[i]] = [other, same]
    flat = lambda p: [c for xy in p["pts"] for c in xy]
    rep_index = {shapes[i]: int(rep_of[i]) for i in range(len(shapes))}
    return dict(level=level, levels=list(LEVELS), micro=round(micro, 3),
                pieces=[[p["g"], p["s"], p["k"], rep_index.get(i, -1), flat(p), round(p["len"] / p["w"], 1), p["why"]] for i, p in enumerate(ps)],
                reps=[shapes[i] for i in reps], weight=[int(x) for x in weight],
                tree=[[int(a), int(b), round(float(d), 4)] for a, b, d, _ in Z],
                odd={str(k): v for k, v in odd.items()}, dots=dots)
