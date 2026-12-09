"""
Latin letters written as children are taught to write them: the order of the strokes, where each starts, which way
it goes. The cost (paths.py) finds the cheapest walk, which is often not the taught one (R's stem written up, 5
backwards, E in one stroke going back over its bars), and it can't lift the pen at a corner at all (corners are
folded away in the search). So a letter with a model here gets the model's order as its first guess:

  1. the model's strokes are laid on the glyph's box (x 0..1 across its ink, y 0..1 up);
  2. each is followed along the glyph's lines (derived.follow: at each node the line that best explains the next
     stretch of the stroke), the lines left over written where they join (derived._attach);
  3. that path and every guess of the search are compared with the model, drawn (DTW over points a stroke width
     apart, so order and direction count, a missing or extra pen lift too);
  4. the closest, if close enough (MATCH of the box's diagonal), is put first and marked "taught" (a guess of the
     search keeps its cost; a path made here has none: the editor says "as taught"); else the guesses stay as they
     were and the glyph is flagged "not as taught".

Two models (the owner's choice, 2026-12-07): **ball** (ball-and-stick manuscript, as in Zaner-Bloser: the pen lifts
between a letter's ball and its stick, a stem and its bowls or bars) and **continuous** (continuous print, as in
D'Nealian or the UK's: the pen goes back up a stem instead of lifting). Where they agree a letter is written once.
Several forms per letter (a and g with one or two storeys, an open or closed 4, I with or without bars): the
closest is used. Accented letters (É) take their base letter's model, then the mark (the guesses' order for it).
"""
import math
import unicodedata

import numpy as np

MODELS = ("ball", "continuous")
NAMES = {"ball": "ball-and-stick", "continuous": "continuous print"}
MATCH = 0.1            # mean distance from the model, as a share of the box's diagonal, to count as written as taught
BACKWARDS = 0.05       # (the same) for each stroke written the other way
LIFT_COST = 0.04       # (same units) for each pen stroke more or fewer than the model's
REACH = 2.0            # stroke widths: a model's stroke may also start at a node this far (its places are rough)
WAYS = [(None, True), (REACH, True), (None, False), (REACH, False)]   # follow's ways tried (derived.follow: reach, first)
AGAIN = 0.1            # stroke widths: following a model, going back over a line costs this (it is in the model)
GOOD = 0.03            # a guess of the search this close is taken without making paths (most letters of a print font);
                       # a path made here is not: the next way may make a cleaner one (the first ways can end a
                       # stroke going back down its last line)
PREFER = 0.002         # a guess of the search this close to the path made here is taken instead (it has a cost)


# ---------------------------------------------------------------- the models
def _arc(cx, cy, rx, ry, a0, a1, n=None):
    """Points along an ellipse from angle a0 to a1 (degrees, 0 = right, 90 = up; a1 < a0: clockwise)."""
    n = n or max(4, int(abs(a1 - a0) / 15))
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
            for a in np.linspace(a0, a1, n + 1)]


def _line(*pts):
    return [tuple(p) for p in pts]


DOT = "dot"


