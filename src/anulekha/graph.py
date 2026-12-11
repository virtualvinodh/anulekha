"""
Editing centreline graphs (ductus.json format: nodes {id: {x, y, kind}}, edges {id: {a, b,
level, length, points}}).

    split(nodes, edges, splits, w)    -> (nodes, edges, parts, lifts): edges cut at split points (pen lifts)
    rewrite(path, parts)              -> a path over the uncut edges, rewritten for the cut ones
    join(U, wu, S, ws, dx, dy, level) -> (unit, joint | None): S placed at (dx, dy) joined to U where
                                         their centrelines touch (one graph, written as one)

    edit(nodes, edges, ops, w)        -> (nodes, edges, problems): the centreline edited by hand (delete,
                                         merge, move nodes, mark corners, lift the pen; a glyph fix's "graph")
    lift_breaks(path, edges, lifts)   -> a path broken where it reaches a lift point

split() is the one rule for split points: a viewer that cuts edges itself must do the same.
"""
import math


def _rnd(v):
    return math.floor(v + 0.5)


def _num(i):
    return int(i[1:])


def split(nodes, edges, splits, w):
    """Cut edges at split points, in order. nodes {id: {x, y, kind}}, edges {id: {a, b, length,
    level, points}} as in ductus.json (not changed: copies come back). Each point goes to the
    nearest place on the centreline; within a quarter stroke width of that edge's end it is that
    node (a lift point at a junction, no cut). Otherwise the edge is cut there: the part from its
    start keeps the id, the rest gets the next new id (e<largest + 1>, in the order of the
    points that cut), the new node n<largest + 1> (kind "split").
    Returns (nodes, edges, parts, lifts): parts = {original edge id: [ids in "+" order]} for the
    edges that were cut, lifts = [node id per split point]."""
    nodes = {k: dict(v) for k, v in nodes.items()}
    edges = {k: dict(v, points=[list(p) for p in v["points"]]) for k, v in edges.items()}
    ne, nn = max(map(_num, edges), default=0), max(map(_num, nodes), default=0)
    parts, owner, lifts = {}, {k: k for k in edges}, []
    for px, py in splits:
        best = None
        for eid, e in edges.items():
            P = e["points"]
            for i in range(1, len(P)):
                ax, ay = P[i - 1]; bx, by = P[i]
                vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
                u = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2)) if L2 else 0.0
                qx, qy = ax + u * vx, ay + u * vy
                d = math.hypot(px - qx, py - qy)
                if best is None or d < best[0]: best = (d, eid, i, qx, qy)
        if best is None: continue
        _, eid, i, qx, qy = best
        e = edges[eid]
        ends = sorted((math.hypot(qx - nodes[n]["x"], qy - nodes[n]["y"]), n) for n in (e["a"], e["b"]))
        if ends[0][0] < 0.25 * w:
            lifts.append(ends[0][1]); continue
        q = [_rnd(qx), _rnd(qy)]
        P = e["points"]
        first = P[:i] + ([q] if q != P[i - 1] else [])
        rest = ([q] if q != P[i] else []) + P[i:]
        ne += 1; nn += 1
        nid, new = f"n{nn}", f"e{ne}"
        nodes[nid] = dict(x=q[0], y=q[1], kind="split")
        plen = lambda Q: _rnd(sum(math.hypot(Q[j][0] - Q[j - 1][0], Q[j][1] - Q[j - 1][1]) for j in range(1, len(Q))))
        edges[new] = dict(a=nid, b=e["b"], length=plen(rest), level=e["level"], points=rest)
        edges[eid] = dict(e, b=nid, length=plen(first), points=first)
        edges[eid].pop("ctrl", None)
        o = owner[eid]; owner[new] = o
        seq = parts.setdefault(o, [o])
        seq.insert(seq.index(eid) + 1, new)
        lifts.append(nid)
    return nodes, edges, parts, lifts


def _closest(p, edges):
    """(distance, edge id, nearest point) from p to the nearest place on edges."""
    best = (math.inf, None, None)
    px, py = p
    for eid, e in edges.items():
        P = e["points"]
        for i in range(1, len(P)):
            ax, ay = P[i - 1]; bx, by = P[i]
            vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
            u = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2)) if L2 else 0.0
            qx, qy = ax + u * vx, ay + u * vy
            d = math.hypot(px - qx, py - qy)
            if d < best[0]: best = (d, eid, (qx, qy))
    return best


def _plen(Q):
    return _rnd(sum(math.hypot(Q[j][0] - Q[j - 1][0], Q[j][1] - Q[j - 1][1]) for j in range(1, len(Q))))


def join(U, wu, S, ws, dx, dy, level):
    """Add glyph S (its centreline: nodes, edges as in ductus.json) placed at (dx, dy) to the
    centreline U (same format; the joined unit so far, stroke width wu), joining the two where
    their ink touches: the nearest pair of a node on one and a place on the other's centreline,
    if closer than half of both stroke widths together. The other's edge is cut there (split();
    near its end, that end node is used) and the node becomes a junction of both, S's edges
    reaching it run on to it. S's ids continue after U's (n<k+1>.., e<m+1>..), its edges get
    `level`. Returns (unit, joint): joint = {"at": [x, y], "d": distance} or None when they
    don't touch (S is then added unjoined)."""
    S_nodes = {k: dict(v, x=v["x"] + dx, y=v["y"] + dy) for k, v in S["nodes"].items()}
    S_edges = {k: dict(v, level=level, points=[[x + dx, y + dy] for x, y in v["points"]]) for k, v in S["edges"].items()}
    U_nodes, U_edges = U["nodes"], U["edges"]
    best = None                                   # (d, side, node id, edge id, point)
    for nid, n in S_nodes.items():
        d, eid, q = _closest((n["x"], n["y"]), U_edges)
        if eid and (best is None or d < best[0]): best = (d, "S", nid, eid, q)
    for nid, n in U_nodes.items():
        d, eid, q = _closest((n["x"], n["y"]), S_edges)
        if eid and (best is None or d < best[0]): best = (d, "U", nid, eid, q)
    joint, merge = None, None                     # merge: (S node to drop, U node it becomes)
    if best and best[0] <= 0.5 * (wu + ws):
        d, side, nid, eid, q = best
        if side == "S":                           # an S node onto a U edge: cut U there
            U_nodes, U_edges, _, lifts = split(U_nodes, U_edges, [list(q)], wu)
            merge = (nid, lifts[0])
        else:                                     # a U node onto an S edge: cut S there
            S_nodes, S_edges, _, lifts = split(S_nodes, S_edges, [list(q)], ws)
            merge = (lifts[0], nid)
        at = U_nodes[merge[1]]
        joint = dict(at=[at["x"], at["y"]], d=_rnd(d))
    # S's ids after U's
    nn, ne = max(map(_num, U_nodes), default=0), max(map(_num, U_edges), default=0)
    rn = {k: f"n{nn + i}" for i, k in enumerate(sorted((k for k in S_nodes if not merge or k != merge[0]), key=_num), 1)}
    re_ = {k: f"e{ne + i}" for i, k in enumerate(sorted(S_edges, key=_num), 1)}
    if merge: rn[merge[0]] = merge[1]
    nodes = {k: dict(v) for k, v in U_nodes.items()}
    edges = {k: dict(v, points=[list(p) for p in v["points"]]) for k, v in U_edges.items()}
    for k, v in S_nodes.items():
        if not merge or k != merge[0]: nodes[rn[k]] = dict(v)
    if merge: nodes[merge[1]] = dict(nodes[merge[1]], kind="junction")
    J = [nodes[merge[1]]["x"], nodes[merge[1]]["y"]] if merge else None
    for k, v in S_edges.items():
        P = [list(p) for p in v["points"]]
        a, b = rn[v["a"]], rn[v["b"]]
        if merge and v["a"] == merge[0] and P[0] != J: P = [J] + P        # run on to the joint
        if merge and v["b"] == merge[0] and P[-1] != J: P = P + [J]
        edges[re_[k]] = dict(v, a=a, b=b, points=P, length=_plen(P))
    if merge:
        for k, v in edges.items():                # U's own edges at the joint end exactly there
            if k in re_.values(): continue
            if v["a"] == merge[1] and v["points"][0] != J: v["points"][0] = J
            if v["b"] == merge[1] and v["points"][-1] != J: v["points"][-1] = J
    return dict(nodes=nodes, edges=edges), joint


