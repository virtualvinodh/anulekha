"""
Computing a font's pen paths (the editor's Compute button) and applying hand fixes.

    compute(font_path, glyphs, out_dir, doc, profile, progress=None, cancelled=None, texts=None) -> summary
        every glyph with an outline analysed in parallel (cached by its outline and the profile:
        a second run only redoes what changed), the fixes applied, then the joined units ("written as
        one", anulekha.units) found in the texts; out_dir/ductus.json written. doc = the fixes file
        ({ductus, joins, together, apart, paths}).
    composers(doc, names) -> [(glyph, parts)]: the confirmed composites that take their parts' pen paths
    derivers(doc, names) -> [(glyph, base)]: the glyphs derived from another, written as it is (anulekha.derived)
    refinalize(out_dir, doc, names, profile) -> {name: glyph or unit entry}
        the fixes for these glyphs / units applied again to the stored analysis (instant; no recompute).
    edited(base, fix, profile) -> the analysis with the fix's centreline edits ("graph") applied
                         and ranked again, or base when there are none
    check_fix(entry)  -> raises ValueError if a fix entry is not {"candidate": n} or
                         {"path": [["e1+", ...], ...]}, either optionally with "splits": [[x, y], ...]
                         and "graph": [{"op": "delete" | "merge" | "move" | "corner" | "lift" | "node" | "straighten" |
                         "smooth" | "bend" | "spline" | "run" | "pull", "at": [x, y], ...}]
                         (merge: "with", optionally "to"; move: "to"; straighten / smooth: optionally "to", a
                         part of the line; bend: "by" [dx, dy]; spline: "ctrl" [[x, y], ...], optionally "was" (the
                         points before: only what they govern moves); run: "to" a node, optionally "via" [nodes
                         between]; fitall: no "at", "tol"; delete: optionally "line": true, the line at
                         "at"; pull: "to" and "lines" [a point on each line going with the new node])
                         (the centreline edited by hand: graph.edit); splits or graph alone: guess #1;
                         and "timing": [{"at": [x, y], "dir": degrees, "nth": k, "flow": f}], how the letter
                         times some of its joins in every hand (writer.js timedJoins; alone: the
                         automatic path; a unit's empty list: none, not its glyphs')
    check_marks(list)  -> raises ValueError unless a glyph's headline marks (the fixes file's "headline" section:
                         [{"at": [x, y], "on": bool}], lines marked as the headline or not; anulekha.headline)

A glyph whose fix edits its centreline keeps the analysis as found in its entry's "base" (nodes,
edges, candidates, searchFlags), so the edits are always applied to the original, never to an
already edited graph; "graphEdits" (how many) and "graphProblems" (edits that found no node) say
what was done.

ductus.json: {"version", "profile", "glyphs": {name: {glyph, cp, bounds, strokeWidth, nodes,
edges, candidates, chosen, strokes, flags, searchFlags}}}, the format anulekha.compact reads.
Each glyph is analysed on its own (no "built from" start hints yet).
"""
import concurrent.futures
import hashlib
import json
import math
import os
import re
import time

from .fontfile import is_ufo, open_glyphset
from .geometry import IDENT
from .graph import OPS, edit, lift_breaks, rewrite, split
from .spline import MAX_CTRL
from .paths import analyse, as_graph, finalize, path_geometry, rank
from .profile import INDIC
from .taught import teach, FIELDS
from . import headline as HL

ALGO = 13         # same as anulekha.ALGO

_W = {}


def _init(path, profile):
    _W["gs"] = open_glyphset(path)[0]
    _W["profile"] = profile


def _work(name):
    t0 = time.time()
    try:
        res = analyse(_W["gs"], name, [(name, IDENT)], None, profile=_W["profile"])
        return name, res, None, time.time() - t0
    except Exception as e:                   # one bad glyph must not stop the font
        return name, None, f"{type(e).__name__}: {e}", time.time() - t0


def _key(g, profile):
    return hashlib.sha1(json.dumps([ALGO, profile.key(search=True), g["d"]]).encode()).hexdigest()


def _read(p, default):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def _write(p, data, compact=True):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":") if compact else None, indent=None if compact else 2)
    os.replace(tmp, p)


BASE = ("nodes", "edges", "candidates", "searchFlags")
TAUGHT = FIELDS + HL.FIELDS    # the letter as taught (taught.teach): what it matched, or that nothing did; the cuts made for it;
                               # the cuts where lines leave the headline (headline.cut)
# an entry's fields from links and edits, taken off before it is worked out again
LINKED = ("base", "graphEdits", "graphProblems", "follows", "followFix", "followNote", "composedOf", "derivedFrom")


def edited(base, fix, profile=INDIC, cp=None, name=None):
    """base (an analysis: strokeWidth, nodes, edges, candidates, searchFlags) with the fix's
    centreline edits applied and ranked again: a new dict with base (the original's BASE fields),
    graphEdits and graphProblems; base itself when the fix has no edits. Then, if the profile names a
    model and the character (cp, else base's) has one, the letter as taught put first (taught.teach; name: the
    glyph's, for a font model, else base's). Then, in a font with a headline (profile.head), its lines cut where
    they leave the headline (headline.cut)."""
    res = _edited(base, fix, profile, cp, name)
    return HL.cut(res, profile.head) if profile.head else res


