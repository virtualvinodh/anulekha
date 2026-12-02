# Changes

Changes to how Anulekha behaves: what changed, why, how, and what was measured. Newest first.
Pages carry their own copy of the library (`writer.js`, `elements.js`), so a page gets a change only
when it is rebuilt or its copy replaced.

## 2026-12-02 · Miniatures follow on screen at once, and Save asks about those with their own path

**Before.** A confirmed miniature took its bigger glyph's path only when saved: until then nothing showed the link
(its chips said Auto, no ↳ on its card), and a change to the bigger glyph reached it only on Save, which said nothing
about it. A miniature with a path of its own never followed, silently.

**Now.** Confirming a pair, or changing the bigger glyph (a guess, a trace, a skeleton edit, undo), works its
miniatures out again at once (the server does it as Save would, without saving): their cards show ↳ and the new path,
the bigger glyph's card ⊃ and how many follow it. A linked miniature with its own path says so in the workspace ("but
has its own path"), with **Follow ‹glyph›**. Saving a change to a bigger glyph whose miniatures have their own paths
asks: **Apply to them too** (their own paths go; they follow from then on) or **Keep their own**. The Save message
counts the miniatures that followed. Nothing changes in what is saved or in packages: following still happens on the
server, at Save and Compute.

## 2026-12-02 · The glyph workspace: the path as text, always shown and editable

**Before.** The path could be seen as text only after ticking View › Path as text; it did not follow a guess hovered (the
canvas played it, the text kept the old path), and it could not be typed.