def rewrite(path, parts):
    """A path over the uncut edges, in the cut edges' ids."""
    out = []
    for stroke in path:
        s = []
        for ref in stroke:
            ids = parts.get(ref[:-1])
            if not ids: s.append(ref)
            elif ref[-1] == "+": s += [i + "+" for i in ids]
            else: s += [i + "-" for i in reversed(ids)]
        out.append(s)
    return out


def lift_breaks(path, edges, lifts):
    """The path's pen strokes broken where the pen reaches a lift point (a node in lifts) in the
    middle of a stroke: the pen lifts there."""
    lifts, out = set(lifts), []
    for stroke in path:
        cur = []
        for i, ref in enumerate(stroke):
            cur.append(ref)
            e = edges[ref[:-1]]
            if i < len(stroke) - 1 and (e["b"] if ref[-1] == "+" else e["a"]) in lifts:
                out.append(cur); cur = []
        if cur: out.append(cur)
    return out


# ---------------------------------------------------------------- editing the centreline by hand
# A glyph fix's "graph": [{"op": "delete", "at": [x, y]}, {"op": "merge", "at": [x, y], "with":
# [x2, y2]}, {"op": "move", "at": [x, y], "to": [x2, y2]}], applied in order to the analysed
# centreline (before split points and the choice of path). A node is named by where it is (the
# nearest within NODE_HIT stroke widths), not by its id: ids change when the analysis does.
NODE_HIT = 1.0          # stroke widths: how near "at" must be to a node
MERGE_SHORT = 1.5       # stroke widths: an edge between merged nodes shorter than this goes,
MERGE_STRAIGHT = 1.2    # and one no longer than this x the distance between them (the gap itself:
                        # the analysis already joins junctions closer than geometry.BRIDGE = 1.5
                        # widths, so a pair merged by hand is further apart); a real curve stays
BEND_MAX = 3.0          # stroke widths: a move bends an edge over at most this (or half of it)
SMOOTH_DEG = 45         # a node an edit leaves with two edges is dissolved only if the line runs on
                        # through it turning less than this; at a sharper turn it stays, a corner
CORNER_HIT = 0.5        # stroke widths: a corner edit this near a node is that node, else a place on the
CORNER_REACH = 1.0      # line within this; a corner is made sharp: lines fitted to its two arms
CORNER_ARM = (0.75, 2.0)  # (this far out, in widths) meet at the corner, the rounded stretch
CORNER_MOVE = 1.0       # (the first CORNER_ARM[0]) runs straight to it; it moves at most this far
LIFT_HIT = 0.6          # stroke widths: a lift this near a node is at that node;
LIFT_NEAR = 1.5         # a lift on a line this near a junction takes that line off the junction
LIFT_STRAIGHT = 60      # degrees: at a junction, two lines carrying on through it within this stay one stroke
LINE_HIT = 1.0          # stroke widths: a line edit's "at" (and "to") this near a line is on it
PULL_ALONG = 1.5        # stroke widths: a line pulled off a node with it is named by its point this far out (or half way)
PULL_MIN = 0.25         # stroke widths: a node is pulled apart at least this far
LINE_OPS = ("straighten", "smooth", "bend", "spline", "run")
OPS_ANYWHERE = ("fitall",)  # edits of the whole glyph (no "at")
OPS = ("delete", "merge", "move", "corner", "lift", "node", "start", "pull") + LINE_OPS + OPS_ANYWHERE   # (start: where the pen starts; not an edit
                                                                                            # of the centreline, ranked by build.edited)


def _cum(P):
    c = [0.0]
    for i in range(1, len(P)): c.append(c[-1] + math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
    return c


def _at(P, c, s):
    s = min(max(s, 0.0), c[-1])
    for i in range(1, len(P)):
        if c[i] >= s:
            t = (s - c[i - 1]) / (c[i] - c[i - 1]) if c[i] > c[i - 1] else 0.0
            return [P[i - 1][0] + t * (P[i][0] - P[i - 1][0]), P[i - 1][1] + t * (P[i][1] - P[i - 1][1])]
    return list(P[-1])


def _between(P, s0, s1):
    """The stretch of the polyline P from arc length s0 to s1."""
    c = _cum(P)
    out = [_at(P, c, s0)] + [list(P[i]) for i in range(len(P)) if s0 < c[i] < s1] + [_at(P, c, s1)]
    return [q for i, q in enumerate(out) if i == 0 or q != out[i - 1]]


def _line(P, s0, s1, n=12):
    """The straight line best fitted to the stretch s0..s1 of P: (a point on it, its direction)."""
    c = _cum(P)
    Q = [_at(P, c, s0 + (s1 - s0) * k / n) for k in range(n + 1)]
    mx, my = sum(q[0] for q in Q) / len(Q), sum(q[1] for q in Q) / len(Q)
    sxx = sum((q[0] - mx) ** 2 for q in Q); syy = sum((q[1] - my) ** 2 for q in Q); sxy = sum((q[0] - mx) * (q[1] - my) for q in Q)
    a = 0.5 * math.atan2(2 * sxy, sxx - syy)
    return (mx, my), (math.cos(a), math.sin(a))


def _ends_at(edges, nid):
    """The edge ends at node nid: [(edge id, its points leading away from nid, "a" | "b")]."""
    out = []
    for k, e in edges.items():
        if e["a"] == nid: out.append((k, e["points"], "a"))
        if e["b"] == nid: out.append((k, e["points"][::-1], "b"))
    return out


def _seg_dist(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; L2 = vx * vx + vy * vy
    u = max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L2)) if L2 else 0.0
    return math.hypot(p[0] - a[0] - u * vx, p[1] - a[1] - u * vy)