def _edited(base, fix, profile=INDIC, cp=None, name=None):
    cp = base.get("cp") if cp is None else cp
    name = base.get("glyph") if name is None else name
    every = (fix or {}).get("graph") or []
    starts = [op["at"] for op in every if op.get("op") == "start"]      # (a Start here mark: the last one; not a centreline edit)
    ops = [op for op in every if op.get("op") != "start"]
    start = starts[-1] if starts else None
    cut = not (fix or {}).get("splits")
    if not every:
        return teach(base, cp, profile, cut, name)
    w = base["strokeWidth"]
    merged = []
    nodes, edges, problems = edit(base["nodes"], base["edges"], ops, w, merged) if ops else (base["nodes"], base["edges"], [])
    r = rank(as_graph(dict(nodes=nodes, edges=edges), w), start, profile=profile, start=start is not None) if edges else None
    if r and start is not None and "can't start at the mark" in r["searchFlags"]:
        problems = problems + ["no stroke can start at the Start here mark: it starts at the nearest place one can"]
    keep = {k: base[k] for k in BASE}
    tch = (lambda res, *a: res) if start is not None else teach      # (the mark says where it starts: no model put first)
    if r is None:
        return tch(dict(base, base=keep, graphEdits=len(ops),
                          graphProblems=problems + ["the edited centreline can't be written (edits not applied)"]), cp, profile, cut, name)
    flags = r["searchFlags"] + [f for f in base["searchFlags"] if f == "crossing merged"]
    out = {k: v for k, v in base.items() if k not in TAUGHT}        # (the cuts were the unedited lines')
    return tch(dict(out, nodes=r["nodes"], edges=r["edges"], candidates=r["candidates"], searchFlags=flags,
                      base=keep, graphEdits=len(ops), graphProblems=problems, **({"graphMerged": merged} if merged else {})),
                 cp, profile, cut, name)


def _entry(g, res, fix, profile):
    res = edited(res, fix, profile, cp=(g["unicodes"] or [None])[0], name=g["name"])
    chosen, strokes, flags = finalize(res, fix, profile=profile)
    out = dict(glyph=g["name"], cp=(g["unicodes"] or [None])[0], bounds=g["bounds"],
               strokeWidth=res["strokeWidth"], nodes=res["nodes"], edges=res["edges"],
               candidates=res["candidates"], chosen=chosen, strokes=strokes, flags=flags,
               searchFlags=res["searchFlags"])
    if res.get("cornerParts"): out["cornerParts"] = res["cornerParts"]
    out.update({k: res[k] for k in TAUGHT if k in res})
    if "base" in res:
        out.update(base=res["base"], graphEdits=res["graphEdits"], graphProblems=res["graphProblems"])
    return out


# ---------------------------------------------------------------- glyphs left out
# The fixes file's "leftOut": glyphs not traced: not analysed (an analysis already cached is kept), not in
# ductus.json's glyphs (so not in packages, the link finders, the stroke inventory), not linked. Their entries,
# where there is one, wait in ductus.json's "setAside", so bringing one back needs no Compute.

def active(doc):
    """doc with its links that involve a glyph left out taken away (they are kept in the file for when it is back)."""
    out = set(doc.get("leftOut") or ())
    if not out: return doc
    return dict(doc, miniatures={s: b for s, b in (doc.get("miniatures") or {}).items() if s not in out and b not in out},
                composites={g: p for g, p in (doc.get("composites") or {}).items() if g not in out and not out & set(p)},
                derived={g: b for g, b in (doc.get("derived") or {}).items() if g not in out and b not in out})


def linked_to(doc, names):
    """The glyphs whose links (miniature, composite, derived) involve one of names, and names."""
    names, out = set(names), set(names)
    out |= {s for s, b in (doc.get("miniatures") or {}).items() if s in names or b in names}
    out |= {g for g, p in (doc.get("composites") or {}).items() if g in names or names & set(p)}
    out |= {g for g, b in (doc.get("derived") or {}).items() if g in names or b in names}
    return out


