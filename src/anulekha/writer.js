/* Anulekha writer: writes text out stroke by stroke with the real font (anulekha, font ductus).
   Copyright (C) 2026 Vinodh Rajan Sampath. Free software under the GNU GPL, version 3 or later
   (SPDX-License-Identifier: GPL-3.0-or-later); see LICENSE. No warranty.

   Independent of the page it sits in. It needs only:
     data      the compact ductus data (anulekha.compact: {upem, asc, desc, glyphs: {glyph id: entry}, units})
     harfbuzz  a function returning a Promise of {hb, font} (harfbuzzjs and the same font)
     script    (optional) the characters of the script to write, as the inside of a regular
               expression character class, e.g. '\\u{11380}-\\u{113FF}' (default: letters, marks, digits)
   It shapes the text with HarfBuzz (so ligatures, below-forms placed by GPOS and pre-base
   signs come out as the font draws them, written in visual order), lays it out, and reveals
   each glyph's real outline with a mask that grows along its pen path (tools/DUCTUS.md).
   A page can inline it (anulekha.writer_js()) or load it as a script.

     const W = Anulekha.create({ data, harfbuzz, script })
     W.ready()                          load HarfBuzz (once)
     W.layout(text, opts)               shaped lines of placements, in font units
     W.reveal(parent, placements, o)    the animation of some placements (time -> drawing)
     W.write(svg, text, opts)           a player writing text into an <svg>
     W.playOver(element, text, opts)    a player covering element in place, with a toolbar
                                        (opts.styleFrom: the element whose font size to match)
     W.playInline(root, opts)           a player writing root's own text where it stands: the
                                        words to come faint, each one drawn over in turn, then
                                        the page's text again (opts: unit (selector a word may not
                                        cross, default td/li/p/div/.word), exclude, family (only
                                        text in this font), speed, follow, onEnd(ok, player),
                                        seek (default on: a click on a word jumps the pen there),
                                        canSeek() (when to let it))
     W.popover(anchor, text, opts)      a player in a small floating card
     W.attachHover(root, selector, o)   a ▶ on hovering an element (long-press on touch; ikshu.html
                                        no longer uses it: its pen mode uses syllableAt + popover)
     W.syllableAt(x, y, opts)           the syllable under a point: { text, range } (after ready())
     W.textOf(element)                  the text of an element in the script, annotations left out
     W.showHand(root, opts)             the text of root shown in the hand, still, in place of the font
                                        (the text stays underneath, invisible); { remove(), refresh() }
     W.hideHand(root)                   take it away
     W.setStyle(hand), W.style          the handwriting (Anulekha.STYLE's keys; Anulekha.PRESETS: the
                                        ready-made hands). Font form (free not set): the font's outline
                                        traced, only Anulekha.FONT_FORM's settings apply (speed, pen
                                        lifts, pauses, cuts; Anulekha.handStyle(hand) is what is used).
                                        A hand variant (free: true): every setting, the model draws the
                                        letters as a pen line (Anulekha.HAND_PEN × the stroke width)
                                        over the font's faint outline (opts.guide); opts.keepHand
                                        (playInline) leaves the text in the hand when it is done (in
                                        font form: the outlines as drawn, not the page's text)
   A player: { done (Promise), stop(), pause(), resume(), speed, paused }.
   Helpers (the Ductus tab used them; kept for other pages): glyph, edgesOf, strokePoints, cumLen, segmentStroke,
   strokesFor, checkPath, outlineOf, GAP. Also Anulekha.motion(segmentStroke(points, w), w): how fast the
   pen moves along one pen stroke (sigma-lognormal; at(t) -> length written; motion(prims, w, style, seed)
   for a handwriting style, Anulekha.STYLE the defaults), Anulekha.airTime(distance, style), Anulekha.pulse(u): how far
   through one lognormal pulse (0..1) at u = 0..1 of its time. Anulekha.cornerPoints(edges, stroke, cn):
   a pen stroke's points with .corners (how far along it the entry's corner nodes cn are), which
   segmentStroke and motion carry on (a movement ends at a corner; the free hand keeps it sharp).

   Colours: ink and pen are currentColor, the ghost (the text still to be written) is
   currentColor at low opacity; the toolbar and card take --ikd-bg / --ikd-fg / --ikd-line
   (falling back to the page's --paper / --ink / --paper-line, then white / near-black). */