def _sharpen(nodes, edges, nid, w):
    """Make the turn at a node with two edge ends sharp: the lines fitted to its two arms meet at
    the corner (if they meet within CORNER_MOVE widths; else it stays where it is) and the rounded
    stretch near it runs straight to it."""
    ends = _ends_at(edges, nid)
    if len(ends) != 2: return
    n, arms = nodes[nid], []
    for k, P, end in ends:
        L = _cum(P)[-1]
        arms.append((k, end, P, L, min(CORNER_ARM[0] * w, L / 3), min(CORNER_ARM[1] * w, 2 * L / 3)))
    q = (n["x"], n["y"])
    if all(L > 0 for _, _, _, L, _, _ in arms):
        (c1, d1), (c2, d2) = (_line(P, a0, a1) for _, _, P, _, a0, a1 in arms)
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) >= 0.5:                                 # they meet at 30° or more (a turn, not straight on)
            t = ((c2[0] - c1[0]) * d2[1] - (c2[1] - c1[1]) * d2[0]) / den
            x = (c1[0] + t * d1[0], c1[1] + t * d1[1])
            if math.hypot(x[0] - q[0], x[1] - q[1]) <= CORNER_MOVE * w: q = x
    q = [_rnd(q[0]), _rnd(q[1])]
    rnd = lambda Q: [[_rnd(x), _rnd(y)] for x, y in Q]
    if arms[0][0] == arms[1][0]:                            # a loop: both ends of the one edge
        k = arms[0][0]; P = edges[k]["points"]; L = _cum(P)[-1]
        a0 = {end: a for _, end, _, _, a, _ in arms}
        pts = [q] + rnd(_between(P, a0["a"], L - a0["b"])) + [q]
        edges[k] = dict(edges[k], points=pts, length=_plen(pts))
    else:
        for k, end, P, L, a0, _ in arms:
            away = [q] + rnd(_between(P, a0, L))
            pts = away if end == "a" else away[::-1]
            edges[k] = dict(edges[k], points=pts, length=_plen(pts))
    nodes[nid] = dict(n, x=q[0], y=q[1])


def _straighten(nodes, edges, nid, w):
    """A junction made sharp by hand: every line into it runs straight in over its first
    CORNER_ARM[0] widths, along its direction further out (CORNER_ARM), and the junction moves to
    where those lines best meet (least squares, at most CORNER_MOVE widths). Unlike the analysis's
    own straightening (geometry.STRAIGHTEN), curved lines and lines that meet untidily are done too:
    it was asked for."""
    n, lines, ends = nodes[nid], [], []
    for k, P, end in _ends_at(edges, nid):
        if edges[k].get("dot"): continue
        L = _cum(P)[-1] / (2 if edges[k]["a"] == edges[k]["b"] else 1)
        a0, a1 = min(CORNER_ARM[0] * w, L / 3), min(CORNER_ARM[1] * w, 2 * L / 3)
        ends.append((k, end, a0))
        if a1 - a0 >= 0.4 * w: lines.append(_line(P, a0, a1))
    q = (n["x"], n["y"])
    if len(lines) >= 2:
        A = [[0.0, 0.0], [0.0, 0.0]]; b = [0.0, 0.0]
        for (cx, cy), (dx, dy) in lines:
            M = [[1 - dx * dx, -dx * dy], [-dx * dy, 1 - dy * dy]]
            for i in range(2):
                for j in range(2): A[i][j] += M[i][j]
                b[i] += M[i][0] * cx + M[i][1] * cy
        det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
        if abs(det) > 1e-6:
            x = ((b[0] * A[1][1] - A[0][1] * b[1]) / det, (A[0][0] * b[1] - A[1][0] * b[0]) / det)
            if math.hypot(x[0] - q[0], x[1] - q[1]) <= CORNER_MOVE * w: q = x
    q = [_rnd(q[0]), _rnd(q[1])]
    rnd = lambda Q: [[_rnd(x), _rnd(y)] for x, y in Q]
    for k, end, a0 in ends:                    # one end at a time (a loop's two ends both come round)
        P = edges[k]["points"]; L = _cum(P)[-1]
        pts = [q] + rnd(_between(P, a0, L)) if end == "a" else rnd(_between(P, 0, L - a0)) + [q]
        pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        edges[k] = dict(edges[k], points=pts, length=_plen(pts))
    nodes[nid] = dict(n, x=q[0], y=q[1])


def _node(nodes, edges, at, w, new_edge):
    """The node edit: a place where the pen may start, end or turn back (a retrace), which the search
    keeps ("stop": True; it folds corners away, so a corner alone offers no choice). On a line: cut
    there, a node of kind "node" (no turn made; the hand does not treat it as a corner). A node with
    two edges (a corner): marked "stop" too, staying a corner. On a stop node: undone (a "node" is
    joined into its line again, a corner only unmarked). Returns a problem, or None."""
    best = None
    for k, n in nodes.items():
        d = math.hypot(n["x"] - at[0], n["y"] - at[1])
        if best is None or d < best[0]: best = (d, k)
    nid = best[1] if best and best[0] <= CORNER_HIT * w else None
    if nid is not None:
        n, ends = nodes[nid], _ends_at(edges, nid)
        if n.get("stop"):
            if n.get("kind") == "node" and len(ends) == 2 and ends[0][0] != ends[1][0]:
                _join_at(nodes, edges, nid, new_edge())
            else:
                n.pop("stop", None)
            return None
        if len(ends) != 2: return f"{nid} has {len(ends)} line ends: the pen can start, end or turn there already (skipped)"
        n["stop"] = True
        return None
    d, eid, q = _closest(at, edges)
    if eid is None or d > CORNER_REACH * w: return "no node or line there (skipped)"
    if edges[eid].get("dot"): return "a dot can't have a node (skipped)"
    e, P = edges[eid], edges[eid]["points"]
    i = min(range(1, len(P)), key=lambda i: _seg_dist(q, P[i - 1], P[i]))
    q = [_rnd(q[0]), _rnd(q[1])]
    nid = f"n{max(map(_num, nodes), default=0) + 1}"
    nodes[nid] = dict(x=q[0], y=q[1], kind="node", stop=True)
    first = [list(p) for p in P[:i]] + ([q] if q != list(P[i - 1]) else [])
    rest = ([q] if q != list(P[i]) else []) + [list(p) for p in P[i:]]
    new = new_edge()                                        # (a closed loop: its own node and this one, two edges)
    edges[new] = dict(e, a=nid, b=e["b"], length=_plen(rest), points=rest)
    edges[eid] = dict(e, b=nid, length=_plen(first), points=first)
    return None


