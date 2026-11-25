"""
Editing centreline graphs (ductus.json format: nodes {id: {x, y, kind}}, edges {id: {a, b,
level, length, points}}).

    split(nodes, edges, splits, w)    -> (nodes, edges, parts, lifts): edges cut at split points (pen lifts)
    rewrite(path, parts)              -> a path over the uncut edges, rewritten for the cut ones
    join(U, wu, S, ws, dx, dy, level) -> (unit, joint | None): S placed at (dx, dy) joined to U where
                                         their centrelines touch (one graph, written as one)

    edit(nodes, edges, ops, w)        -> (nodes, edges, problems): the centreline edited by hand (delete,
                                         merge, move nodes; a glyph fix's "graph")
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
OPS = ("delete", "merge", "move")


def _deg(nodes, edges):
    d = {n: 0 for n in nodes}
    for e in edges.values():
        d[e["a"]] = d.get(e["a"], 0) + 1
        d[e["b"]] = d.get(e["b"], 0) + 1
    return d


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


def _join_at(nodes, edges, nid, new_id):
    """Dissolve a node with exactly two edge ends on two different edges: the edges become one
    (new_id). Returns True if it did."""
    inc = [k for k, e in edges.items() if nid in (e["a"], e["b"])]
    if len(inc) != 2 or any(edges[k]["a"] == edges[k]["b"] for k in inc): return False
    f, h = edges[inc[0]], edges[inc[1]]
    P = f["points"] if f["b"] == nid else f["points"][::-1]
    Q = h["points"] if h["a"] == nid else h["points"][::-1]
    fa = f["a"] if f["b"] == nid else f["b"]
    hb = h["b"] if h["a"] == nid else h["a"]
    pts = P + Q[1:]
    for k in inc: del edges[k]
    edges[new_id] = dict(a=fa, b=hb, length=_plen(pts), level=min(f["level"], h["level"]), points=pts)
    del nodes[nid]
    return True


def edit(nodes, edges, ops, w):
    """The centreline (ductus.json format, not changed: copies come back) edited by hand, ops in
    order (see above). delete: an end node takes its edge (a spur) with it; a node with two edges is
    dissolved (the two become one); a junction goes with all its edges; either node of a dot takes
    the dot. merge: the two nodes become one: where "to" says (a node dropped on another), else an
    end merged with a junction goes to the end's place (the stroke turns there; the junction keeps
    its id), else halfway; an edge between them shorter than MERGE_SHORT stroke widths or nearly
    straight (MERGE_STRAIGHT) goes (a curve stays, as a loop), the other's edges come along (two ends
    merged: a gap closed, one continuous edge). move: the node goes there and its edges bend near
    it. Afterwards nodes left with no edge go, nodes left with two are dissolved where the line runs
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

    for op in ops:
        kind, at = op.get("op"), op.get("at")
        where = f"{kind} at ({_rnd(at[0])}, {_rnd(at[1])})" if at else str(kind)
        nid = _nearest(nodes, at, w) if at else None
        if nid is None:
            problems.append(f"{where}: no node there (skipped)"); continue
        touched = set()
        if kind == "delete":
            dot = next((k for k, e in edges.items() if e.get("dot") and nid in (e["a"], e["b"])), None)
            inc = [k for k, e in edges.items() if nid in (e["a"], e["b"])]
            if dot:
                e = edges.pop(dot); touched |= {e["a"], e["b"]}
            elif len(inc) == 2 and not any(edges[k]["a"] == edges[k]["b"] for k in inc):
                _join_at(nodes, edges, nid, new_edge())
            elif len(inc) == 1 and edges[inc[0]]["a"] == edges[inc[0]]["b"]:
                problems.append(f"{where}: the only node of a loop (move it instead; skipped)"); continue
            else:                              # an end (its spur) or a junction (all its edges)
                for k in inc:
                    e = edges.pop(k); touched |= {e["a"], e["b"]}
            touched.discard(nid)
            if nid in nodes and not any(nid in (e["a"], e["b"]) for e in edges.values()): del nodes[nid]
        elif kind == "merge":
            other = _nearest(nodes, op.get("with") or at, w, skip=nid)
            if other is None:
                problems.append(f"{where}: no second node near ({_rnd(op['with'][0])}, {_rnd(op['with'][1])}) (skipped)"); continue
            if any(e.get("dot") and (nid in (e["a"], e["b"]) or other in (e["a"], e["b"])) for e in edges.values()):
                problems.append(f"{where}: a dot can't be merged (skipped)"); continue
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
            problems.append(f"{where}: not an operation (skipped)"); continue
        # afterwards: nodes left with no edge go; with two (on two edges) they are dissolved where the
        # line runs on smoothly (a gap closed), kept where it turns (a corner)
        for t in sorted(touched):
            if t not in nodes: continue
            inc = [k for k, e in edges.items() if t in (e["a"], e["b"])]
            if not inc: del nodes[t]
            elif len(inc) == 2 and _turn_at(nodes, edges, t, w) < SMOOTH_DEG: _join_at(nodes, edges, t, new_edge())
    deg = _deg(nodes, edges)
    loops = {e["a"] for e in edges.values() if e["a"] == e["b"]}
    for k, n in nodes.items():
        if n.get("kind") == "dot": continue
        if deg.get(k, 0) == 2 and k in loops: n["kind"] = "pseudo"        # a loop's own node
        elif deg.get(k, 0) <= 1: n["kind"] = "end"
        elif deg.get(k, 0) == 2: n["kind"] = "corner"                    # two edges meeting at a turn
        else: n["kind"] = "junction"
    return nodes, edges, problems
