"""
The headline (shirorekha): the line along the top that most letters of Devanagari, Bengali, Gurmukhi and a few other
scripts hang from. A hand may write it with each letter (the letter's own path, as found), or apart: after each
letter, after each word, or first, the letters hung from it (writer.js, the hand's `headline`). For that every glyph
of such a font carries its path in three parts: the **body** (the glyph without its headline), the **head** (its
headline, left to right) and what lies **above** it (written after the line: e and ai signs, anusvara, reph).

How:
- **The band** (`band`): the height of the font's headline, found once per font from its letters in a headline script
  (HEAD): every nearly horizontal bit of their centrelines, weighted by its length, the commonest height (bins of a
  quarter stroke width), refined. A font has a headline when at least SHARE of those letters run along it for 1.5
  stroke widths. Measured (2026-12-07): ITF Devanagari 77 / 80 letters (not ऽ ॽ ॐ), the band's spread 0.05 widths;
  Kohinoor Bangla 43 / 54; Gurmukhi Sangam 51 / 51.
- **Cuts** (`cut`, in build.edited after the analysis, like the cuts for letters as taught): a line that runs along
  the headline for CUT_RUN widths and then turns away (the head of अ curving down into its bowl, Bengali গ প শ) is cut
  where it leaves (new nodes of kind "head"; the guesses' paths rewritten, `headParts` kept for fixes saved before).
- **Head lines** (`head_ids`): lines lying within the band (TOL widths of its height), running across more than up;
  short ones between two head lines too. Only in glyphs of a headline script (a Latin T's bar is not a headline).
- **By hand**: the fixes file's `"headline": {glyph: [{"at": [x, y], "on": true | false}]}` sets the line nearest each
  point (within HIT widths) on or off, after the automatic choice; any glyph, any script. Kept apart from the glyph's
  fix, so marking a line never takes a letter off its link (miniature, composite, derived) or its automatic path.
- **The body** (`apply`): a letter with a path of its own (a fix, or followed, derived, composed): that path with its
  head lines taken out (your order kept); else the rest of the letter ranked on its own, as a letter (cached by the
  lines and the habits): measured on ITF Devanagari, क's line walked twice drops from 0.51 of its ink to 0.26.
- **Above**: the body's strokes that never come below the band and rise above it.

    HEAD                                -> the scripts with a headline
    scripts_of(font_path, out_dir)      -> {glyph: [script, ...]} | None (no headline script in the font)
    band(entries, scripts)              -> {"y", "tol", "w"} | None
    cut(res, head)                      -> res with the lines along the headline cut where they turn away
    apply(e, head, marks, profile, cache, auto) -> e["headline"] = {edges, auto, body, head, above, marked, key} or removed
    eligible(glyphs, scripts)           -> the glyphs of a headline script (their head lines are found by themselves)
    apply_all(glyphs, head, fixes, profile, cache, auto, names)
"""
import hashlib
import json
import math
import os
import unicodedata

import numpy as np

HEAD = {"Devanagari", "Bengali", "Gurmukhi", "Tirhuta", "Syloti Nagri", "Takri", "Dogra", "Sharada", "Nandinagari",
        "Siddham"}
MIN_LETTERS = 8         # letters in a headline script, at least, to look for a band
SHARE = 0.5             # of those, at least this share run along it (1.5 widths) for the font to have a headline
TOL = 0.75              # stroke widths: a line within this of the band's height is on it
FLAT = 15               # degrees: a line's direction within this of horizontal runs along it
CUT_RUN = 2.0           # stroke widths: a line running along the band this far, then away, is cut where it leaves
STRAIGHT = 0.4          # stroke widths: and its run along it within this of a straight line
NODE_NEAR = 0.5         # stroke widths: no cut this near a line's end
HIT = 1.0               # stroke widths: a mark by hand takes the line this near


def _script(cp):
    from fontTools import unicodedata as ud
    return ud.script_name(ud.script(chr(cp)))


def scripts_of(font_path, out_dir):
    """Each glyph's scripts (scripts.glyph_info, kept in out_dir/glyphinfo.json as the editor keeps it), or None
    when the font has fewer than MIN_LETTERS letters in a headline script (so nothing is looked for)."""
    from fontTools.ttLib import TTFont
    from .fontfile import is_ufo
    p = font_path
    if is_ufo(p):
        from .units import compile_ufo
        p = compile_ufo(p, out_dir)
    cmap = TTFont(p, lazy=True).getBestCmap() or {}
    n = sum(1 for cp in cmap if unicodedata.category(chr(cp)).startswith("L") and _script(cp) in HEAD)
    if n < MIN_LETTERS: return None
    from .scripts import cached_info
    return cached_info(p, out_dir)["scripts"]


