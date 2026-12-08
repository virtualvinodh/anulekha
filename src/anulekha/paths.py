"""
Centreline graph -> pen paths. Every way to walk all of a glyph's edges (Euler walks, with the
cheapest retraces where the graph needs them) is searched by branch and bound and ranked by the
thesis cost (eq. 3.3: extra travel, turning, and writing against the script's direction, from a
Profile), the best few kept as guesses; the chosen one is segmented into up / down strokes. A
hand fix ({"candidate": n} or {"path": [[edge refs], ...]}, optionally with "splits") overrides
the first guess.

    analyse(glyphset, gname, chain, hint, profile) -> ranked guesses for one glyph (build_graph + rank)
    rank(g, hint, ordered=True, profile)           -> the same for any graph (ordered=False: its
                                                      build levels may be written in any order)
    finalize(res, fix, profile)                    -> (chosen, strokes, flags): the fix applied, the path segmented
    as_graph(unit, width)                          -> a centreline in ductus.json format as a graph for rank()
    fold_corners(g)                                -> g with its corner nodes folded away (what the search walks)
    path_geometry, segment, resample, rdp

`hint` is a point the path should start near (e.g. where the glyph this one is built from starts).
Corner nodes offer the search no choice: it walks the centreline with them folded away and the
paths are given back over the cut edges. A fix's path saved before corners were nodes (over the
uncut edges) is read through the analysis's "cornerParts".
"""
import heapq
import itertools
import math

import numpy as np

from .geometry import IDENT, PX, SHARP_DEG, build_graph, plen, smooth, at_len, tangent_out, t_apply
from .graph import split, rewrite, lift_breaks
from .profile import INDIC

REVIEW_FLAGS = ('close call', 'closed loop (start guessed)')   # a page may mark these with "?"


def components(g):
    parent = {n: n for n in g['nodes']}
    def find(n):
        while parent[n] != n: parent[n] = parent[parent[n]]; n = parent[n]
        return n
    for e in g['edges']: parent[find(e['a'])] = find(e['b'])
    groups = {}
    for n in g['nodes']: groups.setdefault(find(n), []).append(n)
    return [dict(nodes=ns, edges=[e for e in g['edges'] if e['a'] in ns]) for ns in groups.values()]


# ---------------------------------------------------------------- candidate search

def odd_nodes(nodes, edges):
    d = {n: 0 for n in nodes}
    for e in edges: d[e['a']] += 1; d[e['b']] += 1
    return [n for n in nodes if d[n] % 2]


def dijkstra(edges, s):
    dist, prev, pq = {s: 0.0}, {}, [(0.0, s)]
    while pq:
        dd, u = heapq.heappop(pq)
        if dd > dist.get(u, 1e18): continue
        for i, e in enumerate(edges):
            for a, b in ((e['a'], e['b']), (e['b'], e['a'])):
                if a == u and dd + e['len'] < dist.get(b, 1e18):
                    dist[b] = dd + e['len']; prev[b] = (u, i); heapq.heappush(pq, (dist[b], b))
    return dist, prev


def route(prev, s, t):
    out, u = [], t
    while u != s: u, i = prev[u]; out.append(i)
    return out


def best_pairing(nodes, D):
    """Cheapest way to pair up `nodes` (an even count) by retrace length D[a][b]."""
    n = len(nodes)
    memo = {}
    def f(mask):
        if mask == (1 << n) - 1: return 0.0, []
        if mask in memo: return memo[mask]
        i = next(k for k in range(n) if not mask & (1 << k))
        best = (1e18, [])
        for j in range(i + 1, n):
            if mask & (1 << j): continue
            c, p = f(mask | (1 << i) | (1 << j))
            c += D[nodes[i]][nodes[j]]
            if c < best[0]: best = (c, [(nodes[i], nodes[j])] + p)
        memo[mask] = best
        return best
    return f(0)


AIR = 0.25              # the pen's way through the air between strokes, as a share of extra travel
START_HIT = 1.5         # stroke widths: a Start here mark takes the nodes where a stroke can start within this
LIFT_COMBOS = 4000      # at most this many choices of where strokes start and end, per number of lifts


