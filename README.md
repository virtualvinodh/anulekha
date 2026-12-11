# Anulekha (अनुलेख)

**Work out how every letter of a font is written, correct it, and write text with it on a web page, with the
movement of a real hand.**

*Anulekha* is Sanskrit for "tracing, writing after". Give it a font. For each glyph it works out the
**ductus**: where the pen starts, the order of the strokes, which way each goes and where the pen lifts.
Anything it gets wrong, you correct by hand in an editor. The result plays back on any web page: type any
text and it is written stroke by stroke, in the font, with a pen that speeds up, slows down and overlaps its
movements as a hand does.

It works with any script. It was built for, and first used on, the
[Ikshu Tulu-Tigalari font](https://github.com/virtualvinodh/ikshu-tulu-tigalari), and has been tried on Tamil,
Grantha and Latin fonts.

> **Early release (0.1).** It works, and is used, but file formats and defaults may still change.

## What it does

- **Reconstructs the ductus** of every glyph from its outline alone: no drawing by hand, no stroke data.
  The outline is reduced to its centreline, every way of walking it is found, and the ways are ranked by
  effort and by the script's writing habits (writing direction, where letters start, whether the pen lifts).
- **Lets you correct it** in an editor that runs in your browser. Pick another guess, trace the stroke as
  you would write it, mark where the pen lifts, fix the centreline itself (merge, move, delete points, make
  corners sharp), or set how two strokes join. It flags the glyphs that are worth checking.
- **Writes like a hand.** The pen follows Plamondon's sigma-lognormal model of handwriting. Use the
  font's own shapes (*font form*), or let the model draw the letters itself (*hand variants*): rounder,
  quicker, shakier, slanted, with a flat nib. Hands are saved per project; letters can have their own settings.
- **On paper, leaf, papyrus or stone.** A page can write on ruled paper (lines from the font's own metrics), on a palm
  leaf (cut with a stylus, then blackened with soot), on papyrus or vellum (wet ink that runs dry and pools where the pen
  is slow) or on stone (cut in, step by step): `<anulekha-text surface="palm">`, or the reader picks it. Each in colours
  of its own (cream paper, purple vellum, sandstone), and on paper in pencil, ballpoint, fountain pen, felt tip or dip pen,
  in black, blue, red, gold…
- **Finds what belongs together**: signs written in one go with the letter they touch (from the font's
  GPOS); *miniatures* (a smaller form of another glyph, such as a subjoined consonant), which then follow
  the bigger glyph's corrections; and *composites* (one piece of ink that is really several of the font's
  glyphs, such as a consonant and its vowel sign drawn touching), written part by part with the pen lifted
  between, each part as that glyph is written. You confirm each suggestion; fix a part and everything made
  of it follows. A glyph that is another with more written on (aa from a) is suggested too (or linked by hand):
  it is then written as that one is, and what is added where it joins.
- **Keeps your work when the font changes.** Give it a new version of the font: letters that are the same
  keep their pen paths, changed ones are analysed again and your corrections carried over where they fit.
- **Teaches.** Each letter large with its strokes numbered, played slowly or a stroke at a time; the learner
  can trace over it or write it beside it, then watch their letter and the font's played side by side.
- **Puts it on a site.** One file per font (`.anulekha`: the font, its pen paths and hands) and a few lines of
  HTML. The editor can also make a ready-to-upload *site kit* for a font.

## Install

Needs Python 3.9 or later. From a copy of this repository:

```
pip install -e ".[all]"
```

`[all]` adds UFO support (ufoLib2, ufo2ft) and "written as one" (uharfbuzz). The core needs only numpy,
scipy and fontTools: `pip install -e .`

## Quick start

```
anulekha serve
```

Open http://127.0.0.1:8791/ in Chrome, Edge, Firefox or Safari (recent versions: Chrome / Edge 137, Firefox 153,
Safari 27). Your projects are kept in the browser, in its own database for that address: they are still there when you
come back, but another browser (or `localhost:8791` in place of `127.0.0.1:8791`) starts empty, and clearing the site's
data removes them.

The editor's Python runs in your browser (Pyodide, Python compiled to WebAssembly): the first `anulekha serve`
downloads it once (about 30 MB, into `~/.cache/anulekha/`), and after that nothing comes from the internet.
`anulekha serve --native` runs it on your computer instead, which computes about three times faster; then the projects
are kept in a folder, `~/anulekha-projects` (or `anulekha serve --native FOLDER`). Use it too for a browser too old to
run the Python.

The same editor is online at https://virtualvinodh.github.io/anulekha/, and runs without a server anywhere: `python3 scripts/build_site.py OUT` makes a folder of static files for any
web host (github.io), the projects kept in the browser as above.

1. **Drop a font** on the start page (`.ttf`, `.otf`, or a zipped `.ufo`): it gets its own place, named by the font's
   own name, and its pen paths are computed at once, in parallel (a font of 1,500 glyphs takes about 30 s; 10 s with `--native`).
   **Compute** runs it again after a change of the writing habits; **Update font…** takes a new version.
