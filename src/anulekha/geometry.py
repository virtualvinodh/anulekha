"""
Outline -> centreline graph. The glyph's outline (any font fontTools reads) is flattened,
filled nonzero-winding into a raster, thinned (Zhang-Suen), spurs and staircases pruned,
pinholes filled, and the skeleton turned into a graph of nodes (ends, junctions, dots, corners)
and edges (smoothed polylines in font units), with the median stroke width.

Sharp turns are kept: a pointed apex that thinned into a junction with a short spur becomes one
corner at the spur's tip, and wherever the centreline turns sharply (SHARP_DEG, concentrated: not
a tight curve) it is cut at a corner node, placed where the two arms' lines meet; each piece is
smoothed on its own, so the corner stays sharp. The cut edges' first pieces keep their ids, the
others get new ones after the last ("parts": {edge id: [ids in order]}). Lines run straight into
junctions (thinning bends them there), and a junction moves to where they meet. docs/CORRECTIONS.md
lists every correction, with its numbers and what it was measured to do.

    build_graph(glyphset, gname, chain) -> {"nodes", "edges", "width", "merged", "parts"} | None
    outline(glyphset, gname, transform) -> contours (lists of points)
    fill(contours, frame)               -> a nonzero-winding raster
    t_compose / t_inverse / t_apply / t_close, IDENT: affine transforms (xx, xy, yx, yy, dx, dy)
    outline_hash(font, gname)           -> a short hash of a TrueType glyph's points (for caches)

`chain` = [(glyph, transform), ...], the glyphs this one is built from (last = itself): each
edge gets the build level of the first glyph in the chain whose outline covers it.
"""
import hashlib
import math

import numpy as np
from fontTools.pens.basePen import BasePen
from scipy import ndimage


PX = 0.25                       # raster pixels per font unit
BRIDGE = 1.5                    # merge junctions joined by an edge shorter than this x stroke width
SPUR = 60                       # font units: thinning spurs shorter than this are dropped
STUB = 0.75                     # end edges shorter than this x stroke width are dropped after merging
PINHOLE = 120                   # raster pixels (about 44 x 44 units): holes smaller than this are filled
SHARP_DEG = 75                  # turning over +-1.5 stroke widths above this = sharp corner, if the turn is
CORNER_TIGHT = 0.45             # ... this much of it within +-0.5 widths (concentrated, not a tight curve)
CORNER_SPREAD = 0.75            # ... and this much of what it turns over +-3 widths (a curve keeps turning)
CORNER_END = 1.0                # x stroke width: no corner this near an edge's end (a junction's business)
CORNER_ARM = (0.75, 2.0)        # x stroke width: each arm's line fitted over this stretch from the corner
                                # (the thinned centreline rounds a corner within it); the corner is where
                                # the two lines meet, if that is within CORNER_MOVE widths, else as far
                                # towards it as stays CORNER_DEPTH widths inside the ink (a blunt point)
CORNER_MOVE = 1.5
CORNER_DEPTH = 0.4
JUNCTION_ARM = (0.75, 2.0)      # x stroke width: at a junction each line's direction is fitted this far out
JUNCTION_MOVE = 1.0             # (thinning bends it nearer in) and runs straight in over the first part; the
JUNCTION_MEET = 0.25            # junction moves (at most JUNCTION_MOVE widths) to where the lines best meet,
                                # if they meet that cleanly (RMS distance, widths) and it stays in the ink
JUNCTION_STRAIGHT = 0.06        # widths: a line this close to its fitted line (RMS) is straight there; a
                                # curved one keeps its curve (only eased onto the junction if it moves)
STRAIGHTEN = True               # straighten the lines into junctions (False: as thinning leaves them)
JUNCTION_LOG = None             # a list to append measurements to (for checking), or None
APEX_SPUR = 1.5                 # a spur shorter than this x stroke width at a junction ...
APEX_DEG = 100                  # ... whose other two edges leave it less than this far apart ...
APEX_AIM = 35                   # ... pointing within this of straight out between them: a pointed apex
DOT = 1.0                       # a piece of ink whose centreline is shorter than this x stroke width is a dot
SPECK = 0.3                     # ... unless its radius is under this x stroke width (a speck, not ink)
ROUND = 0.6                     # ... and it fills this much of its bounding box (round 0.79, square 1; a dash's L-shaped corner ~0.5 is not a dot)
N8 = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]   # clockwise ring