def _ball():
    M = {}
    # capitals
    M["A"] = [[_line((.5, 1), (0, 0)), _line((.5, 1), (1, 0)), _line((.2, .35), (.8, .35))]]
    upper = _line((0, 1), (.55, 1)) + _arc(.55, .76, .4, .24, 90, -90) + _line((.55, .52), (0, .52))
    lower = _line((0, .52), (.58, .52)) + _arc(.58, .26, .42, .26, 90, -90) + _line((.58, 0), (0, 0))
    M["B"] = [[_line((0, 1), (0, 0)), upper + lower[1:]]]
    M["C"] = [[_arc(.5, .5, .5, .5, 45, 315)]]
    M["D"] = [[_line((0, 1), (0, 0)), _line((0, 1), (.45, 1)) + _arc(.45, .5, .55, .5, 90, -90) + _line((.45, 0), (0, 0))]]
    M["E"] = [[_line((0, 1), (0, 0)), _line((0, 1), (1, 1)), _line((0, .5), (.8, .5)), _line((0, 0), (1, 0))]]
    M["F"] = [[_line((0, 1), (0, 0)), _line((0, 1), (1, 1)), _line((0, .5), (.8, .5))]]
    M["G"] = [[_arc(.5, .5, .5, .5, 45, 360) + _line((1, .45), (.55, .45))],
              [_arc(.5, .5, .5, .5, 45, 340) + _line((1, .4), (1, 0))]]
    M["H"] = [[_line((0, 1), (0, 0)), _line((1, 1), (1, 0)), _line((0, .5), (1, .5))]]
    M["I"] = [[_line((.5, 1), (.5, 0))], [_line((.5, 1), (.5, 0)), _line((0, 1), (1, 1)), _line((0, 0), (1, 0))]]
    M["J"] = [[_line((1, 1), (1, .3)) + _arc(.5, .3, .5, .3, 0, -180)],
              [_line((.7, 1), (.7, .3)) + _arc(.35, .3, .35, .3, 0, -180), _line((.3, 1), (1, 1))]]
    M["K"] = [[_line((0, 1), (0, 0)), _line((1, 1), (0, .45), (1, 0))]]
    M["L"] = [[_line((0, 1), (0, 0), (1, 0))]]
    M["M"] = [[_line((0, 1), (0, 0)), _line((1, 1), (1, 0)), _line((0, 1), (.5, .25), (1, 1))],
              [_line((0, 1), (0, 0)), _line((0, 1), (.5, .25), (1, 1), (1, 0))]]
    M["N"] = [[_line((0, 1), (0, 0)), _line((0, 1), (1, 0), (1, 1))]]
    M["O"] = [[_arc(.5, .5, .5, .5, 90, 450)]]
    M["P"] = [[_line((0, 1), (0, 0)), _line((0, 1), (.55, 1)) + _arc(.55, .74, .45, .26, 90, -90) + _line((.55, .48), (0, .48))]]
    M["Q"] = [[_arc(.5, .5, .5, .5, 90, 450), _line((.55, .3), (1, 0))]]
    R_bowl = _line((0, 1), (.55, 1)) + _arc(.55, .74, .45, .26, 90, -90)
    # the leg from the stem, as taught; or, where the font's leg leaves from the bowl's end (Noto, Helvetica): the
    # bowl back to the stem, then the leg from the bowl's end (followed, the first can't reach that leg)
    M["R"] = [[_line((0, 1), (0, 0)), R_bowl + _line((.55, .48), (0, .48), (1, 0))],
              [_line((0, 1), (0, 0)), R_bowl + _line((.55, .48), (0, .48)), _line((.55, .48), (1, 0))]]
    S = _arc(.5, .75, .45, .25, 25, 270) + _arc(.5, .25, .5, .25, 90, -150)
    M["S"] = [[S]]
    M["T"] = [[_line((.5, 1), (.5, 0)), _line((0, 1), (1, 1))]]
    M["U"] = [[_line((0, 1), (0, .35)) + _arc(.5, .35, .5, .35, 180, 360) + _line((1, .35), (1, 1))],
              [_line((0, 1), (0, .35)) + _arc(.5, .35, .5, .35, 180, 360) + _line((1, .35), (1, 1), (1, 0))]]
    M["V"] = [[_line((0, 1), (.5, 0), (1, 1))]]
    M["W"] = [[_line((0, 1), (.25, 0), (.5, 1), (.75, 0), (1, 1))], [_line((0, 1), (.25, 0), (.5, .7), (.75, 0), (1, 1))]]
    M["X"] = [[_line((0, 1), (1, 0)), _line((1, 1), (0, 0))]]
    M["Y"] = [[_line((0, 1), (.5, .5)), _line((1, 1), (.5, .5), (.5, 0))]]
    M["Z"] = [[_line((0, 1), (1, 1), (0, 0), (1, 0))]]
    # small letters: the box is the letter's own ink (an ascender's letter is taller than an x-height one)
    ball = lambda cx, cy, rx, ry: _arc(cx, cy, rx, ry, 40, 400)          # circle back, from about 2 o'clock
    M["a"] = [[ball(.45, .5, .45, .5), _line((1, 1), (1, 0))],
              [_arc(.45, .8, .45, .2, 160, 10) + _line((.95, .75), (.95, 0)), _line((.95, .5)) + _arc(.5, .27, .45, .25, 90, 300)]]
    M["b"] = [[_line((0, 1), (0, 0)), _line((0, .42)) + _arc(.5, .26, .5, .26, 150, -170)]]
    M["c"] = [[_arc(.5, .5, .5, .5, 45, 315)]]
    M["d"] = [[ball(.45, .27, .45, .27), _line((1, 1), (1, 0))]]
    M["e"] = [[_line((0, .5), (1, .5)) + _arc(.5, .5, .5, .5, 0, 315)]]
    M["f"] = [[_arc(.65, .8, .3, .2, 30, 180) + _line((.35, .8), (.35, 0)), _line((0, .62), (.9, .62))]]
    M["g"] = [[ball(.45, .72, .45, .28), _line((1, 1), (1, .2)) + _arc(.55, .2, .45, .2, 0, -160)]]
    M["h"] = [[_line((0, 1), (0, 0), (0, .35)) + _arc(.5, .35, .5, .25, 180, 0) + _line((1, .35), (1, 0))]]
    M["i"] = [[_line((.5, .7), (.5, 0)), [(.5, .95)]]]
    M["j"] = [[_line((.75, .7), (.75, .15)) + _arc(.4, .15, .35, .15, 0, -170), [(.75, .95)]]]
    M["k"] = [[_line((0, 1), (0, 0)), _line((1, .62), (0, .25), (1, 0))]]
    M["l"] = [[_line((.5, 1), (.5, 0))]]
    M["m"] = [[_line((0, 1), (0, 0), (0, .6)) + _arc(.27, .6, .25, .4, 180, 0) + _line((.52, .6), (.52, 0), (.52, .6))
               + _arc(.76, .6, .24, .4, 180, 0) + _line((1, .6), (1, 0))]]
    M["n"] = [[_line((0, 1), (0, 0), (0, .6)) + _arc(.5, .6, .5, .4, 180, 0) + _line((1, .6), (1, 0))]]
    M["o"] = [[_arc(.5, .5, .5, .5, 70, 430)]]
    M["p"] = [[_line((0, 1), (0, 0)), _line((0, .9)) + _arc(.5, .7, .5, .3, 150, -170)]]
    M["q"] = [[ball(.45, .7, .45, .3), _line((1, 1), (1, 0))]]
    M["r"] = [[_line((0, 1), (0, 0), (0, .6)) + _arc(.55, .6, .55, .4, 180, 30)]]
    M["s"] = [[S]]
    M["t"] = [[_line((.4, 1), (.4, 0)), _line((0, .7), (.9, .7))], [_line((.4, 1), (.4, .15)) + _arc(.7, .15, .3, .15, 180, 300), _line((0, .7), (.9, .7))]]
    M["u"] = [[_line((0, 1), (0, .4)) + _arc(.5, .4, .5, .4, 180, 360) + _line((1, .4), (1, 1), (1, 0))],
              [_line((0, 1), (0, .4)) + _arc(.5, .4, .5, .4, 180, 360) + _line((1, .4), (1, 1))]]
    M["v"] = [[_line((0, 1), (.5, 0), (1, 1))]]
    M["w"] = M["W"]
    M["x"] = [[_line((0, 1), (1, 0)), _line((1, 1), (0, 0))]]
    M["y"] = [[_line((0, 1), (.5, .4)), _line((1, 1), (0, 0))],
              [_line((0, 1), (0, .55)) + _arc(.5, .55, .5, .2, 180, 360) + _line((1, .55), (1, 1), (1, .2)) + _arc(.55, .2, .45, .2, 0, -160)]]
    M["z"] = M["Z"]
    # figures
    M["0"] = [[_arc(.5, .5, .5, .5, 90, 450)]]
    M["1"] = [[_line((.5, 1), (.5, 0))], [_line((0, .8), (.5, 1), (.5, 0))], [_line((0, .8), (.5, 1), (.5, 0)), _line((0, 0), (1, 0))]]
    M["2"] = [[_arc(.5, .72, .45, .28, 160, -30) + _line((0, 0), (1, 0))]]
    M["3"] = [[_arc(.48, .76, .42, .24, 150, -90) + _arc(.48, .27, .48, .27, 90, -150)]]
    M["4"] = [[_line((.1, 1), (.1, .35), (1, .35)), _line((.75, 1), (.75, 0))],
              [_line((.75, 1), (0, .3), (1, .3)), _line((.75, 1), (.75, 0))]]
    M["5"] = [[_line((.1, 1), (.05, .55)) + _arc(.5, .32, .48, .3, 130, -150), _line((.1, 1), (.95, 1))]]
    M["6"] = [[_arc(.55, .55, .45, .45, 70, 180) + _arc(.5, .3, .5, .3, 180, 540)]]
    M["7"] = [[_line((0, 1), (1, 1), (.3, 0))]]
    M["8"] = [[_arc(.5, .75, .42, .25, 30, 270) + _arc(.5, .26, .5, .26, 90, -270) + _line((.5, .5)) + _arc(.5, .75, .42, .25, -90, 30)]]
    M["9"] = [[_arc(.5, .7, .5, .3, 20, 380) + _line((1, .7), (1, 0))],
              [_arc(.5, .7, .5, .3, 20, 380) + _line((1, .7), (1, .45)) + _arc(.45, .45, .55, .45, 0, -115)]]   # (a tail that sweeps left)
    return M


