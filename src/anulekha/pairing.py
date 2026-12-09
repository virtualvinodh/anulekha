"""
Pairing two fonts' glyphs by what they write, not by their names: the same text shaped in both (HarfBuzz), and where
both write a syllable in as many glyphs, the glyphs paired place by place. A glyph without a character of its own (a
consonant with its vowel sign drawn as one, a conjunct, a subjoined form) gets the other font's glyph it most often
stands beside: Noto Sans Telugu's kivoweltelu and another font's ka_i both write కి.

    pairs(target, model) -> ({target glyph: model glyph}, report)

Used by a font model (taught.py: another font's letters as the model), so its forms reach the glyphs a name can't
match. The text: for each script the two fonts share (letters in both, Common and Inherited left out), every letter
alone; each consonant with each sign (vowel signs, virama, nukta, ...); every consonant + virama + consonant, alone
and with each sign. A glyph is paired with the other's glyph it stood beside in at least SHARE of the syllables it
was paired in (a majority: the fonts may cut a syllable differently and still come out as many glyphs); then again
with the pairs already sure taken out of both first, so a syllable whose glyphs the fonts order differently (a vowel
sign before or after a subscript) or cut into a different number pairs what is left. A vote counts only where what
the two glyphs write could be the same: the characters in every syllable one is in (its core) are among the other's,
or the other way round (an alternate met only in longer clusters has a larger core).
"""
import os
import unicodedata
from collections import Counter, defaultdict

from fontTools.unicodedata import script_name, script as script_of

VERSION = 2              # bump when the pairing changes (the server's kept pairs are worked out again)
SHARE = 0.6              # the share of a glyph's votes its pair needs
SURE = 3                 # votes a pair needs to be taken out first in the next round
ROUNDS = 3
VOWELS = {"A", "AA", "I", "II", "U", "UU", "E", "EE", "AI", "O", "OO", "AU", "VOCALIC"}


def _cmap(path):
    from fontTools.ttLib import TTFont
    f = TTFont(path, lazy=True, fontNumber=0)
    return f.getBestCmap() or {}, f.getGlyphOrder()


def _name(ch):
    try: return unicodedata.name(ch)
    except ValueError: return ""


def texts(cps):
    """The text to shape for a set of code points (both fonts' characters): [string]."""
    by = defaultdict(lambda: dict(cons=[], letters=[], signs=[], virama=[]))
    for cp in sorted(cps):
        ch = chr(cp)
        sc = script_of(ch)
        if sc in ("Zyyy", "Zinh", "Zzzz"): continue
        cat, nm = unicodedata.category(ch), _name(ch)
        S = by[sc]
        if cat == "Lo":
            S["letters"].append(ch)
            last = nm.split()[-1] if nm else ""
            if "LETTER" in nm and last.endswith("A") and len(last) > 1 and last not in VOWELS and "VOCALIC" not in nm:
                S["cons"].append(ch)
        elif cat in ("Mn", "Mc"):
            (S["virama"] if unicodedata.combining(ch) == 9 else S["signs"]).append(ch)
    out = []
    for sc, S in by.items():
        if len(S["letters"]) < 10: continue           # (a few letters of a script: nothing to pair by)
        C, signs, V = S["cons"], S["signs"] + S["virama"], S["virama"][:1]
        out += S["letters"]
        out += [c + s for c in C for s in signs]
        for v in V:
            for a in C:
                for b in C:
                    out.append(a + v + b)
                    out += [a + v + b + s for s in S["signs"]]
    return out


def _shape(hbfont, order, text):
    import uharfbuzz as hb
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbfont, buf)
    return [order[i.codepoint] if i.codepoint < len(order) else None for i in buf.glyph_infos]


def _hb(path):
    import uharfbuzz as hb
    with open(path, "rb") as f:
        return hb.Font(hb.Face(hb.Blob(f.read()), 0))