# ---------------------------------------------------------------- affine transforms
# (xx, xy, yx, yy, dx, dy) as in the UFO: x' = xx*x + yx*y + dx, y' = xy*x + yy*y + dy

IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def t_compose(a, b):
    """a after b."""
    axx, axy, ayx, ayy, adx, ady = a
    bxx, bxy, byx, byy, bdx, bdy = b
    return (axx * bxx + ayx * bxy, axy * bxx + ayy * bxy,
            axx * byx + ayx * byy, axy * byx + ayy * byy,
            axx * bdx + ayx * bdy + adx, axy * bdx + ayy * bdy + ady)


def t_inverse(t):
    xx, xy, yx, yy, dx, dy = t
    det = xx * yy - xy * yx
    ixx, ixy, iyx, iyy = yy / det, -xy / det, -yx / det, xx / det
    return (ixx, ixy, iyx, iyy, -(ixx * dx + iyx * dy), -(ixy * dx + iyy * dy))


def t_apply(t, p):
    xx, xy, yx, yy, dx, dy = t
    return (xx * p[0] + yx * p[1] + dx, xy * p[0] + yy * p[1] + dy)


def t_close(a, b):
    return all(abs(u - v) < 0.003 for u, v in zip(a[:4], b[:4])) and abs(a[4] - b[4]) < 1.5 and abs(a[5] - b[5]) < 1.5


# ---------------------------------------------------------------- raster + centreline

class FlattenPen(BasePen):
    def __init__(self, glyphset, transform=IDENT):
        super().__init__(glyphset)
        self.contours, self.cur, self.t = [], [], transform

    def _moveTo(self, p): self.cur = [t_apply(self.t, p)]
    def _lineTo(self, p): self.cur.append(t_apply(self.t, p))

    def _curveToOne(self, a, b, c):
        p0 = np.array(t_apply(t_inverse(self.t), self.cur[-1])); a, b, c = map(np.array, (a, b, c))
        for t in np.linspace(0, 1, 12)[1:]:
            m = 1 - t
            self.cur.append(t_apply(self.t, tuple(m**3 * p0 + 3*m*m*t * a + 3*m*t*t * b + t**3 * c)))

    def _qCurveToOne(self, a, b):
        p0 = np.array(t_apply(t_inverse(self.t), self.cur[-1])); a, b = np.array(a), np.array(b)
        for t in np.linspace(0, 1, 10)[1:]:
            m = 1 - t
            self.cur.append(t_apply(self.t, tuple(m*m * p0 + 2*m*t * a + t*t * b)))

    def _closePath(self):
        if len(self.cur) > 2: self.contours.append(self.cur)
        self.cur = []

    _endPath = _closePath


def outline(glyphset, gname, transform=IDENT):
    pen = FlattenPen(glyphset, transform); glyphset[gname].draw(pen)
    return pen.contours


def fill(contours, frame):
    """Nonzero-winding fill (the compiled contours overlap; even-odd would cut holes)."""
    x0, y1, W, H = frame
    wind = np.zeros((H, W + 1), int)
    for c in contours:
        P = np.array([((x - x0) * PX, (y1 - y) * PX) for x, y in c]); Q = np.roll(P, -1, 0)
        for (ax, ay), (bx, by) in zip(P, Q):
            if ay == by: continue
            lo, hi = sorted((ay, by))
            rows = np.arange(int(np.ceil(lo - 0.5)), int(np.ceil(hi - 0.5)))
            rows = rows[(rows >= 0) & (rows < H)]
            xi = ax + (rows + 0.5 - ay) * (bx - ax) / (by - ay)
            np.add.at(wind, (rows, np.clip(np.ceil(xi - 0.5).astype(int), 0, W)), 1 if by > ay else -1)
    return np.cumsum(wind, 1)[:, :W] != 0


def _ring(P):
    return [P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:], P[2:, 2:], P[2:, 1:-1], P[2:, :-2], P[1:-1, :-2], P[:-2, :-2]]


