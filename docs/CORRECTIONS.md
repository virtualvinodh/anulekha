# Corrections to the centreline

Every step between a glyph's outline and the pen path that corrects what thinning produces, or
what a person corrects by hand: what goes wrong, what is done about it, the numbers that decide it,
and since when. In the order they happen. Constants are in `src/anulekha/geometry.py` unless
another file is named; "w" is the glyph's stroke width (the median width of its ink along the
centreline). Every analysis change bumps `ALGO`, so caches compute again.

Measured on Ikshu (1,511 glyphs in the editor's project; 1,274 in Ikshu's own pipeline) unless
said otherwise.

## 1. Outline to raster

| Step | Why | What is done | Numbers |
|---|---|---|---|
| Raster | Thinning works on pixels | The outline is flattened and filled with the nonzero rule (overlapping contours are one shape) | `PX` 0.25 pixels per font unit (a pixel is 4 × 4 units); 40 units of margin |
| Pinholes | Where contours overlap, a speck of background can be left inside the ink; it would thin into a tiny loop | Holes smaller than `PINHOLE` are filled | 120 pixels (about 44 × 44 font units) |

## 2. Thinning and its leftovers

| Step | What thinning gets wrong | Correction | Numbers |
|---|---|---|---|
| Thinning | — | Zhang–Suen thinning of the raster to a one-pixel centreline | |
| Spurs | Every bump or corner of the outline grows a short whisker | Branches that end freely and are shorter than `SPUR` are removed (three rounds, so whiskers on whiskers go too) | `SPUR` 60 units (15 pixels) |
| Staircases | Zhang–Suen leaves 4-connected corners: some pixels have three neighbours and look like junctions | Pixels whose neighbours stay connected without them are removed, so every line pixel has exactly two | |

## 3. From pixels to a graph

| Step | What goes wrong | Correction | Numbers |
|---|---|---|---|
| Nodes | — | Skeleton pixels with other than two neighbours are nodes: one neighbour an **end**, none a **dot**, three or more a **junction**; neighbouring node pixels are one node at their mean position | 8-connected clusters |
| Edges | — | The chains of two-neighbour pixels between nodes, in font units | |
| Closed loops | A loop with no junction or end on it (an "o") has no node to start from | A **pseudo** node is put at its top (the topmost pixel, then the leftmost); the search flags such glyphs "closed loop (start guessed)" | |
| Crossings | Two strokes crossing thin into two junctions joined by a short edge (an "X" becomes two "Y"s) | Two junctions joined by an edge shorter than `BRIDGE` become one node halfway; flag "crossing merged" | `BRIDGE` 1.5 w |
| Stubs | Spurs longer than `SPUR` but still much shorter than a stroke is wide, left at junctions | An end edge shorter than `STUB` at a junction is dropped; if the junction is left with two edges, they become one edge | `STUB` 0.75 w |

## 4. Sharp turns (ALGO 10, 2026-11-26)