def augmentations(comp, max_lifts=0, price=None):
    """Retraces that make the walk possible: for each choice of the nodes left odd (where the pen
    starts and ends: two for one stroke, four for two, ...), the cheapest pairing of the other odd
    nodes, each pair joined by retracing the shortest route between them. Without lifts (max_lifts
    0), one stroke: [extra edges], cheapest first. With lifts: [(extra edges, lifts)], up to
    max_lifts lifts, in the order price(retrace length, lifts) gives (cheapest first)."""
    odd = odd_nodes(comp['nodes'], comp['edges'])
    if max_lifts:
        return _augmentations_lifting(comp, odd, max_lifts, price)
    if len(odd) <= 2:
        return [[]]
    paths = {s: dijkstra(comp['edges'], s) for s in odd}
    D = {a: {b: paths[a][0].get(b, 1e9) for b in odd} for a in odd}
    out = []
    for keep in itertools.combinations(odd, 2):
        rest = [n for n in odd if n not in keep]
        cost, pairing = best_pairing(rest, D) if len(rest) <= 14 else (0.0, list(zip(rest[::2], rest[1::2])))
        extra = []
        for s, t in pairing:
            extra += [dict(comp['edges'][i], dup=True) for i in route(paths[s][1], s, t)]
        out.append((cost, extra))
    out.sort(key=lambda c: c[0])
    return [e for _, e in out]


def _augmentations_lifting(comp, odd, max_lifts, price):
    if len(odd) <= 2:
        return [([], 0)]
    paths = {s: dijkstra(comp['edges'], s) for s in odd}
    D = {a: {b: paths[a][0].get(b, 1e9) for b in odd} for a in odd}
    out = []
    for k in range(0, max_lifts + 1):
        free = 2 * (k + 1)
        if free > len(odd): break
        if k and math.comb(len(odd), free) > LIFT_COMBOS: break
        for keep in itertools.combinations(odd, free):
            rest = [n for n in odd if n not in keep]
            cost, pairing = best_pairing(rest, D) if len(rest) <= 14 else (0.0, list(zip(rest[::2], rest[1::2])))
            extra = []
            for s, t in pairing:
                extra += [dict(comp['edges'][i], dup=True) for i in route(paths[s][1], s, t)]
            out.append((price(cost, k), k, extra))
    out.sort(key=lambda c: c[0])
    return [(e, k) for _, k, e in out]