def _in_head_script(name, e, scripts):
    if scripts is not None:
        return any(s in HEAD for s in scripts.get(name, []))
    return bool(e.get("cp")) and _script(e["cp"]) in HEAD


def band(entries, scripts=None):
    """The font's headline band from its letters (entries: {name: {edges, strokeWidth, cp}}): {y, tol, w} in font
    units, or None (too few letters in a headline script, or too few of them on one line)."""
    letters = [n for n, e in entries.items() if e and e.get("cp") and unicodedata.category(chr(e["cp"])).startswith("L")
               and _in_head_script(n, e, scripts) and e.get("edges")]
    if len(letters) < MIN_LETTERS: return None
    w = float(np.median([entries[n]["strokeWidth"] for n in letters]))
    if not w > 0: return None
    ys, ws, own = [], [], []
    for n in letters:
        k0 = len(ys)
        for ed in entries[n]["edges"].values():
            P = np.asarray(ed["points"], float)
            if len(P) < 2 or ed.get("dot"): continue
            dP = np.diff(P, axis=0)
            h = np.abs(dP[:, 1]) <= math.tan(math.radians(FLAT)) * np.abs(dP[:, 0])
            ys += list(((P[1:, 1] + P[:-1, 1]) / 2)[h]); ws += list(np.abs(dP[h, 0]))
        own.append((k0, len(ys)))
    if not ys: return None
    ys, ws = np.array(ys), np.array(ws)
    lo, hi = np.percentile(ys, 2), np.percentile(ys, 98)
    if hi - lo < w: return None
    edges_ = np.arange(lo, hi + w / 4, w / 4)
    hist, _ = np.histogram(ys, edges_, weights=ws)
    k = int(hist.argmax()); y0 = (edges_[k] + edges_[k + 1]) / 2
    near = np.abs(ys - y0) < w
    y0 = float(np.average(ys[near], weights=ws[near]))
    spread = float(np.sqrt(np.average((ys[near] - y0) ** 2, weights=ws[near])))
    tol = max(TOL * w, 3 * spread)
    on = sum(1 for a, b in own if ws[a:b][np.abs(ys[a:b] - y0) <= tol].sum() >= 1.5 * w)
    if on < SHARE * len(letters): return None
    return dict(y=round(y0), tol=round(tol), w=round(w))


def _flat_at(P, s, i, h):
    """The direction at point i (over h either way along the line), within FLAT of horizontal?"""
    a = P[max(0, int(np.searchsorted(s, s[i] - h)) - 0)]
    b = P[min(len(P) - 1, int(np.searchsorted(s, s[i] + h)))]
    d = b - a
    return bool(abs(d[1]) <= math.tan(math.radians(FLAT)) * abs(d[0])) if np.hypot(*d) > 0 else False


def _runs(mask):
    out, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j + 1 < len(mask) and mask[j + 1]: j += 1
            out.append((i, j)); i = j + 1
        else: i += 1
    return out


def _cuts(edges, head, w):
    """Where lines leave the headline after running along it: [(x, y)]."""
    Y, tol = head["y"], head["tol"]
    out = []
    for ed in edges.values():
        if ed.get("dot"): continue
        P = np.asarray(ed["points"], float)
        if len(P) < 3: continue
        inb = np.abs(P[:, 1] - Y) <= tol
        if inb.all() or not inb.any(): continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        on = np.array([inb[i] and _flat_at(P, s, i, 0.5 * w) for i in range(len(P))])
        for i, j in _runs(on):
            R = P[i:j + 1]
            if np.ptp(R[:, 0]) < CUT_RUN * w: continue
            A = np.c_[R[:, 0], np.ones(len(R))]
            fit = np.linalg.lstsq(A, R[:, 1], rcond=None)[0]
            if np.abs(A @ fit - R[:, 1]).max() > STRAIGHT * w or abs(fit[0]) > math.tan(math.radians(FLAT)): continue
            for k in (i, j):
                if s[k] < NODE_NEAR * w or s[-1] - s[k] < NODE_NEAR * w: continue
                q = (round(float(P[k][0])), round(float(P[k][1])))
                if any(math.hypot(q[0] - a, q[1] - b) < w for a, b in out): continue
                out.append(q)
    return out