def compute(font_path, glyphs, out_dir, doc, profile=INDIC, progress=None, cancelled=None, workers=None, texts=None):
    os.makedirs(out_dir, exist_ok=True)
    left = set(doc.get("leftOut") or ())
    doc = active(doc)
    fixes = doc.get("ductus", {})
    cache_p = os.path.join(out_dir, "cache.json")
    cache = _read(cache_p, {})
    todo, results, errors = [], {}, {}
    aside = {}
    for g in glyphs:                                 # left out: its analysis only if one is cached (set aside)
        hit = g["name"] in left and not g["empty"] and cache.get(g["name"])
        if hit and hit["key"] == _key(g, profile) and hit["result"]:
            aside[g["name"]] = _entry(g, hit["result"], fixes.get(g["name"]), profile)
    work = [g for g in glyphs if not g["empty"] and g["name"] not in left]
    for g in work:
        hit = cache.get(g["name"])
        if hit and hit["key"] == _key(g, profile):
            results[g["name"]] = hit["result"]
        else:
            todo.append(g)
    total, done = len(work), len(work) - len(todo)
    slow = []
    if progress: progress(done, total, None, slow)
    if todo:
        workers = workers or max(1, (os.cpu_count() or 2) - 1)
        by_name = {g["name"]: g for g in todo}
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers, initializer=_init,
                                                    initargs=(font_path, profile)) as pool:
            futures = [pool.submit(_work, g["name"]) for g in todo]
            for fut in concurrent.futures.as_completed(futures):
                if cancelled and cancelled():
                    for f in futures: f.cancel()
                    break
                name, res, err, secs = fut.result()
                done += 1
                if err: errors[name] = err
                if secs > 5: slow.append([name, round(secs, 1)])
                results[name] = res
                cache[name] = dict(key=_key(by_name[name], profile), result=res)
                if progress: progress(done, total, name, sorted(slow, key=lambda s: -s[1])[:5])
        _write(cache_p, cache)
    if cancelled and cancelled():
        return dict(cancelled=True, done=done, total=total)
    # a font with a headline: its band, so its lines along it are cut (edited) and each letter's path is kept in
    # three parts (headline.apply below)
    head, auto = None, []
    try:
        scripts = HL.scripts_of(font_path, out_dir)
        if scripts is not None:
            cps = {g["name"]: (g["unicodes"] or [None])[0] for g in work}
            found = {n: dict(r, cp=cps.get(n)) for n, r in results.items() if r}
            head = HL.band(found, scripts)
            auto = HL.eligible(found, scripts)
    except Exception as e:                           # (no headline rather than no pen paths)
        errors["(headline)"] = f"{type(e).__name__}: {e}"
    if head:
        import dataclasses
        profile = dataclasses.replace(profile, head=head)
    out = {}
    for g in work:
        res = results.get(g["name"])
        if res:
            out[g["name"]] = _entry(g, res, fixes.get(g["name"]), profile)
    for small, big in followers(doc):               # miniatures take their big glyph's fix
        if small in out and big in out:
            _apply_follow(out[small], out[big], fixes.get(big), profile)
    def derive(names=None):                         # derived glyphs are written as their base is, then what is added
        for g, b in derivers(doc, names):
            if g in out and b in out:
                _apply_derive(out[g], out[b], profile)
    derive()
    composed = set()
    for g, parts in composers(doc):                 # composites are written part by part, as their parts are
        if g in out and all(p == "*" or p in out for p in parts):
            _apply_compose(out[g], [(p, out.get(p)) for p in parts], profile); composed.add(g)
    if composed: derive(composed)                   # (derived from a composite: again, now it is written)
    hcache_p = os.path.join(out_dir, "headline_cache.json")
    if head or doc.get("headline"):
        hcache = HL.read_cache(hcache_p)
        workers = workers or max(1, (os.cpu_count() or 2) - 1)
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
            HL.apply_all(out, head, doc.get("headline") or {}, profile, hcache, auto, pool=pool,
                         progress=(lambda i, n: progress(i, n, None, [], "headline")) if progress else None)
        HL.write_cache(hcache_p, hcache)
    # written as one: only when there is text to look in, or syllables listed by hand
    units, report, skipped, problems, note = {}, {}, {}, [], None
    if texts or doc.get("together") or doc.get("paths"):
        try:
            from .units import build_units, compile_ufo
            if progress: progress(0, 0, None, [], "units")
            compiled = compile_ufo(font_path, out_dir) if is_ufo(font_path) else font_path
            ucache_p = os.path.join(out_dir, "units_cache.json")
            ucache = _read(ucache_p, {})
            units, report, skipped, problems = build_units(
                compiled, out, {g["name"]: g["bounds"] for g in glyphs if g["bounds"]}, doc, texts or [], profile, ucache,
                (lambda i, n, name: progress(i, n, name, [], "units")) if progress else None)
            _write(ucache_p, ucache)
        except ImportError as e:
            note = (f"Written as one needs {e.name or 'uharfbuzz'} (pip install uharfbuzz"
                    + (" ufo2ft" if is_ufo(font_path) else "") + ")")
        except Exception as e:
            note = f"Written as one stopped: {type(e).__name__}: {e}"
    elif doc.get("joins"):
        note = "Add text to the project (Written as one › Texts): only the syllables in it are checked."
    _write(os.path.join(out_dir, "ductus.json"), dict(version=1, profile=profile.key(), glyphs=out, units=units,
                                                      joinReport=report, apart=sorted(doc.get("apart", [])),
                                                      unitsSkipped=skipped, unitsProblems=problems, unitsNote=note,
                                                      **({"headline": dict(head, glyphs=auto)} if head else {}),
                                                      **({"setAside": aside} if aside else {})))
    return dict(glyphs=len(out), analysed=len(todo), errors=errors, leftOut=len(left),
                noPath=[g["name"] for g in work if not results.get(g["name"]) and g["name"] not in errors],
                fixed=sum(1 for e in out.values() if e["chosen"]["source"] == "fix"),
                units=len(units), signs=len(report), unitsNote=note, unitsProblems=problems[:20])


