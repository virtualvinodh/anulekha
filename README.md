# Anulekha (अनुलेख)

**Font ductus: reconstruct, and correct, the pen path of every glyph in a font.**

*Anulekha*: tracing, writing after (Sanskrit *anu-likh*). Given a font, it works out how each
glyph is written: the centreline of the outline, every way to walk it, ranked by effort and by
the script's writing habits, the best guesses kept. Signs that the font places with GPOS
(marks) can be written as one with the letter they touch. Any guess can be corrected by hand.
The result can be played back: any text, written stroke by stroke in the font.

## Status

The core and the writer are here, taken out of the
[Ikshu Tulu-Tigalari font](https://github.com/virtualvinodh/ikshu-tulu-tigalari), which uses this
package for its pen paths (its `ductus.json` came out byte-identical after the move). Ikshu keeps
its Tulu-Tigalari side: which glyphs, their names, how its glyphs are built from each other, the
texts its join check shapes. There is no tool of its own yet for building and correcting (inputs, review page, command line).

```
pip install -e .          # numpy, scipy, fonttools
```

```python
from fontTools.ttLib import TTFont
from anulekha import analyse, finalize, IDENT, INDIC

font = TTFont("Font.ttf")
res = analyse(font.getGlyphSet(), "ka", [("ka", IDENT)], hint=None, profile=INDIC)
chosen, strokes, flags = finalize(res, fix=None, profile=INDIC)
```

| Module | What |
|---|---|
| `anulekha.geometry` | outline → raster → skeleton → centreline graph (nodes, edges, stroke width); affine transforms |
| `anulekha.paths` | every walk of the graph (Euler walks + retraces), ranked by the thesis cost, top guesses; hand fixes; up/down segmentation |
| `anulekha.graph` | split points (pen lifts) and joining two glyphs' centrelines where they touch |
| `anulekha.compact` | the compact format a page loads |
| `anulekha.profile` | a script's writing habits: direction (`ltr` / `rtl`, `ttb` / `btt`), cost weights, guesses kept; preset `INDIC` |
| `writer.js` (`anulekha.writer_js()`) | writes text stroke by stroke in a web page with HarfBuzz and the font: `Anulekha.create({data, harfbuzz, script})` |
| `elements.js` (with the writer in `writer_js()`) | the same as custom elements: `<anulekha-font>`, `<anulekha-text>`, `<anulekha-controls>` (below) |
| `page_data(font, ductus)` | what the writer loads for one font (by glyph id) |

In a page:

```html
<anulekha-font name="f" data="data.json" src="MyFont.ttf" harfbuzz="harfbuzzjs/index.mjs" family="MyFont"></anulekha-font>
<anulekha-controls for="t"></anulekha-controls>          <!-- [▶ Write | 1× | ✎] -->
<anulekha-text id="t" pen exclude="h2">…any content in the font…</anulekha-text>
<script src="writer.js"></script><script src="elements.js"></script>
```

Write writes the text where it stands (click a word to jump there); with the ✎ pen, a click on a
syllable writes it enlarged. Keys W and E; theme with `--anulekha-controls-bg` / `-fg`. See
`demo/` (`python3 demo/build_demo.py FONT DUCTUS_JSON`, then serve the repository and open `/demo/`).
The Ikshu Tulu-Tigalari test page uses these elements for all its Write rows and its pen.

## Planned

1. **Profile**: retrace policy, one pen stroke or several, the order of pen strokes, the
   direction of closed loops; more presets.
2. **Inputs**: TTF / OTF / UFO; every glyph with an outline; start hints from components and
   shaping; text for the join check from the font's own characters and any text given.
3. **Review and correction**: a glyph grid, a glyph window (play, guesses, trace by hand, split
   points), "written as one" for GPOS-placed signs (today in Ikshu's glyph viewer).
4. **A command line and a local app** (`anulekha serve`) with a drop zone for a font.

Works best for monoline or low-contrast designs. High-contrast serif and broad-nib / brush
designs, and cursive joining by attachment, are out of scope at first.

## Background

The method follows chapter 3 of Vinodh Rajan Sampath, *Quantifying Scribal Behavior: A Novel
Approach to Digital Paleography*, PhD thesis, University of St Andrews, 2016
(hdl.handle.net/10023/9429): graph-based trajectory recovery after Jäger (1996), Euler paths
ranked by length, curvature and direction, with per-script weights and direction heuristics.