def cut(res, head):
    """res (an analysis) with its lines that run along the headline and then turn away cut where they leave it
    (graph.split; new nodes of kind "head"), its guesses' paths in the cut lines' ids, headParts {old id: [ids]};
    res itself when nothing is cut (so cutting again changes nothing)."""
    if not head or not res.get("edges"): return res
    w = res["strokeWidth"]
    cuts = _cuts(res["edges"], head, w)
    if not cuts: return res
    from .graph import split, rewrite
    nodes, edges, parts, lifts = split(res["nodes"], res["edges"], [list(c) for c in cuts], w)
    for k in nodes:
        if k not in res["nodes"]: nodes[k]["kind"] = "head"
    if not parts: return res
    cands = [dict(c, path=rewrite(c["path"], parts)) for c in res["candidates"]]
    old = res.get("headParts") or {}
    if old:                                          # cut again (an edited letter): the first ids still read through
        parts = {k: [x for i in v for x in parts.get(i, [i])] for k, v in old.items()} | {k: v for k, v in parts.items() if k not in
                                                                                          {i for v in old.values() for i in v}}
    return dict(res, nodes=nodes, edges=edges, candidates=cands, headCuts=[list(c) for c in cuts], headParts=parts)


FIELDS = ("headCuts", "headParts")   # an analysis's fields from cut(), worked out again with it


def head_ids(edges, head, w):
    """The lines lying on the headline: within the band, running across more than up (short ones between two head
    lines too)."""
    Y, tol = head["y"], head["tol"]
    ids, short = set(), []
    for k, ed in edges.items():
        if ed.get("dot"): continue
        P = np.asarray(ed["points"], float)
        if not (np.abs(P[:, 1] - Y) <= tol).all(): continue
        xe, ye = np.ptp(P[:, 0]), np.ptp(P[:, 1])
        if xe >= 0.5 * w and xe >= 1.5 * ye: ids.add(k)
        elif xe + ye < 1.5 * w: short.append(k)
    return ids | _bridges(edges, ids, short)


def _bridges(edges, ids, short):
    at = {}
    for k in ids:
        for n in (edges[k]["a"], edges[k]["b"]): at[n] = at.get(n, 0) + 1
    return {k for k in short if edges[k]["a"] in at and edges[k]["b"] in at and edges[k]["a"] != edges[k]["b"]}


def _head_strokes(edges, ids):
    """The head lines as pen strokes, left to right: each line the way it runs rightwards, chained where one ends at
    the node the next starts from."""
    refs = []
    for k in ids:
        P = edges[k]["points"]
        fwd = P[0][0] <= P[-1][0]
        x0 = min(P[0][0], P[-1][0])
        refs.append((x0, k + ("+" if fwd else "-"), edges[k]["a"] if fwd else edges[k]["b"], edges[k]["b"] if fwd else edges[k]["a"]))
    refs.sort(key=lambda r: (r[0], r[1]))
    out, end = [], None
    for _, ref, a, b in refs:
        if out and a == end: out[-1].append(ref)
        else: out.append([ref])
        end = b
    return out


def _points(edges, stroke):
    P = []
    for ref in stroke:
        Q = edges[ref[:-1]]["points"]
        P += Q if ref[-1] == "+" else Q[::-1]
    return np.asarray(P, float)


def _key(edges, ids, profile):
    rest = sorted((k, v["a"], v["b"], v["points"]) for k, v in edges.items() if k not in ids)
    return hashlib.sha1(json.dumps([profile.key(search=True), rest]).encode()).hexdigest()[:16]


def _rest(e, ids):
    rest = {k: v for k, v in e["edges"].items() if k not in ids}
    used = {x for v in rest.values() for x in (v["a"], v["b"])}
    return dict(nodes={k: v for k, v in e["nodes"].items() if k in used}, edges=rest, w=e["strokeWidth"])


def rank_rest(job):
    """job (key, rest, profile) -> (key, guess #1's path of the rest ranked on its own, or None if it can't be
    written). For a process pool too (compute ranks many at once)."""
    from .paths import as_graph, path_geometry, rank
    key, R, profile = job
    try:
        r = rank(as_graph(dict(nodes=R["nodes"], edges=R["edges"]), R["w"]), None, profile=profile)
        p = r["candidates"][0]["path"]
        path_geometry(R["edges"], p)
        return key, p
    except Exception:
        return key, None


def _without(path, ids):
    """A path with the head lines taken out: each stroke cut where it runs along them."""
    out = []
    for st in path:
        run = []
        for ref in st:
            if ref[:-1] in ids:
                if run: out.append(run); run = []
            else: run.append(ref)
        if run: out.append(run)
    return out