def refinalize(out_dir, doc, names, profile=INDIC, leave=None):
    """refinalize the glyphs named in ductus.json and write it. leave: (glyphs now left out, glyphs back): their
    entries moved to setAside or back first (one back with no entry there stays out of glyphs: it needs Compute)."""
    p = os.path.join(out_dir, "ductus.json")
    d = _read(p, None)
    if not d:
        return {}
    if leave:
        out, back = leave
        aside = d.setdefault("setAside", {})
        for n in out:
            if n in d["glyphs"]: aside[n] = d["glyphs"].pop(n)
        for n in back:
            if n in aside: d["glyphs"][n] = aside.pop(n)
        if not aside: d.pop("setAside")
    changed = refinalize_in(d, doc, names, profile)
    _write(p, d)
    return changed


def refinalize_in(d, doc, names, profile=INDIC):
    """refinalize on a ductus.json already read (d, changed in place; nothing written): the entries
    changed, by name. d may hold only some glyphs (the follow preview: those it needs)."""
    changed = {}
    doc = active(doc)
    head = d.get("headline")
    if head:
        import dataclasses
        profile = dataclasses.replace(profile, head={k: head[k] for k in ("y", "tol", "w")})
    hcache = {e["headline"]["key"]: e["headline"]["body"] + e["headline"]["above"]
              for e in d["glyphs"].values() if e.get("headline", {}).get("key")}
    for n in names:
        e = d["glyphs"].get(n)
        if e:
            fix = doc.get("ductus", {}).get(n)
            # the centreline edits, applied to the analysis as found (never to an edited one)
            base = dict(e, **e["base"]) if "base" in e else e
            if "base" in e:
                for k in TAUGHT: e.pop(k, None)             # (the edited lines' cuts: the lines as found have none)
            for k in LINKED: e.pop(k, None)
            e.update({k: base[k] for k in BASE})
            res = edited(dict(e), fix, profile)
            e.update({k: res[k] for k in BASE})
            for k in TAUGHT: e.pop(k, None)
            e.update({k: res[k] for k in TAUGHT if k in res})
            if "base" in res:
                e.update(base=res["base"], graphEdits=res["graphEdits"], graphProblems=res["graphProblems"])
        else:
            e = d.get("units", {}).get(n)
            if not e or "searchFlags" not in e: continue
            fix = (doc.get("paths", {}) if e["kind"] == "syllable" else doc.get("ductus", {})).get(n)
        chosen, strokes, flags = finalize(e, fix, profile=profile)
        if e.get("kind") == "rule" and None in e.get("joints", []): flags.append("not all joined")
        e.update(chosen=chosen, strokes=strokes, flags=flags)
        changed[n] = e
    # the miniatures that follow these glyphs (or are these glyphs), after their big glyphs
    for small, big in followers(doc, names):
        e, b = d["glyphs"].get(small), d["glyphs"].get(big)
        if not e or not b: continue
        base = dict(e, **e["base"]) if "base" in e else e
        for k in LINKED: e.pop(k, None)
        e.update({k: base[k] for k in BASE})
        _apply_follow(e, b, doc.get("ductus", {}).get(big), profile)
        changed[small] = e
    # the glyphs derived from these (or from those just followed), or these glyphs themselves; then the composites
    # made of them; then what is derived from those composites
    def derive(touch):
        for g, b in derivers(doc, touch):
            e, be = d["glyphs"].get(g), d["glyphs"].get(b)
            if not e or not be: continue
            _apply_derive(e, be, profile)
            changed[g] = e
    derive(set(names) | set(changed))
    composed = set()
    for g, parts in composers(doc, set(names) | set(changed)):
        e = d["glyphs"].get(g)
        if not e or not all(p == "*" or p in d["glyphs"] for p in parts): continue
        _apply_compose(e, [(p, d["glyphs"].get(p)) for p in parts], profile)
        changed[g] = e; composed.add(g)
    if composed: derive(composed)
    # each letter's path in three parts (headline.apply), for the glyphs changed
    marks = doc.get("headline") or {}
    hn = [n for n in changed if n in d["glyphs"]]
    if head or any(marks.get(n) for n in hn):
        HL.apply_all(d["glyphs"], head and {k: head[k] for k in ("y", "tol", "w")}, marks, profile, hcache,
                     (head or {}).get("glyphs", ()), hn)
    # the units changed, and those with one of these glyphs in them: their glyphs' timing
    from .units import apply_parts_timing
    for n, u in d.get("units", {}).items():
        if n not in changed and not any(p["name"] in changed for p in u["parts"]): continue
        fix = (doc.get("paths", {}) if u["kind"] == "syllable" else doc.get("ductus", {})).get(n)
        was = (u["chosen"].get("timing"), u.get("partsTiming"))
        apply_parts_timing(u, fix, d["glyphs"])
        if (u["chosen"].get("timing"), u.get("partsTiming")) != was: changed[n] = u
    return changed