def search(comp, g, bbox, hint, keep=None, ordered=True, profile=INDIC, force=False):
    """Best `keep` walks for one connected piece, by branch and bound (every cost term only
    grows along a walk, so a partial walk already worse than the keep-th best stops). With
    `ordered`, edges of a lower build level must all be walked before any higher one. force: the walk
    starts at hint (a Start here mark): "strict", at a node within START_HIT stroke widths of it where a stroke
    can start (ways of writing it where none can are left out); "near", else at the nearest such node."""
    nodes, w = g['nodes'], g['width']
    xmin, ymin, xmax, ymax = bbox
    diag = math.hypot(xmax - xmin, ymax - ymin) or 1.0
    ink = sum(e['len'] for e in comp['edges'])
    n_edges = max(1, len(comp['edges']))
    best, seen = [], set()
    if keep is None: keep = profile.top_n
    W_LEN, W_TURN, W_DIR = profile.weights
    hx = 1 if profile.horizontal == 'ltr' else -1      # +1: moving left is against the script
    vy = 1 if profile.vertical == 'ttb' else -1        # +1: moving up is against it
    budget = [profile.step_budget]
    lifting = profile.lift is not None
    price = lambda retrace, k: W_LEN * min(1.0, retrace / ink) + profile.lift * k if ink else 0.0
    for aug in augmentations(comp, profile.max_lifts if lifting else 0, price):
        if budget[0] <= 0: break
        extra, allowed = aug if lifting else (aug, 0)
        E = comp['edges'] + extra
        len_term = min(1.0, sum(e['len'] for e in E) / ink - 1) if ink else 0.0
        geo = []
        for e in E:
            d = {}
            for fwd in (True, False):
                P = e['pts'] if fwd else e['pts'][::-1]
                D = np.diff(P, axis=0)
                d[fwd] = dict(out=tangent_out(P, w), inn=-tangent_out(P[::-1], w),
                              against=float(np.clip(-hx * D[:, 0], 0, None).sum() + np.clip(vy * D[:, 1], 0, None).sum()))
            geo.append(d)
        total_move = sum(float(np.abs(np.diff(e['pts'], axis=0)).sum()) for e in E) or 1.0
        adj = {n: [] for n in comp['nodes']}
        for i, e in enumerate(E):
            adj[e['a']].append(i)
            if e['b'] != e['a']: adj[e['b']].append(i)
        remaining = {}
        for e in E: remaining[e['level']] = remaining.get(e['level'], 0) + 1
        odd = odd_nodes(comp['nodes'], E)
        starts = odd if odd else [n for n in comp['nodes'] if adj[n]]
        if force and hint is not None:
            dist = lambda n: math.hypot(nodes[n]['xy'][0] - hint[0], nodes[n]['xy'][1] - hint[1])
            near = sorted((n for n in starts if dist(n) <= START_HIT * w), key=dist)
            starts = near or ([] if force == "strict" else sorted(starts, key=dist)[:1])
            if not starts: continue
        used = [False] * len(E)
        left = {n: len(adj[n]) + sum(1 for i in adj[n] if E[i]['a'] == E[i]['b']) for n in comp['nodes']}   # unused edge ends at each node
        ends = {n for n in comp['nodes'] if left[n] % 2}           # where strokes may start and end (odd)
        lifts = dict(n=0, air=0.0, starts=0.0, breaks=[])

        def bound():
            return -best[0][0] if len(best) >= keep else 1e18

        def corner_term(n):
            x, y = nodes[n]['xy']
            fx = (x - xmin) if hx == 1 else (xmax - x)
            fy = (ymax - y) if vy == 1 else (y - ymin)
            return (fx / max(xmax - xmin, 1) + fy / max(ymax - ymin, 1)) / 2

        def dfs(u, trail, turn, against, start_term, prev):
            budget[0] -= 1
            if budget[0] <= 0: return
            # (with lifts: their cost, the way through the air, and where each later stroke starts, at half weight)
            st = start_term + 0.5 * lifts['starts']
            ln = len_term + (AIR * lifts['air'] / ink if ink else 0.0)
            base = W_LEN * ln + W_TURN * turn / (math.pi * n_edges) + W_DIR * (0.5 * st + 0.5 * against / total_move) + (profile.lift or 0) * lifts['n']
            if base >= bound(): return
            if len(trail) == len(E):
                key = tuple((E[i]['id'], f) for i, f in trail) + tuple(lifts['breaks'])
                if key in seen: return
                seen.add(key)
                res = dict(cost=base, trail=[(E[i], f) for i, f in trail], len=ln,
                           turn=turn, dir=0.5 * st + 0.5 * against / total_move)
                if lifts['breaks']: res['breaks'] = list(lifts['breaks'])
                heapq.heappush(best, (-base, len(seen), res))
                if len(best) > keep: heapq.heappop(best)
                return
            low = min(l for l, c in remaining.items() if c) if ordered else None
            moves = []
            for i in adj[u]:
                if used[i] or (ordered and E[i]['level'] != low): continue
                e = E[i]
                for fwd in ((True, False) if e['a'] == e['b'] else (e['a'] == u,)):
                    gi = geo[i][fwd]
                    t = 0.0 if prev is None else math.acos(max(-1.0, min(1.0, float(prev @ gi['out']))))
                    moves.append((t, i, fwd, gi))
            moves.sort(key=lambda m: m[0])
            for t, i, fwd, gi in moves:
                e = E[i]
                used[i] = True; remaining[e['level']] -= 1; trail.append((i, fwd)); left[e['a']] -= 1; left[e['b']] -= 1
                dfs(e['b'] if fwd else e['a'], trail, turn + t, against + gi['against'], start_term, gi['inn'])
                trail.pop(); remaining[e['level']] += 1; used[i] = False; left[e['a']] += 1; left[e['b']] += 1
            # the pen lifts (if it may), where it can go no further or at a node strokes may end at (a stem
            # written whole after the bowl that meets it), and starts again where a stroke can
            if lifting and lifts['n'] < allowed and trail and (not moves or u in ends):
                todo = [n for n in comp['nodes'] if left[n] > 0 and (not ordered or any(not used[i] and E[i]['level'] == low for i in adj[n]))]
                nxt = [n for n in todo if left[n] % 2] or todo
                ux, uy = nodes[u]['xy']
                for s in sorted(nxt, key=lambda n: corner_term(n)):
                    x, y = nodes[s]['xy']
                    lifts['n'] += 1; lifts['air'] += math.hypot(x - ux, y - uy); lifts['starts'] += corner_term(s); lifts['breaks'].append(len(trail))
                    dfs(s, trail, turn, against, start_term, None)
                    lifts['n'] -= 1; lifts['air'] -= math.hypot(x - ux, y - uy); lifts['starts'] -= corner_term(s); lifts['breaks'].pop()

        for s in starts:
            x, y = nodes[s]['xy']
            if hint is not None:
                start_term = min(1.0, math.hypot(x - hint[0], y - hint[1]) / diag)
            else:
                start_term = corner_term(s)
            dfs(s, [], 0.0, 0.0, start_term, None)
    return [r for _, _, r in sorted(best, key=lambda t: -t[0])]


