"""
Splines over the centreline (thesis: a B-spline laid over the skeleton so its lines can be shaped by hand).

A line (an edge's points, from node a to node b) is fitted with a clamped B-spline: its ends on the line's ends, its
inner control points by least squares (chord-length parameters, refined by projecting the points onto the curve), as few
as keep every point of the line within `tol` stroke widths of it: 2 control points (a straight line), else cubic with 4,
5, … up to MAX_CTRL. Lines are already cut at corners and junctions, so a line never needs a sharp turn inside.

    fit(P, w, tol)           -> control points [[x, y], ...] (the ends: P's)
    curve(ctrl, w)           -> the spline's points, about every STEP stroke widths (ends exact)
    fit_lines(g, tol)        -> build_graph's graph with every line (not dots, not shorter than MIN_LEN) refitted: the
                                Writing habits' "Lines: spline" (profile.lines); each line keeps its control points
                                ("ctrl", from node a to node b), shown and dragged in the editor's Line tool
    local(P, was, ctrl, w)   -> P moved by the change of its spline: only the stretch the moved points govern
    straighten(P, s0, s1, w) / smooth(P, s0, s1, w, tol) / bend(P, s, by, w)   the line edits' shapes (graph.py)

The editor draws and drags the same splines (app/index.html splEval / splFit: keep the two alike).
"""
import math

import numpy as np

MAX_CTRL = 16           # control points at most
STEP = 0.25             # stroke widths between the points of a fitted line
MIN_LEN = 1.0           # stroke widths: a shorter line is left as it is
SMOOTH_TOL = 0.3        # stroke widths: the Smooth edit's fit
ITER = 3                # parameter refinements per fit


def _knots(n, k):
    """A clamped uniform knot vector for n control points of degree k."""
    inner = np.linspace(0, 1, n - k + 1)[1:-1]
    return np.r_[np.zeros(k + 1), inner, np.ones(k + 1)]


def basis(n, k, t):
    """The B-spline basis (len(t) × n) of degree k over the clamped uniform knots (Cox–de Boor)."""
    t = np.clip(np.asarray(t, float), 0, 1)
    U = _knots(n, k)
    m = len(U) - 1
    B = np.zeros((len(t), m))
    for i in range(m):
        B[:, i] = (U[i] <= t) & (t < U[i + 1])
    last = np.max(np.nonzero(U < 1)[0])            # t == 1 belongs to the last non-empty span
    B[t >= 1, :] = 0
    B[t >= 1, last] = 1
    for d in range(1, k + 1):
        N = np.zeros((len(t), m - d))
        for i in range(m - d):
            a = U[i + d] - U[i]
            b = U[i + d + 1] - U[i + 1]
            if a > 0: N[:, i] += (t - U[i]) / a * B[:, i]
            if b > 0: N[:, i] += (U[i + d + 1] - t) / b * B[:, i + 1]
        B = N
    return B[:, :n]


def degree(n):
    return min(3, n - 1)


def evaluate(ctrl, t):
    C = np.asarray(ctrl, float)
    return basis(len(C), degree(len(C)), t) @ C


def _cum(P):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def resample(P, step):
    """P every `step` along it (the ends exact)."""
    P = np.asarray(P, float)
    c = _cum(P)
    if c[-1] <= 0: return P[:1].copy()
    n = max(1, int(math.ceil(c[-1] / step)))
    s = np.linspace(0, c[-1], n + 1)
    return np.c_[np.interp(s, c, P[:, 0]), np.interp(s, c, P[:, 1])]


def curve(ctrl, w, step=STEP):
    """The spline's points, about every step stroke widths."""
    C = np.asarray(ctrl, float)
    if len(C) == 2: return resample(C, step * w)
    dense = evaluate(C, np.linspace(0, 1, 40 * (len(C) - 1) + 1))
    return resample(dense, step * w)


def _dist(P, Q):
    """For each point of P, its distance to the polyline Q."""
    A, B = Q[:-1], Q[1:]
    V = B - A
    L2 = np.maximum((V ** 2).sum(1), 1e-12)
    u = np.clip(((P[:, None, :] - A[None]) * V[None]).sum(2) / L2[None], 0, 1)
    X = A[None] + u[..., None] * V[None]
    return np.linalg.norm(P[:, None, :] - X, axis=2).min(1)


def _ls(P, t, n):
    """Least-squares control points (n) for points P at parameters t, the ends fixed to P's."""
    k = degree(n)
    B = basis(n, k, t)
    C = np.zeros((n, 2)); C[0], C[-1] = P[0], P[-1]
    if n > 2:
        R = P - np.outer(B[:, 0], P[0]) - np.outer(B[:, -1], P[-1])
        M = B[:, 1:-1]
        C[1:-1] = np.linalg.lstsq(M, R, rcond=None)[0]
    return C


def _reparam(P, C, t):
    """Each point's parameter moved to where the curve is nearest it (a dense sample searched)."""
    ts = np.linspace(0, 1, 30 * len(C) + 1)
    Q = evaluate(C, ts)
    d = np.linalg.norm(P[:, None, :] - Q[None], axis=2)
    out = ts[d.argmin(1)]
    out[0], out[-1] = 0, 1
    return np.maximum.accumulate(out)