# ---------------------------------------------------------------- miniatures follow their big glyph
# A glyph confirmed as a miniature of a bigger one (the fixes file's "miniatures": {small: big}) and
# with no fix of its own takes the big glyph's: its skeleton edits and split points carried through the
# pair's scale and shift (minis.measure, box to box), its path mapped edge for edge where the edges
# correspond, else the miniature's own guess that draws the same way; failing both, guess #1 (noted).
# The entry says so: follows (the big glyph), followFix (the fix it was given), followNote.
FOLLOW_TOL = 0.5        # stroke widths: how near a carried line must lie to count as the same


def _resample(P, k=24):
    import numpy as np
    P = np.asarray(P, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] == 0:
        return np.repeat(P[:1], k, 0)
    t = np.linspace(0, d[-1], k)
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


def _mean_d(A, B):
    import numpy as np
    return float(np.mean(np.hypot(*(A - B).T)))


def _carried_path(big_edges, big_path, T, edges, cands, w):
    """The big glyph's path (over big_edges) for the small one (over edges, its candidates cands
    already in those ids): edge for edge if every big edge has one small edge along it, both ways
    one to one, else the candidate drawn the same way; None if neither."""
    tol = FOLLOW_TOL * w
    carried = {k: _resample([T(p) for p in e["points"]]) for k, e in big_edges.items()}
    small = {k: _resample(e["points"]) for k, e in edges.items()}
    used = {r[:-1] for st in big_path for r in st}
    m, flip = {}, {}
    for k in used:
        best = min(((min(_mean_d(carried[k], S), _mean_d(carried[k][::-1], S)), j) for j, S in small.items()), default=(None, None))
        if best[0] is None or best[0] > tol:
            m = None; break
        m[k] = best[1]; flip[k] = _mean_d(carried[k][::-1], small[best[1]]) < _mean_d(carried[k], small[best[1]])
    want = [_resample([T(p) for p in P]) for P in path_geometry(big_edges, big_path)]
    draws_so = lambda path: (lambda got: len(got) == len(want) and all(_mean_d(a, b) < tol for a, b in zip(want, got)))(
        [_resample(P) for P in path_geometry(edges, path)])
    if m is not None and len(set(m.values())) == len(m):
        path = [[m[r[:-1]] + ("+" if (r[-1] == "+") != flip[r[:-1]] else "-") for r in st] for st in big_path]
        try:
            if draws_so(path): return path, "path"      # (a loop's way round is only seen drawn)
        except ValueError:
            pass
    for i, c in enumerate(cands):
        if draws_so(c):
            return c, f"guess #{i + 1}" if i else "guess #1"
    return None, None


def follow(small, big, big_fix, profile=INDIC):
    """(fix for the small glyph, note): the big glyph's fix (big_fix, may be None: then its automatic
    path) carried onto the small one. small: its entry with the analysis as found (no edits); big:
    the big glyph's final entry."""
    from .minis import _cloud, measure
    cb, cs = _cloud(big, strict=False), _cloud(small, strict=False)
    if cb is None or cs is None:
        return None, "no centreline to compare"
    m = measure(cb, cs)
    return carry(small, big, big_fix, profile, m["scale"], m["shift"])


def carry(small, big, big_fix, profile=INDIC, scale=(1, 1), shift=(0, 0)):
    """big's fix carried onto small through scale and shift (a miniature: its pair's; a glyph's new
    version after a font update: none), by where its lines run, not by their ids: (fix, note), note
    None when the path could be carried (or small's own guess #1 already draws it)."""
    (sx, sy), (tx, ty) = scale, shift
    T = lambda p: [p[0] * sx + tx, p[1] * sy + ty]
    R = lambda p: [round(v) for v in T(p)]
    fix, w = {}, small["strokeWidth"]
    ops = [dict(op, **{k: R(op[k]) for k in ("at", "with", "to") if k in op},
                **({"by": [round(op["by"][0] * sx), round(op["by"][1] * sy)]} if "by" in op else {}),
                **({"ctrl": [R(q) for q in op["ctrl"]]} if "ctrl" in op else {}),
                **({"was": [R(q) for q in op["was"]]} if "was" in op else {}),
                **({"via": [R(q) for q in op["via"]]} if "via" in op else {}),
                **({"lines": [R(q) for q in op["lines"]]} if "lines" in op else {}))
           for op in (big_fix or {}).get("graph", [])]
    if ops: fix["graph"] = ops
    if big["chosen"].get("timing"):              # where it times its joins; the direction through the scale too
        turned = lambda a: round(math.degrees(math.atan2(math.sin(math.radians(a)) * sy, math.cos(math.radians(a)) * sx)))
        fix["timing"] = [dict(t, at=R(t["at"]), dir=turned(t["dir"])) for t in big["chosen"]["timing"]]
    res = edited(small, fix, profile) if ops else small
    sp = big["chosen"].get("splits")
    edges, parts, lifts = res["edges"], None, []
    if sp:
        fix["splits"] = [R(q) for q in sp]
        _, edges, parts, lifts = split(res["nodes"], res["edges"], fix["splits"], w)
    cands = [c["path"] for c in res["candidates"]]
    if parts is not None:
        cands = [lift_breaks(rewrite(c, parts), edges, lifts) for c in cands]
    big_edges = big["edges"]
    if big["chosen"].get("splits"):
        _, big_edges, _, _ = split(big["nodes"], big["edges"], big["chosen"]["splits"], big["strokeWidth"])
    path, how = _carried_path(big_edges, big["chosen"]["path"], T, edges, cands, w)
    if path is None:
        return (fix or None), "its path could not be carried over: guess #1"
    if (how == "guess #1" or path == cands[0]) and not sp:
        return (fix or None), None                 # its own first guess already: no path to keep
    fix["path"] = path
    return fix, None


