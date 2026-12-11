"""
Two computations of a font's pen paths compared: the same project computed in the browser (anulekha serve) and here
(anulekha serve --native), or before and after a change.

    python3 scripts/compare_ductus.py A/build/FONT/ductus.json B/build/FONT/ductus.json

Per glyph: identical; drawn the same (every guess drawn alike, rank by rank, with the same costs; guesses of equal cost
may come in either order, and the chosen path drawn alike); or drawn differently, with why (the costs differ, or only
the order of guesses of equal cost). Measured 2026-12-10 (Noto Sans Telugu Thin, 844 glyphs, browser vs native):
792 identical, 22 drawn the same, 30 only the order of exact ties (numpy's last digits).
"""
import json
import sys

import numpy as np


def drawn(r, path):
    """A walk as it is drawn: each stroke its points in order, 24 points evenly along it."""
    E = r["edges"]
    out = []
    for stroke in path:
        pts = []
        for step in stroke:
            P = E[step[:-1]]["points"]
            pts += P if step[-1] == "+" else P[::-1]
        out.append(resample(pts, 24))
    return out


def resample(pts, k):
    P = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] == 0:
        return np.repeat(P[:1], k, 0)
    t = np.linspace(0, d[-1], k)
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


def near(x, y, tol):                    # (a guess made from a model, as taught, has no cost)
    return x is None and y is None or x is not None and y is not None and abs(x - y) <= tol


def alike(a, b, w, tol=0.05):
    return len(a) == len(b) and all(np.abs(x - y).max() <= tol * w for x, y in zip(a, b))


def same_drawing(r1, r2):
    """Every guess drawn alike, rank by rank, with the same costs (equal costs in either order)."""
    c1, c2 = r1.get("candidates", []), r2.get("candidates", [])
    if len(c1) != len(c2):
        return False
    w = r1["strokeWidth"]
    D1 = [drawn(r1, c["path"]) for c in c1]
    D2 = [drawn(r2, c["path"]) for c in c2]
    for i, c in enumerate(c1):
        if not near(c["cost"], c2[i]["cost"], 1e-6):
            return False
        if not any(alike(D1[i], D2[j], w) for j, d in enumerate(c2) if near(d["cost"], c["cost"], 1e-9)):
            return False
    return True


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    A, B = (json.load(open(p, encoding="utf-8"))["glyphs"] for p in sys.argv[1:3])
    ident = same = 0
    odd = {}
    for n in sorted(set(A) | set(B)):
        a, b = A.get(n), B.get(n)
        if a == b:
            ident += 1
            continue
        if not a or not b:
            odd.setdefault("in one only", []).append(n)
            continue
        if same_drawing(a, b) and alike(drawn(a, a["chosen"]["path"]), drawn(b, b["chosen"]["path"]), a["strokeWidth"]):
            same += 1
            continue
        ca, cb = [c["cost"] for c in a["candidates"]], [c["cost"] for c in b["candidates"]]
        tie = len(ca) == len(cb) and all(near(x, y, 1e-6) for x, y in zip(ca, cb))
        odd.setdefault("only the order of guesses of equal cost" if tie else "the costs differ", []).append(n)
    print(f"{len(set(A) | set(B))} glyphs: identical {ident}, drawn the same {same}")
    for why, names in odd.items():
        print(f"  {why}: {len(names)}  {' '.join(names[:12])}{' …' if len(names) > 12 else ''}")


if __name__ == "__main__":
    main()