Thinning rounds every sharp turn, and a pointed apex is the worst case. Before this, a corner was
only a bend inside an edge, and a pointed apex either became a fork (a junction plus a short spur
to the tip, so the pen walked out to the tip and back) or was cut off (M's peaks about 1 w short).

| Step | Correction | Numbers |
|---|---|---|
| **Apex** | A spur at a three-way junction becomes one **corner at the spur's tip** (spur and junction removed, the other two edges joined) when the spur is short, the other two edges leave the junction in a V, and the spur points straight out of the V. In Ikshu the tip is often a small rectangular tab of real ink (two arches meeting), so the corner goes to the tip, never to where the arms' lines meet (curved arches meet elsewhere) | `APEX_SPUR` 1.5 w; `APEX_DEG` 100° between the arms; `APEX_AIM` 35° |
| **Corner** | On each edge's raw (unsmoothed) chain, a turn is a corner when it is sharp, concentrated (not a tight curve) and not near the edge's ends. It becomes a node of kind `corner` and the edge is cut there | turn over ±1.5 w ≥ `SHARP_DEG` 75°; at least `CORNER_TIGHT` 45 % of it within ±0.5 w; at least `CORNER_SPREAD` 75 % of the turn over ±3 w; ≥ `CORNER_END` 1 w from the ends |
| Corner position | The thinned line rounds the corner off over about ¾ w. Lines are fitted to the two arms beyond that, and the corner goes where they meet: within `CORNER_MOVE` of the chain, and as far towards that point as stays `CORNER_DEPTH` inside the ink (a blunt, flat-cut point otherwise puts the corner on the outline's edge) | arms fitted over `CORNER_ARM` 0.75–2 w; `CORNER_MOVE` 1.5 w; `CORNER_DEPTH` 0.4 w (a sharp mitre's corner is about 0.5 w deep) |
| Keeping it sharp | Each piece of a cut edge is smoothed on its own; smoothing keeps a piece's ends, so the corner stays a point | |
| Ids | The analysis's edge ids stay; a cut edge's first piece keeps its id and the others get new ones after the last (like split points). `cornerParts` records what became of each cut edge, so a fix path saved before corners existed is still read | |

Measured: about 1,273 corners in 812 of 1,511 glyphs; 278 glyphs changed shape through the apex
rule (in Ikshu's pipeline: 750 of 1,274 glyphs with corners, 271 apex changes, glyphs with a
retrace 844 → 709, worth checking 216 → 170). Checked by eye on before/after sheets: no curves
taken for corners. Not converted: a spur that fails the apex test (one in aatutg.alt4); Merge it by
hand.

## 5. Junctions (ALGO 11, 2026-11-26)

Where strokes meet, the ink is wider, so thinning pulls the centreline towards the middle of that
wider patch: every line bends within about 1 w of a junction, and the junction sits off the
strokes' own lines (in a T, slightly down the stem rather than on the bar).

| Step | Correction | Numbers |
|---|---|---|
| Directions | Each line into a junction is fitted with a straight line a little way out, where it is not bent yet | `JUNCTION_ARM` 0.75–2 w |
| Curved lines | A line that is not straight there (a loop arriving at a junction) keeps its curve; only straight lines are straightened. A curved one is only eased onto the junction if the junction moves | straight if within `JUNCTION_STRAIGHT` 0.06 w (RMS) of its fitted line |
| The junction | Moves to where the straight lines best meet (least squares), only if they meet cleanly, not far, and inside the ink | meet within `JUNCTION_MEET` 0.25 w RMS; move at most `JUNCTION_MOVE` 1 w; at least 0.3 w inside the ink |
| The lines | Each straight line runs straight from the junction to where its own direction starts (0.75 w out), then as it was | |

Measured on 757 junctions in 321 Tigalari glyphs: 90 % moved, median 0.20 w (90th percentile
0.38, at most 0.82); the lines meet within a median 0.03 w (14 junctions do not meet cleanly and
stay put); the bend removed, a median 0.18 w (at most 0.52). Checked on before/after sheets (the 12
largest moves, 12 at random, the 12 largest bends): stems run straight through, diagonals straight
to their baseline, curves untouched. The guesses: 1,066 of 1,511 glyphs identical, 366 the same
first guess, 64 a different first guess, all of them exact ties (44) or within 0.01 in cost (20).
In Ikshu's pipeline 1,091 of 1,274 glyphs had a junction moved, 42 a different chosen path,
worth checking 170 → 176. `geometry.STRAIGHTEN = False` turns it off; `geometry.JUNCTION_LOG = []`
collects these measurements.

## 6. Dots

| Step | Correction | Numbers |
|---|---|---|
| Dots | A piece of ink with no centreline, or one shorter than `DOT`, that is not a speck and is round enough, becomes a tap: a tiny edge across its centre carrying its radius. A dash's L-shaped end is not round enough | `DOT` 1.0 w; radius ≥ `SPECK` 0.3 w; fills ≥ `ROUND` 60 % of its bounding box (a disc 79 %, a square 100 %) |
| Order (paths.py) | Dots come after the strokes of their build level (the dot of i after its stem); four or more dots round a common centre (a dotted circle) are written going round it, from the top | radii within 20 % of their mean |

## 7. The line itself

| Step | Why | What is done | Numbers |
|---|---|---|---|
| Smoothing | The pixel chain is a staircase | A moving average over ±4 pixel steps; a piece's ends stay where they are | about ±16 units |
| Build levels | A glyph built from others (ka + a sign) should be written base first | Each edge gets the level of the first glyph in its build chain whose outline (grown slightly) holds most of it | grown by 0.35 w; ≥ 60 % inside |
| Ids | Fixes name edges | Nodes n1…, edges e1… in reading order (top to bottom, left to right); later cuts (corners, split points) get new ids after the last | |
| Simplification | ductus.json size | Points simplified (Ramer–Douglas–Peucker) | 1.2 units |

## 8. In the search (paths.py), not the shape

| What | Rule |
|---|---|
| Retraces | When the graph needs them (more than two odd nodes), the cheapest pairing of the odd nodes is retraced along shortest routes (exact pairing up to 14 odd nodes) |
| Corners | Folded away for the search (`fold_corners`): a corner offers no choice and turns the same in every walk, so the guesses are those of the centreline without them; paths are given back over the cut edges |
| Build order | Lower levels are written first; if one stroke cannot do that, the pen lifts between levels (flag "pen lift between parts") or the order is given up ("build order not kept") |
| Pieces of ink | Within a build level, pieces side by side are written in the writing direction (ai, au: the left part first); a piece over or under another (across > 25 % of the narrower, or above / below it within its width, or alone above / below longer ones) goes after it, strokes longer first, then dots as read (rows from the top). The old order (longer first) is guess #2 where it differs, at the same cost, and not a close call (ALGO 12, `side_by_side`) |
| Primitives | A path is cut into up / down strokes where the vertical movement reverses by more than 0.5 w (resampled every 8 units) |

## 9. By hand (graph.py, the editor's Skeleton tools)

Saved in a glyph's fix as `"graph": [...]`, always applied to the centreline as the analysis found
it (kept in the entry's `base`), in order. A node is named by its position, not its id.

| Edit | What it does | Numbers |
|---|---|---|
| Delete | An end takes its spur; a node between two edges joins them (a corner's turn rounded again); a junction goes with all its edges; either node of a dot takes the dot | node within `NODE_HIT` 1 w |
| Merge | Two nodes become one: an end with a junction at the end's place (the junction keeps its id), else halfway, or where it was dropped; a short or nearly straight edge between them goes, a curve stays as a loop | edge between them goes if shorter than `MERGE_SHORT` 1.5 w or no longer than `MERGE_STRAIGHT` 1.2 × their distance |
| Move | The node goes there; its edges bend near it with a smooth falloff | over half the edge or `BEND_MAX` 3 w |
| Corner | A node between two edges, or a place on the line (cut there), becomes a sharp corner: lines fitted to its arms meet there, the rounded stretch runs straight to it. A junction: every line runs straight into it, curved ones too, and the junction moves to where they best meet (`_straighten`), and it is marked `sharp` (the hand ends a movement there). On a corner, or a sharp node: undone (a corner's edges join, the turn rounded with a quadratic curve over 0.75 w each side; a junction is no longer sharp, its lines stay straight) | node within `CORNER_HIT` 0.5 w, else the line within `CORNER_REACH` 1 w; arms 0.75–2 w; the corner moves only for a turn ≥ 30° and at most `CORNER_MOVE` 1 w |
| Afterwards | A node an edit leaves with two edges is dissolved only where the line runs on through it; where it turns it stays, a corner. Kinds are set again (end, corner, junction; dots and a loop's own node keep theirs) | `SMOOTH_DEG` 45° |
| Split points | Not a shape edit: where the pen lifts. The nearest place on the line; within 0.25 w of a node, a lift at that node, else the edge is cut there | 0.25 w |

## 10. Joined units (graph.join)

Glyphs written as one (a base and its sign, a listed syllable) are joined where their ink touches:
the nearest pair of a node on one and a place on the other's line, if closer than half of both
stroke widths together; the other's edge is cut there and the node becomes a junction of both.

## 11. In the hand (writer.js), not the centreline

| What | Rule |
|---|---|
| Corners | A corner node (or a sharp junction), passed in the page data as `cn`, always ends a movement (unless "New movement at" is off); the free hand never smooths a join there, whatever "Corners from" says |
| Retrace loop (`loop`, hand variants) | Where the pen goes straight back over a line it has just drawn, it comes back beside it: a half circle at the turn, the way back offset by the loop's width, easing onto the line over its last ≤ 2 w; on the side away from where the pen goes next, so the way back crosses over to it, as in a cursive l (2026-12-03; before: towards it, a hairpin, which the owner found unnatural). Skipped where either leg is shorter than twice the width. The pen is 1.15 w wide, so a loop shows open from about 1.3 w |
| Per-letter settings (`letters`) | A hand's own settings for single letters, on top of the hand (a font-form hand: only its speed, pen lifts, pauses and cuts) |

## History

| ALGO | Date | Change |
|---|---|---|
| 9 | before 2026-11-26 | Dots |
| 10 | 2026-11-26 | Corners: sharp turns as nodes, pointed apexes as one corner |
| 11 | 2026-11-26 | Junctions: lines run straight into them, the junction where they meet |
| 12 | 2026-12-07 | Pieces of ink side by side in the writing direction, not longer first |