def apply(e, head, marks=None, profile=None, cache=None, auto=True, todo=None):
    """e's "headline" (its path in three parts) worked out again: the head lines (found when auto, then the marks
    by hand), the body (the letter's own path without them, else the rest ranked: cache {key: path}), what lies
    above. Removed when the letter has neither head lines nor anything above. Returns e.
    todo (a dict): nothing is set, the rest to rank is put in it instead ({key: job for rank_rest}) when not cached."""
    from .graph import _closest, split
    if todo is None: e.pop("headline", None)
    ch = e.get("chosen")
    if not ch or not e.get("edges"): return e
    w = e["strokeWidth"]
    edges = e["edges"]
    if ch.get("splits"):                                     # (old fixes' split points: the path is in the cut lines' ids)
        edges = split(e["nodes"], e["edges"], ch["splits"], w)[1]
    found = head_ids(edges, head, w) if head and auto else set()
    ids, marked = set(found), 0
    for m in marks or []:
        d, k, _ = _closest(tuple(m["at"]), {k: v for k, v in edges.items() if not v.get("dot")})
        if k is None or d > HIT * w: continue
        marked += 1
        if m.get("on", True): ids.add(k)
        else: ids.discard(k)
    if marks: ids |= _bridges(edges, ids, [k for k in edges if k not in ids and not edges[k].get("dot")
                                            and sum(np.ptp(np.asarray(edges[k]["points"], float), axis=0)) < 1.5 * w
                                            and (not head or (np.abs(np.asarray(edges[k]["points"], float)[:, 1] - head["y"]) <= head["tol"]).all())])
    path = ch["path"]
    key = None
    if todo is not None and (not ids or ch.get("source") == "fix" or ch.get("splits")): return e
    if not ids:
        body = path
    elif ch.get("source") == "fix" or ch.get("splits"):
        body = _without(path, ids)
    else:
        key = _key(edges, ids, profile)
        hit = cache is not None and key in cache
        if todo is not None:
            if not hit: todo[key] = (key, _rest(dict(e, edges=edges), ids), profile)
            return e
        if hit: body = cache[key]
        else:
            body = rank_rest((key, _rest(dict(e, edges=edges), ids), profile))[1] if profile else None
            if cache is not None: cache[key] = body
        if body is None: body = _without(path, ids)
    # above: strokes never below the band that rise above it (a mark above the line)
    Y = head["y"] if head else (float(np.mean([p[1] for k in ids for p in edges[k]["points"]])) if ids else None)
    tol = head["tol"] if head else TOL * w
    above, rest = [], []
    for st in body:
        P = _points(edges, st)
        if Y is not None and len(P) and P[:, 1].min() >= Y - tol and P[:, 1].max() >= Y + tol: above.append(st)
        else: rest.append(st)
    if not ids and not above: return e
    out = dict(edges=sorted(ids, key=lambda s: int(s[1:])), auto=sorted(found, key=lambda s: int(s[1:])),
               body=rest, head=_head_strokes(edges, ids), above=above)
    if marked: out["marked"] = marked
    if key: out["key"] = key
    e["headline"] = out
    return e


def eligible(glyphs, scripts=None):
    """The glyphs whose head lines are found by themselves: those of a headline script."""
    return sorted(n for n, e in glyphs.items() if e and _in_head_script(n, e, scripts))


def apply_all(glyphs, head, marks, profile, cache, auto=(), names=None, pool=None, progress=None):
    """apply() over the glyphs (all, or names): the head lines found by themselves only in auto's glyphs (eligible);
    marked by hand (marks: {glyph: [mark]}) in any. pool (a concurrent.futures executor): the rests not cached ranked there first, all at
    once; progress(done, total)."""
    auto = set(auto)
    names = names if names is not None else list(glyphs)
    def each(todo=None):
        for n in names:
            e = glyphs.get(n)
            if not e: continue
            mk = marks.get(n)
            a = bool(head) and n in auto
            if not a and not mk:
                if todo is None: e.pop("headline", None)
                continue
            apply(e, head, mk, profile, cache, a, todo)
    if pool is not None:
        todo = {}
        each(todo)
        if len(todo) > 1:
            import concurrent.futures
            futs = [pool.submit(rank_rest, job) for job in todo.values()]
            for i, f in enumerate(concurrent.futures.as_completed(futs)):
                k, p = f.result()
                cache[k] = p
                if progress: progress(i + 1, len(futs))
    each()


def read_cache(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError):
        return {}


def write_cache(p, cache):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(cache, f, separators=(",", ":"))
    os.replace(tmp, p)