def zhang_suen(img):
    I = img.astype(np.uint8).copy()
    while True:
        changed = False
        for step in (0, 1):
            n = _ring(np.pad(I, 1))
            B = sum(n); A = sum(((n[i] == 0) & (n[(i + 1) % 8] == 1)).astype(int) for i in range(8))
            c = ((n[0]*n[2]*n[4] == 0) & (n[2]*n[4]*n[6] == 0)) if step == 0 else \
                ((n[0]*n[2]*n[6] == 0) & (n[0]*n[4]*n[6] == 0))
            m = (I == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if m.any(): I[m] = 0; changed = True
        if not changed: return I.astype(bool)


def nbrs(sk, y, x):
    H, W = sk.shape
    return [(y + dy, x + dx) for dy, dx in N8 if 0 <= y + dy < H and 0 <= x + dx < W and sk[y + dy, x + dx]]


def crossing_at(sk, y, x):
    H, W = sk.shape
    v = [0 <= y + dy < H and 0 <= x + dx < W and sk[y + dy, x + dx] for dy, dx in N8]
    return sum((not v[i]) and v[(i + 1) % 8] for i in range(8))


def prune_spurs(sk, max_px):
    sk = sk.copy()
    for _ in range(3):
        for e in [p for p in zip(*np.where(sk)) if len(nbrs(sk, *p)) == 1]:
            if not sk[e]: continue
            path, cur, hit = [e], e, False
            while len(path) <= max_px:
                nx = [q for q in nbrs(sk, *cur) if q not in path]
                if not nx: break
                if len(nx) > 1 or crossing_at(sk, *nx[0]) >= 3: hit = True; break
                cur = nx[0]; path.append(cur)
            if hit and len(path) <= max_px:
                for q in path: sk[q] = False
    return sk


def _one_group(pts):
    pts = set(pts); st = [pts.pop()]
    while st:
        a = st.pop()
        for b in [b for b in pts if max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1]:
            pts.discard(b); st.append(b)
    return not pts


def thin_staircases(sk):
    """Remove pixels whose neighbours stay connected without them, so every line pixel has
    exactly two neighbours (Zhang-Suen leaves 4-connected corners)."""
    sk = sk.copy(); changed = True
    while changed:
        changed = False
        for y, x in zip(*np.where(sk)):
            n = nbrs(sk, y, x)
            if len(n) >= 2 and _one_group(n):
                sk[y, x] = False; changed = True
    return sk


# ---------------------------------------------------------------- graph

def plen(P): return float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1))) if len(P) > 1 else 0.0


def smooth(P, k=4):
    if len(P) < 2 * k + 1: return P
    Q = P.copy()
    for i in range(1, len(P) - 1):
        Q[i] = P[max(0, i - k):i + k + 1].mean(0)
    return Q


def at_len(P, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = min(max(s, 0), d[-1]); i = int(np.searchsorted(d, s))
    if i == 0: return P[0]
    t = (s - d[i - 1]) / max(d[i] - d[i - 1], 1e-9)
    return P[i - 1] + t * (P[i] - P[i - 1])


def tangent_out(P, w):
    """Direction leaving P[0], measured 0.5-1.5 stroke widths out (thinning bends the
    centreline right at a junction)."""
    L = plen(P)
    v = at_len(P, min(1.5 * w, 2 * L / 3)) - at_len(P, min(0.5 * w, L / 3))
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([1.0, 0.0])


def _apex_spur(e, end, other, edges, w):
    """The spur e (from junction `other` to `end`) is the thinned point of a V-shaped apex: its
    tip, else None."""
    inc = [(f, f['a'] == other) for f in edges if f is not e and other in (f['a'], f['b']) and f['a'] != f['b']]
    if len(inc) != 2 or plen(e['pts']) >= APEX_SPUR * w: return None
    arms = [tangent_out(f['pts'] if fwd else f['pts'][::-1], w) for f, fwd in inc]
    spur = tangent_out(e['pts'] if e['a'] == other else e['pts'][::-1], w)
    if math.degrees(math.acos(np.clip(arms[0] @ arms[1], -1, 1))) >= APEX_DEG: return None
    out = -(arms[0] + arms[1]); n = np.linalg.norm(out)
    if n < 1e-9 or math.degrees(math.acos(np.clip(out @ spur / n, -1, 1))) >= APEX_AIM: return None
    return np.array(e['raw'][-1] if e['b'] == end else e['raw'][0], float)


def _turns(P, s, r):
    """At every point of P (arc lengths s): how much the line turns (degrees) between the chord
    from r before it and the chord to r after it."""
    at = lambda t: np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1)
    u, v = P - at(s - r), at(s + r) - P
    nu, nv = np.linalg.norm(u, axis=1), np.linalg.norm(v, axis=1)
    c = np.einsum('ij,ij->i', u, v) / np.maximum(nu * nv, 1e-9)
    return np.where((nu > 1e-6) & (nv > 1e-6), np.degrees(np.arccos(np.clip(c, -1, 1))), 0.0)