def _apply_follow(e, big, big_fix, profile):
    """The small glyph's entry e (as found in its BASE fields) given the big glyph's fix."""
    fix, note = follow(e, big, big_fix, profile)
    res = edited(dict(e), fix, profile)
    e.update({k: res[k] for k in BASE})
    e.update({k: res[k] for k in HL.FIELDS if k in res})
    for k in ("base", "graphEdits", "graphProblems"): e.pop(k, None)
    if "base" in res:
        e.update(base=res["base"], graphEdits=res["graphEdits"], graphProblems=res["graphProblems"])
    chosen, strokes, flags = finalize(e, fix, profile=profile)
    e.update(chosen=chosen, strokes=strokes, flags=flags, follows=big["glyph"])
    if fix: e["followFix"] = fix
    if note: e["followNote"] = note


def own_fixes(doc):
    """The glyphs with a fix of their own (for links: those are not written as another)."""
    return set(doc.get("ductus") or {})


def followers(doc, names=None):
    """The confirmed miniatures with no fix of their own, bigs before their smalls (a chain: a
    miniature of a miniature), as [(small, big)]; names: only those touching these glyphs."""
    own = own_fixes(doc)
    links = {s: b for s, b in (doc.get("miniatures") or {}).items() if s not in own}
    order, seen = [], set()
    def depth(s, k=0):
        return depth(links[s], k + 1) if s in links and k < 20 else k
    for s in sorted(links, key=depth):
        order.append((s, links[s]))
    if names is None:
        return order
    touch, out = set(names), []
    for s, b in order:
        if s in touch or b in touch:
            out.append((s, b)); touch.add(s)
    return out


# ---------------------------------------------------------------- composites: written part by part
# A glyph confirmed as made of others (the fixes file's "composites": {glyph: [part, ...]}, "*" for the
# rest; anulekha.composites) with no fix of its own and not a followed miniature: its lines parted where
# one part meets another, each part's lines written as that part's own pen path, in the order given. The
# entry says so as a miniature's does (follows: "a + b", followFix, followNote) and composedOf: the parts.
def _apply_compose(e, parts, profile):
    from .composites import compose
    base = dict(e, **e["base"]) if "base" in e else e
    for k in LINKED: e.pop(k, None)
    e.update({k: base[k] for k in BASE})
    try:
        fix, note = compose(e, parts, profile)
    except Exception as ex:                      # (one glyph that can't be composed must not stop the rest)
        fix, note = None, f"{type(ex).__name__}: {ex}"
    names = [p for p, _ in parts]
    if fix is None:
        note = f"not composed: {note}"
    res = edited(dict(e), fix, profile) if fix else e
    e.update({k: res[k] for k in BASE})
    e.update({k: res[k] for k in HL.FIELDS if k in res})
    if "base" in res:
        e.update(base=res["base"], graphEdits=res["graphEdits"], graphProblems=res["graphProblems"])
    chosen, strokes, flags = finalize(e, fix, profile=profile)
    e.update(chosen=chosen, strokes=strokes, flags=flags, follows=" + ".join(names), composedOf=names)
    if fix: e["followFix"] = fix
    if note: e["followNote"] = note


def composers(doc, names=None):
    """The confirmed composites with no fix of their own (and not followed miniatures), those made of
    composites after them, as [(glyph, parts)]; names: only those made of these glyphs or these glyphs."""
    own, minis = own_fixes(doc), doc.get("miniatures") or {}
    links = {g: list(p) for g, p in (doc.get("composites") or {}).items() if g not in own and g not in minis}
    def depth(g, k=0):
        return max([depth(p, k + 1) for p in links.get(g, []) if p in links and k < 10] or [k])
    order = sorted(links, key=lambda g: (depth(g), g))
    if names is None:
        return [(g, links[g]) for g in order]
    touch, out = set(names), []
    for g in order:
        if g in touch or any(p in touch for p in links[g]):
            out.append((g, links[g])); touch.add(g)
    return out