def _corner(nodes, edges, at, w, new_edge):
    """The corner edit: a node with two edges, or a place on the line (cut there), becomes a sharp
    corner; a junction is straightened (_straighten) and marked sharp; a loop's own node is marked
    sharp; on a corner or a sharp node it is undone (a corner's two edges join again, the turn
    rounded; a junction is no longer sharp, its lines stay straight). Returns a problem, or None."""
    best = None
    for k, n in nodes.items():
        d = math.hypot(n["x"] - at[0], n["y"] - at[1])
        if best is None or d < best[0]: best = (d, k)
    nid = best[1] if best and best[0] <= CORNER_HIT * w else None
    if nid is None:
        d, eid, q = _closest(at, edges)
        if eid is None or d > CORNER_REACH * w: return "no node or line there (skipped)"
        if edges[eid].get("dot"): return "a dot can't have a corner (skipped)"
        e, P = edges[eid], edges[eid]["points"]
        i = min(range(1, len(P)), key=lambda i: _seg_dist(q, P[i - 1], P[i]))
        q = [_rnd(q[0]), _rnd(q[1])]
        nid = f"n{max(map(_num, nodes), default=0) + 1}"
        nodes[nid] = dict(x=q[0], y=q[1], kind="corner")
        first = [list(p) for p in P[:i]] + ([q] if q != list(P[i - 1]) else [])
        rest = ([q] if q != list(P[i]) else []) + [list(p) for p in P[i:]]
        new = new_edge()
        edges[new] = dict(e, a=nid, b=e["b"], length=_plen(rest), points=rest)
        edges[eid] = dict(e, b=nid, length=_plen(first), points=first)
        _sharpen(nodes, edges, nid, w)
        return None
    n, ends = nodes[nid], _ends_at(edges, nid)
    if any(edges[k].get("dot") for k, _, _ in ends): return "a dot can't be a corner (skipped)"
    loop = len(ends) == 2 and ends[0][0] == ends[1][0]
    if n.get("sharp"):                                      # undo: no longer sharp
        nodes[nid] = {k: v for k, v in n.items() if k != "sharp"}
    elif n.get("kind") == "corner" and len(ends) == 2 and not loop:
        _join_at(nodes, edges, nid, new_edge(), soften=w)   # undo: the edges join, the turn rounded
    elif len(ends) == 1:
        return "an end isn't a corner (skipped)"
    elif len(ends) == 2:
        _sharpen(nodes, edges, nid, w)
        if loop: nodes[nid]["sharp"] = True
    else:                                                   # a junction: straight lines into it, sharp
        _straighten(nodes, edges, nid, w)
        nodes[nid] = dict(nodes[nid], sharp=True)
    return None


def _lift(nodes, edges, at, w, new_edge):
    """The pen lifts here (the Split tool): the centreline is taken apart there, so every way to walk
    it lifts the pen there and the letter is ranked again. On a line: cut, each side its own end. At a
    node with two edges: they part. At a junction: the lines that carry straight on through it stay
    together (a bowl the stem meets), the others come off it; on a line near a junction (LIFT_NEAR):
    that line comes off it. Returns a problem, or None."""
    new_node = lambda: f"n{max(map(_num, nodes), default=0) + 1}"
    def detach(k, end, nid):
        n = new_node(); nodes[n] = dict(x=nodes[nid]["x"], y=nodes[nid]["y"], kind="end"); edges[k][end] = n
    best = None
    for k, n in nodes.items():
        d = math.hypot(n["x"] - at[0], n["y"] - at[1])
        if best is None or d < best[0]: best = (d, k)
    nid = best[1] if best and best[0] <= LIFT_HIT * w else None
    if nid is None:
        d, eid, q = _closest(at, edges)
        if eid is None or d > CORNER_REACH * w: return "no node or line there (skipped)"
        e = edges[eid]
        if e.get("dot"): return "a dot is a tap already (skipped)"
        deg = _deg(nodes, edges)
        for end in ("a", "b"):                       # near a junction: that line off it
            n = nodes[e[end]]
            if deg.get(e[end], 0) >= 3 and math.hypot(n["x"] - q[0], n["y"] - q[1]) <= LIFT_NEAR * w:
                detach(eid, end, e[end]); return None
        P = e["points"]
        i = min(range(1, len(P)), key=lambda i: _seg_dist(q, P[i - 1], P[i]))
        q = [_rnd(q[0]), _rnd(q[1])]
        first = [list(p) for p in P[:i]] + ([q] if q != list(P[i - 1]) else [])
        rest = ([q] if q != list(P[i]) else []) + [list(p) for p in P[i:]]
        if len(first) < 2 or len(rest) < 2: return "too near the end of the line (skipped)"
        n1 = new_node(); nodes[n1] = dict(x=q[0], y=q[1], kind="end")
        n2 = new_node(); nodes[n2] = dict(x=q[0], y=q[1], kind="end")
        new = new_edge()
        edges[new] = dict(e, a=n2, b=e["b"], length=_plen(rest), points=rest)
        edges[eid] = dict(e, b=n1, length=_plen(first), points=first)
        return None
    ends = _ends_at(edges, nid)
    if any(edges[k].get("dot") for k, _, _ in ends): return "a dot is a tap already (skipped)"
    if len(ends) <= 1: return "an end: the pen lifts there anyway (skipped)"
    if len(ends) == 2:
        k, _, end = ends[1]; detach(k, end, nid); return None
    # a junction: pair the lines that carry straight on through it
    def heading(P):
        L, s, q = _cum(P)[-1], 0.0, P[-1]
        reach = min(w, 0.5 * L)
        for i in range(1, len(P)):
            s += math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])
            if s >= reach: q = P[i]; break
        return math.atan2(q[1] - nodes[nid]["y"], q[0] - nodes[nid]["x"])
    hd = [heading(P) for _, P, _ in ends]
    pairs = sorted(((abs(180 - abs((math.degrees(hd[i] - hd[j]) + 180) % 360 - 180)), i, j)
                    for i in range(len(ends)) for j in range(i + 1, len(ends))))
    taken, keep = set(), []
    for dev, i, j in pairs:
        if dev <= LIFT_STRAIGHT and i not in taken and j not in taken: keep.append((i, j)); taken |= {i, j}
    for i, (k, _, end) in enumerate(ends):           # the rest: each line off it
        if i not in taken: detach(k, end, nid)
    for i, j in keep[1:]:                             # a second line through it: its own crossing
        n = new_node(); nodes[n] = dict(x=nodes[nid]["x"], y=nodes[nid]["y"], kind="corner")
        for x in (i, j): k, _, end = ends[x]; edges[k][end] = n
    for n in [nid] + [edges[ends[i][0]][ends[i][2]] for i, _ in keep[1:]]:
        if n in nodes and len(_ends_at(edges, n)) == 2 and _turn_at(nodes, edges, n, w) < SMOOTH_DEG:
            _join_at(nodes, edges, n, new_edge())
    return None