def _continuous(B):
    M = dict(B)
    bowl_b = _arc(.5, .26, .5, .26, 150, -170)
    M["a"] = [[_arc(.45, .5, .45, .5, 40, 400) + _line((1, 1), (1, 0))], B["a"][1]]
    M["b"] = [[_line((0, 1), (0, 0), (0, .42)) + bowl_b]]
    M["d"] = [[_arc(.45, .27, .45, .27, 40, 400) + _line((1, 1), (1, 0))]]
    M["g"] = [[_arc(.45, .72, .45, .28, 40, 400) + _line((1, 1), (1, .2)) + _arc(.55, .2, .45, .2, 0, -160)]]
    M["p"] = [[_line((0, 1), (0, 0), (0, .9)) + _arc(.5, .7, .5, .3, 150, -170)]]
    M["q"] = [[_arc(.45, .7, .45, .3, 40, 400) + _line((1, 1), (1, 0))]]
    up = lambda s: _line((0, 1), (0, 0), (0, 1)) + s[1:]
    M["B"] = [[up(B["B"][0][1])]]
    M["D"] = [[up(B["D"][0][1])]]
    M["P"] = [[up(B["P"][0][1])]]
    # (the leg from the bowl's end: one stroke still, back along the bar to it)
    M["R"] = [[up(B["R"][0][1])], [up(B["R"][1][1] + _line((0, .48), (.55, .48), (1, 0))[1:])]]
    M["E"] = [[_line((1, 1), (0, 1), (0, 0), (1, 0)), _line((0, .5), (.8, .5))]]
    M["F"] = [[_line((1, 1), (0, 1), (0, 0)), _line((0, .5), (.8, .5))]]
    M["M"] = [[_line((0, 1), (0, 0), (0, 1), (.5, .25), (1, 1), (1, 0))]]
    M["N"] = [[_line((0, 1), (0, 0), (0, 1), (1, 0), (1, 1))]]
    M["K"] = [[_line((0, 1), (0, 0)), _line((1, 1), (0, .45), (1, 0))]]
    M["k"] = [[_line((0, 1), (0, 0), (0, .25), (1, .62), (0, .25), (1, 0))], B["k"][0]]
    M["4"] = B["4"]
    return M