def _corners(P, w):
    """Indices of the sharp corners along a centreline chain P (raw, unsmoothed)."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if len(P) < 5 or s[-1] < 2 * CORNER_END * w: return []
    T1, Tn, T2 = _turns(P, s, 1.5 * w), _turns(P, s, 0.5 * w), _turns(P, s, 3 * w)
    ok = (T1 >= SHARP_DEG) & (Tn >= CORNER_TIGHT * T1) & (T1 >= CORNER_SPREAD * T2) \
        & (s >= CORNER_END * w) & (s <= s[-1] - CORNER_END * w)
    runs, out = [], []
    for i in np.flatnonzero(ok):
        if runs and s[i] - s[runs[-1][-1]] <= 0.5 * w: runs[-1].append(i)
        else: runs.append([i])
    for run in sorted(runs, key=lambda r: -max(T1[r])):      # the sharpest point of each turn
        i = max(run, key=lambda j: (Tn[j], T1[j]))
        if all(abs(s[i] - s[j]) >= 1.5 * w for j in out): out.append(i)
    return sorted(out)


def _straighten_junctions(nodes, edges, w, depth):
    """Thinning bends every line within about a stroke width of a junction (the ink is wider where
    strokes meet) and pulls the junction off the strokes' own lines. Each line into a junction is
    made to run straight into it over its first JUNCTION_ARM[0] widths, along its direction further
    out; the junction moves to where those lines best meet (least squares), if they meet cleanly,
    within JUNCTION_MOVE widths and inside the ink. Works on the raw chains (e['raw'])."""
    a0w, a1w = JUNCTION_ARM[0] * w, JUNCTION_ARM[1] * w
    for nid, n in nodes.items():
        if n['kind'] != 'junction': continue
        arms = []                                   # (edge, from its start?, chain away from the junction, s, line)
        for e in edges:
            if e.get('dot'): continue
            for start in ((True, False) if e['a'] == e['b'] == nid else (e['a'] == nid,) if nid in (e['a'], e['b']) else ()):
                P = np.asarray(e['raw'], float); P = P if start else P[::-1]
                s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
                L = s[-1] / (2 if e['a'] == e['b'] else 1)        # a loop: each end has half of it
                a0, a1 = min(a0w, L / 3), min(a1w, 2 * L / 3)
                Q = P[(s >= a0) & (s <= a1)]
                line = _fit_line(Q) if a1 - a0 >= 0.4 * w and len(Q) >= 3 else None
                if line is not None:                # a curve has no one direction: leave its shape
                    c, d = line
                    if np.sqrt(np.mean(((Q - c) @ np.array([-d[1], d[0]])) ** 2)) > JUNCTION_STRAIGHT * w: line = None
                arms.append((e, start, P, s, a0, line))
        lines = [a[5] for a in arms if a[5] is not None]
        J = np.asarray(n['xy'], float)
        q, moved, resid = J, 0.0, None
        if len(lines) >= 2:
            A = np.zeros((2, 2)); b = np.zeros(2)
            for c, d in lines:
                M = np.eye(2) - np.outer(d, d); A += M; b += M @ c
            if np.linalg.cond(A) < 1e6:
                x = np.linalg.solve(A, b)
                resid = float(np.sqrt(np.mean([np.linalg.norm((np.eye(2) - np.outer(d, d)) @ (x - c)) ** 2 for c, d in lines]))) / w
                if resid <= JUNCTION_MEET and np.linalg.norm(x - J) <= JUNCTION_MOVE * w and depth(x) >= 0.3 * w:
                    q, moved = x, float(np.linalg.norm(x - J)) / w
        bends, by_edge = [], {}
        for e, start, P, s, a0, line in arms:
            if line is not None:
                c, d = line
                head = P[(s > 0.05 * w) & (s < a0)]
                if len(head): bends.append(float(np.max(np.abs((head - c) @ np.array([-d[1], d[0]])))) / w)
            by_edge.setdefault(id(e), [e, {}])[1][start] = (a0, line is not None)
        # a straight line: from the junction straight to where its own direction starts, then as it
        # was; a curved one: its first stretch eased over to where the junction went
        for e, ends in by_edge.values():
            P = np.asarray(e['raw'], float).copy()
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            keep = np.ones(len(P), bool)
            for start, (a0, straight) in ends.items():
                t = s if start else s[-1] - s
                if straight: keep &= t > max(a0, 1e-9)
                else:
                    span = max(a0, 1e-9); f = np.clip(1 - t / span, 0, 1); f = f * f * (3 - 2 * f)
                    P += np.outer(f, q - J)
                    keep &= t > 1e-9
            Pn = np.vstack([[q if True in ends else P[0]], P[keep], [q if False in ends else P[-1]]])
            e['raw'] = Pn[np.r_[True, np.linalg.norm(np.diff(Pn, axis=0), axis=1) > 1e-9]]
            e['straight'] = True
        n['xy'] = q
        if JUNCTION_LOG is not None:
            JUNCTION_LOG.append(dict(arms=len(arms), fitted=len(lines), moved=moved, resid=resid, bend=max(bends) if bends else 0.0, xy=[round(v) for v in J]))


def _fit_line(Q):
    c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c)
    return c, vt[0]


def _cut_corners(P, cuts, w, depth):
    """The raw chain P cut at corners [(index, apex tip or None)]: an apex's corner at its tip, any
    other where its two arms' lines meet (near the chain, inside the ink), else at the chain's own
    point. Returns the corner points and the pieces of P between them."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    lo_hi = [0.0] + [(s[cuts[k][0]] + s[cuts[k + 1][0]]) / 2 for k in range(len(cuts) - 1)] + [s[-1]]
    a0, a1 = CORNER_ARM[0] * w, CORNER_ARM[1] * w
    pts, trims = [], []
    for k, (i, fb) in enumerate(cuts):
        lo, hi = lo_hi[k], lo_hi[k + 1]
        before = P[(s >= max(lo, s[i] - a1)) & (s <= s[i] - a0)]
        after = P[(s >= s[i] + a0) & (s <= min(hi, s[i] + a1))]
        ref = P[i] if fb is None else fb
        q = None
        if fb is not None:                     # an apex: at the spur's tip (its arms are often curved)
            q = fb
        elif len(before) >= 3 and len(after) >= 3:
            (c1, d1), (c2, d2) = _fit_line(before), _fit_line(after)
            den = d1[0] * d2[1] - d1[1] * d2[0]
            if abs(den) > 0.2:                 # not (nearly) parallel
                t = ((c2[0] - c1[0]) * d2[1] - (c2[1] - c1[1]) * d2[0]) / den
                x = c1 + t * d1
                if np.linalg.norm(x - ref) <= CORNER_MOVE * w:
                    ok = [ref + u * (x - ref) for u in np.linspace(0, 1, 21) if depth(ref + u * (x - ref)) >= CORNER_DEPTH * w]
                    if ok: q = ok[-1]
        if q is None:
            q = ref
            trim = a0 if fb is not None else 0.0
        else:
            trim = a0
        pts.append(np.asarray(q, float)); trims.append((s[i] - trim, s[i] + trim))
    # the pieces: the chain up to the first corner (less what its arm's line replaced), between
    # corners, after the last; each keeps the chain's own end
    first, last = np.arange(len(P)) == 0, np.arange(len(P)) == len(P) - 1
    keep = [P[(s <= trims[0][0]) | first]]
    keep += [P[(s >= trims[k - 1][1]) & (s <= trims[k][0])] for k in range(1, len(cuts))]
    keep += [P[(s >= trims[-1][1]) | last]]
    pieces = []
    for k, seg in enumerate(keep):
        Q = ([pts[k - 1]] if k else []) + list(seg) + ([pts[k]] if k < len(pts) else [])
        Q = [q for j, q in enumerate(Q) if j == 0 or np.linalg.norm(q - Q[j - 1]) > 1e-6]
        pieces.append(np.array(Q if len(Q) > 1 else Q * 2, float))
    return pts, pieces


