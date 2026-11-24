"""
Editing centreline graphs (ductus.json format: nodes {id: {x, y, kind}}, edges {id: {a, b,
level, length, points}}).

    split(nodes, edges, splits, w)    -> (nodes, edges, parts, lifts): edges cut at split points (pen lifts)
    rewrite(path, parts)              -> a path over the uncut edges, rewritten for the cut ones
    join(U, wu, S, ws, dx, dy, level) -> (unit, joint | None): S placed at (dx, dy) joined to U where
                                         their centrelines touch (one graph, written as one)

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