_B = _ball()
TABLE = {"ball": _B, "continuous": _continuous(_B)}


def model_of(cp, model, name=None, pairs=None):
    """The model's forms for the character cp (a list of forms, each a list of strokes in the unit box), the
    character it is taught as (an accented letter: its base letter's; a font model's glyph without a character: its
    name there), and whether that is a base letter (the mark written after), or (None, None, False). name: the glyph's
    name; a font model takes, where the character is not in it, the glyph pairs ({glyph: the model's glyph}, found by
    shaping the same text in both fonts: pairing.py) gives, else a glyph of the same name."""
    if is_font(model):
        M = FONTS.get(model)
        if not M: return None, None, False
        if cp is not None:
            if cp in M["cps"]: return M["cps"][cp], chr(cp), False
            base = _base(chr(cp))
            if base and ord(base) in M["cps"]: return M["cps"][ord(base)], base, True
        o = (pairs or {}).get(name)
        if o and o in M["names"]: return M["names"][o], o, False
        if name and name in M["names"]: return M["names"][name], name, False
        return None, None, False
    if cp is None or model not in TABLE: return None, None, False
    ch = chr(cp)
    M = TABLE[model]
    if ch in M: return M[ch], ch, False
    base = _base(ch)
    if base and base in M: return M[base], base, True
    return None, None, False


def _base(ch):
    """An accented letter's base letter (NFD: a letter and non-spacing marks, é = e + ´; or one letter, K for the
    Kelvin sign), else None (a letter with a
    spacing vowel sign, Tigalari aa = a + aa-sign, is a letter of its own)."""
    d = unicodedata.normalize("NFD", ch)
    if d == ch: return None
    return d[0] if all(unicodedata.category(c) == "Mn" for c in d[1:]) else None      # (a singleton: the Kelvin sign is K)


# ---------------------------------------------------------------- another font's letters as the model
# A font of another project, its letters' paths as they are now (checked ones only: marked Looks right or fixed by
# hand; or every one), stands as the model: "font:PROJECT/FONT" (checked) or "font:PROJECT/FONT:all". The server reads
# that font's ductus.json and registers its forms here (FONTS) before working with a profile naming it; a model not
# registered (the font gone) teaches nothing. Matched by character, else an accented letter's base, else glyph name.
FONTS = {}             # model name -> {"cps": {cp: [form]}, "names": {glyph: [form]}}


def is_font(model):
    return isinstance(model, str) and model.startswith("font:")


def font_model(model):
    """(project, font, every letter?) of a font model's name."""
    body = model[5:]
    every = body.endswith(":all")
    pid, _, fid = (body[:-4] if every else body).partition("/")
    return pid, fid, every


def font_forms(glyphs, only=None):
    """A font's letters as model forms (ductus.json's glyphs: their chosen paths' pen strokes): {"cps": {cp: [form]},
    "names": {glyph: [form]}}, a form being the pen strokes in the letter's own box (0..1 each way across its
    centreline, as the built-in forms are), points about half a stroke width apart; a dot one point. only: the
    glyph names to take (None: every one with a path)."""
    from .strokes import _strokes_of
    cps, names = {}, {}
    for n, e in glyphs.items():
        if only is not None and n not in only: continue
        S = _strokes_of(e)
        if not S: continue
        w = e.get("strokeWidth") or 1
        allp = np.concatenate([P for P, _ in S])
        lo, hi = allp.min(0), allp.max(0)
        span = np.maximum(hi - lo, 1.0)
        form = []
        for P, _ in S:
            L = float(np.hypot(*np.diff(P, axis=0).T).sum()) if len(P) > 1 else 0.0
            if L < w:
                Q = P.mean(0, keepdims=True)
            else:
                d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
                t = np.linspace(0, d[-1], max(2, int(d[-1] / (w / 2)) + 1))
                Q = np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]
            form.append([tuple(round(float(v), 4) for v in q) for q in (Q - lo) / span])
        names[n] = [form]
        if e.get("cp") is not None and e["cp"] not in cps: cps[e["cp"]] = [form]
    return dict(cps=cps, names=names)