def _deg(nodes, edges):
    d = {n: 0 for n in nodes}
    for e in edges.values():
        d[e["a"]] = d.get(e["a"], 0) + 1
        d[e["b"]] = d.get(e["b"], 0) + 1
    return d


def _s_on(P, q):
    """The arc length along P of the place on it nearest q."""
    c, best = _cum(P), (math.inf, 0.0)
    for i in range(1, len(P)):
        ax, ay = P[i - 1]; bx, by = P[i]
        vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
        u = max(0.0, min(1.0, ((q[0] - ax) * vx + (q[1] - ay) * vy) / L2)) if L2 else 0.0
        d = math.hypot(q[0] - ax - u * vx, q[1] - ay - u * vy)
        if d < best[0]: best = (d, c[i - 1] + u * (c[i] - c[i - 1]))
    return best[1]


def _line_edit(nodes, edges, op, w):
    """The line edits (spline.py shapes the line; its ends, on its nodes, stay): straighten / smooth the line nearest
    "at", or only its stretch from "at" to "to" (on the same line); bend: the line pulled by "by" where "at" is, easing
    off to its ends; spline: the line replaced by the B-spline through "ctrl" (its first and last points put on the
    line's nodes, the list turned round if it was given the other way). Returns a problem, or None."""
    from . import spline as S
    at = op["at"]
    d, eid, q = _closest(at, {k: e for k, e in edges.items() if not e.get("dot")})
    if eid is None or d > LINE_HIT * w: return "no line there (skipped)"
    e = edges[eid]
    P = [list(p) for p in e["points"]]
    if len(P) < 2: return "the line is a point (skipped)"
    c = _cum(P)
    kind = op["op"]
    if kind in ("straighten", "smooth"):
        s0, s1 = 0.0, c[-1]
        if op.get("to"):
            d2, e2, q2 = _closest(op["to"], {eid: e})
            if d2 > LINE_HIT * w: return "the second point is not on the same line (skipped)"
            s0, s1 = sorted((_s_on(P, q), _s_on(P, q2)))
            if s1 - s0 < 0.5 * w: return "the part chosen is too short (skipped)"
        Q = S.straighten(P, s0, s1, w) if kind == "straighten" else S.smooth(P, s0, s1, w)
    elif kind == "bend":
        Q = S.bend(P, _s_on(P, q), op["by"], w)
    else:
        C = [list(p) for p in op["ctrl"]]
        W = [list(p) for p in op["was"]] if op.get("was") else None
        a, b = [nodes[e["a"]]["x"], nodes[e["a"]]["y"]], [nodes[e["b"]]["x"], nodes[e["b"]]["y"]]
        if e["a"] != e["b"] and math.dist(C[0], b) + math.dist(C[-1], a) < math.dist(C[0], a) + math.dist(C[-1], b):
            C = C[::-1]; W = W[::-1] if W else None
        C[0], C[-1] = a, b
        if W:                                    # only the stretch the moved points govern changes
            W[0], W[-1] = a, b
            Q = S.local(P, W, C, w)
        else:
            Q = S.curve(C, w)
    Q = [[_rnd(x), _rnd(y)] for x, y in Q]
    Q[0], Q[-1] = list(P[0]), list(P[-1])
    Q = [p for i, p in enumerate(Q) if i == 0 or p != Q[i - 1]]
    if len(Q) < 2: Q = [list(P[0]), list(P[-1])]
    edges[eid] = dict(e, points=Q, length=_plen(Q))
    edges[eid].pop("ctrl", None)
    if kind == "spline": edges[eid]["ctrl"] = S.rnd_ctrl(C)
    return None


def _fitall(nodes, edges, op, w):
    """Every line of the glyph (not dots, not shorter than spline.MIN_LEN widths) refitted as a spline within op["tol"]
    stroke widths (default 0.15), as the Writing habits' Lines do for a whole font."""
    from . import spline as S
    tol = op.get("tol", 0.15)
    for k, e in edges.items():
        P = e["points"]
        if e.get("dot") or len(P) < 2 or _plen(P) < S.MIN_LEN * w: continue
        C = S.fit(P, w, tol)
        Q = [[_rnd(x), _rnd(y)] for x, y in S.curve(C, w)]
        Q[0], Q[-1] = list(P[0]), list(P[-1])
        Q = [p for i, p in enumerate(Q) if i == 0 or p != Q[i - 1]]
        edges[k] = dict(e, points=Q, length=_plen(Q), ctrl=S.rnd_ctrl(C))


def _route(nodes, edges, stops):
    """The shortest way along the lines (not dots, not loops) through the nodes `stops` in order: [(edge id, forward)],
    or None when there is none or it would pass a node twice."""
    import heapq
    adj = {}
    for k, e in edges.items():
        if e.get("dot") or e["a"] == e["b"]: continue
        adj.setdefault(e["a"], []).append((k, e["b"], True))
        adj.setdefault(e["b"], []).append((k, e["a"], False))
    out, seen = [], {stops[0]}
    for s, t in zip(stops, stops[1:]):
        best, prev, heap = {s: 0.0}, {}, [(0.0, s)]
        while heap:
            d, n = heapq.heappop(heap)
            if n == t: break
            if d > best.get(n, math.inf): continue
            for k, m, fwd in adj.get(n, ()):
                if m in seen and m != t: continue
                nd = d + edges[k]["length"]
                if nd < best.get(m, math.inf): best[m] = nd; prev[m] = (n, k, fwd); heapq.heappush(heap, (nd, m))
        if t not in prev: return None
        leg, n = [], t
        while n != s:
            p, k, fwd = prev[n]; leg.append((k, fwd)); n = p
        leg.reverse()
        for k, fwd in leg:
            m = edges[k]["b"] if fwd else edges[k]["a"]
            if m in seen: return None
            seen.add(m)
        out += leg
    return out


