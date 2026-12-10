"""
Compare the in-browser analysis (wasm/, its Download results) with Python on this computer.

    python3 scripts/wasm_compare.py RESULTS.json FONT [--workers N]

For every glyph in the results: the same analysis here (build._work, as Compute), timed one by one in this process,
then all of them again with Compute's process pool (N workers, default the cores less one). Says how many glyphs came
out exactly the same, how many differ only in the last digits of a number (different maths libraries round
differently), how many name their lines differently but draw every guess the same (a line's ends, a and b, can come out
the other way round: WebAssembly's Python is 32-bit, so sets of pixels are walked in another order), and how many are
drawn differently; and the time each way.
"""
import argparse
import concurrent.futures
import json
import os
import time

from anulekha import build
from anulekha.profile import INDIC, LATIN


def numbers_close(a, b, tol=1e-6):
    """a and b the same but for floats within tol (relative)."""
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(numbers_close(a[k], b[k], tol) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(numbers_close(x, y, tol) for x, y in zip(a, b))
    return a == b


def drawn(r, path):
    """A walk as it is drawn: each stroke its points in order, 24 points evenly along it (edge ids and which end of a
    line is its a or b left out: those can come out differently while the pen moves the same)."""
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
    import numpy as np
    P = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] == 0:
        return np.repeat(P[:1], k, 0)
    t = np.linspace(0, d[-1], k)
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


def same_drawing(r1, r2, tol=0.05):
    """Every guess drawn alike, rank by rank (strokes in order, each the same way, within tol stroke widths), with
    the same costs; guesses of equal cost may come in either order."""
    import numpy as np
    c1, c2 = (r1 or {}).get("candidates", []), (r2 or {}).get("candidates", [])
    if len(c1) != len(c2):
        return False
    w = r1["strokeWidth"]
    D1 = [drawn(r1, c["path"]) for c in c1]
    D2 = [drawn(r2, c["path"]) for c in c2]
    def alike(a, b):
        return len(a) == len(b) and all(np.abs(x - y).max() <= tol * w for x, y in zip(a, b))
    for i, c in enumerate(c1):
        if abs(c["cost"] - c2[i]["cost"]) > 1e-6:
            return False
        tied = [j for j, d in enumerate(c2) if abs(d["cost"] - c["cost"]) <= 1e-9]
        if not any(alike(D1[i], D2[j]) for j in tied):
            return False
    return True


def walks(r):
    return [c["path"] for c in (r or {}).get("candidates", [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("font")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    with open(a.results, encoding="utf-8") as f:
        W = json.load(f)
    P = LATIN if W.get("profile") == "latin" else INDIC
    names = list(W["results"])
    build._init(a.font, P)
    native, secs = {}, {}
    t0 = time.perf_counter()
    for n in names:
        _, res, err, s = build._work(n)
        native[n], secs[n] = res, s
    one = time.perf_counter() - t0
    t0 = time.perf_counter()
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers, initializer=build._init, initargs=(a.font, P)) as pool:
        list(pool.map(build._work, names, chunksize=4))
    pooled = time.perf_counter() - t0

    same = close = paths_same = drawn_same = differ = 0
    odd = []
    for n in names:
        w, nat = W["results"][n]["res"], json.loads(json.dumps(native[n]))
        if w == nat:
            same += 1
        elif numbers_close(w, nat):
            close += 1
        elif walks(w) == walks(nat):
            paths_same += 1
            odd.append((n, "numbers differ, walks the same"))
        elif same_drawing(w, nat):
            drawn_same += 1
        else:
            differ += 1
            odd.append((n, "drawn differently"))
    med = lambda v: sorted(v)[len(v) // 2] * 1000
    wsecs = [W["results"][n]["secs"] for n in names]
    print(f"{W['font']}: {len(names)} glyphs, habits {W.get('profile')}")
    print(f"  identical                     {same}")
    print(f"  numbers within 1e-6           {close}")
    print(f"  numbers differ, walks same    {paths_same}")
    print(f"  named apart, drawn the same   {drawn_same}")
    print(f"  drawn differently             {differ}")
    for n, why in odd[:15]:
        print(f"    {n}: {why}")
    print("time                         browser (wasm)                 here (native)")
    print(f"  per glyph, median          {med(wsecs):6.0f} ms                      {med(list(secs.values())):6.0f} ms")
    print(f"  one worker, all            {sum(wsecs):6.1f} s (sum)                  {one:6.1f} s")
    print(f"  {W['workers']} browser workers        {W['computeMs'] / 1000:6.1f} s (+ {W['loadMs'] / 1000:.1f} s loading)")
    print(f"  {a.workers} native processes                                         {pooled:6.1f} s")


if __name__ == "__main__":
    main()