# ---------------------------------------------------------------- matching
def _pieces(edges):
    """The connected pieces of the lines: lists of edge ids."""
    at = {}
    for k, e in edges.items():
        at.setdefault(e["a"], []).append(k); at.setdefault(e["b"], []).append(k)
    seen, out = set(), []
    for k in edges:
        if k in seen: continue
        comp, todo = [], [k]
        while todo:
            x = todo.pop()
            if x in seen: continue
            seen.add(x); comp.append(x)
            for n in (edges[x]["a"], edges[x]["b"]):
                todo += at.get(n, [])
        out.append(comp)
    return out


def _ink(edges, ids):
    return sum(float(np.hypot(*np.diff(np.asarray(edges[k]["points"], float), axis=0).T).sum()) for k in ids)


def _main(edges, accented):
    """The lines the model is laid on: all of them, or for an accented letter its base letter's (the largest piece
    and the pieces beside it, not above or below it: the mark is written after, as the guesses write it)."""
    if not accented: return set(edges)
    pcs = sorted(_pieces(edges), key=lambda c: -_ink(edges, c))
    ys = lambda c: (min(p[1] for k in c for p in edges[k]["points"]), max(p[1] for k in c for p in edges[k]["points"]))
    y0, y1 = ys(pcs[0])
    main = set(pcs[0])
    for c in pcs[1:]:
        a, b = ys(c)
        if min(b, y1) - max(a, y0) >= 0.5 * max(b - a, 1): main |= set(c)
    return main


def _box(edges, ids=None):
    P = np.concatenate([np.asarray(edges[k]["points"], float) for k in (ids or edges)])
    return P.min(0), P.max(0)


def _cloud(edges, ids, step):
    out = []
    for k in ids:
        P = np.asarray(edges[k]["points"], float)
        if len(P) < 2: out.append(P); continue
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        t = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
        out.append(np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])])
    return np.concatenate(out)


def _laid(form, edges, ids, w):
    """The form's strokes laid on the lines ids: first on their box, then fitted (derived.fit: a scale and shift
    each way, so a model drawn wider or with its bar higher still finds its lines)."""
    from .derived import fit
    lo, hi = _box(edges, ids)
    span = np.maximum(hi - lo, 1.0)
    S = [np.asarray(st, float) * span + lo for st in form]
    P = _cloud(edges, ids, w / 3)
    Q = _seq(S, w / 3)[0]
    try:
        share, sc, t = fit(P, Q, w)
        if share >= 0.5: S = [st * sc + t for st in S]
    except Exception:
        pass
    return S


def _seq(strokes, step):
    """Points along the strokes about step apart, and each point's stroke number."""
    out, which = [], []
    for k, P in enumerate(strokes):
        P = np.asarray(P, float)
        if len(P) < 2:
            Q = P[:1]
        else:
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            n = max(3, int(d[-1] / step) + 1) if d[-1] > 0 else 1
            t = np.linspace(0, d[-1], n)
            Q = np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]
        out.append(Q); which += [k] * len(Q)
    return np.concatenate(out), np.array(which)


def _dtw(A, B):
    """Mean distance along the best alignment of two point sequences in order (both ends tied), worked out an
    anti-diagonal at a time."""
    n, m = len(A), len(B)
    C = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
    D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0
    L = np.zeros((n + 1, m + 1))
    for k in range(2, n + m + 1):
        i = np.arange(max(1, k - m), min(n, k - 1) + 1)
        j = k - i
        opts = np.stack([D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]])
        lens = np.stack([L[i - 1, j - 1], L[i - 1, j], L[i, j - 1]])
        c = np.argmin(opts, 0)
        D[i, j] = opts[c, np.arange(len(i))] + C[i - 1, j - 1]
        L[i, j] = lens[c, np.arange(len(i))] + 1
    return float(D[n, m] / L[n, m])