**Now.** Under the guesses, always: one box with the path the canvas shows, as `e1- e5- e5+ e1+ e7+ e6- | e4+ e2+ e3-`
(the lines in the order written; `+` along a line's own way, `-` against it; `|`, or a new line, where the pen lifts). It
follows every change (a guess picked or hovered, dimmed while hovered, a trace, a skeleton edit, undo, Revert). Typed over,
the line ids show on the canvas and the line at the caret is marked; it is checked as you type, with the trace's own checks
("e9" is not a line of this glyph; e1: which way?; e2+ starts at n3, but the pen is at n7; not traced yet: e6, in red), and
drawn on the canvas while it makes sense. **Enter**, or leaving the box, applies it as the glyph's fix (one undo step; a
guess's path is kept as that guess); **Esc** puts back what was there. The server checks it on Save as before.

## 2026-12-02 · Skeleton: a Node tool, for a retrace in the middle of a line

**What was missing.** A's ductus (Shantell Sans) should turn back at the top of its arch: start at the top, down the
left leg, back up it, down the right leg (a retrace). A path can only turn back at a node, and the top of the arch is
the middle of a line. Corner (C) does put a node there, but the planner folds every corner away before it searches
(`paths.fold_corners`: a corner offers no choice), so the pen could only pass straight through; Split (S) makes a real
place to turn, but as two ends, so the pen lifts there.

**The change.** A new skeleton edit, `{"op": "node", "at": [x, y]}` (`graph._node`), the editor's **Node** tool (O, ◎):
- on a line: the line is cut there and a node of kind `node`, marked `"stop": True`, is made (no turn is made, unlike
  Corner);
- on a node between two lines (a corner): it is marked `stop` too, and stays a corner;
- on a stop node: undone (a `node` is joined into its line again; a corner is only unmarked).

`fold_corners` skips `stop` nodes, so the search and Trace can start, end or turn back there. A `node` is not a corner
for the hand (left out of compact `cn`: no movement is made to end there). `stop` is kept through ranking and joined
units (`rank`'s output, `as_graph`); compact lists the stop nodes as `sn`, and the editor draws them as a ring. The
edit's clean-up (two-line nodes where the line runs straight on are dissolved) never dissolves one.

**How to use it.** Node at the point, then trace the letter through it as it is written, and Save. The guesses still
start strokes at line ends, so they won't use the node; the trace does.

**Checked.** Shantell's A.alt2: Node at the top of the arch, then a mouse trace in the editor (top, left foot, back up,
right foot; then the bar) was recorded as `[["e1-","e5-","e5+","e1+","e7+","e6-"],["e4+","e2+","e3-"]]` with the edit
`{"op": "node", "at": [406, 676]}`, and finalized with no error into two strokes (down, up, down; then the bar). The same
walk costs a little more with the node in place (guess #1, 0.206 → 0.234): turns are measured at the node too. Glyphs
without a node edit: unchanged (nothing else reads `stop` or kind `node`).

## 2026-12-02 · Font form: no ink from a crossing line while the pen passes a junction

**What you saw.** Writing "A" in font form (Shantell Sans), the first stroke (the legs) passed the
crossbar and little square tabs of the crossbar's ink appeared on both sides of each leg, long before
the crossbar itself was written.

**Why.** In font form the letter is the font's real outline, uncovered by a mask: a round pen line
that grows along the centreline, and only ink under it shows. That pen was 1.45 stroke widths wide
everywhere (`writer.js`, `reveal()`; the value came over from Ikshu's writer, undocumented). Wider than
the stroke on purpose: it catches ink where the centreline is not exactly centred and where the stroke
swells (round ends, the outside of corners). But passing a junction, everything within 0.72 widths of
the pen shows, so the crossing line's ink beside the leg showed too.

**Why not simply a narrower pen.** Measured over 400 glyphs per font (how far ink lies from its
centreline), the share of ink a pen of each width never reaches, so that it only appears when the
letter is finished:

| Pen width | Shantell Sans Light | Noto Sans Tamil Thin |
|---|---|---|
| 1.45 w (as it was) | 1.7 % | 1.7 % |
| 1.30 w | 2.3 % | 2.0 % |
| 1.15 w | 3.2 % | 5.1 % |

A narrower pen everywhere would make more ink pop in at the end.

**The change.** Narrower only near junctions. Within `JUNCTION_R` = 1.25 stroke widths of a junction
(a node where 3 or more lines meet, from the glyph's or unit's own nodes and edges: `junctionsOf`), the
pen is `MASK_NARROW` = 1.05 widths: the stroke's own band. Everywhere else it stays `MASK_W` = 1.45.
How: each stroke's mask has the narrow line over its whole length, plus wide pieces between the
junctions (`nearJunctions`, `subLine`), each growing as the pen passes it; their round ends are the
pen at that point, so the wide pen never reaches into a junction. Glyphs without junctions are
unchanged (the line stays one, 1.45 wide). Dots, and hand variants (they draw their own line), are
not affected.

**Measured** (500 glyphs per font, each glyph's chosen strokes, the mask as above):

| | Shantell Sans Light | Noto Sans Tamil Thin | Ikshu |
|---|---|---|---|
| Ink shown before its own stroke is written (the tabs) | 2.79 % → 1.71 % | 0.00 % → 0.00 % | 0.02 % → 0.01 % |
| Ink only shown when the letter is finished | 1.74 % → 1.95 % | 2.10 % → 2.34 % | 0.76 % → 1.03 % |

The early ink left on Shantell is mostly the crossing square itself, which both strokes share. Tamil
and Ikshu hardly cross one stroke with another (Indic writing goes back over a line instead of lifting
the pen), so for them this changes almost nothing. In the browser (the start page's "Anulekha", at ¼
speed): the tabs are gone, a hairline remains where the bar meets a leg at a slant; the finished
word is the same.

**What else changes.** Every page in font form, while writing (the finished text is the font, as
before; the masks are removed at the end). Ikshu's pages, once rebuilt: its Basic tab will no longer
be pixel-identical mid-writing to the old builds (the timing is unchanged). Writing time: unchanged.

## 2026-12-02 · `elements.js`: the browser's CSS object

`elements.js` has its own constant named `CSS` (its stylesheet's text), which hid the browser's. So
`CSS.escape` threw whenever an `<anulekha-text>` named its font (`font="…"`, needed on a page with
more than one font), and the pen's highlight of the syllable under the pointer never turned on. Now
`global.CSS`. Found when the editor's start page put several fonts on one page. A page sees the pen's
highlight only if it styles `::highlight(ikd-pen)`.