2. **Confirm what belongs together.** The **Miniatures** and **Composites** tabs list what was found from the
   shapes; ✓ what is right.
3. **Check the letters.** Hover a card to see which way the pen goes; click it to see it written. The category
   **To be reviewed** lists the ones the analysis is unsure about. Double-click a letter to open it and correct it.
4. **Set the hand** in the Handwriting panel: speed, pauses, and with a hand variant how the hand shapes
   the letters. Save it; a page names the hand it writes in (or uses the library's Default). **The playground** (`/playground`) writes simple
   shapes (lines, curves, corners, retraces, one you draw) with any settings, to see what each one does.
5. **Try it ↗** writes any text you type; **Teach ↗** is a copybook, each letter large with its strokes numbered,
   written slowly or one stroke at a time, with **Trace** (write over the letter) and **Copy** (write it beside). **Put on a site…** makes a folder to upload; **Export package**
   makes the `.anulekha` file alone.

## On a web page

```html
<anulekha-font name="myfont" package="MyFont.anulekha" register="MyFont" family="MyFont"
               harfbuzz="harfbuzz/index.mjs"></anulekha-font>

<anulekha-controls for="text"></anulekha-controls>      <!-- Write, speed, hand, outline, surface, ink, pen -->

<anulekha-text id="text" pen style="font-family: 'MyFont'">
  <p>Any text in the font.</p>
</anulekha-text>

<script src="anulekha/writer.js"></script>
<script src="anulekha/elements.js"></script>
```

The library is `src/anulekha/writer.js` and `src/anulekha/elements.js`; HarfBuzz (for shaping) is in
`src/anulekha/vendor/harfbuzzjs/`. The site kit puts all of them in place for you. Serve the page from a web
server: a browser won't load the package from a file opened by double-clicking. A page that must work from
disk can carry the package inside it (see the documentation).

## From the command line, or Python

```
anulekha package --project ~/anulekha-projects/MyProject --font myfont -o MyFont.anulekha    # a --native project
anulekha package MyFont.ttf ductus.json -o MyFont.anulekha [--hands hands.json]
```

```python
from fontTools.ttLib import TTFont
from anulekha import analyse, finalize, IDENT, INDIC

font = TTFont("MyFont.ttf")
res = analyse(font.getGlyphSet(), "ka", [("ka", IDENT)], hint=None, profile=INDIC)
chosen, strokes, flags = finalize(res, fix=None, profile=INDIC)
```

## How it works

1. The outline is rasterised and thinned to a skeleton, which becomes a graph: lines, junctions, ends,
   corners and dots, with the stroke's width.
2. Every walk that covers every line is found (Euler paths, plus going back over a line where it must; pen
   lifts where the profile allows them), by branch and bound.
3. Each walk is scored: *cost = w₁ · extra travel + w₂ · turning + w₃ · direction*. The weights and
   directions belong to the script (`INDIC`: 0.4 / 0.4 / 0.2, left to right, top to bottom; `LATIN` adds
   pen lifts). The best few are kept as guesses.
4. On a page, the text is shaped with HarfBuzz, each glyph's path is placed, and the pen's speed comes from
   a sum of lognormal pulses, one per movement.

The method is chapter 3 of the thesis below. Fonts with an even stroke (monoline or low contrast) work best.
High-contrast, serif, brush and broad-nib designs give odd centrelines and need more correcting. Cursive
joining between letters is not handled yet.

## Documentation

- [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md): everything in detail: the editor, hands and their
  settings, packages, the page elements, file formats.
- [docs/NOTES.md](docs/NOTES.md): the decisions made and why, measurements, and open items.
- [docs/CORRECTIONS.md](docs/CORRECTIONS.md): every correction the analysis makes to a centreline, with
  measurements.
- [docs/CHANGES.md](docs/CHANGES.md): changes to how it behaves: what, why, how, and what was measured.
- **How it works**: in the editor at `/motion` (or `src/anulekha/app/motion.html` opened beside the library): the
  motion model explained with live examples.
- [demo/](demo/): a demo page (`python3 demo/build_demo.py FONT DUCTUS_JSON`, then
  `python3 -m http.server` in the repository and open `/demo/`).

## Citing

If you use Anulekha in research, please cite the thesis it is based on:

> Vinodh Rajan Sampath. *Quantifying Scribal Behavior: A Novel Approach to Digital Paleography.*
> PhD thesis, University of St Andrews, 2016. http://hdl.handle.net/10023/9429

## Licence

Anulekha is free software under the [GNU General Public License, version 3 or later](LICENSE). Fonts you
analyse and the packages you make from them stay under their own licences. The bundled
[harfbuzzjs](src/anulekha/vendor/harfbuzzjs/LICENSE) is under its own (MIT-style) licence.