def distance(geo, S, diag):
    """How far a path's strokes (point arrays) are from the model's strokes laid on the glyph (S), as a share of
    the box's diagonal: the mean distance along the two drawn in order, LIFT_COST for each stroke more or fewer,
    and BACKWARDS for each stroke starting clearly nearer where the model's ends (taken in order: one long stroke
    written backwards could otherwise hide in the mean)."""
    if not geo: return float("inf")
    step = diag / 40
    back = 0
    for P, Q in zip(geo, S):
        P, Q = np.asarray(P, float), np.asarray(Q, float)
        if len(Q) < 2: continue
        if np.hypot(*(P[0] - Q[0])) > np.hypot(*(P[0] - Q[-1])) + 0.15 * diag: back += 1
    return _dtw(_seq(geo, step)[0], _seq(S, step)[0]) / diag + LIFT_COST * abs(len(geo) - len(S)) + BACKWARDS * back


SPUR = 2.5             # stroke widths: a line no longer than this with a free end (a serif) is left out when comparing


def _on(res, path, ids):
    """The strokes of path on the lines ids (an accented letter's base letter), as point arrays, serifs left out (a
    serif written out and back would count as a detour the model doesn't have)."""
    from .paths import path_geometry
    path_geometry(res["edges"], path)                       # (ValueError if it isn't a walk)
    E, w = res["edges"], res["strokeWidth"]
    spur = set(_spurs(E, w))
    out = []
    for st in path:
        if not all(r[:-1] in ids for r in st): continue
        keep = [r for r in st if r[:-1] not in spur] or st
        P = []
        for r in keep:
            Q = E[r[:-1]]["points"]; Q = Q if r[-1] == "+" else Q[::-1]
            P.extend(Q)
        out.append(np.asarray(P, float))
    return out


def _spurs(E, w, S=None):
    """Serifs: lines no longer than SPUR·w from a junction to a free end; with S (the model laid on the glyph),
    only those whose end the model doesn't come near (t's crossbar is short too, but the model draws it)."""
    deg = {}
    for e in E.values():
        deg[e["a"]] = deg.get(e["a"], 0) + 1; deg[e["b"]] = deg.get(e["b"], 0) + 1
    out = {}
    pts = np.concatenate([np.asarray(st, float) for st in S]) if S is not None else None
    for k, e in E.items():
        if e.get("dot") or e["a"] == e["b"] or _ink(E, [k]) >= SPUR * w: continue
        if deg[e["a"]] == 1 and deg[e["b"]] >= 3: tip, j = e["a"], e["b"]
        elif deg[e["b"]] == 1 and deg[e["a"]] >= 3: tip, j = e["b"], e["a"]
        else: continue
        if pts is not None:
            x = np.asarray(E[k]["points"][0 if tip == e["a"] else -1], float)
            if np.hypot(*(pts - x).T).min() < 1.0 * w: continue
        out[k] = (j, tip)
    return out


def _made(res, S, profile, reach=None, first=True):
    """The model's strokes S (laid on the glyph) followed along its lines, serifs it doesn't draw written in where
    they hang (from a stroke's start, on from its end, out and back where it passes), the lines left over written
    where they join: a path, or None."""
    from .derived import _G, follow, _attach, _resample
    from .paths import path_geometry
    w, E = res["strokeWidth"], res["edges"]
    sp = _spurs(E, w, [_resample(st, w / 4) if len(st) > 1 else st for st in S])
    G = _G(res["nodes"], {k: e for k, e in E.items() if k not in sp})
    path, used = [], set()
    for st in S:
        st = _resample(st, w / 4) if len(st) > 1 else st
        refs = follow(G, st, w, used, again=AGAIN, reach=reach, first=first, tail=False)
        if refs is None: return None
        path.append(refs); used |= {r[:-1] for r in refs}
    ends = lambda r: (E[r[:-1]]["a"], E[r[:-1]]["b"]) if r[-1] == "+" else (E[r[:-1]]["b"], E[r[:-1]]["a"])
    for k, (j, tip) in sp.items():
        out_ref = k + ("+" if E[k]["a"] == j else "-")              # from the junction to the tip
        back_ref = k + ("-" if out_ref[-1] == "+" else "+")
        done = False
        for st in path:
            if ends(st[0])[0] == j: st.insert(0, back_ref); done = True; break
        if done: continue
        for st in path:
            if ends(st[-1])[1] == j: st.append(out_ref); done = True; break
        if done: continue
        for st in path:
            at = next((x for x, r in enumerate(st) if ends(r)[1] == j), None)
            if at is not None: st[at + 1:at + 1] = [out_ref, back_ref]; done = True; break
        if not done: path.append([out_ref])
    _run_on(E, path, w)
    G = _G(res["nodes"], E)
    try:
        path = _attach(G, path, w, profile)
        if path is None: return None
        path_geometry(E, path)
    except (ValueError, KeyError):
        return None
    return path


RUN_ON = 35            # degrees: a line left over that carries a stroke straight on to a free end is written with it