def _cores(rows, side):
    """{glyph: the characters in every syllable it is in}: what a glyph writes, as far as the text tells."""
    core = {}
    for r in rows:
        chars = set(r[2])
        for g in r[side]: core[g] = core[g] & chars if g in core else set(chars)
    return core


def _vote(rows, anchors=None, ok=lambda x, y: True):
    """{target glyph: Counter(model glyph)}: each syllable written in as many glyphs in both, paired place by place;
    with anchors (pairs already sure), those are taken out of both first (wherever they stand: the fonts may order a
    syllable's glyphs differently, a vowel sign before or after a subscript), and what is left, if as many, paired in order."""
    votes = defaultdict(Counter)
    for a, b, _ in rows:
        if anchors:
            left, al = list(b), []
            for x in a:
                y = anchors.get(x)
                if y is not None and y in left: left.remove(y); votes[x][y] += 1
                else: al.append(x)
        elif len(a) != len(b): continue
        else: al, left = a, b
        if len(al) == len(left):
            for x, y in zip(al, left):
                if ok(x, y): votes[x][y] += 1
    return votes


def _plain(name):
    return name.rsplit(".", 1)[0]


def _choose(votes, share, least=1):
    """The pairs the votes settle: a glyph's commonest pair, if it has share of its votes (or its name without the
    last suffix has: kapostscript stood beside tlKAc2 and tlKAc2.spacing, alternates of one drawing)."""
    out = {}
    for g, c in votes.items():
        total = sum(c.values())
        if total < least: continue
        m, n = c.most_common(1)[0]
        if n >= share * total: out[g] = m; continue
        grp = Counter()
        for y, k in c.items(): grp[_plain(y)] += k
        p, k = grp.most_common(1)[0]
        if k >= share * total: out[g] = max((y for y in c if _plain(y) == p), key=c.get)
    return out


def pairs(target, model, share=SHARE, rounds=ROUNDS):
    """{target glyph: model glyph} for the two font files (TTF / OTF; a UFO compiled first), and a report {texts,
    same (shaped into as many glyphs), glyphs (target glyphs paired at all), paired, unsure: [[glyph, [[model glyph,
    votes], ...]]]}. First the syllables written in as many glyphs in both, then again ROUNDS times with the pairs
    sure by then (SURE votes or more) taken out first, so syllables the fonts order or cut differently count too. A
    glyph without a character not reached (an alternate: X.spacing) takes X's pair."""
    tc, to = _cmap(target)
    mc, mo = _cmap(model)
    T = texts(set(tc) & set(mc))
    ft, fm = _hb(target), _hb(model)
    rows = []
    for s in T:
        a = [x for x in _shape(ft, to, s) if x and x != ".notdef"]
        b = [y for y in _shape(fm, mo, s) if y and y != ".notdef"]
        if a and b: rows.append((a, b, s))
    ca, cb = _cores(rows, 0), _cores(rows, 1)
    ok = lambda x, y: ca[x] <= cb[y] or cb[y] <= ca[x]      # (కు written ku + ssa-subscript beside క్ష + u: not a pair)
    votes = _vote(rows, ok=ok)
    for _ in range(rounds):
        votes = _vote(rows, _choose(votes, share, SURE), ok)
    out = _choose(votes, share)
    alts, enc = 0, set(tc.values())
    for g in to:                     # an alternate shaping never reached (mapostscripttelu.spacing, in three-consonant
        if g in out or g in enc: continue                   # clusters): its plain glyph's pair
        p = _plain(g)
        while p != g and p not in out and "." in p: p = _plain(p)
        if p != g and p in out: out[g] = out[p]; alts += 1
    unsure = [[g, c.most_common(3)] for g, c in votes.items() if g not in out]
    return out, dict(texts=len(T), same=sum(len(a) == len(b) for a, b, _ in rows), glyphs=len(votes), paired=len(out) - alts, alternates=alts,
                     unsure=sorted(unsure))
