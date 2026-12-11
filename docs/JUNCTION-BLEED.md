# Ink showing early at junctions (traced view)

Noted 2026-12-11, for later. Nothing changed yet.

**What the owner sees:** in the traced (font form) view, ink sometimes shows through at a junction before the pen gets
there.

## How the traced view uncovers ink now

A stroke appears by uncovering the font's ink with an invisible pen (a mask) that follows the stroke's centreline.
- That pen is `MASK_W` 1.45 stroke widths wide, so it catches ink where the centreline isn't quite centred.
- Within `JUNCTION_R` 1.25 widths of a junction (a node of 3+ lines) it narrows to `MASK_NARROW` 1.05 widths: the
  stroke's own band only (writer.js, "font form's mask near junctions"; CHANGES.md 2026-12-02).

## Why ink still shows early

The junction rule handles lines that meet at a wide angle (T, +). It misses three cases:

1. **Lines that leave a junction at a sharp angle, or run almost touching** (a loop meeting a stem, a curve branching
   off another, the tight joins in many Indic letters). Their inks stay within the wide pen's reach well past 1.25
   widths. Two lines 30° apart stay that close out to about 2.5 widths (where the gap between the two centrelines
   equals 0.725 w + 0.5 w). Past the narrow zone, the wide pen uncovers the neighbouring line early.
2. **Narrow gaps that aren't junctions.** In a tight counter the 1.45-width pen reaches across the gap into the next
   stroke's ink.
3. **The centreline bending into a junction.** Near a junction the skeleton leans towards the other branch, so even the
   narrow pen leans into its ink.

All three get worse in heavier weights, where the strokes are wider relative to the gaps and the junction blobs are
bigger. The front-page gallery is planned in Noto Sans Regular (see below), so this will show more there.

**Not a bug:** a stroke that ends *at* a junction shows a round blob of the junction ink when it gets there. A real pen
does the same.

## Ways to fix it

**Measure first (about 2 hours).**
- Ink ownership: from the analysis's raster, give each ink pixel to its nearest line (scipy `distance_transform_edt`
  with `return_indices` on the skeleton, each skeleton pixel known by its edge).
- Play the traced view's mask over a whole font (Noto Sans Telugu Regular) and count, per letter, how much ink that
  belongs to lines not yet written shows early.

This shows how often it happens, in which letters, and whether fix A is enough. It is also the test for whichever fix is
made.

**A. Narrow the pen wherever other ink is close (recommended first; about half a day, writer.js only).** This
generalises the junction rule.
- Along each stroke, measure the distance to the nearest *other* line's centreline. The other line's ink starts 0.5 w
  beyond that line.
- Make the pen as wide as fits without reaching that ink: 1.45 w in the open, down to about 1.0 w near other ink.
- Draw the pen in pieces of two or three widths, as the junction rule already draws wide and narrow pieces.

It covers all three cases and needs no change to the data or the packages.

**B. Give each piece of ink to one line (exact; about 2 days, if A isn't enough).**
- At Compute, split the glyph's ink by which line each part is nearest to, as a real stroke's ink ends at the boundary
  between strokes.
- Each line uncovers only its own ink as the pen passes (a clip region per line), so nothing shows early anywhere,
  including fillets and tight counters.
- The cost: the regions have to be stored in the package (larger files), and both the Python and writer.js change.

## Context: weight measurements (Noto Sans Telugu, 1,072 glyphs, 2026-12-11)

These numbers came from choosing the gallery's weight, which was decided as Regular.

| | Thin | ExtraLight | Light | Regular |
|---|---|---|---|---|
| Stroke width (font units, of 1,000) | 25 | 40 | 51 | 79 |
| In the analysis's raster (0.25 px per unit) | 6 px | 10 px | 13 px | 20 px |
| On a page at 18 px text | 0.45 px | 0.7 px | 0.9 px | 1.4 px |
| Junctions / corners found | 1,811 / 687 | 1,819 / 680 | 1,819 / 675 | 1,775 / 725 |
| Letters flagged by the search | 145 | 146 | 167 | 177 |
| Same skeleton as Thin (ends and junctions) | – | 97 % | 94 % | 78 % |
| How far the centreline moves from Thin's (median) | – | 10 units | 16 units | 26 units |
| Guess #1 drawn as Thin's | – | 86 % | 79 % | 67 % |