def build_graph(glyphset, gname, chain):
    """Centreline graph of one glyph; chain = [(glyph, transform), ...] of the glyphs it is
    built from (last = itself), used to label each edge with its build level."""
    contours = outline(glyphset, gname)
    pts = np.concatenate([np.array(c) for c in contours])
    x0, y0 = pts.min(0) - 40; x1, y1 = pts.max(0) + 40
    frame = (x0, y1, int((x1 - x0) * PX) + 1, int((y1 - y0) * PX) + 1)
    img = fill(contours, frame)
    # pinholes where overlapping contours leave a speck of background would become tiny loops
    holes = ndimage.binary_fill_holes(img) & ~img
    hl, nh = ndimage.label(holes)
    if nh:
        sizes = ndimage.sum(holes, hl, range(1, nh + 1))
        img = img | np.isin(hl, [i + 1 for i, a in enumerate(sizes) if a < PINHOLE])
    tofont = lambda r, c: ((c + 0.5) / PX + x0, y1 - (r + 0.5) / PX)
    sk = thin_staircases(prune_spurs(zhang_suen(img), int(SPUR * PX)))
    H, W = img.shape
    # pieces of ink (8-connected) and their sizes: a piece with no centreline is a dot (below)
    inkl, ni = ndimage.label(img, np.ones((3, 3)))
    if not sk.any() and not ni:
        return None
    dist = ndimage.distance_transform_edt(img)
    width = float(np.median(2 * dist[sk]) / PX) if sk.any() else None
    deg = {p: len(nbrs(sk, *p)) for p in zip(*np.where(sk))}
    node_mask = np.zeros_like(sk)
    for p, d in deg.items():
        if d != 2: node_mask[p] = True
    lab, nn = ndimage.label(node_mask, np.ones((3, 3)))
    nodes = {}
    for i in range(1, nn + 1):
        ys, xs = np.where(lab == i)
        kind = 'junction'
        if len(ys) == 1:
            kind = {0: 'dot', 1: 'end'}.get(deg[(ys[0], xs[0])], 'junction')
        nodes[i] = dict(xy=np.mean([tofont(r, c) for r, c in zip(ys, xs)], 0), kind=kind)
    elab, ne = ndimage.label(sk & ~node_mask, np.ones((3, 3)))
    edges = []
    for i in range(1, ne + 1):
        comp = set(zip(*np.where(elab == i)))
        in_comp = lambda p: sum(q in comp for q in nbrs(sk, *p))
        # (sorted: a set's order follows hashing, which differs between 64-bit Python and the browser's 32-bit one,
        # and the first end decides which way the line runs and how it is named; ALGO 13)
        ends = sorted(p for p in comp if in_comp(p) <= 1)
        if not ends:                       # closed loop with no node: pseudo-node at its top
            top = min(comp); nid = max(nodes, default=0) + 1
            nodes[nid] = dict(xy=np.array(tofont(*top)), kind='pseudo')
            comp.discard(top); lab[top] = nid
            ends = sorted(p for p in comp if in_comp(p) <= 1)
            if not ends: continue
        chain_px, seen = [ends[0]], {ends[0]}
        while True:
            nx = [q for q in nbrs(sk, *chain_px[-1]) if q in comp and q not in seen]
            if not nx: break
            chain_px.append(nx[0]); seen.add(nx[0])
        la = [lab[q] for q in nbrs(sk, *chain_px[0]) if lab[q]]
        lb = [lab[q] for q in nbrs(sk, *chain_px[-1]) if lab[q]]
        if len(chain_px) == 1:
            la = lb = sorted(set(la))
            if len(la) > 1: lb = la[1:]
        if not la or not lb: continue
        a, b = la[0], lb[-1]
        P = np.array([nodes[a]['xy']] + [tofont(*p) for p in chain_px] + [nodes[b]['xy']])
        edges.append(dict(a=a, b=b, pts=smooth(P), raw=P))
    merged = []
    while True:                            # crossing split into two junctions -> one node
        e = next((e for e in edges if e['a'] != e['b'] and nodes[e['a']]['kind'] == 'junction'
                  and nodes[e['b']]['kind'] == 'junction' and plen(e['pts']) < BRIDGE * width), None)
        if not e: break
        keep, drop = e['a'], e['b']
        nodes[keep]['xy'] = (nodes[keep]['xy'] + nodes[drop]['xy']) / 2
        merged.append([round(v) for v in nodes[keep]['xy']])
        edges = [f for f in edges if f is not e]; del nodes[drop]
        for f in edges:
            if f['a'] == drop: f['a'] = keep
            if f['b'] == drop: f['b'] = keep
            if f['a'] == keep: f['pts'][0] = f['raw'][0] = nodes[keep]['xy']
            if f['b'] == keep: f['pts'][-1] = f['raw'][-1] = nodes[keep]['xy']
    # end stubs much shorter than a stroke is wide are thinning leftovers, not strokes: drop
    # them, then join the two edges left meeting at what is now just a point on a line. A pointed
    # apex (the foot of a V, the points of W) thins into a junction with a short spur towards the
    # point: the spur goes too, and the two arms meet in a corner where the spur ended
    def degree(n): return sum((e['a'] == n) + (e['b'] == n) for e in edges)
    changed = True
    while changed:
        changed = False
        for e in edges:
            if e['a'] == e['b']: continue
            for end, other in ((e['a'], e['b']), (e['b'], e['a'])):
                if nodes[end]['kind'] != 'end' or degree(end) != 1 or degree(other) < 3: continue
                tip = _apex_spur(e, end, other, edges, width) if degree(other) == 3 else None
                if tip is None and plen(e['pts']) >= STUB * width: continue
                edges = [f for f in edges if f is not e]
                del nodes[end]
                inc = [f for f in edges if other in (f['a'], f['b'])]
                if len(inc) == 2 and inc[0] is not inc[1] and inc[0]['a'] != inc[0]['b'] and inc[1]['a'] != inc[1]['b']:
                    f, h = inc
                    o = lambda x, keep: x if keep else x[::-1]
                    fa = f['a'] if f['b'] == other else f['b']
                    hb = h['b'] if h['a'] == other else h['a']
                    P, Q = o(f['pts'], f['b'] == other), o(h['pts'], h['a'] == other)     # into other, out of it
                    Pr, Qr = o(f['raw'], f['b'] == other), o(h['raw'], h['a'] == other)
                    apex = f.get('apex', []) + h.get('apex', []) + ([(nodes[other]['xy'], tip)] if tip is not None else [])
                    edges = [x for x in edges if x is not f and x is not h]
                    edges.append(dict(a=fa, b=hb, pts=np.vstack([P, Q[1:]]), raw=np.vstack([Pr, Qr[1:]]),
                                      **({'apex': apex} if apex else {})))
                    del nodes[other]
                changed = True
                break
            if changed: break
    # Dots: a piece of ink whose centreline is missing or shorter than DOT x the stroke width (a
    # full stop, the dot of i or !, a nukta, the dots of a dotted circle) is written as a tap: a
    # tiny edge across its centre, carrying its radius (from the ink's area), and its own pieces
    # of centreline, if any, go
    def piece_of(xy):
        r, c = int(round((y1 - xy[1]) * PX - 0.5)), int(round((xy[0] - x0) * PX - 0.5))
        return int(inkl[r, c]) if 0 <= r < H and 0 <= c < W else 0
    plens = {}
    for e in edges:
        k = piece_of(e['pts'][len(e['pts']) // 2])
        plens[k] = plens.get(k, 0.0) + plen(e['pts'])
    areas = ndimage.sum(img, inkl, range(1, ni + 1)) if ni else []
    radii = {k: math.sqrt(areas[k - 1] / math.pi) / PX for k in range(1, ni + 1)}
    ref_w = width or 2 * float(np.median(list(radii.values()))) if radii else width
    dots = []
    for k in range(1, ni + 1):
        if plens.get(k, 0.0) >= DOT * ref_w or radii[k] < SPECK * ref_w:
            continue
        ys, xs = np.where(inkl == k)
        if len(ys) < ROUND * (ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1):
            continue                       # not round enough: a bit of a stroke, not a dot
        edges = [e for e in edges if piece_of(e['pts'][len(e['pts']) // 2]) != k]
        dots.append((np.mean([tofont(r, c) for r, c in zip(ys, xs)], 0), radii[k]))
    for c, r in dots:
        na = max(nodes, default=0) + 1
        nodes[na] = dict(xy=np.array([c[0] - 0.5, c[1]]), kind='dot')
        nodes[na + 1] = dict(xy=np.array([c[0] + 0.5, c[1]]), kind='dot')
        edges.append(dict(a=na, b=na + 1, pts=np.array([[c[0] - 0.5, c[1]], [c[0] + 0.5, c[1]]]), dot=r))
    if not edges:
        return None
    if width is None:
        width = ref_w
    nodes = {k: v for k, v in nodes.items() if any(k in (e['a'], e['b']) for e in edges)}
    for e in edges: e['len'] = plen(e['pts'])
    # build level of each edge: the first chain step whose (slightly grown) outline holds most of it
    levels = []
    grow = max(1, int(0.35 * width * PX))
    for g2, t in chain[:-1]:
        m = fill(outline(glyphset, g2, t), frame)
        levels.append(ndimage.binary_dilation(m, iterations=grow))
    for e in edges:
        e['level'] = len(chain) - 1
        inner = e['pts'][1:-1] if len(e['pts']) > 2 else e['pts']
        rc = [(int(round((y1 - y) * PX - 0.5)), int(round((x - x0) * PX - 0.5))) for x, y in inner]
        rc = [(r, c) for r, c in rc if 0 <= r < H and 0 <= c < W]
        for k, m in enumerate(levels):
            if rc and sum(m[r, c] for r, c in rc) >= 0.6 * len(rc):
                e['level'] = k; break
    # stable, readable ids: nodes n1.., edges e1.. in reading order (top-to-bottom, left-to-right)
    order = sorted(nodes, key=lambda k: (-round(nodes[k]['xy'][1] / 50), nodes[k]['xy'][0]))
    rename = {k: f'n{i}' for i, k in enumerate(order, 1)}
    nodes = {rename[k]: v for k, v in nodes.items()}
    for e in edges: e['a'], e['b'] = rename[e['a']], rename[e['b']]
    edges.sort(key=lambda e: (-round(e['pts'][len(e['pts']) // 2][1] / 50), e['pts'][len(e['pts']) // 2][0]))
    for i, e in enumerate(edges, 1): e['id'] = f'e{i}'
    # sharp corners become nodes (kind "corner"): each edge is cut there, the first piece keeping
    # its id and the others getting new ones after the last (as split points do), so the ids
    # above stay as they were; parts says what became of each cut edge
    def depth(p):                          # how far inside the ink (font units)
        r, c = int(round((y1 - p[1]) * PX - 0.5)), int(round((p[0] - x0) * PX - 0.5))
        return float(dist[r, c]) / PX if 0 <= r < H and 0 <= c < W else 0.0
    if STRAIGHTEN: _straighten_junctions(nodes, edges, width, depth)
    ne, nn, parts, cut_edges = len(edges), len(nodes), {}, []
    for e in list(edges):
        if e.get('dot'): cut_edges.append(e); continue
        P = np.asarray(e['raw'], float)
        cuts = {}
        for joint, tip in e.get('apex', []):
            i = int(np.argmin(np.linalg.norm(P - joint, axis=1)))
            cuts[i] = tip
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for i in _corners(P, width):
            if all(abs(s[i] - s[j]) >= 1.5 * width for j in cuts): cuts[i] = None
        if not cuts:
            if e.get('straight'): e['pts'] = smooth(P); e['len'] = plen(e['pts'])
            cut_edges.append(e); continue
        pts, pieces = _cut_corners(P, sorted(cuts.items()), width, depth)
        ids, ends = [e['id']], [e['a']]
        for q in pts:
            nn += 1; nid = f'n{nn}'
            nodes[nid] = dict(xy=q, kind='corner'); ends.append(nid)
        ends.append(e['b'])
        for k, piece in enumerate(pieces):
            if k: ne += 1; ids.append(f'e{ne}')
            cut_edges.append(dict(id=ids[k], a=ends[k], b=ends[k + 1], pts=smooth(piece), raw=piece,
                                  level=e['level'], len=plen(piece)))
        parts[e['id']] = ids
    edges = sorted(cut_edges, key=lambda e: int(e['id'][1:]))
    for e in edges: e.pop('raw', None); e.pop('apex', None); e.pop('straight', None)
    return dict(nodes=nodes, edges=edges, width=width, merged=merged, parts=parts)


def outline_hash(font, gname):
    glyf = font['glyf']; g = glyf[gname]
    coords, ends, flags = g.getCoordinates(glyf)
    return hashlib.sha1(np.array(list(coords), float).tobytes() + bytes(str(list(ends)), 'ascii')).hexdigest()[:16]
