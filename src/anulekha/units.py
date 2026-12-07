"""
Written as one: glyphs the font places together (a base and the marks GPOS hangs on it) written
as one pen path. Driven by text: the syllables found in the project's texts (shaped with
HarfBuzz: one cluster = one syllable) are the only ones checked.

    syllables(hbfont, order, texts)  -> [(syllable, [(glyph, x, y), ...])] for every cluster in the texts
    build_units(...)                 -> (units, report, skipped, problems)

report = {mark: {base: [distance, example syllable]}} for every mark (GDEF class 3) whose
centreline touches its base's somewhere in the texts. A join rule {mark: {"except": [base, ...]}}
makes every touching base + mark a unit ("base+mark"); "together" lists syllables written as one
whatever touches; "apart" syllables are never joined; "paths" are hand-traced syllables (units too).
Needs uharfbuzz, and a font with its GPOS (a UFO is compiled first: compile_ufo).
"""
import hashlib
import json
import math
import os
import re

from .graph import join
from .paths import as_graph, finalize, rank
from .profile import INDIC

SEP = re.compile(r"[\s,;、，]+")


def hb_font(path):
    import uharfbuzz as hb
    with open(path, "rb") as f:
        return hb.Font(hb.Face(hb.Blob(f.read())))


def clusters(hbfont, order, text):
    """[(cluster text, [(glyph name, x, y), ...])]: text shaped, one item per HarfBuzz cluster."""
    import uharfbuzz as hb
    buf = hb.Buffer()
    buf.add_codepoints([ord(c) for c in text])
    buf.guess_segment_properties()
    hb.shape(hbfont, buf)
    x, groups = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        g = (order[info.codepoint], x + pos.x_offset, pos.y_offset)
        if groups and groups[-1][0] == info.cluster: groups[-1][1].append(g)
        else: groups.append((info.cluster, [g]))
        x += pos.x_advance
    return [(text[c:(groups[i + 1][0] if i + 1 < len(groups) else len(text))], gl) for i, (c, gl) in enumerate(groups)]


def syllables(hbfont, order, texts):
    """Every cluster of every word in the texts (words: split at white space, commas, semicolons)."""
    seen, out = set(), []
    for t in texts:
        for w in SEP.split(t):
            if not w or w in seen: continue
            seen.add(w)
            out.extend(clusters(hbfont, order, w))
    return out


def compile_ufo(ufo_path, out_dir):
    """The UFO compiled (ufo2ft, glyph names kept) to out_dir/compiled.ttf, again only when the UFO
    changed. Returns the path, or raises ImportError without ufo2ft / ufoLib2."""
    import ufo2ft
    import ufoLib2
    target = os.path.join(out_dir, "compiled.ttf")
    newest = max((os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(ufo_path) for f in fs), default=0)
    if os.path.exists(target) and os.path.getmtime(target) >= newest:
        return target
    ttf = ufo2ft.compileTTF(ufoLib2.Font.open(ufo_path), useProductionNames=False)
    ttf.save(target)
    return target


def parts_timing(parts, glyphs):
    """The joined glyphs' own timing (their fixes' "timing"), moved to where each glyph sits. A place
    its path no longer comes to, joined, is not used (writer.js timedJoins)."""
    out = []
    for p in parts:
        for t in (glyphs.get(p["name"]) or {}).get("chosen", {}).get("timing") or []:
            out.append(dict(t, at=[t["at"][0] + p["dx"], t["at"][1] + p["dy"]]))
    return out


def apply_parts_timing(u, fix, glyphs):
    """A unit's timing, after finalize: its own fix's, if that says any (an empty list: none), else its
    glyphs' (partsTiming, kept either way)."""
    u.pop("partsTiming", None)
    ti = parts_timing(u["parts"], glyphs)
    if ti: u["partsTiming"] = ti
    if "timing" not in (fix or {}):
        u["chosen"].pop("timing", None)
        if ti: u["chosen"]["timing"] = ti