(function (global) {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  // pauses (ms), at least: between glyphs of one syllable, syllables, words, lines (a pen lift takes
  // airTime(distance), longer if it needs); a glyph with no ductus (punctuation, a dotted circle's
  // dashes) fades in instead
  const GAP = { glyph: 140, cluster: 260, space: 420, fade: 220, line: 500 };
  const SPEEDS = [['½×', 0.5], ['1×', 1], ['2×', 2], ['4×', 4], ['8×', 8]];
  const CSS = `
.ikd-ghost { fill: currentColor; fill-opacity: 0.13; }
.ikd-ink { fill: currentColor; }
.ikd-pen { fill: currentColor; }
.ikd-over { position: relative; }
.ikd-layer { position: absolute; left: 0; top: 0; width: 0; height: 0; overflow: visible; pointer-events: none; z-index: 2; }
.ikd-layer svg { pointer-events: none; }
::highlight(ikd-pen) { background-color: rgba(214, 150, 40, 0.28); }
.ikd-seekable { cursor: pointer; }
.ikd-over > svg { display: block; overflow: visible; }
.ikd-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin: 0 0 8px; font: 13px/1.3 system-ui, sans-serif; }
.ikd-bar button { font: inherit; padding: 3px 9px; border-radius: 6px; cursor: pointer;
  border: 1px solid var(--ikd-line, var(--paper-line, #ccc)); background: var(--ikd-bg, var(--paper, #fff)); color: var(--ikd-fg, var(--ink, #222)); }
.ikd-bar button.on { background: var(--ikd-fg, var(--ink, #222)); color: var(--ikd-bg, var(--paper, #fff)); }
.ikd-bar .ikd-note { opacity: 0.65; margin-left: 4px; }
.ikd-pop { position: fixed; z-index: 10000; padding: 10px 12px 12px; border-radius: 10px; max-width: calc(100vw - 16px);
  background: var(--ikd-bg, var(--paper, #fff)); color: var(--ikd-fg, var(--ink, #222));
  border: 1px solid var(--ikd-line, var(--paper-line, #ccc)); box-shadow: 0 8px 28px rgba(0,0,0,0.22); }
.ikd-pop svg { display: block; }
.ikd-pop .ikd-bar { margin: 0 0 6px; }
.ikd-bar .ikd-close { margin-left: auto; }
.ikd-hover { position: fixed; z-index: 9999; width: 22px; height: 22px; padding: 0; border-radius: 50%; cursor: pointer;
  font: 11px/20px system-ui, sans-serif; text-align: center; display: none;
  border: 1px solid var(--ikd-line, var(--paper-line, #ccc)); background: var(--ikd-bg, var(--paper, #fff)); color: var(--ikd-fg, var(--ink, #222));
  box-shadow: 0 1px 4px rgba(0,0,0,0.18); }
.ikd-hover:hover { background: var(--ikd-fg, var(--ink, #222)); color: var(--ikd-bg, var(--paper, #fff)); }
@media print { .ikd-hover, .ikd-pop, .ikd-bar, .ikd-layer:not(.ikd-planview) { display: none !important; } }
.ikd-learn { transition: opacity 0.4s; }
.ikd-learn .mk { opacity: 0.45; transition: opacity 0.25s; }
.ikd-learn.all .mk { opacity: 0.75; }
.ikd-learn .mk.now, .ikd-learn .mk.on { opacity: 1; }
.ikd-learn .mk.done { opacity: 0; }
.ikd-learn .mk .ring { fill: Canvas; fill-opacity: 0.6; stroke: currentColor; transition: fill 0.15s, fill-opacity 0.15s; }
.ikd-learn .mk.on .ring { fill: currentColor; fill-opacity: 1; }
.ikd-learn .mk text { fill: currentColor; font-family: system-ui, sans-serif; font-weight: 700; text-anchor: middle; dominant-baseline: central; }
.ikd-learn .mk.on text { fill: Canvas; }
.ikd-learn .mk .chev { fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; }
.ikd-learn .air { fill: none; stroke: currentColor; opacity: 0.55; stroke-linecap: round; transition: opacity 0.25s; }
`;
  let cssDone = false;
  function injectCss() {
    if (cssDone || typeof document === 'undefined') return;
    const s = document.createElement('style');
    s.textContent = CSS; document.head.appendChild(s); cssDone = true;
  }
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function html(tag, cls, parent, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  const ptsAttr = P => P.map(p => p[0] + ',' + p[1]).join(' ');

  // ---- lognormal speed pulse (thesis section 3.3): progress(u), u = 0..1 through the pulse ----
  function erf(x) {
    const s = Math.sign(x); x = Math.abs(x);
    const t = 1 / (1 + 0.3275911 * x);
    return s * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x));
  }
  const PHI = x => 0.5 * (1 + erf(x / Math.SQRT2));
  // The handwriting: how the pen moves (the path is the font's). Anulekha.STYLE has the defaults;
  // a page passes its own as create({ style }) or W.setStyle(), the editor's Handwriting panel sets them.
  //   tempo     ms a 300-unit movement takes (lower: a faster writer)
  //   sizeLaw   how duration grows with length: time ∝ length^sizeLaw (0: all the same time, isochrony;
  //             0.5: square root; 1: constant speed)
  //   ovSmooth  overlap of the next movement where the path carries on smoothly (0..0.9; low: the pen
  //             slows at every join, a learner; high: it carries through, fluent)
  //   ovSharp   the same at a corner (120° or sharper)
  //   ovCusp    the same at a cusp, where the pen turns right back (CUSP_DEG, 150°, or more); -1: as ovSharp
  //   ovJunction   in place of ovSmooth where the pen passes a junction (a place where three or more
  //             lines of the letter meet); -1: as ovSmooth
  //   ovBend    free hand: in place of ovSmooth where a stroke is cut only so the model can draw it in
  //             arcs (one movement is one arc: where a bend reverses, as in the middle of an S, or
  //             tightens, as in a spiral); high: the pen sweeps through, low: it eases there; -1: as ovSmooth
  //   sigma     σ, each lognormal pulse's spread (small: brisk, it stops as quickly as it starts;
  //             large: sluggish, a long slow ending)
  //   peak      e^μ, the system's delay (μ = ln peak): larger, every movement slower
  //   cutDeg    a turn sharper than this starts a new movement (180: only at up / down strokes)
  //   split     each movement made of this many smaller ones (1..4: broken, hesitant writing)
  //   lift      pen-up moves take this many times as long
  //   pauses    the pauses between glyphs, syllables, words and lines, times this
  //   variation 0..1: each movement's tempo, overlap and shape vary at random (seeded by where it is
  //             written, so the same text comes out the same), as no two letters by hand are alike
  //   free      free hand: the parameters draw the letter (see motion), it no longer follows the font
  //   curve     free hand: above 1 the bends get tighter, below 1 rounder and wider
  //   joinSmooth free hand, 0..1: how strictly two movements meeting at a smooth join share their
  //             direction there (the fit's second aim, beside following the font; 1: fully)
  //   cornerDeg free hand: where the font turns more than this, a join is a corner and keeps it
  //   shake     free hand, 0..1: a fresh random turn at every join (shared by both movements there,
  //             so the line wobbles without breaking), unlike variation's slow drift
  //   response  keep the start times (as in the model; on by default): the start times (t₀) come from
  //             tempo and flow alone, and σ and μ change only the strokes, so a slower response runs
  //             further into the next movement (smoother, rounder), a quicker one leaves a pause. Off:
  //             each start waits for the stretched stroke before it (σ and μ then act like a second
  //             tempo). Identical at the default σ and μ
  //   sigmaDown, peakDown   down-strokes' own σ and e^μ (a movement that ends lower than it starts; the
  //             model has no up and down, only a σ and μ for each movement); 0: linked, as sigma and
  //             peak, which are then the up-strokes' alone once these are set
  //   downSigma, downMu   before those: down-strokes' σ and e^μ as a multiple of sigma and peak. Still
  //             drawn where sigmaDown / peakDown is 0 (the editor turns them into those)
  //   tilt      free hand, degrees: every movement's direction turned by this (the whole letter tilts)
  //   slant     free hand, degrees: the drawn letter leans by this (a shear, applied by the page with
  //             Anulekha.lean(point, slant); uprights lean, the baseline stays)
  //   landing   free hand, 0..: after a pen lift the next stroke lands off by this share of the distance the pen
  //             travelled in the air, half of it on in the writing direction, half at random (airPlan): the
  //             parts of a letter come apart, as in hurried writing
  //   hooks     free hand, 0..1: the pen's move through the air overlaps the strokes on either side, by
  //             (0.12 + 0.13 × this) × tempo ms (0: not at all), so a stroke's end bends towards where the pen goes next and the next stroke
  //             starts coming in (it leaves and meets the paper still moving)
  //   loop      free hand, stroke widths: where the pen goes straight back over a line it has just
  //             drawn (a retrace), it comes back beside it, a loop this wide on the side away from where
  //             the pen goes next, crossing over to it, as in a cursive l (0: back over the same line)
  //   loopSide  free hand: 1, the loop crosses (as above); -1, it opens: the way back on the side the pen goes to next,
  //             a hairpin opening into what follows
  //   headline  a font with a headline (Devanagari, Bengali, Gurmukhi…; the data's hd): 0, written with each letter, as
  //             the letter's path goes; 1, after each letter (its body, then its headline, then what lies above it);
  //             2, after each word (the word's letters, then its headline in one stroke, then what lies above); 3,
  //             before the word (its headline first, the letters hung from it). Both kinds of hand (headlineOrder)
  //   letters   { glyph name: { setting: value } }: this hand's own settings for single letters, on
  //             top of the rest (a font-form hand: only its FONT_FORM ones apply); letterStyle().
  //             A letter may also carry moves (hand variants only): its movements' own t₀, D, μ, σ, θs,
  //             θe, [{ at, n, set: { movement: { t0, D, mu, sigma, thS, thE } } }], one entry per
  //             stroke: at, n say which (strokeMark); see movesOf
  const STYLE = Object.freeze({ tempo: 480, sizeLaw: 0.5, ovSmooth: 0.65, ovSharp: 0.35, sigma: 0.45, peak: 0.55,
                                cutDeg: 50, split: 1, lift: 1, pauses: 1, variation: 0, free: false, curve: 1,
                                joinSmooth: 0.3, cornerDeg: 100, shake: 0, response: true,
                                penWidth: 1.15, flat: false, nibAngle: 30, nibThin: 0.15,
                                ovCusp: -1, ovJunction: -1, ovBend: -1, sigmaDown: 0, peakDown: 0, downSigma: 1, downMu: 1, tilt: 0, slant: 0, loop: 0, loopSide: 1, landing: 0, hooks: 0,
                                headline: 0 });
  const styleOf = st => (st && st !== STYLE ? Object.assign({}, STYLE, st) : STYLE);
  // Two kinds of hand. A font-form hand (free not set) traces the font: only the settings that
  // change the speed and never the shape apply (FONT_FORM; the measured shift of the free-hand line
  // is 0 for these), everything else stays at STYLE, the hand the free hand is fitted to, so the pen
  // keeps the speed of a pen that writes the outline. A hand variant (free: true) uses every setting
  // and the model draws the letter.
  const FONT_FORM = Object.freeze(['tempo', 'lift', 'pauses', 'cutDeg', 'split', 'headline']);
  function handStyle(st) {
    const s = styleOf(st);
    if (s.free || s === STYLE) return s;
    const o = Object.assign({}, STYLE);
    FONT_FORM.forEach(k => { o[k] = s[k]; });
    if (s.letters) o.letters = s.letters;
    return o;
  }
  // a hand as it writes one letter (glyph name): its own settings for that letter on top
  const letterStyle = (st, name) => {
    const o = st && st.letters && name ? st.letters[name] : null;
    return o ? Object.assign({}, st, o, { free: st.free, letters: st.letters }) : st;
  };
  // ready-made hands (the editor shows them beside the project's own); differences from STYLE.
  // Fluent and Careful trace the font (font form: speed, pen lifts, pauses, hesitation); Unsteady
  // is a hand variant (free: the model draws it, so flow, σ, μ, variation and shake show)
  const PRESETS = Object.freeze({
    Fluent: { tempo: 150, cutDeg: 70, lift: 0.6, pauses: 0.6 },
    Careful: { tempo: 600, cutDeg: 30, split: 2, lift: 1.6, pauses: 2 },
    Unsteady: { free: true, tempo: 620, sigma: 0.6, peak: 0.5, ovSmooth: 0.25, ovSharp: 0, lift: 1.5, pauses: 1.5, variation: 0.8, shake: 0.5 },
    // from published measurements of handwriting (2026-12-03, docs/NOTES.md "Measured"): fast strokes' σ 0.27 (the
    // speed peaking at 49 % of a movement, as measured ~48 %), strokes of 100–200 ms, durations growing as length^0.4
    Measured: { free: true, tempo: 180, sigma: 0.27, sizeLaw: 0.4 },
  });
  // one lognormal pulse: progress(u) for u = 0..1 of its time, where it is fastest (uPeak), and how
  // much longer than the default pulse it lasts (tm). It runs to x = span on the lognormal's own
  // scale, about 99 % of it (2.33 σ above μ). As in the model, σ is the pulse's spread in log time:
  // the rise to the peak takes as long whatever σ is, a larger σ draws out the ending (sluggish);
  // μ is a time scale (the system's delay): a larger μ makes every movement slower.
  const LOGN_SPAN = 1.6, MU0 = Math.log(0.55), SIG0 = 0.45, SPAN_K = LOGN_SPAN / Math.exp(MU0 + 2.33 * SIG0);
  function pulseShape(sigma, peak) {
    const mu = Math.log(peak), span = sigma === SIG0 && peak === 0.55 ? LOGN_SPAN : SPAN_K * Math.exp(mu + 2.33 * sigma), end = PHI((Math.log(span) - mu) / sigma);
    const tm = Math.exp(2.33 * (sigma - SIG0) + sigma * sigma - SIG0 * SIG0 + (mu - MU0));
    return { prog: u => u <= 0 ? 0 : u >= 1 ? 1 : PHI((Math.log(u * span) - mu) / sigma) / end, uPeak: Math.exp(mu - sigma * sigma) / span, tm, span, sigma, peak };
  }
  const SHAPE = Object.assign(pulseShape(STYLE.sigma, STYLE.peak), { tm: 1 });
  const progress = SHAPE.prog;
  // how long a movement of length L (font units) takes, ms; the pen in the air between two strokes:
  // a lift, a movement as long as the distance, a landing
  const primTime = (L, st = STYLE) => st.tempo * (st.sizeLaw === 0.5 ? Math.sqrt(Math.max(L, 40) / 300) : Math.pow(Math.max(L, 40) / 300, st.sizeLaw));
  const airTime = (d, style) => { const st = handStyle(style); return st.lift * (80 + 0.6 * primTime(d, st)); };
  // A hand variant's pen in the air between two strokes, as a movement of the model: a pulse from a (where the
  // last stroke's line ended) towards b (where the font's next stroke would start, from there). landing: where it
  // really lands, b off by STYLE.landing × the distance (half on in the writing direction, half at random, seeded
  // so the same text comes out the same; land false: exactly b, as a letter's first stroke); err = to − b, which the
  // caller takes off again before aiming the stroke after (each stroke is aimed by eye: errors don't add up).
  // hooks: the pulse starts (0.12 + 0.13 × STYLE.hooks) × tempo ms (at most half its time) before the last stroke ends and the
  // pen lands that long before it ends, so both strokes take part of it: a fixed time, so a long move through the
  // air hooks hardly more than a short one (hookEnd, hookStart: copies of a line drawn every dt ms with their hooks).
  // -> { a, to, err, V: to − a, Ta: the pulse's time, k: each overlap's share of it, h: each overlap (ms), T: the time in the air, ms }
  function airPlan(a, b, style, seed, land = true) {
    const st = handStyle(style), free = st.free === true;
    let to = b;
    const d = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (free && land && st.landing > 0 && d > 0) {
      const g = rng(((seed || 1) ^ 0x2545f491) >>> 0), e = st.landing * d;
      to = [b[0] + e * (0.5 + 0.35 * g()), b[1] + e * 0.35 * g()];
    }
    const V = [to[0] - a[0], to[1] - a[1]], Ta = airTime(Math.hypot(V[0], V[1]), st);
    const k = free && st.hooks > 0 ? Math.min(0.5, (0.12 + 0.13 * st.hooks) * st.tempo / Ta) : 0;
    return { a, to, err: [to[0] - b[0], to[1] - b[1]], V, Ta, k, h: k * Ta, T: Ta * (1 - 2 * k) };
  }
  function hookEnd(F, plan, dt) {
    if (!plan || !(plan.h > 0) || F.length < 2) return F;
    const n = Math.min(F.length - 1, Math.round(plan.h / dt)), i0 = F.length - 1 - n, out = F.slice();
    for (let i = i0; i < F.length; i++) { const g = progress((i - i0) * dt / plan.Ta); out[i] = [F[i][0] + plan.V[0] * g, F[i][1] + plan.V[1] * g]; }
    return out;
  }
  function hookStart(F, plan, dt) {
    if (!plan || !(plan.h > 0) || F.length < 2) return F;
    const n = Math.min(F.length - 1, Math.round(plan.h / dt)), out = F.slice();
    for (let i = 0; i <= n; i++) { const r = 1 - progress(Math.min(1, 1 - plan.k + i * dt / plan.Ta)); out[i] = [F[i][0] - plan.V[0] * r, F[i][1] - plan.V[1] * r]; }
    return out;
  }
  // a small seeded random number generator (mulberry32) and a normal deviate from it
  function rng(seed) {
    let a = seed >>> 0;
    const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    return () => Math.sqrt(-2 * Math.log(u() || 1e-12)) * Math.cos(2 * Math.PI * u());
  }
  let maskSeq = 0;

  // Which stroke a letter's changed movements (moves) belong to: five points along it, evenly spaced
  // (so a closed stroke written the other way round is another one), and how many movements it has.
  // movesOf: the entry for this stroke, or null. A letter whose path changed since is simply not matched,
  // so a change never lands on another movement.
  function strokeMark(P) {
    const c = cumLen(P), total = c[c.length - 1];
    return [0, 0.25, 0.5, 0.75, 1].map(u => pointAt(P, c, u * total).map(v => Math.round(v * 10) / 10));
  }
  function movesOf(moves, mark, w) {
    if (!Array.isArray(moves) || !mark) return null;
    return moves.find(e => e && e.set && e.n === mark.n && Array.isArray(e.at) && e.at.length === mark.at.length &&
      e.at.every((p, i) => Math.hypot(p[0] - mark.at[i][0], p[1] - mark.at[i][1]) <= 0.5 * w)) || null;
  }

  // The letter's own timing at some joins, part of its ductus (its entry's tm, from the fix's "timing"),
  // in every hand: [{ at: [x, y], dir, nth, flow }]. flow takes the place of the hand's Flow there: how
  // much of a movement's time (the shorter of the two) the next one starts early (0.9, the most a hand does: carry through;
  // 0: it starts as the one before ends), or, negative, how long the pen waits, times the hand's tempo
  // (-0.3: a short pause, -1: a full stop). Tempo, not the movements beside it: font form has a few
  // long ones where a hand variant has many, and a pause is as long in both; a fast hand pauses
  // briefly. Where:
  // the point, dir (degrees) the way the pen comes to it, and, if it comes that way more than once,
  // the nth time (from 0, over the whole path).
  // passesAt: the times the pen comes to `at` that way: [[stroke, arc length], ...], strokes: each
  // stroke's points (null: a dot)
  const AT_TOL = 0.5, DIR_TOL = 60;
  const arriving = (P, c, s, w) => {               // the way the pen comes to s (at the start: the way it leaves)
    const h = 0.75 * w, total = c[c.length - 1], a = pointAt(P, c, Math.max(0, s - h)), b = pointAt(P, c, s > 1e-6 ? s : Math.min(total, h));
    return Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
  };
  function passesAt(strokes, at, dir, w) {
    const out = [];
    strokes.forEach((P, si) => {
      if (!P || P.length < 2) return;
      const c = cumLen(P);
      let best = null;
      const end = () => { if (best) out.push([si, best.s]); best = null; };
      for (let i = 1; i < P.length; i++) {
        const [ax, ay] = P[i - 1], vx = P[i][0] - ax, vy = P[i][1] - ay, L2 = vx * vx + vy * vy;
        const u = L2 ? Math.max(0, Math.min(1, ((at[0] - ax) * vx + (at[1] - ay) * vy) / L2)) : 0;
        const d = Math.hypot(at[0] - ax - u * vx, at[1] - ay - u * vy), s = c[i - 1] + u * Math.sqrt(L2);
        const off = d <= AT_TOL * w ? Math.abs(((arriving(P, c, s, w) - dir) % 360 + 540) % 360 - 180) : 999;
        if (off > DIR_TOL) { end(); continue; }
        if (!best || d < best.d - 1e-6) best = { d, s };
      }
      end();
    });
    return out;
  }
  // each stroke's timed joins, [[arc length, flow], ...] in order, for strokes (their points) and tm;
  // out.lost: the entries whose place the path no longer comes to
  function timedJoins(strokes, tm, w) {
    const out = strokes.map(() => []);
    out.lost = [];
    (Array.isArray(tm) ? tm : []).forEach(e => {
      const hit = e && Array.isArray(e.at) && typeof e.flow === 'number' ? passesAt(strokes, e.at, e.dir || 0, w)[e.nth || 0] : null;
      if (hit) out[hit[0]].push([hit[1], e.flow, e]); else out.lost.push(e);
    });
    out.forEach(l => l.sort((a, b) => a[0] - b[0]));
    return out;
  }
  // the entry for a join at arc length s of stroke si (without its flow)
  function joinPlace(strokes, si, s, w) {
    const P = strokes[si], c = cumLen(P), at = pointAt(P, c, s).map(v => Math.round(v)), dir = Math.round(arriving(P, c, s, w));
    let nth = 0, best = Infinity;
    passesAt(strokes, at, dir, w).forEach(([k, x], i) => { if (k === si && Math.abs(x - s) < best) { best = Math.abs(x - s); nth = i; } });
    return nth ? { at, dir, nth } : { at, dir };
  }

  function cumLen(P) {
    const c = [0];
    for (let i = 1; i < P.length; i++) c.push(c[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    return c;
  }
  function pointAt(P, c, s) {
    let lo = 1, hi = P.length - 1;                 // the first i with c[i] >= s (or the last)
    while (lo < hi) { const m = (lo + hi) >> 1; if (c[m] < s) lo = m + 1; else hi = m; }
    const i = lo;
    const t = c[i] > c[i - 1] ? Math.min(1, Math.max(0, (s - c[i - 1]) / (c[i] - c[i - 1]))) : 0;
    return [P[i - 1][0] + t * (P[i][0] - P[i - 1][0]), P[i - 1][1] + t * (P[i][1] - P[i - 1][1])];
  }
  // A pen stroke's points from its edges (E: id -> { a, b, points }), with .corners: how far along it
  // the line passes a corner (a node in cn, the entry's corner nodes): there a movement of the hand
  // always ends, and the free hand keeps the turn sharp; and .retraces: [[s0, s1, s2], ...] where the
  // pen goes out along edges (s0 to s1) and straight back over them (s1 to s2), for the free hand's
  // retrace loop (STYLE.loop). Also .junctions: how far along it passes a node where three or more
  // edges meet (STYLE.ovJunction).
  const DEGREES = new WeakMap();
  function degreesOf(E) {
    if (!DEGREES.has(E)) { const d = {}; Object.values(E).forEach(e => { d[e.a] = (d[e.a] || 0) + 1; d[e.b] = (d[e.b] || 0) + 1; }); DEGREES.set(E, d); }
    return DEGREES.get(E);
  }
  function cornerPoints(E, stroke, cn) {
    const out = [], corners = [], junctions = [], deg = degreesOf(E), isCorner = cn && cn.length ? new Set(cn) : null, at = [];
    let len = 0;
    stroke.forEach((ref, k) => {
      at.push(len);
      const e = E[ref.slice(0, -1)], fwd = ref.endsWith('+');
      (fwd ? e.points : e.points.slice().reverse()).forEach((p, i) => {
        if (i || !out.length) {
          if (out.length) { const q = out[out.length - 1]; len += Math.hypot(p[0] - q[0], p[1] - q[1]); }
          out.push(p);
        }
      });
      if (isCorner && k < stroke.length - 1 && isCorner.has(fwd ? e.b : e.a)) corners.push(len);
      if (k < stroke.length - 1 && deg[fwd ? e.b : e.a] >= 3) junctions.push(len);
    });
    at.push(len);
    if (corners.length) out.corners = corners;
    if (junctions.length) out.junctions = junctions;
    // back and forth: ref i then its reverse, and so on outwards (out along a spur and straight back)
    const id = r => r.slice(0, -1), back = (a, b) => id(a) === id(b) && a !== b && E[id(a)].a !== E[id(a)].b;
    const retraces = [];
    for (let i = 0; i + 1 < stroke.length; i++) {
      if (!back(stroke[i], stroke[i + 1])) continue;
      let j = 0;
      while (i - j - 1 >= 0 && i + j + 2 < stroke.length && back(stroke[i - j - 1], stroke[i + j + 2])) j++;
      retraces.push([at[i - j], at[i + 1], at[i + j + 2]]);
      i += j + 1;
    }
    if (retraces.length) out.retraces = retraces;
    return out;
  }
  // Primitive strokes of one pen stroke: the same rule as generate_ductus.segment (cut where the
  // vertical movement reverses by more than half a stroke width; 210-330 degrees = down-stroke).
  // The points' corners (P.corners) come along as the result's .corners, so do its junctions and
  // timed joins (P.joins: [[arc length, flow], ...], timedJoins).
  function segmentStroke(P, w) {
    const prims = segmentPrims(P, w);
    if (P.corners) prims.corners = P.corners;
    if (P.junctions) prims.junctions = P.junctions;
    if (P.joins && P.joins.length) prims.joins = P.joins;
    if (P.retraces) prims.retraces = P.retraces;
    return prims;
  }
  function segmentPrims(P, w) {
    if (P.length < 2) return [{ points: [P[0], P[0]], down: false }];
    const c = cumLen(P), total = c[c.length - 1], Q = [];
    for (let s = 0, i = 1; ; s = Math.min(s + 8, total)) {
      while (i < P.length - 1 && c[i] < s) i++;
      const t = c[i] > c[i - 1] ? (s - c[i - 1]) / (c[i] - c[i - 1]) : 0;
      Q.push([P[i - 1][0] + t * (P[i][0] - P[i - 1][0]), P[i - 1][1] + t * (P[i][1] - P[i - 1][1])]);
      if (s >= total) break;
    }
    const cuts = []; let ref = 0, trend = 0;
    for (let i = 1; i < Q.length; i++) {
      const dy = Q[i][1] - Q[ref][1];
      if (trend >= 0 && dy < -w / 2) { if (trend > 0) cuts.push(ref); trend = -1; ref = i; }
      else if (trend <= 0 && dy > w / 2) { if (trend < 0) cuts.push(ref); trend = 1; ref = i; }
      else if ((trend > 0 && Q[i][1] > Q[ref][1]) || (trend < 0 && Q[i][1] < Q[ref][1])) ref = i;
    }
    const b = [0, ...cuts, Q.length - 1], prims = [];
    for (let k = 0; k + 1 < b.length; k++) {
      if (b[k + 1] <= b[k]) continue;
      const seg = Q.slice(b[k], b[k + 1] + 1), v = [seg[seg.length - 1][0] - seg[0][0], seg[seg.length - 1][1] - seg[0][1]];
      const ang = (Math.atan2(v[1], v[0]) * 180 / Math.PI + 360) % 360;
      prims.push({ points: seg, down: ang >= 210 && ang <= 330 });
    }
    return prims.length ? prims : [{ points: Q, down: false }];
  }

  // ---- the motion of one pen stroke: sigma-lognormal (Plamondon's kinematic theory, DUCTUS.md §8) ----
  // The stroke is cut into pulses: its primitives (the up and down strokes above) and, inside them,
  // sharp turns. Each pulse is a lognormal speed pulse over its own stretch of the path; the next
  // starts before it ends, more so where the path carries on smoothly (overlap OV_SMOOTH) than at a
  // corner (OV_SHARP, from SHARP_DEG on). The pulses are added as vectors, each pointing along the
  // path where that pulse has got to: where two point opposite ways (a cusp) the pen stops, where
  // they agree it carries on. The pen stays on the path: the summed speed only says how fast it moves
  // along it, and the slowest moment between two pulses is pinned to the point where they meet.
  // Added as vectors, pulses lose some distance where they overlap at an angle; so each pulse's
  // amplitude D is fitted (a few passes) until the stretch between two meeting points comes out at
  // its length, and only what is left (a percent or so) is taken up by stretching time.
  //   motion(prims, w, style, seed) -> { T (ms), total (length), pulses, at(t) -> length written by time t,
  //                         profile() -> { dt, speed: [units/s every dt ms], joins: [ms],
  //                                        pulses: [{ t0, T, L, v: [that pulse's own speed] }] } }
  const SHARP_DEG = 120, DT = 5;
  function tangentAt(P, c, s, h) {
    const total = c[c.length - 1];
    const a = pointAt(P, c, Math.max(0, s - h)), b = pointAt(P, c, Math.min(total, s + h));
    const dx = b[0] - a[0], dy = b[1] - a[1], n = Math.hypot(dx, dy);
    return n > 1e-9 ? [dx / n, dy / n] : [0, 0];
  }
  const turnAt = (P, c, s, h) => {
    const a = tangentAt(P, c, s - h / 2, h / 2), b = tangentAt(P, c, s + h / 2, h / 2);
    return Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1]))) * 180 / Math.PI;
  };
  // the sharpest points of turns of more than CUT_DEG (over about a stroke width): arc lengths
  function sharpTurns(P, c, h, cutDeg) {
    const total = c[c.length - 1], out = [], samples = [];
    if (total < 3 * h || cutDeg >= 180) return out;
    for (let s = h; s <= total - h; s += Math.max(3, h / 4)) samples.push([s, turnAt(P, c, s, h)]);
    samples.forEach(([s, d], i) => {
      if (d < cutDeg || (i && samples[i - 1][1] > d) || (i + 1 < samples.length && samples[i + 1][1] >= d)) return;
      if (!out.length || s - out[out.length - 1] >= 2 * h) out.push(s);
    });
    return out;
  }
  // ---- free hand: each movement as the model has it, a circular arc (its direction turns steadily
  // from θs by Δθ as the pulse goes on). The heading along the path, unwrapped (a loop turns 2π):
  function headingAt(P, c, s, h) { const d = tangentAt(P, c, s, h); return Math.atan2(d[1], d[0]); }
  function arcOf(P, c, s0, s1, h) {
    const L = s1 - s0, n = Math.max(4, Math.ceil(L / Math.max(2, h / 3)));
    const hs = [];
    for (let i = 0; i <= n; i++) {
      const s = s0 + L * i / n, a = Math.max(s0, s - h / 2), b = Math.min(s1, s + h / 2);
      const p = pointAt(P, c, a), q = pointAt(P, c, b);
      let th = Math.atan2(q[1] - p[1], q[0] - p[0]);
      if (hs.length) { const prev = hs[hs.length - 1][1]; while (th - prev > Math.PI) th -= 2 * Math.PI; while (th - prev < -Math.PI) th += 2 * Math.PI; }
      hs.push([s, th]);
    }
    return { th0: hs[0][1], dth: hs[n][1] - hs[0][1], hs, L };
  }
  // the point at distance s along an arc from p0 heading th0, turning k per unit length
  const arcPoint = (p0, th0, k, s) => Math.abs(k * s) < 1e-6
    ? [p0[0] + s * Math.cos(th0), p0[1] + s * Math.sin(th0)]
    : [p0[0] + (Math.sin(th0 + k * s) - Math.sin(th0)) / k, p0[1] - (Math.cos(th0 + k * s) - Math.cos(th0)) / k];
  // split [s0, s1] until one arc each fits the path within tol: at the point whose heading strays
  // most from a steady turn (for an S, the inflection)
  function arcCuts(P, c, s0, s1, h, tol, depth, out) {
    const A = arcOf(P, c, s0, s1, h), k = A.dth / A.L, p0 = pointAt(P, c, s0);
    let dev = 0, worst = null, far = 0;
    A.hs.forEach(([s, th]) => {
      const q = arcPoint(p0, A.th0, k, s - s0), r = pointAt(P, c, s);
      dev = Math.max(dev, Math.hypot(q[0] - r[0], q[1] - r[1]));
      const off = Math.abs(th - (A.th0 + k * (s - s0)));
      if (s - s0 > h && s1 - s > h && off > far) { far = off; worst = s; }
    });
    if (dev > tol && depth < 7 && worst !== null) {
      arcCuts(P, c, s0, worst, h, tol, depth + 1, out); out.push(worst); arcCuts(P, c, worst, s1, h, tol, depth + 1, out);
    }
    return out;
  }
  // the movements' ends (b) with the stroke's timed joins (prims.joins) in them: each is the join within
  // h of it, else a join of its own (if h or more from the ends and the other joins), so it is a join in
  // every hand. Returns { b, flow: { join: its flow } }
  function withTimed(b, prims, h) {
    const total = b[b.length - 1], flow = {};
    if (!prims.joins || !prims.joins.length) return { b, flow };
    const out = b.slice(), set = [];
    prims.joins.forEach(([s, v]) => {
      if (s < h || total - s < h) return;
      const near = out.slice(1, -1).reduce((m, x) => (m === null || Math.abs(x - s) < Math.abs(m - s) ? x : m), null);
      if (near !== null && Math.abs(near - s) < h) { set.push([near, v]); return; }
      out.push(s); out.sort((x, y) => x - y); set.push([s, v]);
    });
    set.forEach(([x, v]) => { flow[out.indexOf(x)] = v; });
    return { b: out, flow };
  }
  const CUSP_DEG = 150;         // a turn this sharp or more is a cusp (Ikshu's joins: 0.1 % turn 110-170°, 5 % more)
  // the movements of a stroke and their timing: lengths, start times, durations, pulse shapes. near: the
  // junctions along it; flow: { join: its own flow } (the letter's timing, in place of the hand's)
  // own (free hand): { movement: its own t0, mu, sigma }: each replaces that one number as the model has
  // it (σ alone keeps μ, so the rise changes); variation still varies around μ and σ. The movements
  // after it that have no t₀ of their own follow it, as the rule below says
  // bends: where a stroke is cut only for the free hand's arcs (fitArcs' b), timed by ovBend
  function timing(P, c, b, h, st, gauss, vary, near, flow, own, bends) {
    const shapeOf = (sg, pk) => (sg === STYLE.sigma && pk === STYLE.peak ? SHAPE : pulseShape(sg, pk));
    const up = { sigma: st.sigma, peak: st.peak }, down = { sigma: st.sigmaDown > 0 ? st.sigmaDown : st.sigma * st.downSigma, peak: st.peakDown > 0 ? st.peakDown : st.peak * st.downMu };
    const shapeUp = shapeOf(up.sigma, up.peak), shapeDown = down.sigma === up.sigma && down.peak === up.peak ? shapeUp : shapeOf(down.sigma, down.peak);
    const pulses = [];
    for (let i = 0; i + 1 < b.length; i++) {
      const L = b[i + 1] - b[i];
      const pa = pointAt(P, c, b[i]), pb = pointAt(P, c, b[i + 1]), isDown = pb[1] < pa[1];
      const base = isDown ? down : up;
      let T = primTime(L, st), sh = isDown ? shapeDown : shapeUp, ovJ = 0;
      const o = own && own[i], sh0 = sh, T0 = T;
      if (gauss) {                              // this movement's own tempo, shape and overlap
        T *= Math.exp(0.2 * vary * gauss());
        sh = pulseShape(Math.min(1.2, Math.max(0.1, base.sigma * Math.exp(0.2 * vary * gauss()))), Math.min(0.95, Math.max(0.2, base.peak * Math.exp(0.1 * vary * gauss()))));
        ovJ = 0.1 * vary * gauss();
      }
      // Tc: the command's time, as tempo and flow set it; T: the response, stretched by σ and μ.
      // Response timing: the next command follows Tc; else it waits for the stretched response
      const Tc = T;
      T *= sh.tm;
      if (o && (o.mu !== undefined || o.sigma !== undefined)) {
        // the hand's μ and σ, replaced where set, then what variation did to them; the time is what they say
        const mu = (o.mu !== undefined ? o.mu : Math.log(sh0.peak * (T0 * sh0.tm / 1000) / sh0.span)) + Math.log(Tc / T0) + Math.log(sh.peak / sh0.peak);
        let sigma = (o.sigma !== undefined ? o.sigma : sh0.sigma) * (sh.sigma / sh0.sigma);
        if (gauss) sigma = Math.min(1.2, Math.max(0.05, sigma));
        sh = pulseShape(sigma, sh.peak);
        T = 1000 * Math.exp(mu) * sh.span / sh.peak;
      }
      let t0 = 0, join = null;
      if (i) {
        const q = pulses[i - 1], turn = turnAt(P, c, b[i], h), set = flow && flow[i] !== undefined;
        const kind = turn >= CUSP_DEG ? 'cusp' : near && near.some(x => Math.abs(x - b[i]) <= h) ? 'junction'
          : bends && bends.some(x => Math.abs(x - b[i]) < 1e-6) ? 'bend' : 'join';
        const smooth = kind === 'junction' && st.ovJunction >= 0 ? st.ovJunction : kind === 'bend' && st.ovBend >= 0 ? st.ovBend : st.ovSmooth;
        const rule = kind === 'cusp' && st.ovCusp >= 0 ? st.ovCusp : smooth - (smooth - st.ovSharp) * Math.min(1, turn / SHARP_DEG);
        const ov = set && flow[i] <= 0 ? Math.min(0, flow[i] + ovJ) : Math.min(0.9, Math.max(0, (set ? flow[i] : rule) + ovJ));
        join = { turn, kind, set, flow: set ? flow[i] : rule, unit: st.response ? Math.min(q.Tc, Tc) : Math.min(q.T, T), wait: st.tempo };
        // a timed stop: from when every movement before it has really ended, whatever σ and μ made of them
        if (set && flow[i] <= 0) t0 = Math.max(q.t0 + (st.response ? q.Tc : 0), ...pulses.map(p => p.t0 + p.T)) - ov * st.tempo;
        else t0 = st.response ? q.t0 + q.Tc - ov * Math.min(q.Tc, Tc) : q.t0 + q.T - ov * Math.min(q.T, T);
        // never peak before the movement before it has (else there is no moment where they meet)
        t0 = Math.max(t0, q.t0 + q.uPeak * q.T + 0.1 * Math.min(q.T, T) - sh.uPeak * T);
      }
      if (o && o.t0 !== undefined) t0 = o.t0;
      pulses.push({ s0: b[i], L, t0, T, Tc, join, prog: sh.prog, uPeak: sh.uPeak, span: sh.span, sigma: sh.sigma, peak: sh.peak, down: isDown });
    }
    return pulses;
  }
  // each pulse's share of its movement at each step: [k, Δprogress, mid progress]
  function steps(q, K, dt = DT) {
    const out = [];
    for (let k = Math.max(1, Math.floor(q.t0 / dt)); k <= K; k++) {
      const u0 = ((k - 1) * dt - q.t0) / q.T, u1 = (k * dt - q.t0) / q.T;
      if (u0 >= 1) break;
      if (u1 <= 0 || u0 >= 1) continue;
      const g0 = q.prog(u0), g1 = q.prog(u1);
      if (g1 > g0) out.push([k, g1 - g0, (g0 + g1) / 2]);
    }
    return out;
  }
  // where two pulses meet: the slowest moment between their peaks
  function meetings(pulses, V, K, dt = DT) {
    const pins = [[0, 0]];
    for (let i = 0; i + 1 < pulses.length; i++) {
      const q = pulses[i], n = pulses[i + 1];
      const k0 = Math.max(pins[pins.length - 1][0] + 1, Math.round((q.t0 + q.uPeak * q.T) / dt));
      const k1 = Math.min(K - 1, Math.round((n.t0 + n.uPeak * n.T) / dt));
      if (k0 > k1) continue;
      let km = k0;
      for (let k = k0 + 1; k <= k1; k++) if (V[k] < V[km]) km = k;
      pins.push([km, n.s0]);
    }
    return pins;
  }
  // the joins between the movements, for showing and setting them: { i, s: where along the stroke, t: ms
  // (the slowest moment between the two peaks), flow: how it is timed, set: by the letter (its ductus),
  // unit: the movement's time an overlap is a share of, wait: the tempo a pause is (ms), kind: 'cusp' | 'junction' | 'bend' | 'join', turn }
  function joinList(pulses, V, K, dt, where = s => s) {
    return pulses.slice(1).map((n, j) => {
      const q = pulses[j], pk = [q.t0 + q.uPeak * q.T, n.t0 + n.uPeak * n.T], k0 = Math.max(0, Math.round(pk[0] / dt)), k1 = Math.min(K, Math.round(pk[1] / dt));
      let km = k0, last = k0;
      for (let k = k0 + 1; k <= k1; k++) { if (V[k] < V[km] - 1e-9) { km = k; last = k; } else if (V[k] <= V[km] + 1e-9 && last === k - 1) last = k; }
      return { i: j + 1, s: where(n.s0), t: k0 > k1 ? (pk[0] + pk[1]) / 2 : (km + last) / 2 * dt, flow: n.join.flow, set: n.join.set, unit: n.join.unit, wait: n.join.wait, kind: n.join.kind, turn: n.join.turn };
    });
  }
  const cornersOf = (prims, total, h) => (prims.corners || []).filter(s => s > h && s < total - h);
  // The free hand's retrace loop: the stroke P (arc lengths c) with each retrace (prims.retraces:
  // out s0..s1, back s1..s2) coming back d beside the way out: a half circle at the turn, then the
  // way back offset by d, easing onto the line again over its last stretch (at most 2 widths). The
  // way back runs on the side away from where the pen goes next and crosses over to it, a loop as in a cursive l
  // (or, at the stroke's end, away from where it came).
  // Returns { P, corners (moved along by what the half circles add), along, back }, or null. along: an
  // arc length of the stroke on the new line, back: the other way, both by its measured lengths (the
  // way back is longer or shorter than the way out where it bends).
  function loopLine(P, c, prims, d, h, open = false) {
    const total = c[c.length - 1], w = h / 0.75;
    const R = (prims.retraces || []).filter(([s0, s1, s2]) => s1 - s0 > 2 * d && s2 - s1 > 2 * d);
    if (!R.length) return null;
    const dir = (a, b) => { const p = pointAt(P, c, a), q = pointAt(P, c, b), n = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1; return [(q[0] - p[0]) / n, (q[1] - p[1]) / n]; };
    const out = [], step = Math.max(2, h / 4);
    let s = 0, added = 0;
    const shifts = [];                           // [arc length on P, length added before it]
    const knots = [[0, 0]];                      // [arc length on P, index in out]
    R.forEach(([s0, s1, s2]) => {
      for (let i = 0; i < P.length && c[i] <= s1; i++) if (c[i] >= s) out.push(P[i]);
      const p1 = pointAt(P, c, s1), fwd = dir(Math.max(s0, s1 - h), s1), bk = dir(s1, Math.min(s2, s1 + h));
      // which side (left: +1): away from where the pen goes next, so the way back crosses the way out to get there, a
      // loop as in a cursive l (STYLE.loopSide 1); open (-1): towards it, a hairpin opening into what follows, as in a
      // quick print h; at the end of a stroke, away from the way in
      const after = s2 < total - h ? dir(s2, Math.min(total, s2 + 2 * h)) : null, before = dir(Math.max(0, s0 - 2 * h), s0);
      const bk2 = dir(Math.max(s1, s2 - h), s2);
      let side = after ? (open ? 1 : -1) * Math.sign(bk2[0] * after[1] - bk2[1] * after[0]) : -Math.sign(bk2[0] * before[1] - bk2[1] * before[0]);
      if (!side) side = 1;
      const nrm = v => [-v[1] * side, v[0] * side];          // the side the way back runs on
      const n1 = nrm(bk), ctr = [p1[0] + n1[0] * d / 2, p1[1] + n1[1] * d / 2];
      // the half circle: from p1, round past the end (heading fwd), to p1 + d·n
      const a0 = Math.atan2(p1[1] - ctr[1], p1[0] - ctr[0]), turn = -side * Math.PI;
      const k = Math.max(6, Math.ceil(Math.PI * d / 2 / step));
      out.push(p1);
      knots.push([s1, out.length - 1]);
      // turning the way that passes through the forward direction first
      const mid = [ctr[0] + Math.cos(a0 + turn / 2) * d / 2, ctr[1] + Math.sin(a0 + turn / 2) * d / 2];
      const sgn = ((mid[0] - p1[0]) * fwd[0] + (mid[1] - p1[1]) * fwd[1]) >= 0 ? 1 : -1;
      for (let j = 1; j <= k; j++) { const a = a0 + sgn * turn * j / k; out.push([ctr[0] + Math.cos(a) * d / 2, ctr[1] + Math.sin(a) * d / 2]); }
      added += Math.PI * d / 2;
      shifts.push([s1, added]);
      knots.push([s1, out.length - 1]);
      // the way back, beside the way out, easing back onto the line
      const ease = Math.min(2 * w, (s2 - s1) / 2);
      for (let t = s1 + step; t < s2; t += step) {
        const p = pointAt(P, c, t), v = dir(Math.max(s1, t - h / 2), Math.min(s2, t + h / 2)), n = nrm(v);
        const u = t < s2 - ease ? 1 : (s2 - t) / ease, f = u * u * (3 - 2 * u);
        out.push([p[0] + n[0] * d * f, p[1] + n[1] * d * f]);
      }
      s = s2;
      knots.push([s2, out.length]);
    });
    for (let i = 0; i < P.length; i++) if (c[i] >= s) out.push(P[i]);
    const corners = (prims.corners || []).map(x => x + shifts.filter(([at]) => at < x).reduce((m, [, a]) => Math.max(m, a), 0));
    const lo = cumLen(out), K = knots.map(([x, i]) => [x, lo[Math.min(i, lo.length - 1)]]).concat([[total, lo[lo.length - 1]]]);
    const read = (from, to) => v => {
      let i = 1;
      while (i < K.length - 1 && K[i][from] < v) i++;
      const a = K[i - 1], b = K[i], u = b[from] > a[from] ? Math.min(1, Math.max(0, (v - a[from]) / (b[from] - a[from]))) : 0;
      return a[to] + u * (b[to] - a[to]);
    };
    return { P: out, corners, along: read(0, 1), back: read(1, 0) };
  }
  function motion(prims, w, style, seed) {
    const st = handStyle(style), gauss = st.variation > 0 ? rng(seed || 1) : null, vary = st.variation;
    const P = [], cuts = [];
    let acc = 0;
    prims.forEach((pr, i) => {
      pr.points.forEach((p, j) => { if (j || !P.length) P.push(p); });
      acc += cumLen(pr.points)[pr.points.length - 1];
      if (i < prims.length - 1) cuts.push(acc);
    });
    const c = cumLen(P), total = c[c.length - 1], h = Math.max(0.75 * w, 8);
    if (P.length < 2 || total < 1) {
      const T = primTime(0, st);
      return { T, total, pulses: 1, joins: () => [], at: t => (t >= T ? total : 0), free: st.free === true ? { dt: T, at: () => [0, 0], points: () => [[0, 0]], end: [0, 0] } : null,
               profile: () => ({ dt: T, speed: [0, 0], joins: [], pulses: [] }),
               movements: () => [{ t0: 0, T, planned: T, s0: 0, L: 0, D: 0, mu: Math.log(st.peak * (T / 1000) / LOGN_SPAN), sigma: st.sigma, thS: 0, thE: 0, down: false, dot: true }] };
    }
    if (st.free === true && st.loop > 0 && prims.retraces) {     // retraces as loops: the line it fits goes round
      const L = loopLine(P, c, prims, st.loop * w, h, st.loopSide < 0);
      if (L) {
        const p2 = segmentPrims(L.P, w), P2 = [];
        p2.corners = L.corners;
        if (prims.junctions) p2.junctions = prims.junctions.map(L.along);
        if (prims.joins) p2.joins = prims.joins.map(([s, v]) => [L.along(s), v]);
        p2.forEach(pr => pr.points.forEach((p, j) => { if (j || !P2.length) P2.push(p); }));
        return freeMotion(p2, P2, cumLen(P2), w, h, st, gauss, vary, seed, strokeMark(P), L.back);
      }
    }
    if (st.free === true) return freeMotion(prims, P, c, w, h, st, gauss, vary, seed, strokeMark(P));
    let b = [0];
    // a sharp turn within two half-widths of an up / down split is the same turn (else a sliver of a
    // movement is left between them, e.g. just after the point of a V); a corner of the centreline
    // is a sharp turn wherever cutDeg would have found it
    const corners = cornersOf(prims, total, h);
    const turns = st.cutDeg >= 180 ? [] : [...corners, ...sharpTurns(P, c, h, st.cutDeg).filter(t => !corners.some(x => Math.abs(x - t) < 2 * h))];
    [...cuts, ...turns.filter(t => !cuts.some(x => Math.abs(x - t) < 2 * h))].sort((x, y) => x - y)
      .forEach(s => { if (s - b[b.length - 1] > h && total - s > h) b.push(s); });
    b.push(total);
    if (st.split > 1) {                       // each movement made of smaller ones
      const nb = [0];
      for (let i = 0; i + 1 < b.length; i++) {
        const L = b[i + 1] - b[i], n = Math.max(1, Math.min(Math.round(st.split), Math.floor(L / (2 * h))));
        for (let k = 1; k <= n; k++) nb.push(b[i] + L * k / n);
      }
      b = nb;
    }
    let bends = null;
    if (st.free === 'ref') {                  // the free hand's reference: each movement one arc
      const nb = [0];
      bends = [];
      for (let i = 0; i + 1 < b.length; i++) { const k = nb.length; arcCuts(P, c, b[i], b[i + 1], h, Math.max(ARC_TOL * w, 3), 0, nb); bends.push(...nb.slice(k)); nb.push(b[i + 1]); }
      b = nb;
    }
    const timed = withTimed(b, prims, h);
    b = timed.b;
    const pulses = timing(P, c, b, h, st, gauss, vary, prims.junctions, timed.flow, null, bends);
    const K = Math.ceil(Math.max(...pulses.map(q => q.t0 + q.T)) / DT);
    const S = new Float64Array(K + 1), V = new Float64Array(K + 1);
    // each pulse's direction at each step (where along the path it has got to): the same every pass
    const dirs = pulses.map(q => {
      const out = new Array(K + 1).fill(null);
      steps(q, K).forEach(([k, dg, gm]) => { out[k] = [dg, tangentAt(P, c, q.s0 + q.L * gm, h / 2)]; });
      return out;
    });
    const D = pulses.map(q => q.L);
    const integrate = () => {
      for (let k = 1; k <= K; k++) {
        let vx = 0, vy = 0;
        pulses.forEach((q, i) => { const e = dirs[i][k]; if (e) { vx += D[i] * e[0] * e[1][0]; vy += D[i] * e[0] * e[1][1]; } });
        V[k] = Math.hypot(vx, vy); S[k] = S[k - 1] + V[k];
      }
    };
    // each stretch between two meeting points should come out at its length: D[j] *= want / got
    // (damped by the exponent; a pass may change a pulse by 3× at most); worst: how far off
    const correct = (pins, damp) => {
      let worst = 0;
      const r = pulses.map((q, j) => {
        const got = S[pins[j + 1][0]] - S[pins[j][0]], want = pins[j + 1][1] - pins[j][1];
        const x = got > 1e-6 ? Math.min(3, Math.max(1 / 3, want / got)) : 1;
        worst = Math.max(worst, Math.abs(x - 1));
        return x;
      });
      return [worst, () => r.forEach((x, i) => { D[i] *= Math.pow(x, damp); })];
    };
    let pins, first = null, off = 0;
    for (let pass = 0; ; pass++) {
      integrate();
      // pin the slowest moment between two pulses' peaks to the point where they meet
      pins = meetings(pulses, V, K);
      pins.push([K, total]);
      if (!first) first = pins.slice();
      if (pins.length !== pulses.length + 1) { off = 1; break; }
      const [worst, apply] = correct(pins, 1);
      off = worst;
      if (pass === 6 || worst < 0.005) break;
      apply();
    }
    // with much overlap the meeting points move as the pulses change and the plain fit swings back
    // and forth: then hold them where they were first found and damp each correction
    if (off > 0.05 && first.length === pulses.length + 1) {
      D.forEach((_, i) => { D[i] = pulses[i].L; });
      pins = first;
      let worst = 1;
      for (let pass = 0; pass < 24; pass++) {
        integrate();
        const [w, apply] = correct(pins, 0.5);
        worst = w;
        if (worst < 0.005) break;
        apply();
      }
      integrate();
      // still off: pinning would stretch time in steps (the speed would jump); one even stretch for
      // the whole stroke instead (where the pulses overlap this much, the pen hardly slows anyway)
      if (worst > 0.05) pins = [[0, 0], [K, total]];
    }
    const A = new Float64Array(K + 1);
    for (let j = 0; j + 1 < pins.length; j++) {
      const [ka, sa] = pins[j], [kb, sb] = pins[j + 1], d = S[kb] - S[ka];
      for (let k = ka; k <= kb; k++) A[k] = sa + (sb - sa) * (d > 1e-9 ? (S[k] - S[ka]) / d : (k - ka) / Math.max(1, kb - ka));
    }
    return {
      T: K * DT, total, pulses: pulses.length, free: null,
      ref: st.free === 'ref' ? { pulses, A, K, b, D, P, c, flow: timed.flow, bends } : undefined,
      joins: () => joinList(pulses, V, K, DT),
      at(t) {
        if (t <= 0) return 0;
        if (t >= K * DT) return total;
        const x = t / DT, k = Math.floor(x);
        return A[k] + (A[k + 1] - A[k]) * (x - k);
      },
      movements: () => pulses.map((q, i) => movement(q, D[i], P, c, h)),
      // for showing it: the pen's speed along the path, each pulse's own, where they meet
      profile() {
        const speed = [0], f = [1];          // f: the time stretch left over (about 1)
        for (let k = 1; k <= K; k++) { speed.push((A[k] - A[k - 1]) / DT * 1000); f.push(V[k] > 1e-9 ? (A[k] - A[k - 1]) / V[k] : 1); }
        return {
          dt: DT, speed, joins: pins.slice(1, -1).map(([k]) => k * DT),
          pulses: pulses.map((q, i) => ({ t0: q.t0, T: q.T, L: q.L, D: D[i], v: dirs[i].map((e, k) => e ? D[i] * e[0] * f[k] / DT * 1000 : 0) })),
        };
      },
    };
  }

  // a movement in the model's terms: t₀, how long, D, μ (seconds, as fitted in the literature), σ,
  // its start and end directions (degrees; pinned: the font's path there; free hand: the arc's)
  const deg = r => r * 180 / Math.PI;
  function movement(q, D, P, c, h, arc) {
    const mu = Math.log(q.peak * (q.T / 1000) / q.span);
    const th = arc ? [arc.th0, arc.th0 + arc.dth]
      : [q.s0 + Math.min(h / 2, q.L / 4), q.s0 + q.L - Math.min(h / 2, q.L / 4)].map(s => { const d = tangentAt(P, c, s, Math.min(h / 2, q.L / 4)); return Math.atan2(d[1], d[0]); });
    return { t0: q.t0, T: q.T, planned: q.Tc, s0: q.s0, L: q.L, D, mu, sigma: q.sigma, thS: deg(th[0]), thE: deg(th[1]), down: q.down };
  }
  // the free hand's pen: this many times the glyph's stroke width (the centreline's estimate), which
  // gives as much ink as the font (Ikshu: the font 15 % more than the width alone)
  const HAND_PEN = 1.15;
  // The pen a hand variant writes with (font form shows the font's own outline): round, a line penWidth
  // stroke widths wide (the default 1.15: measured, the same ink as the font); or flat, a broad nib
  // penWidth wide held at nibAngle (degrees from the horizontal), its ink the area it sweeps: thin
  // moving along the nib, full width across it, never thinner than nibThin of it (a nib has some body).
  function penOf(style, w) {
    const st = styleOf(style), W = (st.penWidth || HAND_PEN) * w;
    if (!st.flat) return { flat: false, width: W };
    const a = (st.nibAngle || 0) * Math.PI / 180;
    return { flat: true, width: W, hx: 0.5 * W * Math.cos(a), hy: 0.5 * W * Math.sin(a), thin: Math.max(st.nibThin || 0, 0.02) * W, step: 0.1 * w };
  }
  // the points the nib's sweep is built on: a free-hand line has one every millisecond, far closer than
  // the ink needs; one about every tenth of a stroke width (and the last) -> [{ p, i }] (i: its index in Q)
  function nibPts(Q, pen) {
    const out = [{ p: Q[0], i: 0 }];
    let last = Q[0];
    for (let i = 1; i < Q.length; i++) {
      if (i === Q.length - 1 || Math.hypot(Q[i][0] - last[0], Q[i][1] - last[1]) >= pen.step) { out.push({ p: Q[i], i }); last = Q[i]; }
    }
    return out;
  }
  // the nib's sweep from point i0 - 1 to i1 of Q: one four-sided piece per step, all wound the same way
  // (so overlapping pieces fill, nonzero), as SVG path data
  function nibQuads(Q, i0, i1, pen) {
    const f = v => Math.round(v * 10) / 10;
    let d = '';
    for (let i = Math.max(1, i0); i <= i1; i++) {
      const p = Q[i - 1], q = Q[i], hx = pen.hx, hy = pen.hy;
      const A = `${f(p[0] + hx)},${f(p[1] + hy)}`, B = `${f(q[0] + hx)},${f(q[1] + hy)}`, C = `${f(q[0] - hx)},${f(q[1] - hy)}`, E = `${f(p[0] - hx)},${f(p[1] - hy)}`;
      const turn = (q[0] - p[0]) * (-2 * hy) - (q[1] - p[1]) * (-2 * hx);
      d += turn >= 0 ? `M${A}L${B}L${C}L${E}Z` : `M${A}L${E}L${C}L${B}Z`;
    }
    return d;
  }
  // a dot (a full stop, the dot of i) is a tap: this share of a short movement's time
  const DOT_TIME = 0.55;
  const lean = (p, slant) => (slant ? [p[0] + p[1] * Math.tan(slant * Math.PI / 180), p[1]] : p);

  // ---- free hand: the letter drawn by the model itself, not held to the font.
  // The parameters are fitted once per stroke (fitArcs: the font's stroke written in the default
  // hand, held to the path, is the target; each pulse's start direction θs, turn Δθ and length D are
  // fitted to it by least squares, Levenberg-Marquardt), so the default hand gives back the font.
  // A different hand then changes only the timing (tempo, flow, σ, μ, variation) and the turn
  // (curve), and the shape follows from the model: more overlap rounds corners, and so on. The
  // letter's own timing (prims.joins) is part of how the letter is written, not of a hand: the
  // default hand it is fitted to writes it with that timing, so a pause keeps the letter's shape.
  const FITS = new Map();
  const ARC_TOL = 0.6;          // a movement is one arc within this many stroke widths (the fit does the rest)
  const FDT = 1;                // free hand: the line drawn every this many ms (fine enough for fast curves)
  // the joins' weight in the fit (per stroke width, per √step), from joinSmooth 0..1 on a log scale:
  // 0.2 → 0.03 (joins a median 28° apart), 0.4 → 0.1 (11°), 0.6 → 0.3 (2°), 1 → 3 (shared)
  const joinWeight = s => (s > 0 ? Math.pow(10, -2 + 2.5 * s) : 0);
  function fitArcs(prims, P, c, w, h, smooth = 0, cornerDeg = 180, ovBend = -1) {
    const corners = cornersOf(prims, c[c.length - 1], h), atCorner = s => corners.some(x => Math.abs(x - s) < 2 * h);
    const key = w + '|' + P.length + '|' + P[0] + '|' + P[P.length - 1] + '|' + P[P.length >> 1] + '|' + smooth + '|' + cornerDeg + '|' + corners + (prims.joins ? '|' + prims.joins.map(([s, v]) => s + ':' + v) : '') + (ovBend >= 0 ? '|b' + ovBend : '');
    if (FITS.has(key)) return FITS.get(key);
    const ref = motion(prims, w, Object.assign({}, STYLE, { free: 'ref', ovBend })).ref;
    const { pulses, A, K, b, D, flow, bends } = ref, n = pulses.length, m = 3 * n;
    const tx = new Float64Array(K + 1), ty = new Float64Array(K + 1);
    for (let k = 0; k <= K; k++) { const p = pointAt(P, c, A[k]); tx[k] = p[0] - P[0][0]; ty[k] = p[1] - P[0][1]; }
    const act = pulses.map(q => steps(q, K));
    let par = pulses.map((q, i) => { const a = arcOf(P, c, q.s0, q.s0 + q.L, h); return [a.th0, a.dth, D[i]]; });
    // smooth joins: movement j starts heading where movement j - 1 ends (up to whole turns); not
    // where the font turns by cornerDeg or more, nor at a corner of the centreline (corners)
    const lam = joinWeight(smooth) * w * Math.sqrt(K);
    const joins = lam > 0 ? b.slice(1, -1).map((s, i) => [i + 1, turnAt(P, c, s, h), s]).filter(([, t, s]) => t < cornerDeg && !atCorner(s))
      .map(([j]) => { const off = par[j][0] - par[j - 1][0] - par[j - 1][1]; return [j, Math.round(off / (2 * Math.PI)) * 2 * Math.PI]; }) : [];
    const joinRes = pr => joins.map(([j, k2]) => lam * (pr[j][0] - pr[j - 1][0] - pr[j - 1][1] - k2));
    const positions = pr => {
      const vx = new Float64Array(K + 1), vy = new Float64Array(K + 1);
      act.forEach((st, i) => st.forEach(([k, dg, gm]) => { const th = pr[i][0] + pr[i][1] * gm; vx[k] += pr[i][2] * dg * Math.cos(th); vy[k] += pr[i][2] * dg * Math.sin(th); }));
      for (let k = 1; k <= K; k++) { vx[k] += vx[k - 1]; vy[k] += vy[k - 1]; }
      return [vx, vy];
    };
    const cost = ([X, Y], pr) => { let e = 0; for (let k = 1; k <= K; k++) e += (X[k] - tx[k]) ** 2 + (Y[k] - ty[k]) ** 2; joinRes(pr).forEach(r => { e += r * r; }); return e; };
    let XY = positions(par), E = cost(XY, par), lambda = 1e-3;
    for (let it = 0; it < 12; it++) {
      // the Jacobian of the positions: column j = d(position)/d(parameter j), cumulative in time
      const Jx = [], Jy = [];
      act.forEach((stp, i) => {
        const cx = [new Float64Array(K + 1), new Float64Array(K + 1), new Float64Array(K + 1)], cy = [new Float64Array(K + 1), new Float64Array(K + 1), new Float64Array(K + 1)];
        stp.forEach(([k, dg, gm]) => {
          const th = par[i][0] + par[i][1] * gm, cs = Math.cos(th), sn = Math.sin(th), d = par[i][2];
          cx[0][k] = -d * dg * sn; cy[0][k] = d * dg * cs;
          cx[1][k] = -d * dg * gm * sn; cy[1][k] = d * dg * gm * cs;
          cx[2][k] = dg * cs; cy[2][k] = dg * sn;
        });
        for (let j = 0; j < 3; j++) { for (let k = 1; k <= K; k++) { cx[j][k] += cx[j][k - 1]; cy[j][k] += cy[j][k - 1]; } Jx.push(cx[j]); Jy.push(cy[j]); }
      });
      const JJ = Array.from({ length: m }, () => new Float64Array(m)), Jr = new Float64Array(m);
      const [X, Y] = XY;
      for (let a = 0; a < m; a++) {
        for (let k = 1; k <= K; k++) Jr[a] += Jx[a][k] * (X[k] - tx[k]) + Jy[a][k] * (Y[k] - ty[k]);
        for (let bb = a; bb < m; bb++) { let v = 0; for (let k = 1; k <= K; k++) v += Jx[a][k] * Jx[bb][k] + Jy[a][k] * Jy[bb][k]; JJ[a][bb] = JJ[bb][a] = v; }
      }
      const jr = joinRes(par);
      joins.forEach(([j], q) => {                // d r / d (θs of j, θs of j - 1, Δθ of j - 1) = λ, −λ, −λ
        const g = [[3 * j, lam], [3 * (j - 1), -lam], [3 * (j - 1) + 1, -lam]];
        g.forEach(([a, ga]) => { Jr[a] += ga * jr[q]; g.forEach(([bb, gb]) => { JJ[a][bb] += ga * gb; }); });
      });
      let improved = false;
      for (let tries = 0; tries < 6 && !improved; tries++) {
        const M = JJ.map((row, a) => { const r = Array.from(row); r[a] += lambda * (row[a] || 1); r.push(-Jr[a]); return r; });
        const delta = solve(M, m);
        if (!delta) { lambda *= 10; continue; }
        const cand = par.map((pp, i) => [pp[0] + delta[3 * i], pp[1] + delta[3 * i + 1], Math.max(0.2 * pulses[i].L, pp[2] + delta[3 * i + 2])]);
        const XY2 = positions(cand), E2 = cost(XY2, cand);
        if (E2 < E) { par = cand; XY = XY2; E = E2; lambda = Math.max(1e-7, lambda / 10); improved = true; }
        else lambda *= 10;
      }
      if (!improved || (!joins.length && Math.sqrt(E / K) < 0.02 * w)) break;
    }
    let worst = 0;
    for (let k = 1; k <= K; k++) worst = Math.max(worst, Math.hypot(XY[0][k] - tx[k], XY[1][k] - ty[k]));
    // how far apart the directions still are at the smooth joins (degrees), all joins but corners
    const smoothJoins = b.slice(1, -1).map((s, i) => [i + 1, turnAt(P, c, s, h), s]).filter(([, t, s]) => t < cornerDeg && !atCorner(s));
    const joinOff = smoothJoins.reduce((mx, [j]) => { let d = par[j][0] - par[j - 1][0] - par[j - 1][1]; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI; return Math.max(mx, Math.abs(d) * 180 / Math.PI); }, 0);
    const fit = { b, par, flow, bends, err: worst / w, joinOff, turns: b.slice(1, -1).map(s => turnAt(P, c, s, h)) };
    if (FITS.size > 3000) FITS.clear();
    FITS.set(key, fit);
    return fit;
  }
  // Gaussian elimination with partial pivoting; M is n rows of n + 1 (the right-hand side last)
  function solve(M, n) {
    for (let col = 0; col < n; col++) {
      let piv = col;
      for (let r = col + 1; r < n; r++) if (Math.abs(M[r][col]) > Math.abs(M[piv][col])) piv = r;
      if (Math.abs(M[piv][col]) < 1e-12) return null;
      [M[col], M[piv]] = [M[piv], M[col]];
      for (let r = col + 1; r < n; r++) {
        const f = M[r][col] / M[col][col];
        if (f) for (let k = col; k <= n; k++) M[r][k] -= f * M[col][k];
      }
    }
    const x = new Array(n).fill(0);
    for (let r = n - 1; r >= 0; r--) { let v = M[r][n]; for (let k = r + 1; k < n; k++) v -= M[r][k] * x[k]; x[r] = v / M[r][r]; }
    return x;
  }
  // The free hand's movements, changed by the hand. Each turns steadily from its start to its end
  // direction; two movements meet at a join. Nothing here may put a kink in the line or turn the rest
  // of the letter, so:
  //   curvature   a bend's movements get shorter (tighter, above 1) or longer (wider, below 1), by
  //               how much each turns, and the straighter ones make up the difference, so the stroke
  //               keeps its length; the headings stay
  //   variation   a slow random turn added at each join (shared by both movements there) and slow
  //               changes in length, more on the bends: AR(1) series, as a hand wanders rather than jerks
  // A corner (a cusp, a sharp turn) stays as it is: the drift only adds to the headings on both sides.
  // own: { movement: its own D, thS, thE (degrees) }: they replace the fitted ones after tilt and
  // curvature (so they are what is drawn), the other movements stay; variation and shaking come on top.
  function freeHeadings(par, st, gauss, vary, shaky, own) {
    const n = par.length;
    const ar = () => { let x = gauss ? gauss() : 0; const rho = 0.75; return () => (x = gauss ? rho * x + Math.sqrt(1 - rho * rho) * gauss() : 0); };
    const oN = ar(), dN = ar(), cN = ar();
    // variation: a slow drift; shakiness: a fresh turn at every join (and length), on top. Both are
    // returned: arcs without the shaking (base) and with it (freeMotion keeps only its wobble)
    const drift = [], shakeT = [];
    for (let j = 0; j <= n; j++) { drift.push(0.08 * vary * oN()); shakeT.push(shaky ? 0.35 * st.shake * shaky() : 0); }
    const tilt = (st.tilt || 0) * Math.PI / 180;     // the whole letter tilts: every direction turned
    const base = par.map(([th0, dth, d], i) => {
      const bend = Math.min(1, Math.abs(dth) / (Math.PI / 2));
      const tight = Math.pow(Math.max(0.05, st.curve) * Math.exp(0.2 * vary * cN()), bend);
      const o = own && own[i];
      if (o && (o.thS !== undefined || o.thE !== undefined)) {
        const s = o.thS !== undefined ? o.thS * Math.PI / 180 : th0 + tilt, e = o.thE !== undefined ? o.thE * Math.PI / 180 : th0 + tilt + dth;
        th0 = s - tilt; dth = e - s;
      }
      return { th0: th0 + tilt + drift[i], dth: dth + drift[i + 1] - drift[i], d: d / tight, dv: Math.exp(0.06 * vary * dN()), sv: shaky ? Math.exp(0.2 * st.shake * shaky()) : 1 };
    });
    // the stroke keeps its length: what the bends gain or lose, the rest gives back
    const before = par.reduce((a, q) => a + q[2], 0), after = base.reduce((a, q) => a + q.d, 0);
    base.forEach((q, i) => {
      const o = own && own[i];
      if (o && o.D !== undefined) q.d = o.D * q.dv; else q.d *= (after > 0 ? before / after : 1) * q.dv;
    });
    const shaken = base.map((q, i) => ({ th0: q.th0 + shakeT[i], dth: q.dth + shakeT[i + 1] - shakeT[i], d: q.d * q.sv }));
    return { base, shaken: shaky ? shaken : null };
  }
  function freeMotion(prims, P, c, w, h, st, gauss, vary, seed, at, where) {
    const fit = fitArcs(prims, P, c, w, h, st.joinSmooth, st.cornerDeg, st.ovBend), total = c[c.length - 1];
    const mark = { at, n: fit.b.length - 1 }, entry = movesOf(st.moves, mark, w), own = entry ? entry.set : null;
    const pulses = timing(P, c, fit.b, h, st, gauss, vary, prims.junctions, fit.flow, own, fit.bends);
    const heads = freeHeadings(fit.par, st, gauss, vary, st.shake > 0 ? rng((seed || 1) ^ 0x5bd1e995) : null, own);
    const arcs = heads.shaken || heads.base;
    const K = Math.ceil(Math.max(...pulses.map(q => q.t0 + q.T)) / FDT);
    const X = new Float64Array(K + 1), Y = new Float64Array(K + 1), V = new Float64Array(K + 1), S = new Float64Array(K + 1);
    const act = pulses.map(q => steps(q, K, FDT));
    const trace = set => {
      const vx = new Float64Array(K + 1), vy = new Float64Array(K + 1), x = new Float64Array(K + 1), y = new Float64Array(K + 1);
      act.forEach((stp, i) => stp.forEach(([k, dg, gm]) => { const a = set[i], th = a.th0 + a.dth * gm; vx[k] += a.d * dg * Math.cos(th); vy[k] += a.d * dg * Math.sin(th); }));
      for (let k = 1; k <= K; k++) { x[k] = x[k - 1] + vx[k]; y[k] = y[k - 1] + vy[k]; }
      return [x, y];
    };
    const [x1, y1] = trace(arcs);
    if (heads.shaken) {
      // shaking: keep its wobble, not its wander. The shaken line minus the plain one, averaged over
      // about one movement's time, is how far the shaking has walked the pen off; take that away
      const [x0, y0] = trace(heads.base), win = Math.max(1, Math.round(pulses.reduce((a, q) => a + q.T, 0) / pulses.length / FDT / 2));
      const dx = new Float64Array(K + 2), dy = new Float64Array(K + 2);
      for (let k = 0; k <= K; k++) { dx[k + 1] = dx[k] + (x1[k] - x0[k]); dy[k + 1] = dy[k] + (y1[k] - y0[k]); }
      for (let k = 0; k <= K; k++) {
        const a = Math.max(0, k - win), b = Math.min(K, k + win), n = b - a + 1;
        X[k] = x1[k] - (dx[b + 1] - dx[a]) / n; Y[k] = y1[k] - (dy[b + 1] - dy[a]) / n;
      }
    } else { X.set(x1); Y.set(y1); }
    for (let k = 1; k <= K; k++) { V[k] = Math.hypot(X[k] - X[k - 1], Y[k] - Y[k - 1]); S[k] = S[k - 1] + V[k]; }
    const pins = meetings(pulses, V, K, FDT);
    return {
      T: K * FDT, total, pulses: pulses.length, fitError: fit.err, joinOff: fit.joinOff,
      mark, own,                                // which stroke this is, and its movements' own values (movesOf)
      movements: () => pulses.map((q, i) => movement(q, arcs[i].d, P, c, h, arcs[i])),
      joins: () => joinList(pulses, V, K, FDT, where),
      free: {
        dt: FDT,
        at(t) {
          const x = Math.max(0, Math.min(K, t / FDT)), k = Math.min(K - 1, Math.floor(x)), u = x - k;
          return [X[k] + (X[k + 1] - X[k]) * u, Y[k] + (Y[k + 1] - Y[k]) * u];
        },
        points: () => Array.from(X, (x, k) => [x, Y[k]]),
        end: [X[K], Y[K]],
      },
      at(t) {                                   // how far the pen has gone (its own path), for callers that ask
        if (t <= 0) return 0;
        if (t >= K * FDT) return S[K];
        const x = t / FDT, k = Math.floor(x);
        return S[k] + (S[k + 1] - S[k]) * (x - k);
      },
      profile() {                               // every DT ms, as the held hand's
        const speed = [0], step = Math.round(DT / FDT), KK = Math.floor(K / step);
        for (let kk = 1; kk <= KK; kk++) speed.push((S[kk * step] - S[(kk - 1) * step]) / DT * 1000);
        return {
          dt: DT, speed, joins: pins.slice(1).map(([k]) => k * FDT),
          pulses: pulses.map((q, i) => {
            const v = new Array(KK + 1).fill(0);
            act[i].forEach(([k, dg]) => { const kk = Math.ceil(k / step); if (kk <= KK) v[kk] += arcs[i].d * dg / DT * 1000; });
            return { t0: q.t0, T: q.T, L: q.L, D: arcs[i].d, v };
          }),
        };
      },
    };
  }

  const DEFAULT_SCRIPT = '\\p{L}\\p{M}\\p{N}';
  const DROP_SEL = '.ann, .tex-ann, .tex-lbl, .tex-guide, .label, .seq, script, style, button, .ikd-hover';

  function create({ data, harfbuzz, script, style: style0 }) {
    injectCss();
    let hand = handStyle(style0);           // the handwriting (not `style`: playInline has a <style> of that name)
    // the script's characters; worth writing: those, joiners, variation selectors, the dotted
    // circle and white space
    const SCRIPT = script || DEFAULT_SCRIPT;
    const TIG = new RegExp('[' + SCRIPT + ']', 'u');
    const KEEP = new RegExp('[' + SCRIPT + '\\u200C\\u200D\\uFE00-\\uFE0F\\u25CC\\s]', 'u');
    const upem = data.upem, asc = data.asc || 0.8 * upem, desc = data.desc || 0.25 * upem;
    let hbP = null, HB = null;
    const ready = () => hbP || (hbP = Promise.resolve().then(harfbuzz).then(x => { HB = x; return x; }));
    const outlines = new Map();
    const outlineOf = key => {
      if (!outlines.has(key)) outlines.set(key, HB.font.glyphToPath(Number(key)));
      return outlines.get(key);
    };
    const glyph = key => data.glyphs[key];
    function edgesOf(g) {
      if (!g._edges) {
        g._edges = {};
        Object.entries(g.e).forEach(([id, [a, b, level, flat, dot]]) => {
          const points = []; let x = 0, y = 0;
          for (let i = 0; i < flat.length; i += 2) { x += flat[i]; y += flat[i + 1]; points.push([x, y]); }
          g._edges[id] = { a, b, level, points, dot: dot || 0 };
        });
      }
      return g._edges;
    }
    // a pen stroke's points; out.corners: how far along it the corners are (nodes in g.cn)
    function strokePoints(g, stroke) {
      return cornerPoints(edgesOf(g), stroke, g.cn);
    }
    // a pen stroke's primitives; a dot (a stroke of one dot edge) is one primitive at its centre,
    // with its radius: written as a tap
    // (g.tm: the letter's own timing at some joins, see timedJoins)
    const strokesFor = (g, path) => {
      const dotOf = stroke => { const e = stroke.length === 1 && edgesOf(g)[stroke[0].slice(0, -1)]; return e && e.dot ? e : null; };
      const pts = path.map(stroke => dotOf(stroke) ? null : strokePoints(g, stroke));
      if (g.tm) timedJoins(pts, g.tm, g.w).forEach((l, i) => { if (l.length) pts[i].joins = l; });
      return path.map((stroke, i) => {
        const e = dotOf(stroke);
        if (e) {
          const P = e.points, c = [(P[0][0] + P[P.length - 1][0]) / 2, (P[0][1] + P[P.length - 1][1]) / 2];
          return [{ points: [c, c], down: false, dot: e.dot }];
        }
        return segmentStroke(pts[i], g.w);
      });
    };
    const strokeCache = new Map();
    const chosenStrokes = key => {
      if (!strokeCache.has(key)) strokeCache.set(key, strokesFor(data.glyphs[key], data.glyphs[key].p));
      return strokeCache.get(key);
    };
    // Same checks as generate_ductus.path_geometry: a continuous walk per pen stroke that
    // covers every edge.
    function checkPath(g, path) {
      if (!path.length) return 'The path is empty.';
      const E = edgesOf(g), covered = new Set();
      for (const stroke of path) {
        let at = null;
        for (const ref of stroke) {
          const m = /^(e\d+)([+-])$/.exec(ref);
          if (!m || !E[m[1]]) return `"${ref}" is not an edge id followed by + or -.`;
          const e = E[m[1]], fwd = m[2] === '+';
          if (at !== null && (fwd ? e.a : e.b) !== at) return `${ref} starts at ${fwd ? e.a : e.b}, but the pen is at ${at}.`;
          at = fwd ? e.b : e.a; covered.add(m[1]);
        }
      }
      const missing = Object.keys(E).filter(id => !covered.has(id));
      return missing.length ? 'It does not cover ' + missing.join(', ') + '.' : null;
    }

    // ---- joined units (DUCTUS.md, "Joined units"): a base and the signs that join it, or a whole
    // syllable, written as one pen path across its glyphs. data.units (generate_ductus.py) has
    // each with its glyphs and where they sit (pt: [[glyph id, dx, dy], ...]); data.apart lists
    // syllables never joined. A shaped syllable is matched to them here. ----
    const units = data.units || {}, apart = new Set(data.apart || []);
    const unitsByFirst = new Map();
    Object.entries(units).forEach(([name, u]) => {
      if (u.kd === 'syllable') return;
      const k = String(u.pt[0][0]);
      if (!unitsByFirst.has(k)) unitsByFirst.set(k, []);
      unitsByFirst.get(k).push(name);
    });
    unitsByFirst.forEach(list => list.sort((a, b) => units[b].pt.length - units[a].pt.length));
    const unitStrokeCache = new Map();
    const unitStrokes = name => {
      if (!unitStrokeCache.has(name)) unitStrokeCache.set(name, strokesFor(units[name], units[name].p));
      return unitStrokeCache.get(name);
    };
    const TOL = 3;                              // font units a glyph may sit off the unit's placement
    const sits = (pl, host, dx, dy) => Math.abs(pl.gx - host.gx - dx) <= TOL && Math.abs(host.gy - pl.gy - dy) <= TOL;
    function unitPlacement(name, host, members) {
      const u = units[name];
      return { key: name, unit: u, gx: host.gx, gy: host.gy, gap: host.gap, cluster: host.cluster, ce: host.ce,
               parts: u.pt.map(([k, dx, dy]) => ({ d: outlineOf(String(k)), dx, dy })), strokes: unitStrokes(name), members };
    }
    // placements (in writing order, each with cluster / ce: its syllable is text.slice(cluster,
    // ce)) -> the same with joined units in place of their glyphs
    function joinUnits(pls, text) {
      if (!pls.length || (!unitsByFirst.size && !Object.keys(units).length)) return pls;
      const out = [];
      for (let i = 0; i < pls.length;) {
        let j = i;
        while (j < pls.length && pls[j].cluster === pls[i].cluster) j++;
        const group = pls.slice(i, j), syl = text.slice(group[0].cluster, group[0].ce);
        i = j;
        if (apart.has(syl)) { out.push(...group); continue; }
        const su = units[syl];
        if (su && su.kd === 'syllable' && su.pt.length === group.length &&
            su.pt.every(([k, dx, dy], m) => String(k) === group[m].key && sits(group[m], group[0], dx, dy))) {
          out.push(unitPlacement(syl, group[0], group)); continue;
        }
        const used = new Set();
        group.forEach((pl, a) => {
          if (used.has(a)) return;
          for (const name of unitsByFirst.get(pl.key) || []) {
            const take = [];
            const ok = units[name].pt.slice(1).every(([k, dx, dy]) => {
              const b = group.findIndex((q, m) => m > a && !used.has(m) && !take.includes(m) && q.key === String(k) && sits(q, pl, dx, dy));
              if (b < 0) return false;
              take.push(b); return true;
            });
            if (ok) { take.forEach(b => used.add(b)); used.add(a); out.push(unitPlacement(name, pl, [a, ...take].map(m => group[m]))); return; }
          }
          out.push(pl);
        });
      }
      return out;
    }
    // where each glyph's syllable ends: the next cluster's start (clusters rise in reading order)
    function clusterEnds(glyphs, len) {
      const starts = [...new Set(glyphs.map(g => g.cluster))].sort((a, b) => a - b);
      const next = new Map();
      starts.forEach((c, i) => next.set(c, i + 1 < starts.length ? starts[i + 1] : len));
      return c => next.get(c);
    }

    // ---- layout: each paragraph shaped once, broken into lines between words ----
    // -> { lines: [{ y (baseline), placements }], width, height } in font units; a placement is
    // { key, d (outline), gx, gy (where the glyph's origin goes), strokes (null: fades in), gap }
    function layout(text, opts = {}) {
      const { hb, font } = HB;
      const maxW = opts.maxWidth || Infinity, lineH = opts.lineHeight || 2.1 * upem;
      const first = opts.firstBaseline !== undefined ? opts.firstBaseline : (lineH - asc - desc) / 2 + asc;
      const lines = [];
      let y = first, maxX = 0;
      String(text).replace(/\s+$/, '').split('\n').forEach(para => {
        const buffer = new hb.Buffer();
        buffer.addText(para);
        buffer.guessSegmentProperties();
        hb.shape(font, buffer);
        const glyphs = buffer.getGlyphInfosAndPositions();
        if (buffer.destroy) buffer.destroy();
        const endOf = clusterEnds(glyphs, para.length);
        // words: runs of glyphs between spaces
        const tokens = []; let word = null;
        glyphs.forEach(gl => {
          if (/\s/.test(para.charAt(gl.cluster))) { word = null; tokens.push({ space: true, adv: gl.xAdvance }); return; }
          if (!word) { word = { glyphs: [], width: 0 }; tokens.push(word); }
          word.glyphs.push(gl); word.width += gl.xAdvance;
        });
        let line = { y, placements: [] }, x = 0, pending = lines.length ? GAP.line : 0, prevCluster = null;
        lines.push(line);
        tokens.forEach(tk => {
          if (tk.space) { if (x > 0) x += tk.adv; pending = Math.max(pending, GAP.space); prevCluster = null; return; }
          if (x > 0 && x + tk.width > maxW) {
            maxX = Math.max(maxX, x); y += lineH; x = 0;
            line = { y, placements: [] }; lines.push(line); pending = GAP.line;
          }
          const word = [];
          tk.glyphs.forEach(gl => {
            const key = String(gl.codepoint), d = outlineOf(key);
            if (d) {
              const gap = Math.max(pending, prevCluster === null ? 0 : gl.cluster !== prevCluster ? GAP.cluster : GAP.glyph);
              word.push({ key, d, gx: x + gl.xOffset, gy: y - gl.yOffset, strokes: data.glyphs[key] ? chosenStrokes(key) : null, gap,
                          cluster: gl.cluster, ce: endOf(gl.cluster) });
              pending = 0; prevCluster = gl.cluster;
            }
            x += gl.xAdvance;
          });
          line.placements.push(...joinUnits(word, para));
        });
        maxX = Math.max(maxX, x); y += lineH;
      });
      // line i's box is [i * lineH, (i + 1) * lineH], its baseline first below its top
      return { lines, width: maxX, height: y - first, lineHeight: lineH, first };
    }

    // a placement's outline into parent: one path, or (a joined unit) a group of its glyphs' paths
    function outlineInto(parent, pl, cls) {
      if (!pl.parts) return el('path', { d: pl.d, class: cls }, parent);
      const g = el('g', { class: cls }, parent);
      pl.parts.forEach(pt => { if (pt.d) el('path', { d: pt.d, transform: `translate(${pt.dx},${pt.dy})` }, g); });
      return g;
    }

    // ---- font form's mask near junctions (2026-12-02, docs/CHANGES.md). The pen that uncovers the
    // font's ink is MASK_W stroke widths wide, so it catches ink where the centreline is not quite
    // centred and where the stroke swells; but passing a junction it would also uncover the crossing
    // line's ink beside it (A's bar as the legs are written). Within JUNCTION_R widths of a junction
    // (a node of 3+ lines) it is MASK_NARROW wide instead: the stroke's own band only. ----
    const MASK_W = 1.45, MASK_NARROW = 1.05, JUNCTION_R = 1.25;
    const junctionCache = new WeakMap();
    // a font-form stroke's free ends: the centreline stops short of the outline's tip (by about half a stroke
    // width, more at a blunt end), past what the mask's round end reaches, so the tip only came with the full
    // letters at the end (they "thickened"). A short piece of mask, END_CAP widths on along the line, shows it
    // when the pen gets there (a stroke's start or end, or where it turns back in a retrace). Only at a line's
    // own end (a node of one edge), not where it meets another (where ink must not come early)
    // A sharp corner of the line (a node in cn the pen turns at by SHARP_TIP or more, as at the foot of an n's stem)
    // has the same: its outline's point is past the mask's round join; a piece on out through the point, one straight
    // on the way the line came (CORNER_ON widths: the h's stem runs on 1.3 widths below where its centreline turns into
    // the arch) and a round patch CORNER_DISC widths in radius on the corner.
    const END_CAP = 0.5, CORNER_CAP = 0.8, CORNER_ON = 1.3, CORNER_DISC = 1.1, SHARP_TIP = 60, endCache = new WeakMap();
    function endsOf(g) {                       // a glyph's or unit's compact entry -> { ends: [[x, y]], corners: [[x, y]] }
      if (!g || !g.e || !g.nd) return { ends: [], corners: [] };
      if (!endCache.has(g)) {
        const deg = {};
        for (const id in g.e) { const [a, b] = g.e[id]; deg[a] = (deg[a] || 0) + 1; deg[b] = (deg[b] || 0) + 1; }
        endCache.set(g, { ends: Object.keys(deg).filter(n => deg[n] === 1 && g.nd[n]).map(n => g.nd[n]),
                          corners: (g.cn || []).filter(n => g.nd[n]).map(n => g.nd[n]) });
      }
      return endCache.get(g);
    }
    function junctionsOf(g) {                  // a glyph's or unit's compact entry -> [[x, y], ...]
      if (!g || !g.e || !g.nd) return [];
      if (!junctionCache.has(g)) {
        const deg = {};
        for (const id in g.e) { const [a, b] = g.e[id]; deg[a] = (deg[a] || 0) + 1; deg[b] = (deg[b] || 0) + 1; }
        junctionCache.set(g, Object.keys(deg).filter(n => deg[n] >= 3 && g.nd[n]).map(n => g.nd[n]));
      }
      return junctionCache.get(g);
    }
    // the stretches [a, b] of arc length along P (cumulative lengths c) that come within r of a junction
    function nearJunctions(P, c, J, r) {
      if (!J.length) return [];
      const out = [], step = r / 6;
      let open = null;
      const inside = q => J.some(j => Math.hypot(q[0] - j[0], q[1] - j[1]) < r);
      for (let i = 0; i + 1 < P.length; i++) {
        const L = c[i + 1] - c[i], n = Math.max(1, Math.ceil(L / step));
        for (let k = i ? 1 : 0; k <= n; k++) {
          const u = k / n, s = c[i] + u * L, q = [P[i][0] + u * (P[i + 1][0] - P[i][0]), P[i][1] + u * (P[i + 1][1] - P[i][1])];
          if (inside(q)) { if (open === null) open = s; } else if (open !== null) { out.push([open, s]); open = null; }
        }
      }
      if (open !== null) out.push([open, c[c.length - 1]]);
      return out;
    }
    // the polyline P between arc lengths a and b
    function subLine(P, c, a, b) {
      const out = [pointAt(P, c, a)];
      for (let i = 0; i < P.length; i++) if (c[i] > a && c[i] < b) out.push(P[i]);
      out.push(pointAt(P, c, b));
      return out;
    }

    // ---- the animation of some placements: a time -> drawing function. One mask line per pen
    // stroke; an attribute is only written when it changes (each write redraws that mask). ----
    // Free hand (hand.free): the model draws each glyph itself, as a pen line the glyph's stroke
    // width wide, over the font's faint outline (opts.ghost) if asked: within a glyph each stroke starts
    // where the pen got to plus the font's move to it (turned by the tilt); the slant leans it.
    // ---- the headline written apart (the hand's headline; data's hd, headline.py) ----
    // placements -> placements: each letter's strokes in parts, every part pointing to its letter (host: drawn into
    // its group, its outline and mask made once); a word's headline one placement of its own (heads: per stroke,
    // the letters it runs over), its pieces joined left to right where they meet (HEAD_JOIN widths)
    const HEAD_JOIN = 1.5;
    const hdCache = new Map();
    function hdOf(pl) {
      if (pl.unit || !pl.strokes) return null;
      const g = data.glyphs[pl.key];
      if (!g || !g.hd) return null;
      if (!hdCache.has(pl.key)) hdCache.set(pl.key, g.hd.map(list => list.length ? strokesFor(g, list) : []));
      return hdCache.get(pl.key);
    }
    function headOf(word) {
      const pieces = [];
      word.forEach(pl => {
        const g = !pl.unit && pl.strokes && data.glyphs[pl.key];
        if (!g || !g.hd || !g.hd[1].length) return;
        g.hd[1].forEach(st => pieces.push({ pl, w: g.w, P: strokePoints(g, st).map(([x, y]) => [pl.gx + x, pl.gy - y]) }));   // page units
      });
      if (!pieces.length) return null;
      pieces.sort((a, b) => a.P[0][0] - b.P[0][0]);
      const H = pieces[0].pl, w = pieces[0].w, lines = [];
      let cur = null;
      pieces.forEach(pc => {
        if (cur) {
          const end = cur.P[cur.P.length - 1], k = pc.P.findIndex(p => p[0] > end[0]);
          if (k < 0) { cur.hosts.add(pc.pl); return; }                    // within the line so far
          if (pc.P[k][0] - end[0] <= HEAD_JOIN * w && Math.abs(pc.P[k][1] - end[1]) <= HEAD_JOIN * w) {
            cur.P.push(...pc.P.slice(k)); cur.hosts.add(pc.pl); return;
          }
        }
        cur = { P: pc.P.slice(), hosts: new Set([pc.pl]) };
        lines.push(cur);
      });
      const local = P => P.map(([x, y]) => [x - H.gx, H.gy - y]);
      return { key: H.key, d: H.d, gx: H.gx, gy: H.gy, host: H, gap: GAP.glyph, head: true,
               strokes: lines.map(l => segmentStroke(local(l.P), w)), heads: lines.map(l => [...l.hosts]) };
    }
    function headlineOrder(pls, mode) {
      mode = Math.round(mode || 0);
      if (mode <= 0 || !pls.some(hdOf)) return pls;
      const part = (pl, strokes, gap) => Object.assign({}, pl, { strokes, host: pl, gap });
      if (mode === 1) return pls.map(pl => { const h = hdOf(pl); return h ? part(pl, [...h[0], ...h[1], ...h[2]], pl.gap) : pl; });
      const words = [];
      pls.forEach(pl => { if (!words.length || (pl.gap || 0) >= GAP.space) words.push([]); words[words.length - 1].push(pl); });
      const out = [];
      words.forEach(word => {
        const head = headOf(word);
        let first = true;
        const gapOf = pl => { const g = first ? pl.gap : Math.min(pl.gap || 0, GAP.cluster); first = false; return g; };
        if (head && mode === 3) { head.gap = word[0].gap; first = false; out.push(head); }
        word.forEach(pl => {
          const h = hdOf(pl);
          if (!h) { out.push(Object.assign({}, pl, { gap: gapOf(pl) })); return; }
          const strokes = mode === 3 ? [...h[0], ...h[2]] : h[0];
          if (strokes.length) out.push(part(pl, strokes, gapOf(pl)));
        });
        if (mode === 2) {
          if (head) out.push(head);
          word.forEach(pl => { const h = hdOf(pl); if (h && h[2].length) out.push(part(pl, h[2], 0)); });
        }
      });
      return out;
    }

    function reveal(parent, placements, opts = {}) {
      const strokes = [], fades = [], prims = [], groups = [], airs = [];
      const free = hand.free === true;
      placements = headlineOrder(placements, hand.headline);
      let t = 0, penAt = null;                 // where the pen last left the paper (this svg's units)
      let carry = null;                        // a hand variant's move to this letter from the last one (Hooks), begun there
      // each letter's group (its ghost; font form: its outline under a mask the strokes uncover), made when one of
      // its parts first comes (the headline written apart: a letter's parts are several placements, see headlineOrder)
      const made = new Map();
      const groupOf = h => {
        if (made.has(h)) return made.get(h);
        const grp = el('g', { transform: `translate(${h.gx},${h.gy}) scale(1,-1)` }, parent);
        if (opts.ghost) outlineInto(grp, h, opts.ghostClass || 'ikd-ghost');
        let mask = null;
        if (!free && h.strokes) {
          const id = 'ikd-mask-' + (++maskSeq);
          mask = el('mask', { id }, grp);
          const ink = outlineInto(grp, h, opts.inkClass || 'ikd-ink');
          ink.setAttribute('mask', `url(#${id})`);
          groups.push({ mask, ink });
        }
        const x = { grp, mask };
        made.set(h, x);
        return x;
      };
      placements.forEach((pl, pi) => {
        // this letter's hand: the hand's own settings for it, if it has any (letters)
        const name = pl.unit ? pl.unit.n : (data.glyphs[pl.key] || {}).n, lh = handStyle(letterStyle(hand, name));
        const tilt = (lh.tilt || 0) * Math.PI / 180, slant = lh.slant || 0;
        let pending = (pl.gap || 0) * lh.pauses;
        const { grp, mask } = groupOf(pl.host || pl);
        if (!pl.strokes) {
          const ink = el('path', { d: pl.d, class: opts.inkClass || 'ikd-ink', opacity: 0 }, grp);
          t += pending;
          fades.push({ ink, t0: t, T: GAP.fade, op: 0 }); t += GAP.fade;
          penAt = null;
          return;
        }
        const w = pl.unit ? pl.unit.w : data.glyphs[pl.key].w;
        // a hand variant: each stroke's line first, placed where its pen landed (airPlan: the font's move from the
        // last stroke's end, turned by tilt, plus Landing; a letter's first stroke at the font's start), then Hooks
        // between strokes, and on to the next letter of the word (the move begun here, ended there: carry)
        const pre = free ? [] : null, lead = carry;
        carry = null;
        if (free) {
          let fa = null, fo = null;
          pl.strokes.forEach((primList, i) => {
            const dot = primList.length === 1 && primList[0].dot, P0 = primList[0].points[0];
            const lastPr = primList[primList.length - 1], Pend = dot ? P0 : lastPr.points[lastPr.points.length - 1];
            const x = { dot };
            if (!dot) {
              const seed0 = (Math.round(pl.gx) * 73856093) ^ (Math.round(pl.gy) * 19349663) ^ (P0[0] * 83492791 | 0) ^ (P0[1] * 2654435761 | 0);
              x.m = motion(primList, w, lh, seed0);
            }
            x.O = P0;
            if (fa) {
              const dx = P0[0] - fo[0], dy = P0[1] - fo[1];
              x.plan = airPlan(fa, [fa[0] + dx * Math.cos(tilt) - dy * Math.sin(tilt), fa[1] + dx * Math.sin(tilt) + dy * Math.cos(tilt)], lh,
                               (Math.round(pl.gx) * 40503) ^ (Math.round(pl.gy) * 7919) ^ (i * 104729));
              x.O = x.plan.to;
            }
            x.raw = dot ? [x.O] : x.m.free.points().map(([px, py]) => [px + x.O[0], py + x.O[1]]);
            const e = x.plan ? x.plan.err : [0, 0], end = dot ? x.O : x.raw[x.raw.length - 1];
            fa = [end[0] - e[0], end[1] - e[1]]; fo = Pend;
            pre.push(x);
          });
          pre.forEach((x, i) => {
            if (x.dot) return;
            const next = pre[i + 1], dt = x.m.free.dt;
            if (x.plan && !pre[i - 1].dot) { x.raw = hookStart(x.raw, x.plan, dt); x.hs = x.plan.h > 0; }
            else if (!i && lead) { x.raw = hookStart(x.raw, lead, dt); x.plan = lead; x.hs = true; }
            if (next && next.plan && !next.dot) x.raw = hookEnd(x.raw, next.plan, dt);
            else if (!next && lh.hooks > 0) {        // the last stroke: on to the next letter of the word, if it follows at once
              const nx = placements[pi + 1], ns = nx && nx.strokes && nx.strokes[0];
              if (ns && !(ns.length === 1 && ns[0].dot) && nx.gy === pl.gy && (nx.gap || 0) <= GAP.cluster) {
                const q = ns[0].points[0], e = x.raw[x.raw.length - 1];
                carry = airPlan(e, [nx.gx - pl.gx + q[0], q[1]], lh, 0, false);
                x.raw = hookEnd(x.raw, carry, dt);
              }
            }
            x.hooked = true;
          });
        }
        pl.strokes.forEach((primList, si) => {
          if (primList.length === 1 && primList[0].dot) {       // a dot: a tap, a disc growing at its centre
            const R = primList[0].dot, c0 = primList[0].points[0];
            let D = c0;
            const x = pre && pre[si];
            if (x) { D = x.O; if (slant) D = lean(D, slant); }
            const from = [pl.gx + D[0], pl.gy - D[1]];
            if (penAt) {
              const air = airTime(Math.hypot(from[0] - penAt[0], from[1] - penAt[1]), lh), wait = Math.max(pending, air);
              airs.push({ a: penAt, b: from, t0: t + wait - air, T: air });
              t += wait;
            } else t += pending;
            pending = 0;
            const T = DOT_TIME * primTime(0, hand);
            // pinned: a growing disc in the mask shows the font's own dot; free hand: ink of its size
            const disc = free ? el('circle', { cx: D[0], cy: D[1], r: 0, fill: 'currentColor', class: 'ikd-hand', visibility: 'hidden' }, grp)
                              : el('circle', { cx: D[0], cy: D[1], r: 0, fill: '#fff', visibility: 'hidden' }, mask);
            const item = { dot: disc, R: free ? R : 1.3 * R + 0.2 * w, P: [D, D], c: [0, 0], total: 1, parts: [{ s0: 0, L: 1, down: false }],
                           m: { at: u => progress(u / T), T }, t0: t, t1: t + T, gx: pl.gx, gy: pl.gy, w, shown: 0, free: false, fontTotal: 1, name };
            strokes.push(item);
            prims.push({ item, k: 0, down: false });
            t += T;
            penAt = from;
            return;
          }
          const P = [], parts = [];
          let s0 = 0;
          primList.forEach(pr => {
            const L = cumLen(pr.points)[pr.points.length - 1];
            pr.points.forEach((p, j) => { if (j || !P.length) P.push(p); });
            parts.push({ s0, L, down: pr.down });
            s0 += L;
          });
          // free hand: the model's own line (glyph units); it starts at the font's start, or where the
          // pen got to plus the font's move to here
          let F = null, mFree = null;
          const x = pre && pre[si];
          if (x) {
            mFree = x.m;
            F = slant ? x.raw.map(q => lean(q, slant)) : x.raw;
          }
          const S0 = F ? F[0] : P[0];
          // to the start: the pen moves through the air, taking as long as the distance needs (at
          // least the pause asked for between glyphs and syllables)
          const from = [pl.gx + S0[0], pl.gy - S0[1]];
          if (penAt) {
            const air = x && x.hs ? x.plan.T : airTime(Math.hypot(from[0] - penAt[0], from[1] - penAt[1]), lh), wait = Math.max(pending, air);
            airs.push({ a: penAt, b: from, t0: t + wait - air, T: air });
            t += wait;
          } else t += pending;
          pending = 0;
          // the seed: where it is written, so the same text varies the same way every time
          const seed = (Math.round(pl.gx) * 73856093) ^ (Math.round(pl.gy) * 19349663) ^ (from[0] * 83492791 | 0) ^ (from[1] * 2654435761 | 0);
          const m = mFree || motion(primList, w, lh, seed), end = t + m.T;
          const Q = F || P, c = cumLen(Q), total = c[c.length - 1];
          const pen = free ? penOf(lh, w) : null;
          let nib = null;
          if (pen && pen.flat) {                  // a flat nib: its sweep, filled as the pen gets there, over a thin line
            const g2 = el('g', { class: 'ikd-hand', visibility: 'hidden' }, grp), pts = nibPts(Q, pen);
            nib = { g: g2, path: el('path', { d: '', fill: 'currentColor' }, g2), pen, pts, P: pts.map(x => x.p), j: 0, d: '' };
          }
          const line = free
            ? el('polyline', { points: ptsAttr(Q), fill: 'none', stroke: 'currentColor', 'stroke-width': nib ? pen.thin : pen.width, class: nib ? '' : 'ikd-hand',
                               'stroke-linecap': 'round', 'stroke-linejoin': 'round', visibility: nib ? 'inherit' : 'hidden' }, nib ? nib.g : grp)   // (the nib's line shows with its group: 'visible' would show it at once)
            : el('polyline', { points: ptsAttr(P), fill: 'none', stroke: '#fff', 'stroke-width': MASK_W * w,
                               'stroke-linecap': 'round', 'stroke-linejoin': 'round', visibility: 'hidden' }, mask);
          // font form passing a junction: the line above narrow over the whole stroke, and wide pieces
          // between the junctions (each grows as the pen passes it; its round ends = the pen there)
          // the word's headline (headlineOrder): the same line in the mask of every other letter it runs over
          let copies = null;
          if (!free && pl.heads) {
            copies = [];
            pl.heads[si].forEach(h => {
              const m = h !== pl.host && groupOf(h).mask;
              if (m) copies.push(el('polyline', { points: ptsAttr(P), transform: `translate(${pl.gx - h.gx},${h.gy - pl.gy})`, fill: 'none', stroke: '#fff',
                                                  'stroke-width': MASK_W * w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', visibility: 'hidden' }, m));
            });
          }
          let wide = null;
          if (!free && !pl.heads) {
            const near = nearJunctions(P, c, junctionsOf(pl.unit || data.glyphs[pl.key]), JUNCTION_R * w);
            if (near.length) {
              line.setAttribute('stroke-width', MASK_NARROW * w);
              wide = [];
              let a = 0;
              for (const [z0, z1] of near.concat([[total, total]])) {
                if (z0 > a + 1e-6) {
                  const pts = subLine(P, c, a, z0);
                  wide.push({ a, b: z0, L: z0 - a, shown: 0, el: el('polyline', { points: ptsAttr(pts), fill: 'none', stroke: '#fff', 'stroke-width': MASK_W * w,
                    'stroke-linecap': 'round', 'stroke-linejoin': 'round', visibility: 'hidden' }, mask) });
                }
                a = Math.max(a, z1);
              }
            }
          }
          // the free ends the stroke comes to (at its start or end, or turning back there in a retrace): each gets
          // a short piece of mask on past it, the way the line runs into it, shown when the pen has got there
          let caps = null;
          if (!free && P.length > 1) {
            caps = [];
            const EC = endsOf(pl.unit || data.glyphs[pl.key]);
            const along = (i, dir, back = 0.3) => {   // the unit direction from the line `back` widths away (dir: -1 before, +1 after) into P[i]
              let k = i; while (k + dir >= 0 && k + dir < P.length && Math.hypot(P[k][0] - P[i][0], P[k][1] - P[i][1]) < back * w) k += dir;
              const dx = P[i][0] - P[k][0], dy = P[i][1] - P[k][1], n = Math.hypot(dx, dy);
              return n < 1e-6 ? null : [dx / n, dy / n];
            };
            const capAt = (i, d, len = END_CAP) => caps.push({ s: c[i], el: el('polyline', { points: ptsAttr([P[i], [P[i][0] + d[0] * len * w, P[i][1] + d[1] * len * w]]),
              fill: 'none', stroke: '#fff', 'stroke-width': MASK_W * w, 'stroke-linecap': 'round', visibility: 'hidden' }, mask) });
            // sharp corners: out through the point (the way in, minus the way out)
            for (const e of EC.corners) {
              let i = -1, bd = Infinity;
              for (let k = 1; k < P.length - 1; k++) { const d = Math.hypot(P[k][0] - e[0], P[k][1] - e[1]); if (d < bd) { bd = d; i = k; } }
              if (i < 0 || bd > 0.5 * w) continue;
              const a = along(i, -1), b = along(i, 1);
              if (!a || !b) continue;
              const turn = Math.acos(Math.max(-1, Math.min(1, -(a[0] * b[0] + a[1] * b[1])))) * 180 / Math.PI;   // b points back: −b is the way out
              if (turn < SHARP_TIP) continue;
              const ox = a[0] + b[0], oy = a[1] + b[1], n = Math.hypot(ox, oy);
              capAt(i, n < 1e-6 ? a : [ox / n, oy / n], CORNER_CAP);
              const on = along(i, -1, 1.2) || a;      // straight on, the way the line came from 1.2 widths back (a foot below the corner, as an h's)
              capAt(i, on, CORNER_ON);
              // and a round patch on the corner (a foot that flares, as an h's where the arch rises), CORNER_DISC widths across each way
              caps.push({ s: c[i], el: el('polyline', { points: ptsAttr([P[i], P[i]]), fill: 'none', stroke: '#fff', 'stroke-width': 2 * CORNER_DISC * w,
                                                        'stroke-linecap': 'round', visibility: 'hidden' }, mask) });
            }
            for (const e of EC.ends) {
              let bi = -1, bd = Infinity;
              for (let i = 0; i < P.length; i++) { const d = Math.hypot(P[i][0] - e[0], P[i][1] - e[1]); if (d < bd) { bd = d; bi = i; } }
              if (bd > 0.5 * w) continue;
              // the way in: from the line 0.3 w back (before it, or after it at the stroke's start)
              const back = bi > 0 ? -1 : 1;
              let k = bi; while (k + back >= 0 && k + back < P.length && Math.hypot(P[k][0] - P[bi][0], P[k][1] - P[bi][1]) < 0.3 * w) k += back;
              const dx = P[bi][0] - P[k][0], dy = P[bi][1] - P[k][1], n = Math.hypot(dx, dy);
              if (n < 1e-6) continue;
              const tipPt = [P[bi][0] + dx / n * END_CAP * w, P[bi][1] + dy / n * END_CAP * w];
              caps.push({ s: c[bi], el: el('polyline', { points: ptsAttr([P[bi], tipPt]), fill: 'none', stroke: '#fff', 'stroke-width': MASK_W * w,
                                                         'stroke-linecap': 'round', visibility: 'hidden' }, mask) });
            }
            // the word's headline: the free ends of the other letters it runs over, each in its letter's mask
            if (pl.heads) pl.heads[si].forEach(h => {
              if (h === pl.host || !groupOf(h).mask) return;
              const ox = h.gx - pl.gx, oy = pl.gy - h.gy;
              for (const e of endsOf(data.glyphs[h.key]).ends) {
                const ex = e[0] + ox, ey = e[1] + oy;
                let bi = -1, bd = Infinity;
                for (let i = 0; i < P.length; i++) { const d = Math.hypot(P[i][0] - ex, P[i][1] - ey); if (d < bd) { bd = d; bi = i; } }
                if (bd > 0.5 * w) continue;
                const back = bi > 0 ? -1 : 1;
                let k = bi; while (k + back >= 0 && k + back < P.length && Math.hypot(P[k][0] - P[bi][0], P[k][1] - P[bi][1]) < 0.3 * w) k += back;
                const dx = P[bi][0] - P[k][0], dy = P[bi][1] - P[k][1], n = Math.hypot(dx, dy);
                if (n < 1e-6) continue;
                caps.push({ s: c[bi], el: el('polyline', { points: ptsAttr([e, [e[0] + dx / n * END_CAP * w, e[1] + dy / n * END_CAP * w]]), fill: 'none', stroke: '#fff',
                                                           'stroke-width': MASK_W * w, 'stroke-linecap': 'round', visibility: 'hidden' }, groupOf(h).mask) });
              }
            });
            if (!caps.length) caps = null;
          }
          const item = { line, copies, wide, nib, caps, P: Q, c, total, parts, m, t0: t, t1: end, gx: pl.gx, gy: pl.gy, w, shown: 0,
                         free: !!F, own: F ? m.at(m.T) : 0, fontTotal: s0, byTime: x && x.hooked && x.raw !== null && lh.hooks > 0 ? mFree.free.dt : 0, name };
          strokes.push(item);
          parts.forEach((pa, k) => prims.push({ item, k, down: pa.down }));
          t = end;
          penAt = [pl.gx + Q[Q.length - 1][0], pl.gy - Q[Q.length - 1][1]];
        });
      });
      // the pen's dot: at least as wide as twice the stroke it is on, so it stands out of the ink at
      // any size (opts.penR is the least, e.g. a couple of pixels for small text)
      const penMin = opts.penR || 0.03 * upem;
      const pen = el('circle', { r: penMin, class: opts.penClass || 'ikd-pen', visibility: 'hidden' }, parent);
      let penShown = false, penR = penMin, penAir = false;
      const penLift = up => { if (up !== penAir) { pen.setAttribute('opacity', up ? 0.35 : 1); penAir = up; } };
      function show(it, s) {
        if (it.dot) {                            // a dot: its disc, grown as far as the tap has got
          const f = Math.round(Math.max(0, Math.min(1, s / it.total)) * 40) / 40;
          if (f === it.shown) return;
          it.dot.setAttribute('visibility', f > 0 ? 'visible' : 'hidden');
          it.dot.setAttribute('r', f * it.R);
          it.shown = f;
          return;
        }
        const q = Math.min(it.total, Math.round(s * 2) / 2);
        if (q === it.shown) return;
        const vis = it.nib ? it.nib.g : it.line;
        if (it.caps) it.caps.forEach(cp => cp.el.setAttribute('visibility', q > 0 && q >= Math.min(cp.s, it.total - 0.5) ? 'visible' : 'hidden'));   // each free end as the pen gets there
        if (it.copies) it.copies.forEach(cp => {
          cp.setAttribute('visibility', q > 0 ? 'visible' : 'hidden');
          if (q > 0) cp.setAttribute('stroke-dasharray', q >= it.total - 0.5 ? 'none' : `${q} ${it.total + 1}`);
        });
        if (q <= 0) {
          vis.setAttribute('visibility', 'hidden');
          if (it.wide) it.wide.forEach(pc => { if (pc.shown > 0) { pc.el.setAttribute('visibility', 'hidden'); pc.shown = 0; } });
        } else {
          if (it.shown <= 0) vis.setAttribute('visibility', 'visible');
          it.line.setAttribute('stroke-dasharray', q >= it.total - 0.5 ? 'none' : `${q} ${it.total + 1}`);
          if (it.wide) for (const pc of it.wide) {
            const v = Math.max(0, Math.min(pc.L, q - pc.a));
            if (v === pc.shown) continue;
            if (v <= 0) pc.el.setAttribute('visibility', 'hidden');
            else {
              if (pc.shown <= 0) pc.el.setAttribute('visibility', 'visible');
              pc.el.setAttribute('stroke-dasharray', v >= pc.L - 0.5 ? 'none' : `${v} ${pc.L + 1}`);
            }
            pc.shown = v;
          }
          if (it.nib) {                          // the nib's sweep, as far as the pen has got
            const nb = it.nib;
            let j = nb.j;
            while (j + 1 < nb.pts.length && it.c[nb.pts[j + 1].i] <= q + 1e-6) j++;
            if (j > nb.j) { nb.d += nibQuads(nb.P, nb.j + 1, j, nb.pen); nb.path.setAttribute('d', nb.d); nb.j = j; }
          }
        }
        it.shown = q;
      }
      function movePen(it, s) {
        if (!it) { if (penShown) { pen.setAttribute('visibility', 'hidden'); penShown = false; } return; }
        const p = pointAt(it.P, it.c, s), r = Math.max(penMin, it.w || 0);
        if (r !== penR) { pen.setAttribute('r', r); penR = r; }
        pen.setAttribute('cx', it.gx + p[0]); pen.setAttribute('cy', it.gy - p[1]);
        penLift(false);
        if (!penShown) { pen.setAttribute('visibility', 'visible'); penShown = true; }
      }
      // the pen off the paper, on its way to the next stroke: fainter
      function airPen(a, elapsed) {
        const u = progress((elapsed - a.t0) / a.T);
        pen.setAttribute('cx', a.a[0] + u * (a.b[0] - a.a[0])); pen.setAttribute('cy', a.a[1] + u * (a.b[1] - a.a[1]));
        penLift(true);
        if (!penShown) { pen.setAttribute('visibility', 'visible'); penShown = true; }
      }
      function lengthAt(it, elapsed) {
        if (elapsed <= it.t0) return 0;
        if (elapsed >= it.t1) return it.total;
        if (it.byTime) { const u = Math.max(0, Math.min(it.c.length - 1, (elapsed - it.t0) / it.byTime)), k = Math.min(it.c.length - 2, Math.floor(u)); return it.c[k] + (u - k) * (it.c[k + 1] - it.c[k]); }   // with hooks: its points, one every dt ms
        if (it.free) return it.own > 0 ? it.total * Math.min(1, it.m.at(elapsed - it.t0) / it.own) : 0;   // its own line, slanted or not
        return Math.min(it.m.at(elapsed - it.t0), it.total);
      }
      function update(elapsed) {
        for (const f of fades) {
          const op = Math.round(Math.max(0, Math.min(1, (elapsed - f.t0) / f.T)) * 50) / 50;
          if (op !== f.op) { f.ink.setAttribute('opacity', op); f.op = op; }
        }
        let active = null, activeS = 0;
        for (const it of strokes) {
          const s = lengthAt(it, elapsed);
          show(it, s);
          if (elapsed > it.t0 && elapsed < it.t1) { active = it; activeS = s; }
        }
        const air = !active && airs.find(a => elapsed > a.t0 && elapsed < a.t0 + a.T);
        if (air) airPen(air, elapsed); else movePen(active, activeS);
      }
      // Step: everything up to the end of primitive stroke k
      function showUntil(k) {
        const target = prims[k];
        let after = false;
        for (const it of strokes) {
          if (it === target.item) { const pa = it.parts[target.k], s = it.free ? it.total * (pa.s0 + pa.L) / it.fontTotal : pa.s0 + pa.L; show(it, s); movePen(it, s); after = true; }
          else show(it, after ? 0 : it.total);
        }
        for (const f of fades) f.ink.setAttribute('opacity', 1);
      }
      // finished: plain ink, no masks left to redraw
      function settle() {
        groups.forEach(({ mask, ink }) => { ink.removeAttribute('mask'); mask.remove(); });
        strokes.forEach(it => { if (it.free || it.dot) show(it, it.total); });
        fades.forEach(f => f.ink.setAttribute('opacity', 1));
        pen.remove();
      }
      // Learn: when the pen gets to s along a stroke's drawn line, and where its parts (its up and down strokes) are on it
      function timeAt(it, s) {
        let lo = it.t0, hi = it.t1;
        for (let k = 0; k < 40 && hi - lo > 0.5; k++) { const mid = (lo + hi) / 2; if (lengthAt(it, mid) < s) lo = mid; else hi = mid; }
        return hi;
      }
      const partsOf = it => it.dot ? [{ s0: 0, s1: it.total }] : it.parts.map(pa => {
        const f = it.free ? it.total / it.fontTotal : 1;
        return { s0: pa.s0 * f, s1: Math.min(it.total, (pa.s0 + pa.L) * f) };
      });
      return { total: t, update, showUntil, settle, prims, pen, items: strokes, airs, timeAt, partsOf, pointOn: (it, s) => pointAt(it.P, it.c, s) };
    }

    // ---- a player: writes text into an svg, one line at a time (a line's animation is only
    // built when the pen gets there, and settled when it is done) ----
    function write(svg, text, opts = {}) {
      const player = { speed: opts.speed || 1, paused: false, stopped: false };
      let resolveDone;
      player.done = new Promise(r => { resolveDone = r; });
      let raf = 0;
      player.stop = () => { if (player.stopped) return; player.stopped = true; cancelAnimationFrame(raf); resolveDone(false); };
      player.pause = () => { player.paused = true; };
      player.resume = () => { player.paused = false; };
      ready().then(() => {
        if (player.stopped) return;
        const L = layout(text, opts), pad = opts.pad !== undefined ? opts.pad : 0.3 * upem;
        const W = isFinite(opts.maxWidth) && opts.fixedWidth ? opts.maxWidth : L.width;
        player.layout = L;
        svg.setAttribute('viewBox', `${-pad} 0 ${W + 2 * pad} ${L.height}`);
        if (opts.onLayout) opts.onLayout(L, W + 2 * pad);
        svg.textContent = '';
        if (opts.ghost !== false) {               // all of it faint first, so the reader sees what is coming
          const ghost = el('g', {}, svg);
          L.lines.forEach(ln => ln.placements.forEach(pl => {
            const g = el('g', { transform: `translate(${pl.gx},${pl.gy}) scale(1,-1)` }, ghost);
            outlineInto(g, pl, 'ikd-ghost');
          }));
        }
        const ink = el('g', {}, svg);
        const penR = opts.penR || 0.035 * upem;
        let li = -1, rv = null, elapsed = 0, last = null;
        const next = () => {
          if (rv) rv.settle();
          li++;
          while (li < L.lines.length && !L.lines[li].placements.length) li++;
          if (li >= L.lines.length) { rv = null; return false; }
          const at = ink.childNodes.length;
          rv = reveal(ink, L.lines[li].placements, { penR });
          elapsed = 0;
          if (opts.onLine) opts.onLine(L.lines[li], li, ink.childNodes[at]);
          return true;
        };
        player.rv = () => rv;
        if (!next()) { resolveDone(true); return; }
        const tick = now => {
          if (player.stopped) return;
          if (last !== null && !player.paused) elapsed += Math.min(now - last, 100) * player.speed;
          last = now;
          rv.update(elapsed);
          if (elapsed >= rv.total + 60 && !next()) { player.stopped = true; resolveDone(true); return; }
          raf = requestAnimationFrame(tick);
        };
        raf = requestAnimationFrame(tick);
      }).catch(err => { player.error = err; player.stopped = true; resolveDone(false); if (opts.onError) opts.onError(err); });
      return player;
    }

    // ---- toolbar: pause / stop / speed ----
    function toolbar(parent, player, opts = {}) {
      const bar = html('div', 'ikd-bar', parent);
      const btn = (text, title, fn, cls) => { const b = html('button', cls || '', bar, text); b.type = 'button'; if (title) b.title = title; b.addEventListener('click', fn); return b; };
      const pause = btn('Pause', 'Pause / resume', () => {
        const p = player.current();
        if (!p) return;
        if (p.paused) { p.resume(); pause.textContent = 'Pause'; } else { p.pause(); pause.textContent = 'Resume'; }
      });
      if (opts.again) btn('Again', 'Write it again', () => { pause.textContent = 'Pause'; opts.again(); });
      const speeds = SPEEDS.map(([label, v]) => {
        const b = btn(label, 'Speed', () => {
          player.speed = v; const p = player.current(); if (p) p.speed = v;
          speeds.forEach(x => x.classList.toggle('on', x === b));
        }, v === player.speed ? 'on' : '');
        return b;
      });
      const note = html('span', 'ikd-note', bar);
      if (opts.stopLabel !== false) btn(opts.stopLabel || 'Stop', opts.stopTitle || 'Stop writing', () => opts.stop(), 'ikd-close');
      return { bar, note, close: opts.stop, resetPause: () => { pause.textContent = 'Pause'; } };
    }

    // ---- in place: the element is hidden and the text written where it was, at its size ----
    let active = null;                          // one in-place player at a time
    function playOver(element, text, opts = {}) {
      if (active) active.close();
      const cs = getComputedStyle(opts.styleFrom || element), own = getComputedStyle(element);
      const fontPx = parseFloat(cs.fontSize) || 24;
      const lhPx = cs.lineHeight === 'normal' ? 1.6 * fontPx : parseFloat(cs.lineHeight);
      const k = fontPx / upem;                  // px per font unit
      const contentW = Math.max(60, element.clientWidth - parseFloat(own.paddingLeft) - parseFloat(own.paddingRight));
      const box = html('div', 'ikd-over');
      box.style.paddingLeft = own.paddingLeft; box.style.paddingRight = own.paddingRight;
      box.style.paddingTop = own.paddingTop; box.style.paddingBottom = own.paddingBottom;
      box.style.color = cs.color;
      const ctl = { speed: opts.speed || 1, cur: null, current: () => ctl.cur };
      const prevDisplay = element.style.display;
      let closed = false;
      const close = () => {
        if (closed) return; closed = true;
        if (ctl.cur) ctl.cur.stop();
        box.remove(); element.style.display = prevDisplay;
        if (active === handle) active = null;
        if (opts.onClose) opts.onClose();
      };
      const tb = toolbar(box, ctl, { stop: close, stopLabel: opts.stopLabel, again: () => start() });
      const svg = el('svg', { role: 'img', 'aria-label': 'The text being written' }, box);
      svg.style.width = contentW + 'px';
      element.parentNode.insertBefore(box, element);
      element.style.display = 'none';
      const pad = 0;
      let count = 0;
      function start() {
        if (ctl.cur) ctl.cur.stop();
        tb.resetPause();
        if (!hasScript(text)) { tb.note.textContent = 'Nothing in this script to write here.'; return; }
        tb.note.textContent = 'Loading…';
        const p = ctl.cur = write(svg, text, {
          maxWidth: contentW / k, fixedWidth: true, lineHeight: lhPx / k, pad, speed: ctl.speed, penR: Math.max(0.035 * upem, 2.2 / k),
          onLayout: (L) => {
            svg.style.height = (L.height * k) + 'px';
            count = L.lines.reduce((c, ln) => c + ln.placements.length, 0);
            tb.note.textContent = count ? '' : 'Nothing to write here.';
          },
          onLine: (ln, i, first) => {         // keep the line being written in view, unless the reader scrolled away
            if (opts.follow === false || !first) return;
            const r = first.getBoundingClientRect(), vh = window.innerHeight;
            if (r.bottom > vh - 8 && r.top < vh + 2 * lhPx) first.scrollIntoView({ block: 'center', behavior: 'smooth' });
          },
          onError: err => { tb.note.textContent = "Couldn't load the shaping engine: " + err.message; },
        });
        p.done.then(ok => { if (ok && ctl.cur === p && count) tb.note.textContent = 'Done.'; if (ok && ctl.cur === p && opts.closeWhenDone) setTimeout(() => { if (ctl.cur === p) close(); }, opts.closeWhenDone); });
      }
      start();
      const handle = { close, box, get player() { return ctl.cur; } };
      active = handle;
      return handle;
    }

    // ---- inline: the text written where the page shows it ----
    // The page's own text stays in place (same lines, size, labels). Every word to come is
    // shown faint, the word being written is hidden and drawn over by a small svg at exactly
    // its place on screen, and once written it is the page's text again. Faint / hidden go
    // through the CSS Custom Highlight API, so the page's DOM is not touched (one absolutely
    // placed layer is added to root while it plays).
    const HLR = typeof window !== 'undefined' && window.CSS && window.CSS.highlights;   // (CSS below is our style sheet)
    const HL = !!HLR && typeof Highlight !== 'undefined';
    const UNIT = 'td, th, li, p, div, .word';
    const range = (node, a, b) => { const r = document.createRange(); r.setStart(node, a); r.setEnd(node, b); return r; };
    const rectsOf = r => [...r.getClientRects()].filter(x => x.width > 0 || x.height > 0);
    // runs: maximal stretches of the script (no white space, nothing skipped in between, one
    // unit element) -> [{ pieces: [{ node, start, end }], text, el }]
    function textRuns(root, opts) {
      const skipSel = DROP_SEL + ', .ikd-layer' + (opts.exclude ? ', ' + opts.exclude : '');
      const unitSel = opts.unit || UNIT, okCache = new Map();
      const ok = p => {
        if (!okCache.has(p)) {
          let v = !p.closest(skipSel) && p.getClientRects().length > 0;
          if (v && opts.family) v = getComputedStyle(p).fontFamily.includes(opts.family);
          okCache.set(p, v);
        }
        return okCache.get(p);
      };
      const runs = [];
      let cur = null;
      // a run of other characters (punctuation in another font) is "plain": it just appears
      const end = () => { if (cur && (cur.plain || TIG.test(cur.text))) runs.push(cur); cur = null; };
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let n = tw.nextNode(); n; n = tw.nextNode()) {
        const p = n.parentElement, s = n.data;
        if (!p || !ok(p)) { if (/\S/.test(s)) end(); continue; }
        const unit = p.closest(unitSel);
        if (cur && cur.unit !== unit) end();
        let i = 0;
        for (const ch of s) {
          if (!/\s/.test(ch)) {
            const plain = !KEEP.test(ch);
            if (cur && cur.plain !== plain) end();
            if (!cur) cur = { unit, pieces: [], text: '', el: p, plain };
            const last = cur.pieces[cur.pieces.length - 1];
            if (last && last.node === n && last.end === i) last.end += ch.length;
            else cur.pieces.push({ node: n, start: i, end: i + ch.length });
            cur.text += ch;
          } else end();
          i += ch.length;
        }
      }
      end();
      return runs;
    }
    // a run as drawn: one segment per screen line it sits on (a long run without spaces can wrap)
    function segmentsOf(run) {
      if (run.plain) return [{ plain: true, pieces: run.pieces, text: run.text, ranges: run.pieces.map(pc => range(pc.node, pc.start, pc.end)) }];
      const rs = run.pieces.map(pc => rectsOf(range(pc.node, pc.start, pc.end)));
      const flat = rs.flat();
      if (!flat.length) return [];
      const top0 = flat[0].top, h = flat[0].height || 1;
      const seg = (pieces, text) => ({ pieces, text, unit: run.unit, ranges: pieces.map(pc => range(pc.node, pc.start, pc.end)) });
      if (flat.every(r => Math.abs(r.top - top0) < 2)) return [seg(run.pieces, run.text)];
      // wraps: split character by character on the line each one sits on
      const out = [];
      let cur = null, curTop = null;
      run.pieces.forEach(pc => {
        let i = pc.start;
        for (const ch of pc.node.data.slice(pc.start, pc.end)) {
          const r = rectsOf(range(pc.node, i, i + ch.length))[0];
          if (r && r.height && (curTop === null || Math.abs(r.top - curTop) >= 2)) {
            if (cur) out.push(seg(cur.pieces, cur.text));
            cur = { pieces: [], text: '' }; curTop = r.top;
          }
          if (!cur) cur = { pieces: [], text: '' };
          const last = cur.pieces[cur.pieces.length - 1];
          if (last && last.node === pc.node && last.end === i) last.end += ch.length;
          else cur.pieces.push({ node: pc.node, start: i, end: i + ch.length });
          cur.text += ch;
          i += ch.length;
        }
      });
      if (cur) out.push(seg(cur.pieces, cur.text));
      return out.filter(s => TIG.test(s.text));
    }
    // The text around a segment that the browser shapes together with it: inside the same inline
    // formatting box and unit, back to the start of the previous word and on to the end of the next
    // one. The font's spacing reaches across a space (after a protruding U the next word is pushed
    // right, the U gets room before a space), so a word shaped on its own would be drawn a few
    // pixels away from where the page shows it. Across a line break it depends: Chrome shapes the
    // paragraph first and reshapes a line's ends only up to where breaking is safe, so the player
    // tries the word with both neighbours, one, or none, and keeps the one as wide as the page's.
    function textAround(s, root, skipSel) {
      const first = s.pieces[0], last = s.pieces[s.pieces.length - 1];
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      const box = ifcOf(first.node);
      // chars in reading order away from the segment; false: stop (end of the neighbouring word,
      // a character in another font where the browser breaks its run, or 48 units)
      const side = (chars, put) => {
        for (const ch of chars) {
          const t = put('');
          if (/\s/.test(ch)) { if (/\S/.test(t) && /\s/.test(t)) return false; }
          else if (!KEEP.test(ch)) return false;
          put(ch);
          if (put('').length > 48) return false;
        }
        return true;
      };
      let after = '', before = '';
      const putA = ch => (after += ch), putB = ch => (before = ch + before);
      const go = (dir, node, from, put) => {
        const slice = dir > 0 ? node.data.slice(from) : node.data.slice(0, from);
        if (!slice.length) return true;
        const r = rectsOf(range(node, dir > 0 ? from : 0, dir > 0 ? node.data.length : from));
        if (!r.length) {
          // a space with no box is where a line was broken
          if (!/^\s+$/.test(slice)) return false;    // not drawn
          return side([' '], put);
        }
        const chars = [...slice];
        return side(dir > 0 ? chars : chars.reverse(), put);
      };
      const walk = (dir, start, from, put) => {
        if (!go(dir, start, from, put)) return;
        tw.currentNode = start;
        for (let n = dir > 0 ? tw.nextNode() : tw.previousNode(); n; n = dir > 0 ? tw.nextNode() : tw.previousNode()) {
          const p = n.parentElement;
          if (!p || (s.unit && !s.unit.contains(n))) return;
          if (p.closest(skipSel) || !n.data.length) continue;
          if (ifcOf(n) !== box) return;
          if (!go(dir, n, dir > 0 ? 0 : n.data.length, put)) return;
        }
      };
      walk(-1, first.node, first.start, putB);
      walk(1, last.node, last.end, putA);
      return { before, after };
    }
    const ifcCache = new WeakMap();
    function ifcOf(node) {
      let e = node.parentElement;
      const start = e;
      if (ifcCache.has(start)) return ifcCache.get(start);
      while (e && e.parentElement && getComputedStyle(e).display === 'inline') e = e.parentElement;
      ifcCache.set(start, e);
      return e;
    }
    // a segment shaped with its context: its placements (origin = where its first cluster starts,
    // baseline 0) and its advance
    function shapeInContext(before, text, after) {
      const { hb, font } = HB, buffer = new hb.Buffer();
      buffer.addText(before + text + after);
      buffer.guessSegmentProperties();
      hb.shape(font, buffer);
      const a = before.length, b = a + text.length, pls = [], all = before + text + after;
      let x = 0, x0 = null, width = 0, prevCluster = null;
      const glyphs = buffer.getGlyphInfosAndPositions(), endOf = clusterEnds(glyphs, all.length);
      glyphs.forEach(gl => {
        if (gl.cluster >= a && gl.cluster < b) {
          if (x0 === null) x0 = x;
          const key = String(gl.codepoint), d = outlineOf(key);
          if (d) {
            pls.push({ key, d, gx: x - x0 + gl.xOffset, gy: -gl.yOffset, strokes: data.glyphs[key] ? chosenStrokes(key) : null,
                       gap: prevCluster === null ? 0 : gl.cluster !== prevCluster ? GAP.cluster : GAP.glyph,
                       cluster: gl.cluster, ce: endOf(gl.cluster) });
            prevCluster = gl.cluster;
          }
          width += gl.xAdvance;
        }
        x += gl.xAdvance;
      });
      if (buffer.destroy) buffer.destroy();
      return { pls: joinUnits(pls, all), width };
    }
    // ---- the syllable under a point on the page: the word around the character there, shaped,
    // and the HarfBuzz cluster (syllable) holding that character -> { text, range } or null ----
    function caretAt(x, y) {
      if (document.caretPositionFromPoint) {
        const p = document.caretPositionFromPoint(x, y);
        return p && p.offsetNode ? [p.offsetNode, p.offset] : null;
      }
      if (document.caretRangeFromPoint) {
        const r = document.caretRangeFromPoint(x, y);
        return r ? [r.startContainer, r.startOffset] : null;
      }
      return null;
    }
    function syllableAt(x, y, opts = {}) {
      if (!HB) return null;
      const c = caretAt(x, y);
      if (!c || c[0].nodeType !== 3) return null;
      const [node, off] = c, el0 = node.parentElement;
      if (!el0 || el0.closest(DROP_SEL + ', .ikd-layer, .ikd-pop' + (opts.exclude ? ', ' + opts.exclude : ''))) return null;
      if (opts.within && !opts.within.contains(node)) return null;
      const data = node.data, cps = [];
      for (let i = 0; i < data.length;) { const ch = String.fromCodePoint(data.codePointAt(i)); cps.push({ i, ch }); i += ch.length; }
      const word = ch => !/\s/.test(ch) && KEEP.test(ch);
      // the character the point is on: the one after the caret, or before it, whose box holds x
      let k = cps.findIndex(q => q.i >= off);
      if (k < 0) k = cps.length;
      const holds = j => j >= 0 && j < cps.length && rectsOf(range(node, cps[j].i, cps[j].i + cps[j].ch.length)).some(r => x >= r.left - 1 && x <= r.right + 1 && y >= r.top - 1 && y <= r.bottom + 1);
      k = holds(k) ? k : holds(k - 1) ? k - 1 : -1;
      if (k < 0 || !word(cps[k].ch)) return null;
      let a = k, b = k;
      while (a > 0 && word(cps[a - 1].ch)) a--;
      while (b + 1 < cps.length && word(cps[b + 1].ch)) b++;
      const w0 = cps[a].i, w1 = cps[b].i + cps[b].ch.length, text = data.slice(w0, w1);
      if (!TIG.test(text)) return null;
      const { hb, font } = HB, buffer = new hb.Buffer();
      buffer.addText(text); buffer.guessSegmentProperties(); hb.shape(font, buffer);
      const starts = [...new Set(buffer.getGlyphInfosAndPositions().map(g => g.cluster))].sort((p, q) => p - q);
      if (buffer.destroy) buffer.destroy();
      const rel = cps[k].i - w0;
      let cs = 0;
      starts.forEach(v => { if (v <= rel) cs = v; });
      const ce = starts.find(v => v > cs);
      const end = ce === undefined ? text.length : ce;
      return { text: text.slice(cs, end), range: range(node, w0 + cs, w0 + end), node, start: w0 + cs, end: w0 + end };
    }
    // ---- the text shown in the hand (still): each word drawn as the hand writes it, finished, in
    // place of the font; the text itself stays underneath, invisible (select, copy, search and screen
    // readers still have it). Redrawn when the page's layout changes. With a hand variant this is the
    // hand's own letters (over the font's faint outline, guide "font"); else the font's outlines along
    // the path, i.e. the font. The drawing is done a few words at a time (the page stays usable), the
    // words on screen first, each word changing as it is ready; a hand's drawings are kept (the last
    // few hands), so going back to one is quick. Called again for the same root (another hand), the
    // view is redrawn in place, word by word.
    //   showHand(root, opts) -> { remove(), refresh(), update(opts), whenDone(fn) }
    //   opts: exclude, unit, family (as playInline); guide ("font" | "hand" | "off"); faint (drawn
    //   faint: the guide of a writing); own (not the root's view: kept apart from showHand / hideHand);
    //   onProgress(done, total); onDone()
    const handViews = new Map();
    const HAND_CACHE = new Map();               // a hand -> Map(word in context -> its drawing)
    const SHAPES = new Map();                   // word, context and width -> the shaping that fits
    const inLayer = n => { const e = n && (n.nodeType === 1 ? n : n.parentElement); return !!e && !!e.closest('.ikd-layer'); };
    const isLayer = n => n.nodeType === 1 && n.classList.contains('ikd-layer');
    // a change only in our own layers (a still view, a writing): not the page's
    const layerOnly = r => inLayer(r.target) ||
      (r.type === 'childList' && r.addedNodes.length + r.removedNodes.length > 0 && [...r.addedNodes, ...r.removedNodes].every(isLayer));
    const guideOf = o => (o.guide === 'off' || o.guide === 'hand' ? o.guide : 'font');
    // the shaping of a segment that matches the page's width (with the text around it, or without)
    function fitShape(s, root, skipSel, wPage, k) {
      const ctx = textAround(s, root, skipSel);
      const key = ctx.before + '\u0001' + s.text + '\u0001' + ctx.after + '\u0001' + Math.round(wPage / k);
      if (SHAPES.has(key)) return SHAPES.get(key);
      let shaped = null, used = ['', ''];
      for (const [b, a] of [[ctx.before, ctx.after], ['', ctx.after], [ctx.before, ''], ['', '']]) {
        const sh = shapeInContext(b, s.text, a);
        if (!shaped) { shaped = sh; used = [b, a]; }
        if (Math.abs(sh.width * k - wPage) < 0.75) { shaped = sh; used = [b, a]; break; }
      }
      if (SHAPES.size > 20000) SHAPES.clear();
      const out = { shaped, key: used[0] + '\u0001' + s.text + '\u0001' + used[1] };
      SHAPES.set(key, out);
      return out;
    }
    function showHand(root, opts = {}) {
      if (!opts.own && handViews.has(root)) { const v = handViews.get(root); v.update(opts); return v; }
      const layer = html('div', 'ikd-layer ikd-handview');
      if (opts.faint) layer.style.opacity = '0.16';
      const prevPos = root.style.position;
      if (getComputedStyle(root).position === 'static') root.style.position = 'relative';
      root.appendChild(layer);
      const hl = HL ? new Highlight() : null, hiddenEls = [];
      const hideName = 'ikd-hand-' + (++maskSeq);
      const style = html('style', '', document.head);
      style.textContent = `::highlight(${hideName}) { color: transparent; }`;
      if (hl) HLR.set(hideName, hl);
      let done = false, t = 0, gen = 0;
      const nodes = [];                          // each segment's drawing, in the page's order
      const waiting = [];                        // whenDone: called once, when a drawing is complete
      const view = { remove, refresh: () => schedule(0), update(o) { opts = o || {}; layer.style.opacity = opts.faint ? '0.16' : ''; schedule(0); },
                     whenDone(fn) { waiting.push(fn); } };
      if (!opts.own) handViews.set(root, view);
      function hide(s) {
        if (hl) { s.ranges.forEach(x => hl.add(x)); return; }
        s.pieces.forEach(pc => { const p = pc.node.parentElement; if (!hiddenEls.some(h => h[0] === p)) { hiddenEls.push([p, p.style.color]); p.style.color = 'transparent'; } });
      }
      const progress = (n, total) => { if (opts.onProgress) opts.onProgress(n, total); };
      async function draw() {
        if (done) return;
        const my = ++gen, live = () => !done && my === gen;
        await ready();
        if (!live()) return;
        // a page that rebuilds its content (e.g. a live preview) takes the layer out with it
        if (!root.contains(layer)) { if (getComputedStyle(root).position === 'static') root.style.position = 'relative'; root.appendChild(layer); }
        // a part of the page not shown (a hidden tab): nothing to draw; it is drawn when it shows
        // (its size changes)
        if (!root.getClientRects().length) { while (nodes.length) { const x = nodes.pop(); if (x) x.remove(); } progress(0, 0); finished(); return; }
        const skipSel = DROP_SEL + ', .ikd-layer' + (opts.exclude ? ', ' + opts.exclude : '');
        const free = hand.free === true, ghost = free && guideOf(opts) === 'font' && !opts.faint;
        // a hand variant's drawings are kept per hand (a font-form one has masks with ids: not cloned)
        let cache = null;
        if (free) {
          const hk = JSON.stringify(hand) + '|' + ghost;
          cache = HAND_CACHE.get(hk) || new Map();
          HAND_CACHE.delete(hk); HAND_CACHE.set(hk, cache);
          while (HAND_CACHE.size > 4) HAND_CACHE.delete(HAND_CACHE.keys().next().value);
        }
        // measure everything first (no layout between drawings), then draw
        const segs = [], css = new Map(), o = layer.getBoundingClientRect();
        textRuns(root, opts).filter(r => !r.plain).forEach(run => segmentsOf(run).forEach(sg => {
          if (sg.plain) return;
          sg.ranges = sg.pieces.map(pc => range(pc.node, pc.start, pc.end));
          const rects = sg.ranges.flatMap(rectsOf);
          if (!rects.length) return;
          const el0 = sg.pieces[0].node.parentElement;
          if (!css.has(el0)) { const cs = getComputedStyle(el0); css.set(el0, { k: (parseFloat(cs.fontSize) || 16) / upem, color: cs.color }); }
          let lo = Infinity, hi = -Infinity;
          rects.forEach(x => { lo = Math.min(lo, x.left); hi = Math.max(hi, x.right); });
          const r = rectsOf(sg.ranges[0])[0];
          Object.assign(sg, css.get(el0), { wPage: hi - lo, x: r.left - o.left, y: r.top + r.height * asc / (asc + desc) - o.top,
                                            seen: r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth });
          segs.push(sg);
        }));
        while (nodes.length > segs.length) { const x = nodes.pop(); if (x) x.remove(); }
        const order = segs.map((sg, i) => [sg, i]);
        order.sort((p, q) => (q[0].seen - p[0].seen) || (p[1] - q[1]));    // the words on screen first
        const total = segs.length;
        let n = 0, slice = performance.now();
        progress(0, total);
        for (const [sg, i] of order) {
          if (!live()) return;
          const { shaped, key } = fitShape(sg, root, skipSel, sg.wPage, sg.k);
          let svg = null;
          if (shaped && shaped.pls.length) {
            svg = el('svg', { width: 1, height: 1, 'aria-hidden': 'true' });
            svg.style.cssText = `position:absolute;left:${sg.x}px;top:${sg.y}px;overflow:visible;color:${sg.color}`;
            const g = el('g', { transform: `scale(${sg.k})` }, svg);
            const kept = cache && cache.get(key);
            if (kept) g.appendChild(kept.cloneNode(true));
            else {
              const inner = el('g', {}, g);
              shaped.pls[0].gap = 0;
              const rv = reveal(inner, shaped.pls, { ghost });
              rv.update(rv.total + 1); rv.settle();
              if (cache) cache.set(key, inner.cloneNode(true));
            }
          }
          const old = nodes[i];
          if (svg) { if (old) old.replaceWith(svg); else layer.appendChild(svg); hide(sg); }
          else if (old) old.remove();
          nodes[i] = svg;
          n++;
          if (performance.now() - slice > 12) {        // let the page breathe
            progress(n, total);
            await new Promise(res => setTimeout(res, 0));
            slice = performance.now();
          }
        }
        if (!live()) return;
        // the text hidden is exactly what is drawn now
        if (hl) { hl.clear(); segs.forEach((sg, i) => { if (nodes[i]) sg.ranges.forEach(x => hl.add(x)); }); }
        progress(total, total);
        finished();
      }
      function finished() { if (opts.onDone) opts.onDone(view); waiting.splice(0).forEach(fn => fn(view)); }
      function schedule(ms) { clearTimeout(t); t = setTimeout(draw, ms); }
      let size = '';                             // (the first report is the size it has now)
      const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(es => {
        const r = es[es.length - 1].contentRect, sz = Math.round(r.width) + 'x' + Math.round(r.height);
        if (sz !== size) { if (size) schedule(150); size = sz; }
      }) : null;
      if (ro) ro.observe(root);
      // (changes in parts not written, e.g. the controls' own labels, don't redraw it)
      const elOf = n => (n.nodeType === 1 ? n : n.parentElement);
      const mo = new MutationObserver(recs => {
        if (!recs.every(r => layerOnly(r) || (r.target !== root && opts.exclude && elOf(r.target) && elOf(r.target).closest(opts.exclude)))) schedule(150);
      });
      mo.observe(root, { childList: true, subtree: true, characterData: true });
      function remove() {
        if (done) return;
        done = true; gen++;
        waiting.splice(0).forEach(fn => fn(null));
        clearTimeout(t);
        if (ro) ro.disconnect();
        mo.disconnect();
        if (hl) HLR.delete(hideName);
        while (hiddenEls.length) { const [p, c] = hiddenEls.pop(); p.style.color = c; }
        style.remove(); layer.remove();
        root.style.position = prevPos;
        if (handViews.get(root) === view) handViews.delete(root);
      }
      draw();
      return view;
    }
    const hideHand = root => { if (handViews.has(root)) handViews.get(root).remove(); };

    // ---- a letter's plan, still (<anulekha-teach> before and after it is written): the letter faint (drawn: written), its parts
    // numbered with arrows and the dotted pen lifts (planOf), all shown; the text underneath invisible. Redrawn when its size
    // changes. -> { remove() }
    // opts: drawn (as written, after Play), hidden (nothing shown: the geometry only, for practice from memory),
    // onDraw(parts, strokes). -> { remove, refresh, strokes(), marks(), layer }: strokes() = the pen strokes in page (client)
    // coordinates, in writing order: [{ pts, c (lengths along), total, w (stroke width), dot, R, bounds (where its parts
    // meet, along it), nums (its parts' numbers), pen (its number in its letter), name, letter }]; marks() = each part's mark
    // { mk, air, stroke, num, pen } in order
    function plan(root, opts = {}) {
      const layer = html('div', 'ikd-layer ikd-planview');
      if (opts.hidden) layer.style.visibility = 'hidden';
      const segs = [];
      const prevPos = root.style.position;
      if (getComputedStyle(root).position === 'static') root.style.position = 'relative';
      root.appendChild(layer);
      const hl = HL ? new Highlight() : null, name = 'ikd-plan-' + (++maskSeq), style = html('style', '', document.head);
      style.textContent = `::highlight(${name}) { color: transparent; }`;
      if (hl) HLR.set(name, hl);
      let done = false, t = 0, gen = 0;
      const skipSel = DROP_SEL + ', .ikd-layer' + (opts.exclude ? ', ' + opts.exclude : '');
      async function draw() {
        const my = ++gen;
        await ready();
        if (done || my !== gen) return;
        layer.textContent = ''; if (hl) hl.clear(); segs.length = 0;
        const o = layer.getBoundingClientRect();
        let parts = 0, strokes = 0;
        textRuns(root, opts).filter(r => !r.plain).forEach(run => segmentsOf(run).forEach(sg => {
          if (sg.plain) return;
          sg.ranges = sg.pieces.map(pc => range(pc.node, pc.start, pc.end));
          const rects = sg.ranges.flatMap(rectsOf);
          if (!rects.length) return;
          const el0 = sg.pieces[0].node.parentElement, cs = getComputedStyle(el0), k = (parseFloat(cs.fontSize) || 16) / upem;
          const lo = Math.min(...rects.map(x => x.left)), hi = Math.max(...rects.map(x => x.right)), r0 = rectsOf(sg.ranges[0])[0];
          const { shaped } = fitShape(sg, root, skipSel, hi - lo, k);
          if (!shaped || !shaped.pls.length) return;
          const svg = el('svg', { width: 1, height: 1, 'aria-hidden': 'true' }, layer);
          svg.style.cssText = `position:absolute;left:${r0.left - o.left}px;top:${r0.top + r0.height * asc / (asc + desc) - o.top}px;overflow:visible;color:${cs.color}`;
          const g = el('g', { transform: `scale(${k})` }, svg);
          shaped.pls[0].gap = 0;
          const rv = reveal(g, shaped.pls, { ghost: !opts.drawn });
          if (opts.drawn) { rv.update(rv.total + 1); rv.settle(); } else { rv.update(0); rv.pen.remove(); }
          const P = planOf(g, rv, k);
          parts += P.parts; strokes += P.pens;
          P.marks.classList.add('all');
          P.els.forEach(x => { x.mk.setAttribute('visibility', 'visible'); if (x.air) x.air.setAttribute('visibility', 'visible'); });
          segs.push({ g, P });
          if (hl) sg.ranges.forEach(x => hl.add(x));
        }));
        if (opts.onDraw) opts.onDraw(parts, strokes);   // how many parts the plan marks, and pen strokes it numbers
      }
      const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => { clearTimeout(t); t = setTimeout(draw, 120); }) : null;
      if (ro) ro.observe(root);
      function remove() {
        if (done) return;
        done = true; gen++; clearTimeout(t);
        if (ro) ro.disconnect();
        if (hl) HLR.delete(name);
        style.remove(); layer.remove(); root.style.position = prevPos;
      }
      function strokes() {
        const out = [];
        segs.forEach(({ g, P }, si) => {
          const m = g.getScreenCTM();
          if (!m) return;
          const sc = Math.hypot(m.a, m.b), map = (it, p) => { const x = it.gx + p[0], y = it.gy - p[1]; return [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]; };
          const items = [];
          P.steps.forEach(st => {
            let o = items.find(x => x.it === st.it);
            if (!o) items.push(o = { it: st.it, bounds: [], nums: [], li: st.li, pen: st.pen });
            if (!st.first) o.bounds.push(st.s0 * sc);
            o.nums.push(st.num);
          });
          items.forEach(({ it, bounds, nums, li, pen }) => out.push({ pts: it.P.map(p => map(it, p)), c: it.c.map(x => x * sc), total: it.total * sc,
            w: it.w * sc, dot: !!it.dot, R: (it.R || 0) * sc, bounds, nums, pen, name: it.name, letter: si + ':' + li }));
        });
        return out;
      }
      function marks() {
        const out = [];
        let n = -1, prev = null;                 // the stroke each mark belongs to: its index in strokes()
        segs.forEach(({ P }) => P.steps.forEach((st, i) => {
          if (st.it !== prev) { n++; prev = st.it; }
          out.push({ mk: P.els[i].mk, air: P.els[i].air, stroke: n, num: st.num, pen: st.pen, group: P.marks });
        }));
        return out;
      }
      draw();
      return { remove, refresh: draw, strokes, marks, layer, ready: () => new Promise(res => { const t0 = Date.now(); (function wait() { if (segs.length || done || Date.now() - t0 > 8000) res(); else setTimeout(wait, 30); })(); }) };
    }
    // the font's lines for a ruled guide (<anulekha-teach lines>): ascender, letter height, baseline, descender, in font
    // units. The letter height: the median top of the letters with pen paths in the block of 128 of text's first character
    // (a Tamil font's Latin capitals would put it too high for Tamil), else of all of them
    const ruled = {};
    function lines(text) {
      const c = text ? text.codePointAt(0) >> 7 : -1;
      if (!ruled[c]) {
        const all = Object.values(data.glyphs).filter(g => g.cp && g.p && g.b);
        const mine = all.filter(g => [].concat(g.cp).some(x => x >> 7 === c));
        const tops = (mine.length >= 5 ? mine : all).map(g => g.b[3]).sort((a, b) => a - b);
        ruled[c] = { upem, asc, desc, height: tops.length ? tops[tops.length >> 1] : 0.5 * upem };
      }
      return ruled[c];
    }

    let inline = null;                          // one inline player at a time
    // A letter's plan, as a copybook shows it (Learn, <anulekha-teach>): each stroke cut into its parts (its up and down
    // strokes, the analysis's primitives; one under PART_MIN widths joins the one before), numbered through the letter where
    // they start, with an arrow along each, and a dotted line for each pen lift. g: the svg group the reveal rv was drawn in,
    // at scale k (px per font unit). -> { steps: [{ it, li, num, first, s0, tEnd }], els: [{ mk, air }], letters, per, marks }
    const PART_MIN = 0.8, SUB_RING = 0.42;      // SUB_RING: a later part's ring, × a stroke's number ring
    function planOf(g, rv, k) {
      const items = rv.items.slice().sort((a, b) => a.t0 - b.t0), keys = [], steps = [];
      const r = Math.max(9 / k, 0.06 * upem), marks = el('g', { class: 'ikd-learn' }, g);
      const P = (it, p) => [it.gx + p[0], it.gy - p[1]];
      let count = 0, pens = 0;                   // parts and pen strokes, counted through the syllable (its glyphs one after the other)
      items.forEach((it, si) => {
        const key = it.gx + ',' + it.gy;
        let li = keys.indexOf(key); if (li < 0) { keys.push(key); li = keys.length - 1; }
        const parts = [];
        rv.partsOf(it).forEach(pa => {
          if (parts.length && pa.s1 - pa.s0 < PART_MIN * it.w) parts[parts.length - 1].s1 = pa.s1;
          else if (!parts.length || pa.s1 - pa.s0 >= 1e-6) parts.push(Object.assign({}, pa));
        });
        if (parts.length > 1 && parts[0].s1 - parts[0].s0 < PART_MIN * it.w) { parts[1].s0 = parts[0].s0; parts.shift(); }
        pens++;
        parts.forEach((pa, pi) => {
          count++;
          steps.push({ it, li, num: count, pen: pens, first: pi === 0, s0: pa.s0, s1: pa.s1, tEnd: pi === parts.length - 1 ? it.t1 : rv.timeAt(it, pa.s1) });
        });
      });
      // each pen stroke: a hollow ring with its number on the line where it starts; each later part of it (where the pen turns
      // up or down) a small ring without a number; each a chevron on the line after it pointing the way to go. A ring that would cover an earlier one of its letter (a part starting where the one before ended) slides along
      // its own line until clear, so every number shows in the plan
      const ringAt = (it, s) => P(it, rv.pointOn(it, Math.max(0, Math.min(it.total, s))));
      const geo = [];
      steps.forEach((st, i) => {
        const it = st.it, w = !st.first ? SUB_RING * r : st.pen > 9 ? 1.35 * r : r;
        let s0 = st.s0, c = ringAt(it, s0);
        const clash = q => geo.some((x, j) => steps[j].li === st.li && Math.hypot(x.c[0] - q[0], x.c[1] - q[1]) < x.w + w + 0.15 * r);
        if (!it.dot) for (let t = 0; t < 40 && clash(c) && s0 + 0.25 * r < st.s1 - 2.5 * r; t++) { s0 += 0.25 * r; c = ringAt(it, s0); }
        // the chevron: just past the ring, turned along the line there
        const sc = Math.min(st.s1, s0 + w + 1.0 * r), q = ringAt(it, sc), q2 = ringAt(it, Math.min(it.total, sc + 0.5 * r)), q1 = ringAt(it, sc - 0.5 * r);
        const n = Math.hypot(q2[0] - q1[0], q2[1] - q1[1]), d = n > 1e-6 ? [(q2[0] - q1[0]) / n, (q2[1] - q1[1]) / n] : [1, 0];
        geo.push({ c, w, q, d });
      });
      const els = steps.map((st, i) => {
        const it = st.it, { c, w, q, d } = geo[i];
        const mk = el('g', { class: 'mk', visibility: 'hidden' }, marks);
        if (!st.first) el('circle', { class: 'ring sub', cx: c[0], cy: c[1], r: w, 'stroke-width': 0.14 * r }, mk);
        else {
          if (w > r) el('rect', { class: 'ring', x: c[0] - w, y: c[1] - r, width: 2 * w, height: 2 * r, rx: r, 'stroke-width': 0.14 * r }, mk);
          else el('circle', { class: 'ring', cx: c[0], cy: c[1], r, 'stroke-width': 0.14 * r }, mk);
          const tx = el('text', { x: c[0], y: c[1], 'font-size': 1.15 * r }, mk); tx.textContent = st.pen;
        }
        if (!it.dot) {
          const h = 0.7 * r, o = 0.55 * h, nx = -d[1], ny = d[0], tip = [q[0] + d[0] * 0.5 * h, q[1] + d[1] * 0.5 * h];
          el('path', { class: 'chev', 'stroke-width': 0.22 * r,
            d: `M${tip[0] - d[0] * h + nx * o},${tip[1] - d[1] * h + ny * o}L${tip[0]},${tip[1]}L${tip[0] - d[0] * h - nx * o},${tip[1] - d[1] * h - ny * o}` }, mk);
        }
        let air = null;
        if (st.first && i) {                 // the way through the air from the stroke before (a pen lift), to the ring's edge
          const e = steps[i - 1].it, from = P(e, e.P[e.P.length - 1]), dx = c[0] - from[0], dy = c[1] - from[1], dd = Math.hypot(dx, dy);
          if (dd > 1.2 * r) {
            const to = [c[0] - dx / dd * w * 1.05, c[1] - dy / dd * w * 1.05];
            air = el('path', { class: 'air', d: `M${from[0]},${from[1]}L${to[0]},${to[1]}`, 'stroke-width': 0.3 * r, 'stroke-dasharray': `${0.45 * r} ${0.85 * r}`, visibility: 'hidden' }, marks);
          }
        }
        return { mk, air };
      });
      return { steps, els, letters: keys.length, parts: count, pens, marks };
    }
    function playInline(root, opts = {}) {
      if (inline) inline.stop();
      hideHand(root);                            // the still hand makes way for the writing
      if (active) active.close();
      closePopover();
      const player = { speed: opts.speed || 1, paused: false, stopped: false,
                       stats: { runs: 0, segments: 0, written: 0, off: [] } };
      let resolveDone;
      player.done = new Promise(r => { resolveDone = r; });
      const layer = html('div', 'ikd-layer');
      const skipSel = DROP_SEL + ', .ikd-layer' + (opts.exclude ? ', ' + opts.exclude : '');
      const prevPos = root.style.position;
      if (getComputedStyle(root).position === 'static') root.style.position = 'relative';
      root.appendChild(layer);
      const runs = textRuns(root, opts);
      player.stats.runs = runs.filter(r => !r.plain).length;
      // faint / hidden
      const wait = HL ? new Highlight() : null, now = HL ? new Highlight() : null;
      const col = getComputedStyle(runs.length ? runs[0].el : root).color;
      const m = /rgba?\(([^)]+)\)/.exec(col), rgb = m ? m[1].split(',').slice(0, 3).join(',') : '0,0,0';
      // the guide (opts.guide): what shows of the words to come, and under the word being written.
      // font: the font, faint; hand: the hand's own line, faint (a hand variant; in font form that is
      // the font); off: nothing. A hand variant's written words stay in the hand until the end.
      const free = hand.free === true, kept = [], guide = guideOf(opts);
      const fontGuide = guide === 'font' || (guide === 'hand' && !free);
      const guideView = free && guide === 'hand' ? showHand(root, Object.assign({}, opts, { faint: true, own: true, onProgress: null, onDone: null })) : null;
      const style = html('style', '', document.head);
      style.textContent = `::highlight(ikd-wait) { color: ${fontGuide ? `rgba(${rgb},0.16)` : 'transparent'}; } ::highlight(ikd-now) { color: transparent; }`;
      if (HL) {
        runs.forEach(r => { r.ranges = r.pieces.map(pc => range(pc.node, pc.start, pc.end)); r.ranges.forEach(x => wait.add(x)); });
        HLR.set('ikd-wait', wait); HLR.set('ikd-now', now);
      }
      const hidden = [];                        // without the Highlight API: hide the element instead
      const hide = s => {
        if (HL) { s.ranges.forEach(x => { wait.delete(x); now.add(x); }); return; }
        s.pieces.forEach(pc => { const p = pc.node.parentElement; if (!hidden.some(h => h[0] === p)) { hidden.push([p, p.style.color]); p.style.color = 'transparent'; } });
      };
      const unhide = s => {
        if (HL) { s.ranges.forEach(x => now.delete(x)); return; }
        while (hidden.length) { const [p, c] = hidden.pop(); p.style.color = c; }
      };
      let raf = 0, ri = -1, segs = [], si = 0, cur = null, elapsed = 0, last = null, prevY = null, prevSeen = true;
      // Learn (opts.learn): one stroke at a time, as a teacher shows a script. The pen stops at the end of each
      // stroke (player.next() writes the next, player.back() takes one away, player.learnOff() writes the rest);
      // the letter being written shows where each of its strokes starts, numbered, with an arrow (copybook marks),
      // and, at a stop, the way the pen goes through the air to the next. opts.onStep({ stroke, strokes, letter,
      // letters, done, text }) after each change. Per segment (a word): s.L = { items, letterOf, numOf, marks }
      // opts.stops false: the plan shown and the pen following it without stopping (<anulekha-teach>'s Play);
      // player.setStops(on) switches while it writes
      const learn = { on: !!opts.learn, done: 0, stops: opts.stops !== false };
      player.setStops = on => { learn.stops = !!on; };
      // Each stroke is cut into its parts (its up and down strokes, the analysis's primitives; one under PART_MIN widths
      // joins the one before), numbered through the letter: a step is a part. The letter's whole plan (every number,
      // arrow and the dotted way through the air between its strokes) shows faint when it comes up, the step being or to
      // be written solid.
      function learnSetup(s) {
        if (!learn.on || s.plain || !s.rv.items) return;
        const g = s.svg.firstChild, k = parseFloat(/scale\(([^)]+)\)/.exec(g.getAttribute('transform'))[1]) || 1;
        s.L = planOf(g, s.rv, k);
        learn.done = 0;
        if (opts.even) evenPlan(s);
      }
      // An even teaching pace (opts.even, <anulekha-teach>): the hand's own model writes in pulses, quick then slow at every
      // join, and slowed down for teaching that rhythm shows as stop-go (measured in அ at half speed: the speed falls to 25-30 %
      // of its peak every 0.3-0.4 s, and a pen lift crawls for 0.65-0.8 s). Here the player's clock (elapsed) runs on its own
      // time, mapped to the hand's: each stroke at the hand's own average speed (ink over writing time), easing in and out at its
      // ends and a little (to 60 %) where a numbered part starts; a pen lift a quick EVEN_AIR glide; dots keep their tap. The
      // strokes, their order and their shape are the hand's; only when the pen gets where changes. s.E = { tau, mt }: matching
      // times (ours, the hand's), both rising; the parts' ends (tEnd) are moved into our time.
      const EVEN_AIR = 130, EVEN_LEAD = 80, EVEN_DIP = 0.4;
      function evenPlan(s) {
        const L = s.L, rv = s.rv, items = [];
        L.steps.forEach(st => { if (!items.includes(st.it)) items.push(st.it); });
        let ink = 0, time = 0;
        items.forEach(it => { if (!it.dot && it.total > 0) { ink += it.total; time += it.t1 - it.t0; } });
        const V = ink > 0 && time > 0 ? ink / time : 0;
        if (!V) return;
        const sm = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
        const tau = [0], mt = [0];
        let T = 0, M = 0;
        const push = (dT, m) => { T += Math.max(0, dT); M = Math.max(M, m); tau.push(T); mt.push(M); };
        items.forEach((it, i) => {
          push(i === 0 ? Math.min(Math.max(0, it.t0), EVEN_LEAD) : EVEN_AIR, it.t0);
          if (it.dot || !(it.total > 0)) { push(Math.max(60, Math.min(it.t1 - it.t0, 250)), it.t1); return; }
          const len = it.total, w = it.w || len / 10, ramp = Math.max(1e-6, Math.min(len / 3, 2 * w)), bw = ramp / 2;
          const starts = L.steps.filter(st => st.it === it && st.s0 > 1e-6).map(st => st.s0);
          const f = x => {
            let v = Math.min(1, 0.15 + 0.85 * sm(x / ramp)) * Math.min(1, 0.15 + 0.85 * sm((len - x) / ramp));
            starts.forEach(b => { v *= 1 - EVEN_DIP * Math.exp(-(((x - b) / bw) ** 2)); });
            return v;
          };
          const N = Math.max(20, Math.min(300, Math.ceil(len / (w / 4))));
          for (let k = 1, x0 = 0; k <= N; k++) {
            const x = len * k / N;
            push((x - x0) / (V * f((x0 + x) / 2)), k === N ? it.t1 : rv.timeAt(it, x));
            x0 = x;
          }
        });
        const find = (arr, v) => { let lo = 0, hi = arr.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] < v) lo = m + 1; else hi = m; } return lo; };
        // ours -> the hand's (before 0: as it is, the pause before a word; past the end: the hand's time runs on)
        const at = x => {
          if (x <= 0) return x;
          if (x >= T) return M + (x - T);
          const k = Math.max(1, find(tau, x)), a = tau[k - 1], b = tau[k];
          return b > a ? mt[k - 1] + (mt[k] - mt[k - 1]) * (x - a) / (b - a) : mt[k];
        };
        // the hand's -> ours (the first moment we get there)
        const of = t => {
          if (t <= 0) return t;
          if (t >= M) return T + (t - M);
          const k = Math.max(1, find(mt, t)), a = mt[k - 1], b = mt[k];
          return b > a ? tau[k - 1] + (tau[k] - tau[k - 1]) * (t - a) / (b - a) : tau[k];
        };
        L.steps.forEach(st => { st.tEnd = of(st.tEnd); });
        s.E = { at, of, total: T };
      }
      // the hand's time now (the even pace maps ours onto it)
      const handT = () => (cur && cur.E ? cur.E.at(elapsed) : elapsed);
      // the letter's plan, faint; the step being or to be written solid; its way through the air solid at a stop
      function learnMarks(s, stopped) {
        if (!s || !s.L) return;
        const L = s.L, n = L.steps.length, i = Math.min(learn.done, n - 1), li = L.steps[i].li;
        // written parts fade; the next one (at a stop) dark, its ring hollow; the one being written filled
        L.els.forEach((x, j) => {
          const mine = L.steps[j].li === li, now = j === i && learn.done < n, done = j < learn.done;
          x.mk.setAttribute('visibility', mine ? 'visible' : 'hidden');
          x.mk.classList.toggle('now', now && stopped);
          x.mk.classList.toggle('on', now && !stopped);
          x.mk.classList.toggle('done', done);
          if (x.air) { x.air.setAttribute('visibility', mine ? 'visible' : 'hidden'); x.air.style.opacity = done ? '0' : now && stopped ? '' : '0.25'; }
        });
      }
      function learnInfo() {
        const s = cur, L = s && s.L;
        if (!L) return null;
        const n = L.steps.length, i = Math.min(learn.done, n - 1), st = L.steps[i];
        return { part: st.num, parts: L.parts, stroke: st.pen, strokes: L.pens, letter: st.li + 1, letters: L.letters,
                 done: learn.done, total: n, text: s.text, paused: player.paused };
      }
      const learnTell = () => { if (opts.onStep) opts.onStep(learnInfo()); };
      // the time the pen stops at next in this segment (the end of the stroke being written), or null: run on
      const learnStop = () => (learn.on && learn.stops && cur && cur.L && learn.done < cur.L.steps.length ? cur.L.steps[learn.done].tEnd : null);
      player.next = () => {
        if (!learn.on || player.stopped || !player.paused) return;
        if (cur && cur.L) learnMarks(cur, false);
        player.paused = false; learnTell();
      };
      // one stroke back in this word (from a stop: the last one written taken away; while writing: the one being written)
      player.back = () => {
        if (!learn.on || player.stopped || !cur || !cur.L) return;
        if (player.paused) learn.done = Math.max(0, learn.done - 1);
        const L = cur.L;
        elapsed = learn.done ? L.steps[learn.done - 1].tEnd : 0;
        player.paused = true; cur.rv.update(Math.max(0, handT())); learnMarks(cur, true); learnTell();
      };
      player.learnOff = () => {
        learn.on = false;
        segs.concat(kept, cur ? [cur] : []).forEach(x => { if (x && x.L) x.L.marks.remove(); });
        player.paused = false; if (opts.onStep) opts.onStep(null);
      };
      player.learning = () => learn.on;
      // where a segment's origin is, relative to the layer (re-measured on scroll / resize)
      function place(s) {
        const r = rectsOf(s.ranges[0])[0];
        if (!r) return false;
        const o = layer.getBoundingClientRect();
        s.x = r.left - o.left; s.y = r.top + r.height * asc / (asc + desc) - o.top; s.rect = r;
        if (s.svg) { s.svg.style.left = s.x + 'px'; s.svg.style.top = s.y + 'px'; }
        return true;
      }
      function seen(s) {
        const r = s.rect, el0 = s.pieces[0].node.parentElement;
        if (r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) return false;
        const hit = document.elementFromPoint(Math.min(Math.max(r.left + r.width / 2, 0), innerWidth - 1),
                                              Math.min(Math.max(r.top + r.height / 2, 0), innerHeight - 1));
        return !!hit && (hit === el0 || el0.contains(hit) || hit.contains(el0));
      }
      function begin(s) {
        if (s.plain) {                          // shown as the pen passes
          if (HL) s.ranges.forEach(x => wait.delete(x));
          s.rv = { total: GAP.glyph, update() {} };
          elapsed = 0;
          return true;
        }
        if (!place(s)) return false;
        const el0 = s.pieces[0].node.parentElement, cs = getComputedStyle(el0);
        const k = (parseFloat(cs.fontSize) || 16) / upem;
        const rects = s.ranges.flatMap(rectsOf), w = Math.max(...rects.map(r => r.right)) - Math.min(...rects.map(r => r.left));
        const ctx = textAround(s, root, skipSel);
        let shaped = null;
        for (const [b, a] of [[ctx.before, ctx.after], ['', ctx.after], [ctx.before, ''], ['', '']]) {
          const t = shapeInContext(b, s.text, a);
          if (!shaped) shaped = t;
          if (Math.abs(t.width * k - w) < 0.75) { shaped = t; ctx.used = [b, a]; break; }
        }
        const pls = shaped.pls;
        if (!pls.length) return false;
        // the reader's view follows the pen, unless they scrolled away from it
        if (opts.follow !== false) {
          const vis = seen(s);
          if (!vis && prevSeen) { el0.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'smooth' }); prevSeen = true; }
          else prevSeen = vis;
        }
        // how well the page's line and the shaped one agree (for tests)
        const hbW = shaped.width * k;
        player.stats.segments++;
        if (Math.abs(hbW - w) > 1.5) player.stats.off.push({ text: s.text, page: Math.round(w * 10) / 10, shaped: Math.round(hbW * 10) / 10, before: ctx.before, after: ctx.after, lines: rects.length });
        const svg = s.svg = el('svg', { width: 1, height: 1, 'aria-hidden': 'true' }, layer);
        svg.style.cssText = `position:absolute;left:${s.x}px;top:${s.y}px;overflow:visible;color:${cs.color}`;
        const g = el('g', { transform: `scale(${k})` }, svg);
        pls[0].gap = 0;
        hide(s);
        s.rv = reveal(g, pls, { ghost: fontGuide, penR: Math.max(0.035 * upem, 2.2 / k) });
        const gap = (prevY === null ? 0 : Math.abs(s.rect.top - prevY) > 2 ? GAP.line : GAP.space) * hand.pauses;
        prevY = s.rect.top;
        elapsed = -gap;
        learnSetup(s);
        if (s.L) { learnMarks(s, false); setTimeout(learnTell, 0); }
        return true;
      }
      function endSeg(s) {
        if (s.plain) return;
        if (s.L) { s.L.marks.remove(); s.L = null; }
        if (free && s.svg) { s.rv.settle(); kept.push(s); }   // the hand stays, the font stays hidden
        else { if (s.svg) s.svg.remove(); unhide(s); }
        player.stats.written++;
      }
      function next() {
        if (cur) { endSeg(cur); cur = null; }
        for (;;) {
          if (si < segs.length) {
            const s = segs[si++];
            if (begin(s)) { cur = s; return true; }
            if (HL) s.ranges.forEach(x => wait.delete(x));
            continue;
          }
          ri++;
          if (ri >= runs.length) return false;
          const run = runs[ri];
          segs = segmentsOf(run); si = 0;
          if (HL) { run.ranges.forEach(x => wait.delete(x)); segs.forEach(s => s.ranges.forEach(x => wait.add(x))); }
        }
      }
      const onMove = () => { if (cur && !cur.plain) place(cur); };
      // a click on a word jumps the pen there (back or on): the words before it are the page's
      // text again, it and the ones after it faint
      function seek(target) {
        while (kept.length) { const k = kept.pop(); if (k.svg) k.svg.remove(); unhide(k); }
        if (cur && !cur.plain) { if (cur.svg) cur.svg.remove(); unhide(cur); }
        cur = null;
        if (HL) { wait.clear(); now.clear(); runs.slice(target).forEach(run => run.ranges.forEach(x => wait.add(x))); }
        ri = target - 1; segs = []; si = 0; prevY = null; prevSeen = true; player.paused = false;
        if (!next()) finish(true);
      }
      player.seek = seek;
      const onClick = e => {
        if (opts.canSeek && !opts.canSeek()) return;
        const c = caretAt(e.clientX, e.clientY);
        if (!c) return;
        const r = runs.findIndex(run => run.pieces.some(pc => pc.node === c[0] && c[1] >= pc.start && c[1] <= pc.end));
        if (r < 0) return;
        e.stopPropagation(); e.preventDefault();
        seek(r);
      };
      const mo = new MutationObserver(recs => {
        // changes in the layer, or in parts not written (opts.exclude: e.g. the page's own Write
        // button, whose label changes while it writes), don't stop the writing
        const el = n => n.nodeType === 1 ? n : n.parentElement;
        const ours = r => layerOnly(r) ||
          (r.target !== root && opts.exclude && el(r.target) && el(r.target).closest(opts.exclude));
        if (!recs.every(ours)) finish(false);
      });
      function finish(ok) {
        if (player.stopped) return;
        player.stopped = true;
        cancelAnimationFrame(raf);
        mo.disconnect();
        window.removeEventListener('scroll', onMove, true);
        window.removeEventListener('resize', onMove);
        window.removeEventListener('beforeprint', stop);
        root.removeEventListener('click', onClick, true);
        root.classList.remove('ikd-seekable');
        if (cur && !cur.plain) { if (cur.svg) cur.svg.remove(); unhide(cur); }
        if (guideView) guideView.remove();
        if (inline === player) inline = null;
        if (opts.onStep && learn.on) opts.onStep(null);
        let cleaned = false;
        const cleanup = () => {
          if (cleaned) return;
          cleaned = true;
          while (hidden.length) { const [p, c] = hidden.pop(); p.style.color = c; }
          if (HL && inline === null) { HLR.delete('ikd-wait'); HLR.delete('ikd-now'); }
          style.remove(); layer.remove();
          if (!handViews.has(root)) root.style.position = prevPos;
        };
        // keepHand: the text stays in the hand when the writing is done, a hand variant's line or, in font
        // form, the font's outlines as drawn (the written words stay until the still view has drawn
        // them, so the font does not flash in between)
        if (ok && opts.keepHand) {
          player.handView = showHand(root, opts);
          player.handView.whenDone(cleanup);
          setTimeout(cleanup, 30000);            // (in case it never finishes)
        } else cleanup();
        resolveDone(ok);
        if (opts.onEnd) opts.onEnd(ok, player);
      }
      const stop = () => finish(false);
      player.stop = stop;
      player.pause = () => { player.paused = true; };
      player.resume = () => { player.paused = false; };
      player.segment = () => cur;               // the segment being written (for tests)
      inline = player;
      mo.observe(root, { childList: true, subtree: true, characterData: true });
      window.addEventListener('scroll', onMove, true);
      window.addEventListener('resize', onMove);
      window.addEventListener('beforeprint', stop);
      if (opts.seek !== false) { root.addEventListener('click', onClick, true); root.classList.add('ikd-seekable'); }
      if (!runs.length) { Promise.resolve().then(() => finish(true)); return player; }
      ready().then(() => {
        if (player.stopped) return;
        if (!next()) { finish(true); return; }
        const tick = t => {
          if (player.stopped) return;
          if (last !== null && !player.paused) elapsed += Math.min(t - last, 100) * player.speed;
          last = t;
          if (learn.on && !learn.stops && cur && cur.L) {      // following the plan without stopping: the next number lights up
            let moved = false;
            while (learn.done < cur.L.steps.length && elapsed >= cur.L.steps[learn.done].tEnd) { learn.done++; moved = true; }
            if (moved) { learnMarks(cur, false); learnTell(); }
          }
          const stopAt = learnStop();
          if (stopAt !== null && elapsed >= stopAt && !player.paused) {     // Learn: the stroke is written; wait for Next
            elapsed = stopAt; player.paused = true; learn.done++;          // (done: strokes written; the marks show the next)
            cur.rv.update(Math.max(0, handT())); learnMarks(cur, true);
            learnTell();
          }
          cur.rv.update(Math.max(0, handT()));
          if (handT() >= cur.rv.total + 60 && !next()) { finish(true); return; }
          raf = requestAnimationFrame(tick);
        };
        raf = requestAnimationFrame(tick);
      }).catch(err => { player.error = err; finish(false); if (opts.onError) opts.onError(err); });
      return player;
    }

    // ---- a small floating card next to an element ----
    let pop = null;
    function closePopover() { if (pop) { pop.close(); pop = null; } }
    function popover(anchor, text, opts = {}) {
      closePopover();
      const fontPx = opts.fontPx || 64, k = fontPx / upem;
      const card = html('div', 'ikd-pop');
      card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', 'Writing ' + text);
      const ctl = { speed: opts.speed || 1, cur: null, current: () => ctl.cur };
      const svg = el('svg', { role: 'img', 'aria-label': text });
      const close = () => {
        if (ctl.cur) ctl.cur.stop();
        card.remove();
        document.removeEventListener('pointerdown', outside, true);
        document.removeEventListener('keydown', esc, true);
        if (pop && pop.card === card) pop = null;
      };
      const tb = toolbar(card, ctl, { stop: close, stopLabel: '×', stopTitle: 'Close', again: () => start() });
      card.appendChild(svg);
      document.body.appendChild(card);
      const maxW = Math.min(520, window.innerWidth - 40);
      function place() {
        const r = anchor.getBoundingClientRect(), cw = card.offsetWidth, ch = card.offsetHeight;
        let left = Math.min(Math.max(8, r.left + r.width / 2 - cw / 2), window.innerWidth - cw - 8);
        let top = r.bottom + 8;
        if (top + ch > window.innerHeight - 8) top = Math.max(8, r.top - ch - 8);
        card.style.left = left + 'px'; card.style.top = top + 'px';
      }
      function start() {
        if (ctl.cur) ctl.cur.stop();
        tb.resetPause();
        ctl.cur = write(svg, text, {
          maxWidth: maxW / k, lineHeight: 1.9 * upem, pad: 0.25 * upem, speed: ctl.speed, penR: 0.04 * upem,
          onLayout: (L, vbW) => { svg.style.width = Math.max(120, vbW * k) + 'px'; svg.style.height = (L.height * k) + 'px'; place(); },
          onError: err => { tb.note.textContent = "Couldn't load the shaping engine: " + err.message; },
        });
      }
      const outside = e => { if (!card.contains(e.target) && !(opts.keepOpenFor && opts.keepOpenFor.contains(e.target))) close(); };
      const esc = e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } };
      document.addEventListener('pointerdown', outside, true);
      document.addEventListener('keydown', esc, true);
      place(); start();
      pop = { close, card };
      return pop;
    }

    // ---- the text of an element in the script, without guide annotations or labels ----
    function textOf(node) {
      const c = node.cloneNode(true);
      c.querySelectorAll(DROP_SEL).forEach(x => x.remove());
      return [...c.textContent].filter(ch => KEEP.test(ch)).join('').replace(/\s+/g, ' ').trim();
    }
    const hasScript = s => TIG.test(s);

    // ---- a ▶ on hovering any element matching selector inside root (long-press on touch) ----
    function attachHover(root, selector, opts = {}) {
      const btn = html('button', 'ikd-hover', document.body, '▶');
      btn.type = 'button'; btn.title = opts.title || 'Watch it being written';
      btn.setAttribute('aria-label', btn.title);
      let target = null, hideT = 0;
      const skip = e => opts.exclude && e.closest(opts.exclude);
      const show = elx => {
        clearTimeout(hideT);
        if (target === elx) return;
        target = elx;
        const r = elx.getBoundingClientRect();
        btn.style.left = Math.min(window.innerWidth - 26, r.right - 11) + 'px';
        btn.style.top = Math.max(2, r.top - 11) + 'px';
        btn.style.display = 'block';
      };
      const hide = () => { clearTimeout(hideT); hideT = setTimeout(() => { btn.style.display = 'none'; target = null; }, 260); };
      const find = node => {
        const m = node && node.closest ? node.closest(selector) : null;
        if (m && m === target) return m;
        if (!m || !root.contains(m) || skip(m)) return null;
        return hasScript(textOf(m)) ? m : null;
      };
      root.addEventListener('pointerover', e => {
        if (e.pointerType === 'touch') return;
        const m = find(e.target);
        if (m) show(m); else if (!btn.contains(e.target)) hide();
      });
      root.addEventListener('pointerleave', hide);
      btn.addEventListener('pointerenter', () => clearTimeout(hideT));
      btn.addEventListener('pointerleave', hide);
      window.addEventListener('scroll', () => { btn.style.display = 'none'; target = null; }, true);
      btn.addEventListener('click', e => {
        e.stopPropagation();
        if (!target) return;
        const t = target; btn.style.display = 'none'; target = null;
        popover(t, textOf(t), { keepOpenFor: btn });
      });
      // touch: hold a finger on it
      let lp = 0, lpStart = null, swallowClick = false;
      root.addEventListener('pointerdown', e => {
        if (e.pointerType !== 'touch') return;
        const m = find(e.target);
        if (!m) return;
        lpStart = [e.clientX, e.clientY];
        lp = setTimeout(() => { swallowClick = true; popover(m, textOf(m)); }, 480);
      });
      const cancel = e => { if (lpStart && e.type === 'pointermove' && Math.hypot(e.clientX - lpStart[0], e.clientY - lpStart[1]) < 10) return; clearTimeout(lp); lpStart = null; };
      root.addEventListener('pointermove', cancel);
      root.addEventListener('pointerup', cancel);
      root.addEventListener('pointercancel', cancel);
      root.addEventListener('contextmenu', e => { if (swallowClick) e.preventDefault(); });
      root.addEventListener('click', e => { if (swallowClick) { swallowClick = false; e.stopPropagation(); e.preventDefault(); } }, true);
      return { button: btn };
    }

    return {
      data, upem, GAP, ready, glyph, outlineOf, edgesOf, strokePoints, cumLen, segmentStroke, strokesFor, checkPath,
      layout, reveal, write, playOver, playInline, popover, closePopover, attachHover, textOf, hasScript, hasTigalari: hasScript,
      units, joinUnits, syllableAt, showHand, hideHand, plan, lines,
      get style() { return hand; },
      setStyle(st) { hand = handStyle(st); },
    };
  }

  global.Anulekha = { create, GAP, SPEEDS, STYLE, FONT_FORM, handStyle, letterStyle, PRESETS, HAND_PEN, penOf, nibPts, nibQuads, DOT_TIME, segmentStroke, cornerPoints, cumLen, movesOf, timedJoins, joinPlace, motion, airTime, airPlan, hookEnd, hookStart, pulse: progress, lean };
  global.IkshuDuctus = global.Anulekha;      // the name the Ikshu pages first used
})(typeof window !== 'undefined' ? window : this);
