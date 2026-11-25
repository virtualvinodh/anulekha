"""
Outline -> centreline graph. The glyph's outline (any font fontTools reads) is flattened,
filled nonzero-winding into a raster, thinned (Zhang-Suen), spurs and staircases pruned,
pinholes filled, and the skeleton turned into a graph of nodes (ends, junctions, dots) and
edges (smoothed polylines in font units), with the median stroke width.

    build_graph(glyphset, gname, chain) -> {"nodes", "edges", "width", "merged"} | None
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
PINHOLE = 120                   # raster pixels (~ 85 x 85 units): holes smaller than this are filled
SHARP_DEG = 75                  # turning over +-1.5 stroke widths above this = sharp corner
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
        ends = [p for p in comp if in_comp(p) <= 1]
        if not ends:                       # closed loop with no node: pseudo-node at its top
            top = min(comp); nid = max(nodes, default=0) + 1
            nodes[nid] = dict(xy=np.array(tofont(*top)), kind='pseudo')
            comp.discard(top); lab[top] = nid
            ends = [p for p in comp if in_comp(p) <= 1]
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
        edges.append(dict(a=a, b=b, pts=smooth(P)))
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
            if f['a'] == keep: f['pts'][0] = nodes[keep]['xy']
            if f['b'] == keep: f['pts'][-1] = nodes[keep]['xy']
    # end stubs much shorter than a stroke is wide are thinning leftovers, not strokes: drop
    # them, then join the two edges left meeting at what is now just a point on a line
    def degree(n): return sum((e['a'] == n) + (e['b'] == n) for e in edges)
    changed = True
    while changed:
        changed = False
        for e in edges:
            if e['a'] == e['b']: continue
            for end, other in ((e['a'], e['b']), (e['b'], e['a'])):
                if nodes[end]['kind'] == 'end' and degree(end) == 1 and degree(other) >= 3 and plen(e['pts']) < STUB * width:
                    edges = [f for f in edges if f is not e]
                    del nodes[end]
                    inc = [f for f in edges if other in (f['a'], f['b'])]
                    if len(inc) == 2 and inc[0] is not inc[1] and inc[0]['a'] != inc[0]['b'] and inc[1]['a'] != inc[1]['b']:
                        f, h = inc
                        P = f['pts'] if f['b'] == other else f['pts'][::-1]
                        Q = h['pts'] if h['a'] == other else h['pts'][::-1]
                        fa = f['a'] if f['b'] == other else f['b']
                        hb = h['b'] if h['a'] == other else h['a']
                        edges = [x for x in edges if x is not f and x is not h]
                        edges.append(dict(a=fa, b=hb, pts=np.vstack([P, Q[1:]])))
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
    return dict(nodes=nodes, edges=edges, width=width, merged=merged)


def outline_hash(font, gname):
    glyf = font['glyf']; g = glyf[gname]
    coords, ends, flags = g.getCoordinates(glyf)
    return hashlib.sha1(np.array(list(coords), float).tobytes() + bytes(str(list(ends)), 'ascii')).hexdigest()[:16]