def build_units(compiled_path, glyphs, bounds, doc, texts, profile=INDIC, cache=None, progress=None):
    """glyphs: {name: ductus.json glyph entry}; bounds: {name: [x0, y0, x1, y1]}; doc: the fixes file
    ({ductus, joins, together, apart, paths}); texts: list of strings. Returns (units, report,
    skipped, problems); units in the ductus.json "units" format."""
    from fontTools.ttLib import TTFont
    font = TTFont(compiled_path, lazy=True)
    order = font.getGlyphOrder()
    gdef = font["GDEF"].table.GlyphClassDef.classDefs if "GDEF" in font and font["GDEF"].table.GlyphClassDef else {}
    is_mark = lambda n: gdef.get(n) == 3
    cmap = font.getBestCmap()
    hbfont = hb_font(compiled_path)
    cache = cache if cache is not None else {}
    problems, skipped = [], {}
    joins, apart = doc.get("joins", {}), set(doc.get("apart", []))
    excepts = {}
    for sign, rule in joins.items():
        if sign not in glyphs:
            problems.append(f"joins: {sign}: no such glyph with a pen path")
        ex = set()
        for b in (rule or {}).get("except", []):
            if len(b) == 1 and ord(b) in cmap: ex.add(cmap[ord(b)])
            elif b in glyphs: ex.add(b)
            else: problems.append(f"joins: {sign}: except {b!r} is neither a glyph name nor a letter")
        excepts[sign] = ex
    memo = {}

    def touches(h, m, dx, dy):
        k = (h, m, dx, dy)
        if k not in memo:
            H, M = glyphs.get(h), glyphs.get(m)
            j = None
            if H and M:
                _, j = join(dict(nodes=H["nodes"], edges=H["edges"]), H["strokeWidth"],
                            dict(nodes=M["nodes"], edges=M["edges"]), M["strokeWidth"], dx, dy, 1)
            memo[k] = j
        return memo[k]

    report, wanted = {}, {}
    for syl, gl in syllables(hbfont, order, texts):
        hosts = {}
        for k, (n, x, y) in enumerate(gl):
            if not is_mark(n): continue
            j = next((i for i in range(k - 1, -1, -1) if not is_mark(gl[i][0])), None)
            if j is None: continue
            h, hx, hy = gl[j]
            dx, dy = x - hx, y - hy
            jt = touches(h, n, dx, dy)
            if jt:
                report.setdefault(n, {}).setdefault(h, [jt["d"], syl])
            if jt and n in joins and h not in excepts[n] and syl not in apart:
                hosts.setdefault(j, []).append((n, dx, dy))
        for j, signs in hosts.items():
            parts = ((gl[j][0], 0, 0),) + tuple(signs)
            name = "+".join(p[0] for p in parts)
            slot = wanted.setdefault(name, {}).setdefault(parts, [0, syl, "rule", None])
            slot[0] += 1
    paths = doc.get("paths", {})
    for t in list(doc.get("together", [])) + [t for t in paths if t not in doc.get("together", [])]:
        cl = clusters(hbfont, order, t)
        if len(cl) != 1:
            skipped[t] = f'it shapes as {len(cl)} syllables ({" + ".join(c[0] for c in cl)}), not one'
            continue
        gl = cl[0][1]
        missing = [n for n, _, _ in gl if n not in glyphs]
        if missing:
            skipped[t] = f'{", ".join(missing)} has no pen path'
            continue
        x0, y0 = gl[0][1], gl[0][2]
        wanted[t] = {tuple((n, x - x0, y - y0) for n, x, y in gl): [1, t, "syllable", t]}

    units, todo = {}, []
    for name, variants in wanted.items():
        parts, (count, example, kind, text) = max(variants.items(), key=lambda kv: kv[1][0])
        first = glyphs[parts[0][0]]
        U = dict(nodes={k: dict(v) for k, v in first["nodes"].items()},
                 edges={k: dict(v, level=0) for k, v in first["edges"].items()})
        joints = []
        for i, (n, dx, dy) in enumerate(parts[1:], 1):
            G = glyphs[n]
            U, jt = join(U, first["strokeWidth"], dict(nodes=G["nodes"], edges=G["edges"]), G["strokeWidth"], dx, dy, i)
            joints.append(jt)
        hint = first["strokes"][0]["primitives"][0]["points"][0]
        b = [math.inf, math.inf, -math.inf, -math.inf]
        for n, dx, dy in parts:
            x0, y0, x1, y1 = bounds[n]
            b = [min(b[0], x0 + dx), min(b[1], y0 + dy), max(b[2], x1 + dx), max(b[3], y1 + dy)]
        key = hashlib.sha1(json.dumps([profile.key(search=True), U, first["strokeWidth"], hint], sort_keys=True).encode()).hexdigest()
        units[name] = dict(kind=kind, text=text, example=example,
                           parts=[dict(name=n, glyph=n, dx=dx, dy=dy) for n, dx, dy in parts],
                           joints=joints, strokeWidth=first["strokeWidth"], bounds=b, _U=U, _hint=hint, _key=key)
        hit = cache.get(name)
        if hit and hit["key"] == key: units[name]["_res"] = hit["result"]
        else: todo.append(name)
    for i, name in enumerate(todo, 1):
        u = units[name]
        try:
            res = rank(as_graph(u["_U"], u["strokeWidth"]), u["_hint"], ordered=False, profile=profile)
        except Exception as e:
            res = None
            problems.append(f"{name}: analysis failed ({type(e).__name__}: {e})")
        cache[name] = dict(key=u["_key"], result=res)
        u["_res"] = res
        if progress: progress(i, len(todo), name)
    for k in [k for k in cache if k not in units]: del cache[k]
    final = {}
    for name, u in units.items():
        res = u.pop("_res", None); u.pop("_U"); u.pop("_hint"); u.pop("_key")
        if not res: continue
        fix = paths.get(name) if u["kind"] == "syllable" else doc.get("ductus", {}).get(name)
        chosen, strokes, flags = finalize(res, fix, profile=profile)
        if "fixError" in chosen:
            problems.append(f"fix for {name} ignored: {chosen['fixError']}")
        if u["kind"] == "rule" and None in u["joints"]: flags.append("not all joined")
        final[name] = dict(u, nodes=res["nodes"], edges=res["edges"], candidates=res["candidates"],
                           chosen=chosen, strokes=strokes, flags=flags, searchFlags=res["searchFlags"])
        apply_parts_timing(final[name], fix, glyphs)
    problems += [f"together: {t}: not built, {why}" for t, why in skipped.items()]
    return final, {s: dict(sorted(h.items())) for s, h in sorted(report.items())}, skipped, problems
