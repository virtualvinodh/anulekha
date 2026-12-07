"""Every way of writing a few simple letters, scored as the search scores them: the data of the How it works page's
"Finding the order" tab (app/motion.html, between <script id="rank-data"> and </script>).

The cost of a walk is  w1 · extra travel + w2 · turning + w3 · direction + lift · (pen lifts)  (paths.search): the parts
depend only on the walk and the writing direction, so the page can weigh them again for any weights and lift price.
Each shape is searched with no limit on the guesses kept, under several weights and lift prices (which lifts are tried
depends on them), for each writing direction; the walks found are put together.

    python scripts/make_ranking_demo.py          (from the repository; writes into src/anulekha/app/motion.html)
"""
import json
import math
import os
import re

import numpy as np

from anulekha.paths import as_graph, components, fold_corners, search, walk_to_path
from anulekha.profile import Profile

W = 70                                   # the shapes' stroke width (as the playground's)
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "src", "anulekha", "app", "motion.html")


def arc(cx, cy, r, a0, a1):
    n = max(6, math.ceil(abs(a1 - a0) / 5))
    return [[round(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n))), round(cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))]
            for i in range(n + 1)]


def b_shape():
    upper = [[140, 600], [300, 600]] + arc(300, 465, 135, 90, -90)[1:] + [[140, 330]]
    lower = [[140, 330], [320, 330]] + arc(320, 185, 145, 90, -90)[1:] + [[140, 40]]
    return dict(e1=["b", "m", [[140, 40], [140, 330]]], e2=["m", "t", [[140, 330], [140, 600]]], e3=["t", "m", upper], e4=["m", "b", lower]), ["t", "b"]


# id: (name, what it shows, edges {id: [a, b, points]} (y up), corner nodes)
SHAPES = {
    "T": ("T", "a bar and a stem from its middle", dict(
        e1=["l", "j", [[0, 560], [300, 560]]], e2=["j", "r", [[300, 560], [600, 560]]], e3=["j", "b", [[300, 560], [300, 40]]]), []),
    "plus": ("+", "two lines crossing", dict(
        e1=["l", "c", [[0, 300], [300, 300]]], e2=["c", "r", [[300, 300], [600, 300]]],
        e3=["t", "c", [[300, 600], [300, 300]]], e4=["c", "b", [[300, 300], [300, 0]]]), []),
    "A": ("A", "two legs meeting at the top, and a bar", dict(
        e1=["p", "jl", [[300, 600], [127, 200]]], e2=["jl", "fl", [[127, 200], [40, 0]]],
        e3=["p", "jr", [[300, 600], [473, 200]]], e4=["jr", "fr", [[473, 200], [560, 0]]],
        e5=["jl", "jr", [[127, 200], [473, 200]]]), ["p"]),
    "E": ("E", "a stem and three bars", dict(
        e1=["t", "m", [[100, 600], [100, 300]]], e2=["m", "b", [[100, 300], [100, 0]]],
        e3=["t", "tr", [[100, 600], [520, 600]]], e4=["m", "mr", [[100, 300], [440, 300]]], e5=["b", "br", [[100, 0], [520, 0]]]), ["t", "b"]),
    "B": ("B", "a stem and two bowls: one closed line", *b_shape()),
}
DIRS = {"ltr-ttb": ("ltr", "ttb"), "rtl-ttb": ("rtl", "ttb"), "ltr-btt": ("ltr", "btt"), "rtl-btt": ("rtl", "btt")}
WEIGHTS = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (0.4, 0.4, 0.2), (0.2, 0.2, 0.6), (0.6, 0.3, 0.1)]
LIFTS = [0.001, 0.04, 0.08, 0.16, 0.3]


def graph_of(E, cn):
    deg, pos = {}, {}
    for a, b, P in E.values():
        for n, p in ((a, P[0]), (b, P[-1])):
            pos.setdefault(n, p); deg[n] = deg.get(n, 0) + 1
    nodes = {n: dict(x=p[0], y=p[1], kind="end" if deg[n] == 1 else "corner" if n in cn else "junction") for n, p in pos.items()}
    return dict(nodes=nodes, edges={k: dict(a=a, b=b, points=P, level=0) for k, (a, b, P) in E.items()})


def walks(E, cn):
    """{path key: [path, extra travel, turning (0..1), lifts, turning in degrees, {dir: direction}]}"""
    g0 = as_graph(graph_of(E, cn), W)
    allpts = np.concatenate([e["pts"] for e in g0["edges"]])
    bbox = (*allpts.min(0), *allpts.max(0))
    g = fold_corners(g0)
    comp = [c for c in components(g) if c["edges"]]
    assert len(comp) == 1, "one piece of ink"
    comp = comp[0]
    n_edges = max(1, len(comp["edges"]))
    out = {}
    for dk, (h, v) in DIRS.items():
        for wts in WEIGHTS:
            for lift in [None] + LIFTS:
                pr = Profile(weights=wts, horizontal=h, vertical=v, lift=lift, step_budget=5_000_000)
                for r in search(comp, g, bbox, None, keep=100_000, profile=pr):
                    path = walk_to_path(r["trail"], r.get("breaks", ()))
                    key = json.dumps(path)
                    T = r["turn"] / (math.pi * n_edges)
                    rec = out.setdefault(key, [path, round(r["len"], 4), round(T, 4), len(r.get("breaks", ())), round(math.degrees(r["turn"])), {}])
                    rec[5][dk] = round(r["dir"], 4)
                    # (the parts add up to the search's cost)
                    w1, w2, w3 = wts
                    assert abs(w1 * r["len"] + w2 * T + w3 * r["dir"] + (lift or 0) * rec[3] - r["cost"]) < 1e-6
    return out


def main():
    data = {}
    for sid, (name, what, E, cn) in SHAPES.items():
        found = walks(E, cn)
        data[sid] = dict(name=name, what=what, cn=cn, E={k: dict(a=a, b=b, points=P) for k, (a, b, P) in E.items()},
                         walks=[[p, L, T, n, deg, D] for p, L, T, n, deg, D in found.values()])
        print(sid, len(found), "walks")
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    blob = json.dumps(data, separators=(",", ":"))
    new, k = re.subn(r'(<script id="rank-data" type="application/json">).*?(</script>)', lambda m: m.group(1) + blob + m.group(2), page, flags=re.S)
    assert k == 1, "the page has no rank-data block"
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"{len(blob) // 1024} KB into {os.path.relpath(PAGE)}")


if __name__ == "__main__":
    main()