def _run(nodes, edges, op, w, new_edge, log):
    """The run edit (the Line tool, nodes picked): the lines from node "at" to node "to" (by the shortest way, through
    the nodes "via" in order) made one straight line between those two nodes, which stay where they are. A node between
    with only these two lines goes (the lines become one: a new id, logged as {"new", "from": [[id, forward], ...]} for
    a path to be rewritten); a junction, or a node made by hand (stop), stays, moved onto the line (by its share of the
    way along), its other lines bending to it. Returns a problem, or None."""
    from . import spline as S
    ids = [_nearest(nodes, q, w) for q in [op["at"]] + list(op.get("via") or []) + [op["to"]]]
    if None in ids: return "no node there (skipped)"
    if len(set(ids)) != len(ids): return "the same node twice (skipped)"
    way = _route(nodes, edges, ids)
    if not way: return "no way along the lines between those nodes (skipped)"
    seq = [ids[0]] + [edges[k]["b"] if f else edges[k]["a"] for k, f in way]
    A = (nodes[seq[0]]["x"], nodes[seq[0]]["y"]); B = (nodes[seq[-1]]["x"], nodes[seq[-1]]["y"])
    if math.dist(A, B) < 0.5 * w: return "the two ends are too close (skipped)"
    lens = [edges[k]["length"] for k, _ in way]
    total = sum(lens) or 1.0
    deg = _deg(nodes, edges)
    keep, s = [0], 0.0
    for i in range(1, len(seq) - 1):
        s += lens[i - 1]
        n = seq[i]
        if deg.get(n, 0) > 2 or nodes[n].get("stop"):
            t = s / total
            to = (_rnd(A[0] + t * (B[0] - A[0])), _rnd(A[1] + t * (B[1] - A[1])))
            d = (to[0] - nodes[n]["x"], to[1] - nodes[n]["y"])
            on_way = {k for k, _ in way}
            for k, e in edges.items():
                if k in on_way: continue
                if e["a"] == n: e["points"] = _bend_end(e["points"], True, d, w)
                if e["b"] == n: e["points"] = _bend_end(e["points"], False, d, w)
                if n in (e["a"], e["b"]): e["length"] = _plen(e["points"])
            nodes[n] = dict(nodes[n], x=to[0], y=to[1])
            keep.append(i)
    keep.append(len(seq) - 1)
    for i, j in zip(keep, keep[1:]):                # each stretch between two nodes kept: one straight line
        p, q = nodes[seq[i]], nodes[seq[j]]
        pts = [[_rnd(x), _rnd(y)] for x, y in S.resample([[p["x"], p["y"]], [q["x"], q["y"]]], S.STEP * w)]
        pts = [pt for k, pt in enumerate(pts) if k == 0 or pt != pts[k - 1]]
        part = way[i:j]
        if len(part) == 1:
            k, fwd = part[0]
            edges[k] = dict(edges[k], points=pts if fwd else pts[::-1], length=_plen(pts))
            continue
        first = edges[part[0][0]]
        lv = min(edges[k]["level"] for k, _ in part)
        for k, _ in part: del edges[k]
        for n in seq[i + 1:j]: nodes.pop(n, None)
        new = new_edge()
        edges[new] = dict(first, a=seq[i], b=seq[j], points=pts, length=_plen(pts), level=lv)
        log.append({"new": new, "from": [[k, f] for k, f in part]})
    return None


def pull_point(P, w):
    """The point naming a line pulled off a node (P leading away from it): PULL_ALONG widths out, or half way."""
    c = _cum(P)
    return [_rnd(v) for v in _at(P, c, min(PULL_ALONG * w, 0.5 * c[-1]))]


def _pull(nodes, edges, op, w, new_edge):
    """The pull edit: a junction the thinning made of two (lines meeting close together) pulled apart.
    A new node at "to", joined to the node at "at" by a short straight line; the lines named in "lines"
    (each by its pull_point) leave the old node for the new one, bent near their end as Move bends them.
    Returns a problem, or None."""
    nid = _nearest(nodes, op["at"], w)
    if nid is None: return "no node there (skipped)"
    if any(e.get("dot") and nid in (e["a"], e["b"]) for e in edges.values()): return "a dot can't be pulled apart (skipped)"
    n, to = nodes[nid], op["to"]
    d = (to[0] - n["x"], to[1] - n["y"])
    if math.hypot(*d) < PULL_MIN * w: return "not pulled far enough (skipped)"
    ends = [(k, which, pull_point(P, w)) for k, P, which in _ends_at(edges, nid)]
    pairs = sorted((math.hypot(q[0] - p[0], q[1] - p[1]), i, j) for j, q in enumerate(op["lines"]) for i, (_, _, p) in enumerate(ends))
    took, used = set(), set()
    for dist, i, j in pairs:                  # each named point to the nearest line end not yet taken
        if dist > LINE_HIT * w or i in took or j in used: continue
        took.add(i); used.add(j)
    if not took: return f"none of {nid}'s lines where the edit names them (skipped)"
    if len(took) == len(ends): return f"every line of {nid} would go with it: move it instead (skipped)"
    new = f"n{max(map(_num, nodes), default=0) + 1}"
    nodes[new] = dict(x=_rnd(to[0]), y=_rnd(to[1]), kind="junction")
    level = min(edges[k]["level"] for k, _, _ in ends)
    for i in sorted(took):
        k, which, _ = ends[i]
        e = edges[k]
        e["points"] = _bend_end(e["points"], which == "a", d, w)
        e[which] = new
        e["length"] = _plen(e["points"])
    L = math.hypot(*d)
    m = max(1, int(L // max(0.25 * w, 1.0)))
    pts = [[_rnd(n["x"] + d[0] * j / m), _rnd(n["y"] + d[1] * j / m)] for j in range(m + 1)]
    edges[new_edge()] = dict(a=nid, b=new, length=_plen(pts), level=level, points=pts)
    return None


def _nearest(nodes, at, w, skip=None):
    best = None
    for nid, n in nodes.items():
        if nid == skip: continue
        d = math.hypot(n["x"] - at[0], n["y"] - at[1])
        if best is None or d < best[0]: best = (d, nid)
    return best[1] if best and best[0] <= NODE_HIT * w else None


def _bend_end(P, at_start, d, w):
    """P (a list of points, from the end that moves if at_start, else from the other) with that end
    moved by d: the points near it follow with a smooth falloff (1 at the end, 0 from the bend's
    length on, smoothstep), over half the edge or BEND_MAX stroke widths, whichever is shorter;
    the stretch bent is first filled in (a point every quarter width) so it bends smoothly."""
    Q = P if at_start else P[::-1]
    L = sum(math.hypot(Q[i][0] - Q[i - 1][0], Q[i][1] - Q[i - 1][1]) for i in range(1, len(Q)))
    span = min(0.5 * L, BEND_MAX * w)
    out, s = [list(Q[0])], 0.0
    step = max(0.25 * w, 1.0)
    for i in range(1, len(Q)):
        a, b = Q[i - 1], Q[i]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if s < span and seg > step:            # fill in the part that bends
            k = int(seg // step)
            for j in range(1, k + 1):
                u = j * step / seg
                if u >= 1: break
                out.append([a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])])
        out.append(list(b))
        s += seg
    res, s = [], 0.0
    for i, p in enumerate(out):
        if i: s += math.hypot(p[0] - out[i - 1][0], p[1] - out[i - 1][1])
        t = s / span if span > 0 else 1.0
        f = 1.0 if i == 0 else 0.0 if t >= 1 else 1 - (3 * t * t - 2 * t * t * t)
        res.append([p[0] + f * d[0], p[1] + f * d[1]])
    res = [[_rnd(x), _rnd(y)] for x, y in res]
    res = [p for i, p in enumerate(res) if i == 0 or p != res[i - 1]] or res[:1]
    return res if at_start else res[::-1]


def _move(nodes, edges, nid, to, w):
    n = nodes[nid]
    d = (to[0] - n["x"], to[1] - n["y"])
    if d == (0, 0): return
    for e in edges.values():
        if e.get("dot") and nid in (e["a"], e["b"]):          # a dot moves as a whole
            other = e["b"] if e["a"] == nid else e["a"]
            nodes[other] = dict(nodes[other], x=_rnd(nodes[other]["x"] + d[0]), y=_rnd(nodes[other]["y"] + d[1]))
            e["points"] = [[_rnd(x + d[0]), _rnd(y + d[1])] for x, y in e["points"]]
            continue
        if e["a"] == nid: e["points"] = _bend_end(e["points"], True, d, w)
        if e["b"] == nid: e["points"] = _bend_end(e["points"], False, d, w)
        if nid in (e["a"], e["b"]): e["length"] = _plen(e["points"])
    nodes[nid] = dict(n, x=_rnd(to[0]), y=_rnd(to[1]))


def _turn_at(nodes, edges, nid, w):
    """How much the line turns (degrees) passing through a node with two edges: each edge's
    heading away from the node, a stroke width along it (or half the edge)."""
    n, heads = nodes[nid], []
    for e in edges.values():
        for end in ("a", "b"):
            if e[end] != nid: continue
            P = e["points"] if end == "a" else e["points"][::-1]
            L = sum(math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) for i in range(1, len(P)))
            reach, s, q = min(w, 0.5 * L), 0.0, P[-1]
            for i in range(1, len(P)):
                s += math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])
                if s >= reach: q = P[i]; break
            heads.append(math.atan2(q[1] - n["y"], q[0] - n["x"]))
    if len(heads) != 2: return 180.0
    between = abs((math.degrees(heads[0] - heads[1]) + 180) % 360 - 180)    # 180: straight on
    return 180.0 - between