def fit(P, w, tol, max_ctrl=MAX_CTRL, n=None):
    """The fewest control points (2, then 4…max_ctrl) keeping P within tol·w of the spline; the best found if none do.
    n: exactly that many (the editor's + / −)."""
    P = np.asarray(P, float)
    if len(P) < 2: return P.tolist()
    if np.linalg.norm(P[-1] - P[0]) <= 1e-9 and len(P) < 4: return P[[0, -1]].tolist()
    c = _cum(P)
    if c[-1] <= 0: return P[[0, -1]].tolist()
    D = resample(P, max(0.1 * w, c[-1] / 400))       # evenly spaced, so long straight runs weigh as much as wiggles
    lim = tol * w
    if n is not None:
        if n <= 2: return D[[0, -1]].tolist()
        t = _cum(D) / _cum(D)[-1]
        for _ in range(ITER):
            t = _reparam(D, _ls(D, t, n), t)
        return _ls(D, t, n).tolist()
    straight = np.array([D[0], D[-1]])
    if np.linalg.norm(D[-1] - D[0]) > 1e-9 and _dist(D, straight).max() <= lim:
        return straight.tolist()
    best = None
    for n in range(4, max_ctrl + 1):
        t = _cum(D) / _cum(D)[-1]
        for _ in range(ITER):
            C = _ls(D, t, n)
            t = _reparam(D, C, t)
        C = _ls(D, t, n)
        err = _dist(D, evaluate(C, np.linspace(0, 1, 30 * n + 1))).max()
        if best is None or err < best[0]: best = (err, C)
        if err <= lim: break
    return best[1].tolist()


def fit_lines(g, tol):
    """build_graph's graph with its lines refitted (not dots, not loops onto one node shorter than MIN_LEN widths)."""
    from .geometry import plen
    w = g["width"]
    for e in g["edges"]:
        if e.get("dot"): continue
        P = np.asarray(e["pts"], float)
        if len(P) < 2 or plen(P) < MIN_LEN * w: continue
        C = fit(P, w, tol)
        Q = curve(C, w)
        Q[0], Q[-1] = P[0], P[-1]
        e["pts"] = Q
        e["len"] = plen(Q)
        e["ctrl"] = rnd_ctrl(C)
    return g


def rnd_ctrl(C):
    return [[round(float(x), 1), round(float(y), 1)] for x, y in C]


def params(P, C):
    """For each point of P, the parameter of the place on the spline C nearest it (non-decreasing along P)."""
    P = np.asarray(P, float)
    ts = np.linspace(0, 1, 60 * len(C) + 1)
    Q = evaluate(C, ts)
    t = ts[np.linalg.norm(P[:, None, :] - Q[None], axis=2).argmin(1)]
    t[0], t[-1] = 0, 1
    return np.maximum.accumulate(t)


def local(P, was, ctrl, w):
    """P moved by the change of its spline, from `was` to `ctrl` (the same number of points): each point by how much the
    spline moved where it is nearest. A B-spline control point moves only the stretch it governs, so the rest of the
    line keeps its own points exactly."""
    P = resample(np.asarray(P, float), STEP * w)
    t = params(P, was)
    return P + evaluate(ctrl, t) - evaluate(was, t)


# ---- the line edits' shapes (graph.py applies them to an edge's points, a list of [x, y]; s: arc lengths)

def _at(P, c, s):
    return np.array([np.interp(s, c, P[:, 0]), np.interp(s, c, P[:, 1])])


def _splice(P, s0, s1, mid):
    """P with the stretch s0..s1 replaced by mid (which runs from P(s0) to P(s1))."""
    c = _cum(P)
    head = P[c < s0]
    tail = P[c > s1]
    return np.vstack([head, mid, tail])


def straighten(P, s0, s1, w):
    P = np.asarray(P, float); c = _cum(P)
    a, b = _at(P, c, s0), _at(P, c, s1)
    return _splice(P, s0, s1, resample(np.array([a, b]), STEP * w))


def smooth(P, s0, s1, w, tol=SMOOTH_TOL):
    P = np.asarray(P, float); c = _cum(P)
    inner = np.vstack([[_at(P, c, s0)], P[(c > s0) & (c < s1)], [_at(P, c, s1)]])
    Q = curve(fit(inner, w, tol), w)
    Q[0], Q[-1] = inner[0], inner[-1]
    return _splice(P, s0, s1, Q)


def bend(P, s, by, w):
    """P pulled by `by` at arc length s, the pull easing off (smoothstep) to nothing at both ends: its ends stay."""
    P = resample(np.asarray(P, float), STEP * w)
    c = _cum(P); L = c[-1]
    if L <= 0: return P
    s = min(max(s, 1e-6), L - 1e-6)
    u = np.where(c <= s, c / s, (L - c) / (L - s))
    f = 3 * u ** 2 - 2 * u ** 3
    return P + f[:, None] * np.asarray(by, float)[None]