def _run_on(E, path, w):
    """Lines no stroke took that carry a stroke straight on (within RUN_ON) to a free end, added to that stroke
    (the model laid a little short of A's right foot: the foot belongs to the leg, not to the crossbar after)."""
    used = {r[:-1] for st in path for r in st}
    deg = {}
    for e in E.values():
        deg[e["a"]] = deg.get(e["a"], 0) + 1; deg[e["b"]] = deg.get(e["b"], 0) + 1
    def pts(r):
        P = np.asarray(E[r[:-1]]["points"], float)
        return P if r[-1] == "+" else P[::-1]
    def heading(P, at_end):
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        if at_end:
            k = int(np.searchsorted(L, L[-1] - w)); v = P[-1] - P[max(0, min(k, len(P) - 2))]
        else:
            k = int(np.searchsorted(L, w)); v = P[min(len(P) - 1, max(k, 1))] - P[0]
        n = np.hypot(*v)
        return v / n if n else v
    for st in path:
        while True:
            last = st[-1]; node = E[last[:-1]]["b"] if last[-1] == "+" else E[last[:-1]]["a"]
            h = heading(pts(last), True)
            nxt = None
            for k, e in E.items():
                if k in used or e.get("dot") or node not in (e["a"], e["b"]) or e["a"] == e["b"]: continue
                r = k + ("+" if e["a"] == node else "-")
                far = e["b"] if r[-1] == "+" else e["a"]
                if deg[far] != 1: continue
                c = float(np.dot(h, heading(pts(r), False)))
                if c >= np.cos(np.radians(RUN_ON)): nxt = r; break
            if nxt is None: break
            st.append(nxt); used.add(nxt[:-1])


CUT_NEAR = 1.5         # stroke widths: a model stroke's end this far from a line is not on it
CUT_NODE = 1.2         # and this near a node is at the node (no cut)


def _cuts(res, S):
    """Where the model's strokes start or end on a line, away from its nodes: the places to cut the lines (the
    pen lifts there as taught: E's stem and its top bar where the corner is rounded)."""
    from .graph import _closest
    w = res["strokeWidth"]
    npos = [(v["x"], v["y"]) for v in res["nodes"].values()]
    out = []
    for st in S:
        if len(st) < 2: continue
        turns = []                                  # where the stroke turns back on itself (b: down the stem, back up)
        for k in range(1, len(st) - 1):
            a, b = st[k] - st[k - 1], st[k + 1] - st[k]
            na, nb = np.hypot(*a), np.hypot(*b)
            if na and nb and np.dot(a, b) / (na * nb) < -0.85: turns.append(st[k])
        for x in [st[0], st[-1]] + turns:
            d, eid, q = _closest(tuple(x), res["edges"])
            if eid is None or d > CUT_NEAR * w or res["edges"][eid].get("dot"): continue
            if min(np.hypot(q[0] - a, q[1] - b) for a, b in npos) < CUT_NODE * w: continue
            if any(np.hypot(q[0] - a, q[1] - b) < 0.75 * w for a, b in out): continue
            out.append((round(q[0]), round(q[1])))
    return out


def _cut(res, cuts):
    """res with its lines cut at the points (graph.split; the new nodes of kind "taught", folded away by the
    search like corners) and its guesses' paths in the cut lines' ids; parts: {old id: [new ids]}."""
    from .graph import split, rewrite
    nodes, edges, parts, lifts = split(res["nodes"], res["edges"], [list(c) for c in cuts], res["strokeWidth"])
    for n in lifts:
        if n not in res["nodes"]: nodes[n]["kind"] = "taught"
    cands = [dict(c, path=rewrite(c["path"], parts)) for c in res["candidates"]]
    return dict(res, nodes=nodes, edges=edges, candidates=cands), parts


def _shown(S, w):
    """The model's strokes as laid on the letter, for the editor to draw under a letter that misses: whole numbers,
    points about half a stroke width apart (a dot: its one point)."""
    from .derived import _resample
    out = []
    for st in S:
        P = _resample(st, w / 2) if len(st) > 1 else np.asarray(st, float)
        out.append([[int(round(x)), int(round(y))] for x, y in P])
    return out


def untaught(cands):
    """The search's guesses as they were (a path made here taken out, a guess moved first put back)."""
    out = [dict(c) for c in cands if not c.get("made")]
    for c in out: c.pop("taught", None)
    return sorted(out, key=lambda c: c.get("rank", 0) or 0) if all("rank" in c for c in out) else out


FIELDS = ("taught", "taughtMiss", "taughtCuts", "taughtParts")


def _better(d, p, best):
    """Whether a path made here (distance d) beats best: closer by PREFER, or as close as another made path and
    over fewer lines (no back-and-forth on a short line that the distance hardly sees)."""
    if best is None or d < best[0] - PREFER: return True
    return best[1] is None and d <= best[0] + PREFER and sum(map(len, p)) < sum(map(len, best[2]))