# ---------------------------------------------------------------- derived: written as another, then what is added
# A glyph linked to the glyph it is derived from (the fixes file's "derived": {glyph: base}; anulekha.derived),
# with no fix of its own and not a followed miniature or a confirmed composite: written as its base is written
# now, what is added where it joins. The entry says so as a miniature's does (follows: the base, followFix,
# followNote) and derivedFrom: the base.
def _apply_derive(e, b, profile):
    from .derived import derive
    base = dict(e, **e["base"]) if "base" in e else e
    for k in LINKED: e.pop(k, None)
    e.update({k: base[k] for k in BASE})
    try:
        fix, note = derive(e, b, profile)
    except Exception as ex:                      # (one glyph that can't be derived must not stop the rest)
        fix, note = None, f"{type(ex).__name__}: {ex}"
    if fix is None:
        note = f"not derived: {note}"
    res = edited(dict(e), fix, profile) if fix else e
    e.update({k: res[k] for k in BASE})
    e.update({k: res[k] for k in HL.FIELDS if k in res})
    if "base" in res:
        e.update(base=res["base"], graphEdits=res["graphEdits"], graphProblems=res["graphProblems"])
    chosen, strokes, flags = finalize(e, fix, profile=profile)
    e.update(chosen=chosen, strokes=strokes, flags=flags, follows=b["glyph"], derivedFrom=b["glyph"])
    if fix: e["followFix"] = fix
    if note: e["followNote"] = note


def derivers(doc, names=None):
    """The derived glyphs with no fix of their own (not followed miniatures, not confirmed composites), bases
    before what is derived from them, as [(glyph, base)]; names: only those touching these glyphs."""
    own, minis, comps = own_fixes(doc), doc.get("miniatures") or {}, doc.get("composites") or {}
    links = {g: b for g, b in (doc.get("derived") or {}).items() if g not in own and g not in minis and g not in comps}
    def depth(g, k=0):
        return depth(links[g], k + 1) if g in links and k < 20 else k
    order = sorted(links, key=lambda g: (depth(g), g))
    if names is None:
        return [(g, links[g]) for g in order]
    touch, out = set(names), []
    for g in order:
        if g in touch or links[g] in touch:
            out.append((g, links[g])); touch.add(g)
    return out


# ---------------------------------------------------------------- a font updated (a new version of its file)
# The glyphs whose outline is the same keep their analysis (Compute's cache) and so their fixes; a changed
# glyph's fix names lines of its old centreline, so it is carried to the new one by where they run (follow: the
# old and new centrelines measured against each other, so a letter moved or resized carries too): kept if the new path draws as the old one did, else set aside (the fixes file's "updateKept")
# and the glyph left on its guess (graph edits and timing carried where they could be) and listed to check.
def update_fixes(old_d, new_d, doc, changed, removed, profile=INDIC):
    """doc (the fixes file, changed in place) after a font update: old_d / new_d the ductus.json before and
    after, changed / removed the glyph names. -> {carried, check, kept, removedFixes} (names)."""
    fixes = doc.setdefault("ductus", {})
    kept = doc.setdefault("updateKept", {})
    report = dict(carried=[], check=[], removedFixes=[])
    for n in sorted(changed):
        fix = fixes.get(n)
        if not fix: continue
        old, new = (old_d.get("glyphs") or {}).get(n), (new_d.get("glyphs") or {}).get(n)
        if not old or not new or not old.get("chosen") or not old["chosen"].get("path"):
            kept[n] = fix; fixes.pop(n); report["check"].append(n); continue
        found = dict(new, **new["base"]) if "base" in new else dict(new)
        for k in LINKED: found.pop(k, None)
        try:                                     # (by its centreline's scale and shift: a letter moved or resized carries too)
            carried, note = follow(found, old, fix, profile)
        except Exception as e:                   # (a glyph that can't be carried must not stop the update)
            carried, note = None, f"{type(e).__name__}: {e}"
        if note is None:
            if carried: fixes[n] = carried
            else: fixes.pop(n)                   # its new guess #1 draws as the old path did
            report["carried"].append(n)
        else:
            kept[n] = fix
            if carried: fixes[n] = carried
            else: fixes.pop(n)
            report["check"].append(n)
    for n in sorted(removed):                    # a glyph no longer in the font: its fix set aside
        if n in fixes:
            kept[n] = fixes.pop(n); report["removedFixes"].append(n)
    rv = set(doc.get("reviewed") or [])          # a changed letter is to be looked at again
    doc["reviewed"] = sorted(rv - set(changed))
    return report


FLOW = (-3, 0.9)        # a timed join's flow: from a wait of three times the tempo to as much overlap as a hand may have