def walk_to_path(trail, breaks=()):
    """The walk as pen strokes of edge refs; breaks: where in the walk the pen lifts."""
    strokes, out = [], []
    for k, (e, fwd) in enumerate(trail):
        if k in breaks and out: strokes.append(out); out = []
        seq = e.get('expand') or [(e['id'], True)]
        if not fwd: seq = [(i, not f) for i, f in reversed(seq)]
        out += [i + ('+' if f else '-') for i, f in seq]
    return strokes + [out]


def _flip(e):
    return dict(e, a=e['b'], b=e['a'], pts=e['pts'][::-1],
                expand=[(i, not f) for i, f in reversed(e.get('expand') or [(e['id'], True)])])


def fold_corners(g):
    """g with its corner nodes folded away: the two edges meeting at a corner become one (the
    smaller id; "expand" lists the edges it stands for, in order). The search walks this graph:
    a corner offers no choice, and the line turns there the same in every walk, so the guesses
    and their costs are those of the centreline without corners."""
    nodes, num = dict(g['nodes']), lambda e: int(e['id'][1:])
    edges = sorted((dict(e, expand=[(e['id'], True)]) for e in g['edges']), key=num)
    for c in [n for n, v in g['nodes'].items() if v['kind'] == 'corner' and not v.get('stop')]:   # a stop: kept (graph._node)
        inc = [e for e in edges if c in (e['a'], e['b'])]
        if len(inc) != 2 or any(e['a'] == e['b'] or e.get('dot') for e in inc) or inc[0]['level'] != inc[1]['level']:
            continue
        f, h = inc
        f, h = (f if f['b'] == c else _flip(f)), (h if h['a'] == c else _flip(h))
        m = dict(id=min(f['id'], h['id'], key=lambda i: int(i[1:])), a=f['a'], b=h['b'], level=f['level'],
                 pts=np.vstack([f['pts'], h['pts'][1:]]), len=f['len'] + h['len'], expand=f['expand'] + h['expand'])
        edges = sorted([e for e in edges if e is not inc[0] and e is not inc[1]] + [m], key=num)
        del nodes[c]
    return dict(g, nodes=nodes, edges=edges)


def analyse(glyphset, gname, chain, hint, profile=INDIC):
    """Graph + ranked guesses for one glyph (everything that doesn't depend on hand fixes)."""
    g = build_graph(glyphset, gname, chain)
    if g is None:
        return None
    if profile.lines:                                  # Writing habits' Lines: spline
        from .spline import fit_lines
        g = fit_lines(g, profile.lines)
    return rank(g, hint, profile=profile)


SIDE = 0.25        # pieces overlapping across less than this share of the narrower one sit side by side