def teach(res, cp, profile, cut=True, name=None):
    """res (an analysis: strokeWidth, nodes, edges, candidates) with the taught order first, if the profile names a
    model and cp has one: a new dict (candidates changed; "taught": {model, letter, off}; or "taughtMiss" when no
    way of writing it comes close, with the model's strokes laid on the letter, closest form, to draw for tracing by
    hand; "taughtCuts" / "taughtParts" when its lines were cut for it). res itself
    otherwise. (On an entry already taught: worked out again from the search's guesses.) cut: whether its lines
    may be cut (not under a fix's own split points: their new lines' ids would move)."""
    cands = res.get("candidates") or []
    had = any(c.get("taught") or c.get("made") for c in cands) or any(k in res for k in FIELDS[:2])
    if had: cands = untaught(cands)
    keep = {k: res[k] for k in FIELDS[2:] if k in res}          # (cut before: the cuts stay, they are nodes now)
    out = dict({k: v for k, v in res.items() if k not in FIELDS}, candidates=cands, **keep)
    if not cands or not res.get("edges"):
        return out if had else res
    name = name if name is not None else res.get("glyph")
    # the font model first (the owner's checked letters), then the Latin one: the first that matches; a letter neither
    # matches is reported as the first one that had it missed
    miss = None
    for model in (getattr(profile, "font_model", None), getattr(profile, "model", None)):
        if not model: continue
        forms, ch, accented = model_of(cp, model, name, getattr(profile, "pairs", None))
        if not forms: continue
        r = _teach(out, profile, cut, model, forms, ch, accented)
        if "taughtMiss" not in r and r is not out: return r
        miss = miss or r
    return miss if miss is not None else (out if had else res)


def _teach(out, profile, cut, model, forms, ch, accented):
    """teach with one model's forms: out with the taught order first, or with taughtMiss, or out itself."""
    from .paths import path_geometry
    cands = out["candidates"]
    res = out
    w = res["strokeWidth"]
    ids = _main(res["edges"], accented)
    lo, hi = _box(res["edges"], ids)
    diag = float(np.hypot(*(hi - lo))) or 1.0
    best = None                     # (distance, index in cands or None, path, cut res or None)
    near = None                     # (distance, S): the form laid closest, shown on a letter that misses
    for form in forms:
        if accented and ch in "ij": form = [st for st in form if len(st) > 1]     # (the mark in place of the dot)
        S = _laid(form, res["edges"], ids, w)
        if near is None: near = (float("inf"), S)
        b0 = best
        for i, c in enumerate(cands):
            try: d = distance(_on(out, c["path"], ids), S, diag)
            except ValueError: continue
            if best is None or d < best[0]: best = (d, i, c["path"], None)
        for reach, first in WAYS:
            if best is not None and best[0] <= GOOD and best[1] is not None: break
            p = _made(out, S, profile, reach and reach * w, first)
            if p is not None:
                d = distance(_on(out, p, ids), S, diag)
                if _better(d, p, best): best = (d, None, p, None)
        if best is not b0 and best[0] < near[0]: near = (best[0], S)
        if best is not None and best[0] <= MATCH * 0.5: continue
        cuts = _cuts(out, S) if cut else []
        if not cuts: continue
        cr, parts = _cut(out, cuts)
        cids = {x for k in ids for x in parts.get(k, [k])}
        for reach, first in WAYS:
            if best is not None and best[0] <= GOOD and best[1] is not None: break
            p = _made(cr, S, profile, reach and reach * w, first)
            if p is not None:
                d = distance(_on(cr, p, cids), S, diag)
                if _better(d, p, best): best = (d, None, p, (cr, cuts, parts))
        if best is not b0 and best[0] < near[0]: near = (best[0], S)
    if best is None or best[0] > MATCH:
        if accented: return out                 # (its base letter says it: a mark joined on, ç, throws the comparison)
        return dict(out, taughtMiss=dict(model=model, letter=ch, off=round(best[0], 3) if best else None,
                                         strokes=_shown(near[1], w)))
    d, i, path, cut = best
    if cut:
        cr, cuts, parts = cut
        out = dict(out, nodes=cr["nodes"], edges=cr["edges"], candidates=cr["candidates"],
                   taughtCuts=[list(c) for c in cuts], taughtParts=parts)
        cands = cr["candidates"]
    if i is not None:
        first = dict(cands[i], taught=model)
        rest = cands[:i] + cands[i + 1:]
    else:
        geo = path_geometry(out["edges"], path)
        ink = _ink(out["edges"], out["edges"]) or 1.0
        drawn = sum(float(np.hypot(*np.diff(P, axis=0).T).sum()) for P in geo if len(P) > 1)
        first = dict(cost=None, path=path, length=round(max(0.0, drawn / ink - 1), 3), turning_deg=None, direction=None,
                     taught=model, made=True)
        rest = cands
    return dict(out, candidates=[first] + rest, taught=dict(model=model, letter=ch, off=round(d, 3)))