def check_fix(e):
    if not isinstance(e, dict) or not e or set(e) - {"candidate", "path", "splits", "graph", "timing"} \
            or ("candidate" in e and "path" in e):
        raise ValueError("a fix is {candidate} or {path}, optionally with splits, graph and timing (or those alone)")
    if "candidate" in e and (not isinstance(e["candidate"], int) or isinstance(e["candidate"], bool) or e["candidate"] < 1):
        raise ValueError("candidate is a number from 1")
    if "path" in e:
        p = e["path"]
        if not (isinstance(p, list) and p and all(isinstance(s, list) and s and
                all(isinstance(r, str) and re.fullmatch(r"e\d+[+-]", r) for r in s) for s in p)):
            raise ValueError('a path is a list of pen strokes, each a list like "e3+"')
    if "splits" in e:
        sp = e["splits"]
        if not (isinstance(sp, list) and sp and all(isinstance(q, list) and len(q) == 2 and
                all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in q) for q in sp)):
            raise ValueError("splits is a list of [x, y] points")
    if "timing" in e:
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        if not isinstance(e["timing"], list) or len(e["timing"]) > 500:
            raise ValueError("timing is a list of joins")
        for t in e["timing"]:
            if not (isinstance(t, dict) and {"at", "dir", "flow"} <= set(t) <= {"at", "dir", "flow", "nth"}
                    and isinstance(t["at"], list) and len(t["at"]) == 2 and all(map(num, t["at"])) and num(t["dir"]) and abs(t["dir"]) <= 360):
                raise ValueError('a timed join is {"at": [x, y], "dir": degrees, "flow": f}, with "nth" if the pen comes there that way more than once')
            if not num(t["flow"]) or not FLOW[0] <= t["flow"] <= FLOW[1]:
                raise ValueError(f"timing: flow: {FLOW[0]} to {FLOW[1]}")
            if "nth" in t and not (isinstance(t["nth"], int) and not isinstance(t["nth"], bool) and 0 <= t["nth"] <= 100):
                raise ValueError("timing: nth is a number from 0")
    if "graph" in e:
        pt = lambda q: isinstance(q, list) and len(q) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in q)
        g = e["graph"]
        if not isinstance(g, list) or not g:
            raise ValueError("graph is a list of edits")
        for op in g:
            if isinstance(op, dict) and op.get("op") == "fitall":
                tol = op.get("tol", 0.15)
                if set(op) - {"op", "tol"} or not (isinstance(tol, (int, float)) and not isinstance(tol, bool) and 0.02 <= tol <= 1):
                    raise ValueError('fitall: {"op": "fitall", "tol": stroke widths (0.02 to 1)}')
                continue
            if not (isinstance(op, dict) and op.get("op") in OPS and pt(op.get("at"))):
                raise ValueError('a graph edit is {"op": "' + '" | "'.join(OPS) + '", "at": [x, y], ...}')
            if op["op"] == "pull":
                V = op.get("lines")
                if not (pt(op.get("to")) and isinstance(V, list) and 1 <= len(V) <= 50 and all(map(pt, V)) and set(op) == {"op", "at", "to", "lines"}):
                    raise ValueError('pull: {"op", "at", "to", "lines"}: the node, where its new node goes, and a point on each line that goes with it, as [x, y]')
                continue
            if op["op"] == "delete" and "line" in op:
                if op["line"] is not True or set(op) != {"op", "at", "line"}:
                    raise ValueError('delete a line: {"op": "delete", "at": [x, y] on the line, "line": true}')
                continue
            need = {"delete": set(), "merge": {"with"}, "move": {"to"}, "corner": set(), "lift": set(), "node": set(), "start": set(),
                    "straighten": set(), "smooth": set(), "bend": {"by"}, "spline": {"ctrl"}, "run": {"to"}}[op["op"]]
            may = {"to"} if op["op"] in ("merge", "straighten", "smooth") else set()   # a merge's place; the end of a part of a line
            if op["op"] == "run":
                V = op.get("via", [])
                if not (pt(op.get("to")) and isinstance(V, list) and len(V) <= 50 and all(map(pt, V)) and set(op) <= {"op", "at", "to", "via"}):
                    raise ValueError('run: {"op", "at", "to", "via"?}: two nodes, and the nodes between to go through, as [x, y]')
                continue
            if op["op"] == "spline":
                C = op.get("ctrl")
                W = op.get("was", C)
                if not (isinstance(C, list) and 2 <= len(C) <= MAX_CTRL and all(map(pt, C)) and {"op", "at", "ctrl"} <= set(op) <= {"op", "at", "ctrl", "was"}
                        and isinstance(W, list) and len(W) == len(C) and all(map(pt, W))):
                    raise ValueError(f'spline: {{"op", "at", "ctrl": [[x, y], ...] (2 to {MAX_CTRL} points), "was": the points before (as many)}}')
                continue
            if not need <= set(op) <= {"op", "at"} | need | may or not all(pt(op[k]) for k in set(op) - {"op"}):
                raise ValueError(f'{op["op"]}: {{"op", "at"' + "".join(f', "{k}"' for k in need) + "}, points as [x, y]")
    return e


def check_marks(h):
    ok = lambda m: (isinstance(m, dict) and set(m) == {"at", "on"} and isinstance(m["on"], bool) and isinstance(m["at"], list)
                    and len(m["at"]) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in m["at"]))
    if not isinstance(h, list) or not h or len(h) > 200 or not all(map(ok, h)):
        raise ValueError('headline marks are a list of {"at": [x, y], "on": true | false} (a line marked as headline, or not)')
    return h