def _join_at(nodes, edges, nid, new_id, soften=None):
    """Dissolve a node with exactly two edge ends on two different edges: the edges become one
    (new_id). soften (a stroke width): the turn there rounded (a quadratic curve over CORNER_ARM[0]
    widths each side, as thinning rounds a corner). Returns True if it did."""
    inc = [k for k, e in edges.items() if nid in (e["a"], e["b"])]
    if len(inc) != 2 or any(edges[k]["a"] == edges[k]["b"] for k in inc): return False
    f, h = edges[inc[0]], edges[inc[1]]
    P = f["points"] if f["b"] == nid else f["points"][::-1]
    Q = h["points"] if h["a"] == nid else h["points"][::-1]
    fa = f["a"] if f["b"] == nid else f["b"]
    hb = h["b"] if h["a"] == nid else h["a"]
    pts = P + Q[1:]
    if soften:
        LP, LQ = _cum(P)[-1], _cum(Q)[-1]
        r0, r1 = min(CORNER_ARM[0] * soften, LP / 3), min(CORNER_ARM[0] * soften, LQ / 3)
        A, B = _between(P, 0, LP - r0), _between(Q, r1, LQ)
        p0, p1, p2 = A[-1], P[-1], B[0]
        curve = [[(1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                  (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]] for t in (k / 8 for k in range(1, 8))]
        pts = [[_rnd(x), _rnd(y)] for x, y in A + curve + B]
        pts = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
    for k in inc: del edges[k]
    edges[new_id] = dict(a=fa, b=hb, length=_plen(pts), level=min(f["level"], h["level"]), points=pts)
    del nodes[nid]
    return True


def edit(nodes, edges, ops, w, log=None):
    """The centreline (ductus.json format, not changed: copies come back) edited by hand, ops in
    order (see above). delete: an end node takes its edge (a spur) with it; a node with two edges is
    dissolved (the two become one); a junction goes with all its edges; either node of a dot takes
    the dot; with "line": True, the line at "at" goes alone (a doubled line, a stray loop: its nodes tidied
    as below). merge: the two nodes become one: where "to" says (a node dropped on another), else an
    end merged with a junction goes to the end's place (the stroke turns there; the junction keeps
    its id), else halfway; an edge between them shorter than MERGE_SHORT stroke widths or nearly
    straight (MERGE_STRAIGHT) goes (a curve stays, as a loop), the other's edges come along (two ends
    merged: a gap closed, one continuous edge). move: the node goes there and its edges bend near
    it. corner: a node with two edges, or a place on a line (cut there), becomes a sharp corner (its
    arms' lines meet there; see _sharpen); a junction has every line run straight into it
    (_straighten) and is marked "sharp": True (the hand ends a movement there), a loop's own node only
    marked; on a corner or a sharp node it undoes that (a corner's two
    edges join again, the turn rounded): also how a corner the analysis found is taken away. lift:
    the pen lifts there, the centreline taken apart (see _lift; the Split tool). node: a place where the
    pen may start, end or turn back (a retrace), kept by the search (see _node; the Node tool). pull: a junction the
    thinning made of two pulled apart, the lines named in "lines" going to a new node at "to" (see _pull; Shift-drag in Move). straighten, smooth,
    bend, spline: a line's shape (see _line_edit; the Line tool): nodes and ids stay; a spline with "was" (the control
    points before) moves only the stretch the changed points govern. fitall (no "at"): every line refitted as a spline
    (op "tol", stroke widths). A line keeps its control points ("ctrl") until another edit changes it. run: the lines between two nodes
    made one straight line (see _run; log, if given, gets {"op": index, "new", "from"} for each line made of several).
    Afterwards nodes left with no edge go, nodes left with two are dissolved where the line runs
    on through them (turning less than SMOOTH_DEG) and kept as corners where it turns, and the kinds
    are set again (end, corner, junction; dots and a loop's own node keep theirs). New edges get new
    ids (e<largest + 1>). Returns (nodes, edges, problems): an operation that finds no node where
    it says is skipped, with a note."""
    nodes = {k: dict(v) for k, v in nodes.items()}
    edges = {k: dict(v, points=[list(p) for p in v["points"]]) for k, v in edges.items()}
    ne = [max(map(_num, edges), default=0)]
    problems = []

    def new_edge():
        ne[0] += 1
        return f"e{ne[0]}"

    for i, op in enumerate(ops):
        kind, at = op.get("op"), op.get("at")
        if kind == "start": continue
        had = {k: e["points"] for k, e in edges.items() if "ctrl" in e}   # (a line's control points go when it changes otherwise)
        _apply(nodes, edges, op, kind, at, w, new_edge, log, problems, i)
        for k, e in edges.items():
            if "ctrl" in e and not (kind == "spline" or kind == "fitall") and (k not in had or e["points"] != had[k]): e.pop("ctrl")
    deg = _deg(nodes, edges)
    loops = {e["a"] for e in edges.values() if e["a"] == e["b"]}
    for k, n in nodes.items():
        if n.get("kind") == "dot": continue
        if deg.get(k, 0) == 2 and k in loops: n["kind"] = "pseudo"        # a loop's own node
        elif deg.get(k, 0) <= 1: n["kind"] = "end"
        elif deg.get(k, 0) == 2: n["kind"] = "node" if n.get("kind") == "node" else "corner"   # a turn (or a node made by hand)
        else: n["kind"] = "junction"
        if n.get("stop") and (deg.get(k, 0) != 2 or k in loops): n.pop("stop")   # an end or junction: a stop anyway
    return nodes, edges, problems


def _apply(nodes, edges, op, kind, at, w, new_edge, log, problems, i):
    """One edit (see edit)."""
    where = f"{kind} at ({_rnd(at[0])}, {_rnd(at[1])})" if at else str(kind)
    if kind == "fitall":
        _fitall(nodes, edges, op, w)
        return
    if kind == "corner" and at:
        problem = _corner(nodes, edges, at, w, new_edge)
        if problem: problems.append(f"{where}: {problem}")
        return
    if kind == "node" and at:
        problem = _node(nodes, edges, at, w, new_edge)
        if problem: problems.append(f"{where}: {problem}")
        return
    if kind == "lift" and at:
        problem = _lift(nodes, edges, at, w, new_edge)
        if problem: problems.append(f"{where}: {problem}")
        return
    if kind == "run" and at:
        made = []
        problem = _run(nodes, edges, op, w, new_edge, made)
        if log is not None: log += [dict(m, op=i) for m in made]
        if problem: problems.append(f"{where}: {problem}")
        return
    if kind in LINE_OPS and at:
        problem = _line_edit(nodes, edges, op, w)
        if problem: problems.append(f"{where}: {problem}")
        return
    if kind == "pull" and at:
        problem = _pull(nodes, edges, op, w, new_edge)
        if problem: problems.append(f"{where}: {problem}")
        return
    if kind == "delete" and at and op.get("line"):     # one line, clicked on (its nodes stay, cleaned up below)
        d, eid, _ = _closest(at, edges)
        if eid is None or d > LINE_HIT * w:
            problems.append(f"{where}: no line there (skipped)"); return
        e = edges.pop(eid)
        _tidy(nodes, edges, {e["a"], e["b"]}, w, new_edge)
        return
    nid = _nearest(nodes, at, w) if at else None
    if nid is None:
        problems.append(f"{where}: no node there (skipped)"); return
    touched = set()
    if kind == "delete":
        dot = next((k for k, e in edges.items() if e.get("dot") and nid in (e["a"], e["b"])), None)
        inc = [k for k, e in edges.items() if nid in (e["a"], e["b"])]
        if dot:
            e = edges.pop(dot); touched |= {e["a"], e["b"]}
        elif len(inc) == 2 and not any(edges[k]["a"] == edges[k]["b"] for k in inc):
            _join_at(nodes, edges, nid, new_edge(), soften=w if nodes[nid].get("kind") == "corner" else None)
        elif len(inc) == 1 and edges[inc[0]]["a"] == edges[inc[0]]["b"]:
            problems.append(f"{where}: the only node of a loop (move it instead; skipped)"); return
        else:                              # an end (its spur) or a junction (all its edges)
            for k in inc:
                e = edges.pop(k); touched |= {e["a"], e["b"]}
        touched.discard(nid)
        if nid in nodes and not any(nid in (e["a"], e["b"]) for e in edges.values()): del nodes[nid]
    elif kind == "merge":
        other = _nearest(nodes, op.get("with") or at, w, skip=nid)
        if other is None:
            problems.append(f"{where}: no second node near ({_rnd(op['with'][0])}, {_rnd(op['with'][1])}) (skipped)"); return
        if any(e.get("dot") and (nid in (e["a"], e["b"]) or other in (e["a"], e["b"])) for e in edges.values()):
            problems.append(f"{where}: a dot can't be merged (skipped)"); return
        dg = _deg(nodes, edges)
        ends = [k for k in (nid, other) if dg.get(k, 0) == 1]
        if len(ends) == 1 and ends[0] == nid:   # the junction keeps its id (its edges stay as they are)
            nid, other = other, nid
        a, b = nodes[nid], nodes[other]
        if op.get("to"):                    # where it was dropped
            mid = tuple(op["to"])
        elif len(ends) == 1:                # an end with a junction: the stroke turns where the end is
            mid = (b["x"], b["y"])
        else:                               # a crossing found as two, a gap: halfway
            mid = ((a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2)
        between = [k for k, e in edges.items() if {e["a"], e["b"]} == {nid, other}]
        gap = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
        short = [k for k in between if edges[k]["length"] < max(MERGE_SHORT * w, MERGE_STRAIGHT * gap)]
        for k in short: del edges[k]
        _move(nodes, edges, nid, mid, w)
        _move(nodes, edges, other, mid, w)
        for e in edges.values():
            if e["a"] == other: e["a"] = nid
            if e["b"] == other: e["b"] = nid
        del nodes[other]
        touched.add(nid)
    elif kind == "move":
        to = op.get("to")
        _move(nodes, edges, nid, to, w)
    else:
        problems.append(f"{where}: not an operation (skipped)"); return
    _tidy(nodes, edges, touched, w, new_edge)


def _tidy(nodes, edges, touched, w, new_edge):
    """After an edit: nodes left with no edge go; with two (on two edges) they are dissolved where the
    line runs on smoothly (a gap closed), kept where it turns (a corner)."""
    for t in sorted(touched):
        if t not in nodes: continue
        inc = [k for k, e in edges.items() if t in (e["a"], e["b"])]
        if not inc: del nodes[t]
        elif len(inc) == 2 and not nodes[t].get("stop") and _turn_at(nodes, edges, t, w) < SMOOTH_DEG: _join_at(nodes, edges, t, new_edge())