def side_by_side(comps, w, horizontal='ltr'):
    """Pieces of ink in writing order: within a build level, pieces that sit side by side go in the
    writing direction; a piece over or under another (overlapping across SIDE of the narrower one, or
    above / below it and within its width, or alone and above / below longer ones: a mark, a dot)
    goes after it, longer first, dots last as read (rows from the top, each in the writing direction). comps: already sorted by (level, longer first)."""
    if len(comps) < 2: return comps
    lvl = [min(e['level'] for e in c['edges']) for c in comps]
    dot = [all(e.get('dot') for e in c['edges']) for c in comps]
    box = []
    for c in comps:                                     # the ink's extent: half a stroke round the centreline, a dot's radius
        r = [max(w / 2, e.get('dot') or 0) for e in c['edges']]
        box.append([min(float(e['pts'][:, k].min()) - q for e, q in zip(c['edges'], r)) for k in (0, 1)] +
                   [max(float(e['pts'][:, k].max()) + q for e, q in zip(c['edges'], r)) for k in (0, 1)])
    parent = list(range(len(comps)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            if lvl[i] != lvl[j]: continue
            (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = box[i], box[j]
            over = min(ax1, bx1) - max(ax0, bx0)
            stacked = min(ay1, by1) - max(ay0, by0) <= 0
            if over > SIDE * min(ax1 - ax0, bx1 - bx0) or (over > 0 and stacked): parent[find(i)] = find(j)
    # a piece left alone above or below longer ones (ï's dots in a thin font, off the stem's width) is
    # a mark of the nearest of them
    size = [sum(e['len'] for e in c['edges']) for c in comps]
    alone = [i for i in range(len(comps)) if sum(find(j) == find(i) for j in range(len(comps))) == 1]
    for i in alone:
        cx = (box[i][0] + box[i][2]) / 2
        under = [j for j in range(len(comps)) if j != i and lvl[j] == lvl[i] and size[j] > size[i]
                 and min(box[i][3], box[j][3]) - max(box[i][1], box[j][1]) <= 0]
        if under:
            j = min(under, key=lambda j: max(box[j][0] - cx, cx - box[j][2], 0))
            parent[find(i)] = find(j)
    cols = {}
    for i in range(len(comps)): cols.setdefault(find(i), []).append(i)
    sgn = 1 if horizontal == 'ltr' else -1
    x = lambda i: sgn * (box[i][0] if sgn > 0 else box[i][2])   # where a piece starts, in the writing direction
    order = sorted(cols.values(), key=lambda ix: (lvl[ix[0]], min(x(i) for i in ix)))
    def in_order(ix):                                  # strokes longer first, then the dots as read: rows from the top
        dots = sorted((i for i in ix if dot[i]), key=lambda i: -(box[i][1] + box[i][3]))
        rows = []
        for i in dots:
            yc = (box[i][1] + box[i][3]) / 2
            if rows and rows[-1][0] - yc < w: rows[-1][1].append(i)
            else: rows.append((yc, [i]))
        return [i for i in ix if not dot[i]] + [i for _, r in rows for i in sorted(r, key=x)]
    return [comps[i] for ix in order for i in in_order(ix)]


def rank(g, hint, ordered=True, profile=INDIC, start=False):
    """Ranked guesses for a centreline graph (a glyph's, or a joined unit's with ordered=False:
    its glyphs may be written in any order). start: hint is a Start here mark: the piece of ink nearest it
    is written first, starting there (search's force)."""
    allpts = np.concatenate([e['pts'] for e in g['edges']])
    bbox = (*allpts.min(0), *allpts.max(0))
    out_g, g = g, fold_corners(g)
    comps = [c for c in components(g) if c['edges']]
    # lower build level first (ka before the sign), then the longer piece (thesis); dots come last
    # of their level, so after the strokes they sit on (i, !, a nukta)
    comps.sort(key=lambda c: (min(e['level'] for e in c['edges']), -sum(e['len'] for e in c['edges'])))
    longer_first = list(comps)
    comps = side_by_side(comps, g['width'], profile.horizontal)
    # dots set round a common centre (a dotted circle) are written going round it, from the top
    def ringed(comps):
        dots = [c for c in comps if all(e.get('dot') for e in c['edges'])]
        if len(dots) >= 4:
            ctr = [(c['edges'][0]['pts'][0] + c['edges'][0]['pts'][-1]) / 2 for c in dots]
            mid = np.mean(ctr, 0)
            rad = [float(np.linalg.norm(p - mid)) for p in ctr]
            if np.mean(rad) > 0 and np.std(rad) < 0.2 * np.mean(rad):
                order = sorted(range(len(dots)), key=lambda i: (math.atan2(ctr[i][0] - mid[0], ctr[i][1] - mid[1]) + 2 * math.pi) % (2 * math.pi))
                it = iter([dots[i] for i in order])
                ids = {id(c) for c in dots}
                comps = [next(it) if id(c) in ids else c for c in comps]
        return comps
    comps, longer_first = ringed(comps), ringed(longer_first)
    # the pieces the other way: longer first, offered as a guess when it differs
    other = [next(k for k, c in enumerate(comps) if c is d) for d in longer_first]
    if other == list(range(len(comps))): other = None
    flags = []
    if start and hint is not None:               # the piece the mark is on first; no other order offered
        d = lambda c: min(math.hypot(g['nodes'][n]['xy'][0] - hint[0], g['nodes'][n]['xy'][1] - hint[1]) for n in c['nodes'])
        first = min(comps, key=d)
        comps, other = [first] + [c for c in comps if c is not first], None
    per_comp = []
    for k, c in enumerate(comps):
        h = hint if k == 0 else None
        force = start and k == 0
        r = search(c, g, bbox, h, ordered=ordered, profile=profile, force=force and "strict")
        if force and not r:
            r = search(c, g, bbox, h, ordered=False, profile=profile, force="strict")
            if not r:
                r = search(c, g, bbox, h, ordered=ordered, profile=profile, force="near")
                if r: flags.append('can\'t start at the mark')
        if not r and ordered and len({e['level'] for e in c['edges']}) > 1:
            # one stroke can't finish the lower level first: lift the pen between levels
            parts = []
            for lvl in sorted({e['level'] for e in c['edges']}):
                sub = dict(nodes=c['nodes'], edges=[e for e in c['edges'] if e['level'] == lvl])
                for sc in components(dict(nodes=sub['nodes'], edges=sub['edges'])):
                    if sc['edges']:
                        parts.append(search(sc, g, bbox, h if not parts else None, keep=1, ordered=False, profile=profile)[:1])
            if all(parts):
                trail_paths = [p[0] for p in parts]
                r = [dict(cost=sum(p['cost'] for p in trail_paths) / len(trail_paths),
                          trail=None, paths=[s for p in trail_paths for s in walk_to_path(p['trail'], p.get('breaks', ()))],
                          len=sum(p['len'] for p in trail_paths) / len(trail_paths),
                          turn=sum(p['turn'] for p in trail_paths), dir=sum(p['dir'] for p in trail_paths) / len(trail_paths))]
                flags.append('pen lift between parts')
        if not r:
            r = search(c, g, bbox, h, ordered=False, profile=profile)
            if r: flags.append('build order not kept')
        if not r:
            return None
        for x in r:
            if x.get('trail') is not None: x['paths'] = walk_to_path(x['trail'], x.get('breaks', ()))
        per_comp.append(r)
    # guess #1 = every piece's best walk; the others swap in the cheapest single-piece
    # alternatives (the full product explodes on many-piece glyphs like the dotted circle)
    picks = [tuple(0 for _ in per_comp)]
    alts = sorted((per_comp[k][j]['cost'] - per_comp[k][0]['cost'], k, j)
                  for k in range(len(per_comp)) for j in range(1, len(per_comp[k])))
    for _, k, j in alts[:profile.top_n - 1]:
        picks.append(tuple(j if i == k else 0 for i in range(len(per_comp))))
    combos = []
    orders = [(pick, None) for pick in picks]
    if other: orders.insert(1, (picks[0], other))      # same cost as #1: kept right after it
    for pick, seq in orders:
        rs = [per_comp[k][j] for k, j in enumerate(pick)]
        if seq: rs = [rs[k] for k in seq]
        combos.append(dict(cost=round(sum(r['cost'] for r in rs) / len(rs), 4),
                           path=[s for r in rs for s in r['paths']],
                           length=round(sum(r['len'] for r in rs) / len(rs), 3),
                           turning_deg=round(math.degrees(sum(r['turn'] for r in rs))),
                           direction=round(sum(r['dir'] for r in rs) / len(rs), 3)))
    combos.sort(key=lambda c: c['cost'])
    cands = combos[:profile.top_n]
    for i, c in enumerate(cands, 1): c['rank'] = i
    if any(n['kind'] == 'pseudo' for n in g['nodes'].values()) and hint is None:
        flags.append('closed loop (start guessed)')
    if g['merged']: flags.append('crossing merged')
    g = out_g
    return dict(
        strokeWidth=round(g['width']),
        nodes={k: dict(x=round(v['xy'][0]), y=round(v['xy'][1]), kind=v['kind'], **({'sharp': True} if v.get('sharp') else {}), **({'stop': True} if v.get('stop') else {}))
               for k, v in g['nodes'].items()},
        edges={e['id']: dict(a=e['a'], b=e['b'], length=round(e['len']), level=e['level'],
                             points=[[round(x), round(y)] for x, y in rdp(e['pts'], 1.2)],
                             **({'dot': round(e['dot'])} if e.get('dot') else {}), **({'ctrl': e['ctrl']} if e.get('ctrl') else {}))
               for e in g['edges']},
        candidates=cands, searchFlags=flags, **({'cornerParts': g['parts']} if g.get('parts') else {}))


# ---------------------------------------------------------------- paths -> strokes

def path_geometry(edges, path):
    """Pen strokes as point arrays, or ValueError if the path isn't a valid walk."""
    covered, out = set(), []
    if not path: raise ValueError('the path is empty')
    for stroke in path:
        P, end = [], None
        for ref in stroke:
            eid, sign = ref[:-1], ref[-1:]
            if eid not in edges or sign not in '+-':
                raise ValueError(f'{ref!r} is not an edge id + "+" or "-"')
            e = edges[eid]; fwd = sign == '+'
            a, b = (e['a'], e['b']) if fwd else (e['b'], e['a'])
            if end is not None and a != end:
                raise ValueError(f'{ref} starts at {a}, but the pen is at {end}')
            Q = e['points'] if fwd else e['points'][::-1]
            P.extend(Q if not P else Q[1:]); end = b; covered.add(eid)
        out.append(np.array(P, float))
    missing = set(edges) - covered
    if missing:
        raise ValueError('does not cover ' + ', '.join(sorted(missing, key=lambda s: int(s[1:]))))
    return out


def resample(P, step=8.0):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.arange(0, d[-1] + 1e-9, step)
    if s[-1] < d[-1]: s = np.r_[s, d[-1]]
    return np.c_[np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], s


def rdp(P, eps):
    P = np.asarray(P, float)
    if len(P) < 3: return P
    a, b = P[0], P[-1]; ab = b - a; n = np.linalg.norm(ab)
    R = P - a
    d = np.abs(ab[0] * R[:, 1] - ab[1] * R[:, 0]) / n if n > 1e-9 else np.linalg.norm(R, axis=1)
    i = int(np.argmax(d))
    if d[i] <= eps: return np.array([a, b])
    return np.vstack([rdp(P[:i + 1], eps)[:-1], rdp(P[i:], eps)])


def segment(P, w):
    """Primitive strokes: cut where the vertical movement reverses by more than half a stroke
    width (Teulings & Schomaker up/down strokes). The page's segmentStroke is the same rule."""
    if len(P) < 2:
        return [dict(points=[[round(P[0][0]), round(P[0][1])]] * 2, down=False, length=0)]
    P, s = resample(P)
    hyst = 0.5 * w
    cuts, ref, trend = [], 0, 0
    for i in range(1, len(P)):
        dy = P[i, 1] - P[ref, 1]
        if trend >= 0 and dy < -hyst:
            if trend > 0: cuts.append(ref)
            trend, ref = -1, i
        elif trend <= 0 and dy > hyst:
            if trend < 0: cuts.append(ref)
            trend, ref = 1, i
        elif (trend > 0 and P[i, 1] > P[ref, 1]) or (trend < 0 and P[i, 1] < P[ref, 1]):
            ref = i
    bounds = [0] + cuts + [len(P) - 1]
    prims = []
    for a, b in zip(bounds, bounds[1:]):
        if b <= a: continue
        v = P[b] - P[a]
        ang = math.degrees(math.atan2(v[1], v[0])) % 360
        prims.append(dict(points=[[round(x), round(y)] for x, y in rdp(P[a:b + 1], 1.5)],
                          down=bool(210 <= ang <= 330), length=round(s[b] - s[a])))
    return prims


def finalize(res, fix, profile=INDIC):
    """Apply a hand fix (if any) and segment the chosen path. A fix's split points cut the
    edges first (graph.split); the path then uses the cut edges' ids. Split points with no path
    or guess: guess #1, the pen lifting at them. (A fix's "graph", the centreline's own edits, is
    applied before this: res is the edited analysis.) A fix's "timing" (how some joins are timed, for the
    page's writer) does not touch the path: it is kept as it is, alone too (then the path is
    automatic)."""
    cands = res['candidates']
    chosen, source, err, edges, splits = cands[0]['path'], 'auto', None, res['edges'], None
    timing = (fix or {}).get('timing')
    fix = {k: v for k, v in (fix or {}).items() if k not in ('graph', 'timing', 'headline')}   # (headline: headline.apply)
    if fix:
        try:
            lifts = []
            if fix.get('splits'):
                splits = fix['splits']
                _, edges, parts, lifts = split(res['nodes'], res['edges'], splits, res['strokeWidth'])
            if 'candidate' in fix:
                k = int(fix['candidate'])
                if not 1 <= k <= len(cands): raise ValueError(f'there are {len(cands)} guesses')
                chosen = cands[k - 1]['path'] if not splits else rewrite(cands[k - 1]['path'], parts)
            elif 'path' not in fix and splits:
                chosen = lift_breaks(rewrite(cands[0]['path'], parts), edges, lifts)
            elif 'path' in fix:
                chosen = fix['path']
                if (res.get('cornerParts') or res.get('taughtParts') or res.get('headParts')) and not splits:
                    try: path_geometry(edges, chosen)
                    except ValueError:              # a path saved before corners were nodes, or before the
                        for parts in (res.get('headParts'), res.get('taughtParts'), res.get('cornerParts')):   # lines were cut for the
                            if not parts: continue  # letter as taught or at the headline: its edges as they were then
                            old = rewrite(chosen, parts)
                            if parts is res.get('cornerParts') and res.get('taughtParts'): old = rewrite(old, res['taughtParts'])
                            try: path_geometry(edges, old); chosen = old; break
                            except ValueError: pass
            else:
                raise ValueError('expected "candidate" or "path"')
            path_geometry(edges, chosen)
            source = 'fix'
        except (ValueError, TypeError, KeyError) as e:
            err = str(e) or 'invalid entry'
            chosen, edges, splits = cands[0]['path'], res['edges'], None
    strokes = [dict(primitives=segment(P, res['strokeWidth'])) for P in path_geometry(edges, chosen)]
    ids = [r[:-1] for s in chosen for r in s]
    flags = list(res['searchFlags'])
    # a close call only matters when the runner-up starts somewhere else or the other way
    # round; two walks differing only in where a retrace goes are not worth a look
    # (the same strokes in another order, the pieces of ink longer first, is not one either)
    strokes_of = lambda c: sorted(map(tuple, c['path']))
    runner = next((c for c in cands[1:] if strokes_of(c) != strokes_of(cands[0])), None) if cands else None
    if runner and not cands[0].get('taught') and runner['cost'] - cands[0]['cost'] < profile.close:
        starts = lambda c: [st[0] for st in c['path']]
        if starts(cands[0]) != starts(runner): flags.insert(0, 'close call')
    if res.get('taughtMiss') and source == 'auto': flags.append('not as taught')
    if len(ids) > len(set(ids)): flags.append('retrace')
    if len(chosen) > 1: flags.append(f'{len(chosen)} pen strokes')
    return dict(source=source, path=chosen, **({'splits': splits} if splits else {}), **({'timing': timing} if timing else {}),
                **({'fixError': err} if err else {})), strokes, flags


def as_graph(U, width):
    """A joined unit's centreline (ductus.json format) as build_graph's graph, for rank()."""
    nodes = {k: dict(xy=np.array([v['x'], v['y']], float), kind=v['kind'], **({'sharp': True} if v.get('sharp') else {}), **({'stop': True} if v.get('stop') else {}))
             for k, v in U['nodes'].items()}
    edges = []
    for k, e in U['edges'].items():
        P = np.array(e['points'], float)
        edges.append(dict(id=k, a=e['a'], b=e['b'], pts=P, len=plen(P), level=e['level'], **({'dot': e['dot']} if e.get('dot') else {}),
                          **({'ctrl': e['ctrl']} if e.get('ctrl') else {})))
    edges.sort(key=lambda e: int(e['id'][1:]))
    return dict(nodes=nodes, edges=edges, width=width, merged=[])
