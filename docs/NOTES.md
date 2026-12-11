# Working on Anulekha

Anulekha (अनुलेख, "tracing") reconstructs the **ductus** of a font (how each glyph is written:
stroke order, direction, pen lifts) and writes text with it on web pages, with a model of how a
hand moves. It began inside the Ikshu Tulu-Tigalari font repository
(`~/personal/ikshu-tulu-tigalari`) and was moved out as its own package; Ikshu now uses it.
The owner wrote the PhD thesis this is based on (Sampath 2016, ductus reconstruction); the
method, the cost formula and the up / down stroke primitives come from it.

`README.md` introduces it (for the public), `docs/DOCUMENTATION.md` documents usage in full
(the old README, 2026-12-02). This file (`docs/NOTES.md`; the root `CLAUDE.md` only imports it) is **how to work here, the decisions made and why, and
where things stand** (written 2026-11-25 from a long session that built most of it).

## Working conventions (from the owner)

- **Never commit or push unless asked.** "commit" and "commit and push" are different requests.
  Work is often left uncommitted across several turns on purpose.
- **Commit before a major change** (refactor, restructure, large feature), or at least ask first.
- **"report"** means: answer / propose, do not implement yet. "do it" / "yeah" means implement.
- When proposing, give a clear recommendation; explain plainly (the owner prefers step-by-step
  explanations with a concrete example when something is confusing).
- Keep the owner's email and personal details out of anything sent to outside services.
- Commit messages end with the attribution line the session gives.
- **The remote** (2026-12-11, the owner): https://github.com/virtualvinodh/anulekha, public, `master`. Commits use the
  GitHub no-reply address (repo-local `user.email`; the history was rewritten to it before the first push: keep the
  owner's work email out). "commit" is not "push". The site, https://virtualvinodh.github.io/anulekha/, is built by
  GitHub Actions on every push to master (`.github/workflows/site.yml`: `scripts/build_site.py`); nothing built is
  committed.
- **Licence: GPL-3.0-or-later** (the owner's choice, 2026-12-02): `LICENSE`, `pyproject.toml`, a header in
  writer.js / elements.js (they are copied into other people's pages), and the site kit carries
  `anulekha/LICENSE` (`sitekit.license_text`). harfbuzzjs keeps its own (MIT-style) licence.

## Environment

- Python: the venv at `~/personal/ikshu-tulu-tigalari/tools/.venv` has Anulekha installed
  editable (`pip install -e ~/personal/anulekha`), plus fontTools, ufoLib2, ufo2ft, uharfbuzz,
  numpy, scipy, playwright (chromium installed), Pillow. Use it:
  `source ~/personal/ikshu-tulu-tigalari/tools/.venv/bin/activate`.
- Node 22 is available (used for fast tests of `writer.js` outside a browser).
- Servers the owner keeps running (do not kill them by pattern; kill by port/PID only):
  - `anulekha serve --port 8791` — the editor. Its Python and projects are **in the browser** (see **Python in the
    browser**; since 2026-12-11 the projects in the browser's database, the owner started empty there): a change to the
    analysis, `server.py`'s API or any `.py` reaches it on a page reload (`lib/anulekha.zip` is made again from the
    sources); restart the server only for its own part (static routes, `webbundle`). `~/anulekha-projects` (only
    Noto-Sans-Telugu-Thin; the rest in `.removed`) is what `anulekha serve --native` opens (restart after Python
    changes).
  - `python3 -m http.server 8790` in `~/personal/anulekha` — the demo at `/demo/`.
  - Ikshu's build server on 8765 — not ours, leave it alone.
- For tests: run a second editor on **8792** (`anulekha serve --port 8792`: Playwright's browser has a database of its
  own, empty in each new context: add the font through `POST api/projects` with X-Filename), or `--native` against a
  **scratch copy** of a project (`cp -R ~/anulekha-projects/Noto-Sans-Telugu-Thin <scratch>/projects/`), never the
  owner's real projects.
  Scripts that use the process pool (Compute) must run from a `.py` file, not stdin (spawn). In Playwright the
  browser's Python logs to its workers' consoles (`page.on("worker", …)`), not the page's.

## Layout

```
src/anulekha/
  geometry.py   outline -> raster -> Zhang-Suen skeleton -> centreline graph; dots
  paths.py      search (branch and bound over Euler walks + retraces), rank, analyse, finalize
  minis.py      miniatures: glyphs whose centreline is another's, smaller (structure only)
  pairing.py    two fonts' glyphs paired by what they write (the same syllables shaped in both): a font model's reach
  composites.py composites: one piece of ink written as several of the font's glyphs (a consonant + its sign touching)
  derived.py    derived glyphs: another glyph with more written on (aa from a), written as it, then what is added
  taught.py     Latin letters as taught (ball-and-stick, continuous print): the school order made guess #1
  headline.py   the headline (shirorekha): its band, lines cut where they leave it, each letter's body / head / above
  spline.py     B-splines over the centreline: fit (fewest control points within a tolerance), curve; the Line tool, Lines
  strokes.py    the stroke inventory: pieces of every letter's path, grouped by shape (the Strokes tab)
  graph.py      split points, join (a mark's centreline onto its base), rewrite, edit (skeleton edits)
  profile.py    writing habits (Profile: weights, direction, top_n, close, step_budget)
  compact.py    ductus.json -> the compact page format; page_data(font, d)
  build.py      the editor's Compute (parallel, cached by ALGO + profile + outline)
  units.py      "written as one": syllables from the project's texts, HarfBuzz clusters, GPOS
  webrun.py     the server in the browser (Pyodide): requests in memory, threads / locks / sleeps / process pools
                on the browser's workers (JSPI), the projects in memory and what changed in them
  webbundle.py  Pyodide and its packages (downloaded once, ~/.cache/anulekha/), the UFO wheels, lib/anulekha.zip
  web/          runtime.js (the page: starts the Python, sends it api/ requests), server.js (the server worker),
                pool.js (the pool's workers), storage.js (where the projects are kept), py/ (uharfbuzz and cffsubr
                stand-ins)
  package.py    the .anulekha package (build, from_project, read)
  scripts.py    each glyph's scripts (its character's, else by the font's substitutions) and Unicode names
  sitekit.py    a site kit (Put on a site): page + package + library + HarfBuzz in one zip, and the snippet
  server.py     anulekha serve: projects, fonts, fixes, texts, hands, package, API
  cli.py        anulekha serve | anulekha package
  app/index.html  the editor (one file)
  app/controls.js the setting controls (rows, sliders, choices, links, tabs), shared by the editor and the playground
  app/help.html   Getting started (/help): six steps, the marks on a card, the words; its pictures in app/help/
  writer.js     the page writer: layout with HarfBuzz, reveal, players, motion model
  elements.js   <anulekha-font>, <anulekha-text>, <anulekha-controls>
  vendor/harfbuzzjs/  HarfBuzz for Try it, the site kit and the demo (shipped with the package)
demo/           demo page + build_demo.py (makes demo/out/demo.anulekha)
docs/           DOCUMENTATION.md (full usage), NOTES.md (this), CORRECTIONS.md, CHANGES.md (behaviour changes: what, why, how, measured)
scripts/        build_site.py (the static site: what anulekha serve serves, for github.io), compare_ductus.py (two
                computations' pen paths compared: browser vs native), make_banner.py (the start page's banner: app/banner.anulekha + banner-OFL.txt), make_ranking_demo.py (the How it works page's Finding the order data), make_help_shots.py (the help page's pictures)
banner/         the banner's internal project (Banner: the font cut down to the word, fixes, habits; OFL.txt)
```

`ALGO` (in `__init__.py` and `build.py`, now **13**) must be bumped whenever the analysis output
changes, so caches recompute.

## The method (analysis)

Outline -> nonzero raster -> skeleton -> graph (nodes, edges, stroke width) -> every walk that
covers every edge (Euler + retraces) ranked by **cost = w1·extra travel + w2·turning +
w3·direction** (thesis eq. 3.3; Indic weights 0.4 / 0.4 / 0.2). Direction: half for the start
corner, half for movement against the writing direction. Paths are cut into **primitives** where
the vertical movement reverses (up / down strokes). Pieces: lower build level first; within a level, side by side in the
writing direction, a piece over or under another after it (longer first, dots as read) (`side_by_side`, ALGO 12,
2026-12-07; the owner: Grantha ai written right part first). Before: longer first, which stays as guess #2.

**Dots** (ALGO 9): a piece of ink with no centreline, or one shorter than DOT (1.0) × stroke
width, with radius ≥ SPECK (0.3 × width) and filling ≥ ROUND (60 %) of its bounding box, becomes a
tiny edge across its centre carrying `dot: radius`. Dots come after their glyph's strokes; ≥ 4
dots round a common centre go round it from the top (dotted circle). In compact data the radius
is the edge's 5th element. Known: ";" comes out comma first (fixable per font).

**Corners** (ALGO 10, 2026-11-26; the owner: "sharp turns are very important for handwriting").
Before, a corner was only a bend inside an edge, rounded by `smooth()`; a pointed apex thinned
into a junction + short spur, so the pen walked out to the tip and back (W, N, 3, and the tabs
where two arches meet in many Tigalari letters), or, with the spur pruned, the apex was cut off
(M's peaks ~1 width short). Now (geometry.py):
- **Apex**: a spur < APEX_SPUR 1.5 widths at a 3-way junction whose other two edges leave < 100°
  apart, the spur pointing within 35° of straight out between them -> spur and junction go, the
  arms join in a corner **at the spur's tip** (what the owner's manual Merge did). Ikshu's tabs are
  real ink (design), not noise; at first the corner was put where the arms' lines meet and missed
  them (curved arches): apex corners always go to the tip.
- **Corner**: on each edge's raw (unsmoothed) chain, turn over ±1.5 w ≥ SHARP_DEG 75°, with ≥ 45 %
  of it within ±0.5 w and ≥ 75 % of the turn over ±3 w (a corner, not a tight curve), ≥ 1 w from
  the ends. Placed where lines fitted to the arms (0.75–2 w out) meet, within 1.5 w, else as far
  towards it as stays 0.4 w inside the ink (blunt points; a sharp mitre's corner is ~0.5 w deep).
- Edges are cut there (node kind `corner`), each piece smoothed on its own (ends fixed: the corner
  stays sharp). Ids: the analysis's ids as before, first piece keeps its id, others get new ones
  after the last, like split points; `parts` -> the analysis's `cornerParts` (kept in the
  editor's entries), so a fix path saved over the uncut edges is read through it (finalize).
- The search walks `fold_corners(g)` (corners folded back; they offer no choice and turn the same
  in every walk), then expands paths: guesses as before (Ikshu, 1,511 glyphs: 1,179 identical,
  10 #1 changes, nearly all exact cost ties; 278 shape changes from apexes).
- Compact data: `cn` = corner node ids. writer.js `cornerPoints(edges, stroke, cn)` gives a
  stroke's points with `.corners` (arc lengths), carried by `segmentStroke` to `motion`: a corner
  always ends a movement (unless cutDeg is 180), and in free hand a join at a corner is never
  smoothed (whatever cornerDeg). Data without `cn` behaves exactly as before (checked: 1,685 font
  form + 169 free-hand strokes identical). Free hand at corners: Z cut the corner by 0.6 w, M 0.8,
  R 0.23 -> all ~0.1 w.
- Measured on Ikshu (generate_ductus on a copy): 750 / 1,274 glyphs have corners, 271 changed
  shape (apex), retrace flags 844 -> 709, worth checking 216 -> 170.
- Not converted: a spur that fails the apex test stays (e.g. one in aatutg.alt4); Merge it by hand.
- **Junctions** (ALGO 11, 2026-11-26; the owner: lines bend into junctions, "make them straight";
  measured first on Tigalari, then automatic + by hand): each straight line into a junction runs
  straight in, the junction moves to where they meet (`_straighten_junctions`); curved lines keep
  their curve. The Corner edit on a junction straightens it by force (`graph._straighten`).
  **docs/CORRECTIONS.md** is the record of every correction (thinning, nodes, loops, corners,
  junctions, dots, hand edits) with numbers and measurements: keep it up to date.
- **By hand** (2026-11-26): the skeleton edit `{"op": "corner", "at"}` (editor tool Corner, key C).
  At a node within CORNER_HIT 0.5 w: two edges -> made sharp (`_sharpen`: lines fitted to the arms
  0.75–2 w out meet there if they turn ≥ 30° and it moves ≤ 1 w; the first 0.75 w runs straight to
  it); a junction or a loop's own node -> `"sharp": True` (kept through as_graph / rank; compact
  `cn` lists corners and sharp nodes, so the hand treats them alike; not folded). Else a place on
  the line within 1 w is cut there and made a sharp corner. On a corner (the analysis's too) or a
  sharp node it undoes: the two edges join, the turn rounded (`_join_at(soften=w)`: a quadratic
  over 0.75 w each side); Delete on a corner rounds it too. The editor sends a node's own position
  (or the nearest point on the line), so the op finds what was clicked; corners drawn as small
  squares.

## The motion model (how the pen moves)

Every stroke is a **lognormal speed pulse**; pulses overlap and are **added as vectors** along
the path (Plamondon's sigma-lognormal model). Two modes:

- **Pinned** (default): the pen stays on the font's centreline; the model only sets speed.
  Each pulse's amplitude D is fitted so each stretch between "meeting points" (the slowest moment
  between two pulses' peaks) comes out at its length. If that fit oscillates (heavy overlap), it is
  redone with held meeting points and damped (sqrt) steps; if still > 5 % off, one even time
  stretch for the whole stroke (so speed never jumps). A pulse never peaks before the previous one.
- **Free hand** (`free: true`): the model draws the letter. Each stroke is cut into movements that
  one circular arc fits (ARC_TOL 0.6 × width); θs, Δθ and D per movement are fitted by
  Levenberg-Marquardt to the stroke written in the default hand (cached per stroke), with a
  second aim: **smooth joins** (weight `10^(-2 + 2.5·joinSmooth)`, default joinSmooth 0.3;
  joins where the font turns ≥ `cornerDeg` (100°) are corners, left alone). Without it the fitted
  directions at joins were a median 54° apart, hidden by overlap. Drawn every 1 ms; pen width
  `HAND_PEN` 1.15 × stroke width (measured: same ink as the font).

**What is the model and what is ours** (this confused us for a while; keep it straight):

| Setting | From the model? |
|---|---|
| σ (pulse spread / shape), μ (delay, a time scale) | yes |
| D, θs, θe per stroke (table) | yes (fitted from the font in free hand) |
| overlap of pulses adding up | yes ("ligation") |
| Tempo (480 ms × √(L/300)), "Bigger takes longer" (√L), Flow (overlap %) | **no: Anulekha's rules** for making start times (t0) and durations, which the model would fit from pen recordings |

The model has isochrony built in (duration independent of D): sizeLaw 0 matches it.

**Keep the start times** (`response`, default **on**): t0 comes from Tempo and Flow as if σ and μ
were default; σ and μ then change only the strokes, so they change the **overlap** (slower ->
more overlap, smoother, rounder; quicker -> pauses between strokes). Off: each start waits for the
changed stroke, so overlap stays at Flow and μ acts like a second Tempo. At default σ and μ both
are identical. It does not modify the model; it chooses how we generate its t0 input.

σ: rise time is kept, larger σ draws out the ending (`pulseShape`, `tm`); μ scales time. In free
hand with the box on, σ and μ are strong shape controls (σ 0.7 moves the letter a median 0.9
stroke widths); with it off they barely change shape.

Other hand settings (`writer.js` STYLE): sizeLaw, ovSmooth/ovSharp (Flow), cutDeg, split, lift,
pauses, variation (slow AR(1) drift at joins, shared by both movements), shake (fresh turns,
high-passed so the line wobbles without wandering), curve (bends tighter/wider, stroke keeps its
length), tilt (every θ turned), slant (a shear, `Anulekha.lean`), sigmaDown/peakDown (down-strokes'
own σ, μ; 0 = linked, see **Up / down link**), joinSmooth, cornerDeg, loop. Dots: a tap of `DOT_TIME` (0.55) × a short movement's time.

**Retrace loop** (`loop`, stroke widths, hand variants only; 2026-11-26): `cornerPoints` finds each
back-and-forth in a stroke (an edge then its reverse, extended outwards: out s0..s1, back s1..s2);
`loopLine` makes the line the free hand fits go round: a half circle of diameter d at the turn,
then the way back offset by d, easing onto the line over its last ≤ 2 widths; the side is away from the one
the pen turns to after s2, so the way back crosses over to it, a loop as in a cursive l (2026-12-03, the owner: the side
towards it, a hairpin, "is unnatural"; at a stroke's end: away from where it came, as before). Then (the owner: "may be loop
can be left or right") **loopSide** (Loop: 1 crossing, the default; −1 open, the hairpin, drawing exactly as before:
checked on Ikshu glyphs against the last commit), a two-position slider so a letter can have its own (checkboxes have no
per-letter override in the editor). The server drops RETIRED settings (`taper`, which the owner's Ikshu workbench had saved
while it existed) instead of refusing the save. Skipped where either leg is
shorter than 2d. Same-direction retraces (R's bar walked twice) are not loops. The pen is 1.15 w
wide, so a loop shows open from ~1.3.
**Landing and Hooks** (`landing`, `hooks`, hand variants only; 2026-12-03; the owner: a B "like 13", and the one-stroke B
"curved at the final"; named from the literature: in-air movement / pen-up strokes landing off target, and hooks,
the forensic examiners' initial and terminal strokes, coarticulation in graphonomics). One change: the pen's move through
the air is a movement of the model (`airPlan(a, b, style, seed, land)`: a pulse from the last stroke's drawn end towards
where the font's next stroke would start). Landing: it lands off by landing × the distance (half +x, the writing
direction; half random, seeded), `err` taken off again before aiming the stroke after (each stroke aimed by eye: errors
don't add up; chained, they did: 90 % 4 w at 0.05); a letter's first stroke stays at its place. Hooks: the pulse starts
(0.12 + 0.13 × hooks) × tempo ms before the last stroke ends (at most half its time) and the pen lands that long before it
ends (`hookEnd`, `hookStart` on the lines, 1 ms apart); a fixed time, so a long move hooks hardly more than a short one
(a share of the air time first: up to 13 w); the time in the air that much shorter. Not across taps (dots). Three places
chain strokes, all changed alike: writer.js `reveal` (precomputes a letter's lines, then hooks; the last stroke hooks
towards the next letter when it follows at once on the same line, gap ≤ GAP.cluster, `carry`; a hooked line is drawn by
time, `byTime`), the editor's `timeline` (within the letter), pen-demo's `timeline` (a shape's `exit`: where a next
letter would start; the B's: on the baseline to the right). Ikshu: Landing 0.1 moves strokes after a lift 0.50 w (median;
90 % 1.86), 0.3: 1.50 (5.57); Hooks 0.25: ends 0.20 w (0.57), 0.5: 0.56 (1.05), 1: 1.86 (2.35), writing 3–6 % quicker.
Defaults identical: the page writer on 160 Ikshu glyphs in font form and three variants vs the last commit's library;
the editor's timeline 1,197 / 1,197 vs the old function; the demo pages' shapes 113 / 120 (the 7: dots now at their
centre, were 20 units off). On a B hooks hardly show (both its lifts and its end are on its own ink), so the motion page
shows them on "=".
**Tapered ends** (tried 2026-12-03, removed: "doesn't do much"): the pen's width following a pressure envelope in time
(rising over 0.15 × tempo ms, falling over the last 0.3 × tempo, to 0.25 of the pen), drawn as a swept round pen. Being in
time, it showed only where the pen still moves at a stroke's end (with Hooks: a thin flick); the model brings every other
stroke to a stop, so the ends stayed nearly blunt. If tried again: taper by distance, or with Hooks on by default.

**Per-letter settings** (`letters`: {glyph name: {setting: value}} inside a hand's settings;
2026-11-26, the owner chose "each hand keeps its own"): `Anulekha.letterStyle(hand, name)` puts them
on top; `reveal` takes each placement's own hand (pauses, tilt, slant, motion, air time; units by
unit name), and `handStyle` keeps `letters` for font-form hands (only FONT_FORM keys then apply).
The editor's timeline does the same. The server checks them like any setting (`LETTERS_MAX`).

Lessons from getting here (don't repeat): scaling every turn curls letters (headings integrate);
independent per-movement jitter kinks joins; fixed pulse durations made large σ spiky (σ must
keep the rise time); stretching time per segment made speed jump.

## Hands

- **Two kinds** (decided 2026-11-25). **Font form**: traces the font's outline; only settings that
  change the speed and never the shape apply (`Anulekha.FONT_FORM`: tempo, cutDeg, split, lift,
  pauses; `handStyle()` resets the rest to STYLE inside `motion`/`airTime`/`setStyle`). Why: flow,
  σ, μ, sizeLaw, down-strokes, variation also move the free-hand line (measured, median 0.1–0.9
  stroke widths), so applying their timing to the fixed outline would time it with a pen that writes
  a different letter (the owner's objection). STYLE is what the free hand is fitted to, so font
  form's speed is that of a pen that writes the outline. **Hand variants** (`free: true` in the
  hand's settings): every setting; the model draws. Possible later: refit D/θ per hand so flow/σ could return to font form
  consistently (not started; measure fit error first).
- **Presets** live in the library (`Anulekha.PRESETS`: Fluent, Careful = font form (speed, lifts,
  pauses, cuts only); Unsteady = variant).
- **Saved hands** are per project (`anulekha.json` `hands`), with save as / rename / delete /
  export / import in the editor.
- **Which hand a page writes in is the page's choice** (2026-12-04; the owner: "let the plugin do this … they set the
  default hand"; the ★ was hidden: only on saved traced hands, and no project had one). The library always offers two
  of its own, **Default** (traced, STYLE) and **Default freehand** (`{free: true}`, elements.js `FREE_DEFAULT`), the
  hand menu Traced › Default, presets, saved / Freehand › Default, presets, saved (`handLabel(name, inMenu)`: both
  "Default" under their heading); `hand="NAME"` on `<anulekha-font>` (new, read in `handsChanged` until a hand is
  picked) or on the controls; a reader's remembered pick wins. The ★ is gone from the editor (`HAND.defaultHand` kept
  null, so a save clears an old one; the server still accepts the field), the package no longer publishes it
  (`from_project`, `teaser`: no default; manifest `default` / `defaultHand` stay for older pages, unused;
  `project_default` kept for Ikshu's compile_test_page), the site kit's Hand menu: Default (traced) / Default freehand /
  saved. The banner names its hands (make_banner `HANDS` Quick + Flowing; the start page `hand="Quick"`; pen paths
  byte-identical, the font only head.modified). The Handwriting panel's slider settings (`handwriting`) were the
  **workbench**: saved, never published. (We first published the workbench as the Default, which silently made Ikshu's
  page 75 % slower; that is why ★ existed.)
- **The font's own Defaults** (2026-12-07; the owner: "can't the changes I make override the default values … the whole
  overriding thing is confusing", after Try it ignored a headline order set in the panel): the panel always edits a hand
  by name. `HAND.edit` {free, name}: name null = the font's own **Default** of that kind, else a saved hand of that kind;
  `HAND.draft` = `draftOf(edit)` (its settings over STYLE), saved as it changes (`handSaveNow`: a Default to POST
  `…/P/defaults {defaults: {traced?, free?}}` as `defaultOf` (only what differs from STYLE, so a later library default
  reaches it; letters of its kind), a saved hand to POST …/hands). anulekha.json `defaults` {traced, free}
  (`Store.defaults`: from the old `handwriting` when missing, `package.split_defaults`; `set_defaults` keeps a traced one
  to FONT_FORM). Packages (`package.own_hands`, from_project and teaser) carry them as hands named "Default" and
  "Default freehand"; elements.js `handList` puts those in place of its own two (a library from before ignores them:
  first of a name wins). So Try it, Teach, the site kit, the start page's cards and pages write in them. Panel: kind
  tabs, **Editing** Default · saved hands of the kind (✎ ×) · ＋ New hand… (`handNew`: a copy of the one edited), **Start
  from** the presets of the kind (`handStart`: settings replaced, the letters' own kept, Undo), "n changed from the
  library's · Reset" and a dot on each changed row (`changedKeys`, `markChanged`); "Save to …" and HAND.from are gone
  (every change is kept at once). `editSwitch(e)` saves what is waiting first; per kind the hand last edited
  (`HAND.lastOf`, localStorage `anulekha.handEdit.PID` {kind, traced, freehand}); `editKeep` also writes Try it's
  remembered pick (`anulekha.hand.try`) and Teach's (`anulekha-teach.P/F`.hand), and both pages set `hand=` from it, so
  they open in the hand being edited. Saved hands now keep `headline` and `response` (they were dropped: `handKeys`);
  "Default" / "Default freehand" are refused as saved hands' names. Moved over (2026-12-07, a script, backups kept in the
  session): each project's old panel settings into its Defaults, what differs from STYLE (Gratha Final freehand ovSmooth
  0.45; Devanagari headline 2 in both; Tamil freehand 6 settings; Grantha none); **Ikshu's left at the library's**
  (`defaults` empty: its old panel settings, the ones that slowed its page, are still in `handwriting`, unused).

## Packages and pages

- **`.anulekha`** = zip: `manifest.json` (name, project, font, family, script, letters, default and
  defaultHand (unused since 2026-12-04), hands, counts), `font.ttf`, `ductus.json` (page_data + script + letters),
  `hands.json`. Every character with a pen path is in script/letters, Latin too (we once
  excluded ≤ U+007F; that broke Latin fonts).
- Made by the editor's **Export package**, `anulekha package --project DIR --font ID -o X`, or
  `anulekha package FONT DUCTUS_JSON -o X [--hands F]`.
- A page: `<anulekha-font package="X.anulekha" register="Family" family="Family"
  harfbuzz=".../index.mjs" presets>`; the library unzips it with `DecompressionStream`. A page
  opened from disk can't fetch, so it carries the zip inside: `package="#script-id"`.
- The hand menu (when the font offers more than Default): Default, then optgroups **Font form** /
  **Hand variants**. Picking a variant shows the text in the hand (`W.showHand(root)`: real text
  invisible underneath), drawn progressively: measure all, then on-screen words first, ~12 ms
  slices, each word replaced in place, a thin bar on the controls (`anulekha-show-progress`);
  drawings cached per hand (last 4, cloned `<g>`s; variants only: font form uses masks with ids);
  hidden tabs skip and redraw when their size changes. The controls' **outline** menu (the writer's `guide`; replaced the
  Font form button; `fontEl.fontForm` remains as script API only): font form hands Font form / None,
  variants Font form / Hand / None; defaults auto (font form: font, variant: hand), picks kept per
  kind on the anulekha-text (`pickGuide`). Menus are custom popups (`menu()` in elements.js), not
  `<select>` (its list can't be themed). Controls attributes / properties: hand (the reader's
  remembered pick wins), outline (`guide` still read), speed. Named outline, not guide: Ikshu's page
  has its own unrelated "Guide: Word/Syllable". A variant's writing
  ends in the still view, the writing's layer kept until that view has drawn (`view.whenDone`).
  The old `free` attribute on controls is ignored. Measured on Ikshu's Sample Texts (120 words):
  ~3.5 s, first words ~0.1 s, back to a drawn hand ~0.6–0.9 s, longest stall ~0.4 s (one long
  syllable's first fit).

**Surfaces** (2026-12-08; the owner asked about stone, palm leaf, vellum / papyrus and ruled paper, then "do it all"):
writer.js `SURFACES` {paper, ruled, palm, papyrus, vellum, stone} (label, ink, bg = `texture(base, layers)`: feTurbulence
layers in an SVG data URL, stitched tiles; rules; groove [depth × stroke, shadow, opacity, light, opacity]; scratch;
blacken; wet {cap, fade, dip, bleed}; chisel; pace; keep), `surfaceCss()` (injected with CSS), `filterFor(name, px)` (a
hidden svg's defs, one filter per surface and stroke px to 0.5; a groove's walls max(0.25, depth × px), the lit one × f²
and the shadowed × (0.6 + 0.4 f), f = clamp((px − 2) / 6): thin strokes were washed out by the lit wall), module `SURF` (element → {name, off}), `inkFor(S, text)`
(the word's starting ink from `strHash`). Instance: `surface(root, name)` (a `.ikd-layer.ikd-sf-bg` first in root,
isolation: isolate, class `ikd-sf-NAME`; ruled: `draw` groups text rects by baseline, lines from `lines(sample)`'s new
`body` (the lower quartile of tops: x-height, not the capitals' median `height`, which Teach keeps), `top`, `bottom`;
ResizeObserver + MutationObserver + fonts.ready; the background put back when a page replaces the text, 2026-12-09), `dress(svg, k, S, name)` (the filter group), `chips`. playInline: `SF`,
`keepSegs` (free or SF.keep: words kept drawn), `pace` on the clock, the word's svg in SF.scratch, no ghost under a groove
(it embossed: since 2026-12-09 the outline is a group of its own under the filter, `.ikd-guide`, 0.3, and the words to come 0.3), `onStrike`; finish: the palm wipe (`.ikd-soot`, each kept word's colour by a delayed transition from its x)
before `end`. showHand: the cache key has the surface, `dress`, `ink`. reveal: `ink` (gradient `ikd-ig-N` along each
stroke from l0 to l1, `MK` for the mask's strokes, pools from `lengthAt` sampled every 8 ms: start 1, end 0.8, slower than
35 % of the stroke's peak, 0.6 w apart, opacity 0.22 × strength; dips: an air record standing still), `chisel` (q in steps;
`onStrike` at each), settle keeps masks under ink. The hiding highlights clear text-shadow too (Chromium ignores it there,
so stone's carved CSS text-shadow is `:not(:has(> .ikd-layer:not(.ikd-sf-bg)))`). elements.js: `surface` attribute
(observed), `.surface`, `pickSurface`, `applySurface` (stops a writing, redraws the still view), `keepDrawn` true on a
`keep` surface, options' `surface`; controls `.anulekha-surface` menu ("on"), `surface` attribute as the text's default.
**Tools** (the same day): `TOOLS` {pencil, stylus, reed, quill, chisel} (label, len, angle (degrees clockwise: the shaft
runs down to the right), svg along +x from the tip at 0, 0; the chisel's `.ikd-mallet`, CSS `ikd-hit`), each surface's
`tool`; `makeTool(name, parent, angle)` -> {place(x, y, lift, em) (TOOL_EM 2.2 em long, scaled 1 + 0.07 lift, its shadow
`.ikd-tool-sh` 3,4 -> 11,14 off; lean ±5° from x speed), hide, strike (≥ 150 ms apart), remove}. reveal's `opts.tool` is a
callback {at(x, y, lift) | at(null), strike()} used by movePen / airPen (lift sin(πu), dips 1.8×) in place of the dot.
playInline: `toolName` (opts.tool: auto = SF.tool, dot, a name), `toolAngle` (quill on a broad nib: 90 − nibAngle),
`toolFor(s, k)`: one tool in its own svg in the layer (px, z-index 3), only when k·upem ≥ TOOL_PX 28; at(null) before a
word's first stroke glides from the last place (`toolLast`) to its start, lifted; hidden at finish. elements.js: `tool`
attribute / `.tool` / `pickTool`, options' `tool`, the on menu's "Writing with" (the surface's tool / A dot).
**Tints, inks, colours** (the same day; the owner: colour for papyrus / vellum / paper, "different ink types for paper (say
fountain or ballpoint)"; I reported two steps, the owner: "do it"): the per-surface colours moved out of CSS into data.
SURFACES[s] {label, tints {name: hex | {bg, ink}} (first = default; paper's `page: null` = no background), inks [INKS
names], plain (paper: no ink unless asked), rules, scratch, blacken, keep, chisel, pace, radius, layers, groove};
`INKS` {pencil, ballpoint, fountain, felt, dip, stylus, reed, quill, chisel}: label, tool, colors (INK_COLORS names, first
= default), base (opacity), pool, blob (ballpoint), grain (pencil: `filterFor('grain')`), wet {cap, fade, dip, bleed},
multiply. `INK_COLORS` (cut = null: the groove's own, shade(tint, −0.57)), `METAL` {gold, silver: [light, dark]} (a groove
filter turned round: raised). `resolveLook(name, {tint, ink, color})` -> L {name, S, tint, bg (texture(tint, layers)),
inkName, ink, color, colorName, scratch, metal, multiply, keep}; module `SURF` root -> {look, off}; `lookOf(root)`
(PAGE_LOOK when none); `surface(root, name, o)` returns at once for paper + page tint + no ink (so Page is untouched), sets
`color` and `--anulekha-ink-NAME` on the root; `inkFor(L, text)`; `dress(svg, k, L)`. `cssOk` = window.CSS.supports
(writer.js's own `const CSS` is its stylesheet: a custom colour was silently refused). Tools added: ballpoint, fountain,
marker, dippen (coloured parts in currentColor = L.color). elements.js: `tint` / `ink` / `ink-color` (observed), getters,
`pickLook({tint?, ink?, color?})` (a new ink clears the colour pick), `.look` (`_look`, set by applySurface, which
refreshes the controls), keepDrawn = `_look.keep`; controls: on ▾ + Colour (tints), **with ▾** (`.anulekha-ink`, INK_LABELS:
the surface's inks, "The page's own" on paper, Colour). Checked: CHANGES.md.
**Colour boxes, tool checkbox** (the same day; the owner asked): after on ▾ `.anulekha-bgcolor` (input type=color ->
`pickLook({tint: hex})`), after with ▾ `.anulekha-inkcolor` (-> `pickLook({color: hex})`; resolveLook keeps a colour with no
ink: the page's own text in it) and `.anulekha-toolshow` (checkbox -> `pickTool('auto'|'dot')`, replaces the menu's Shown
writing; disabled with no ink). `toHex` must not touch the text's DOM: a probe element in it stopped every writing.
Page draws byte-identically (reveal's SVG vs HEAD, see CHANGES.md). **Palm's cut** (2026-12-09; the owner: palm "doesn't feel like scratching"):
SURFACES.palm `cut` (in place of `groove`), `scratch` 0.32 (lighter), `pace` 0.6, `even`; `cutOpt`, reveal `opts.cut`
(`own` = free || cut: a visible hairline `cutW(w)` = max(0.3 w, CUT_MIN 1.2 px), no mask), `filterFor('cut')` (dark edge
top left, light bottom right, outside the line), `evenPlan` without Learn's plan; `carved` = groove || cut. Not done: painted-then-cut for stone (Roman ordinatio),
the stone guide for the word being cut, Teach / the editor's previews on surfaces, other browsers checked.

## Skeleton edits (2026-11-25)

A glyph fix may carry `"graph": [{op: delete|merge|move|corner, at, with|to}]`, applied by `graph.edit`
to the centreline as found, then `rank(as_graph(...))` again (`build.edited`). Nodes are named by
position (nearest within 1 stroke width; the editor hits within 0.8), never by id. An edited glyph's
ductus.json entry keeps the original in `base` (nodes, edges, candidates, searchFlags) plus
`graphEdits` / `graphProblems` (compact: `ge`, `gx`); refinalize and Compute always edit the base.
A fix of splits and/or graph without a path means guess #1, broken at the split points
(`graph.lift_breaks`). Editing drops the fix's path/candidate (they name edge ids). After an edit a
node left with two edges is dissolved only if the line runs on through it (turn < SMOOTH_DEG 45°),
else kept as kind `corner` (owner, eetutg.alt1: deleting a spur fused e1 into a new e6 and "lost"
it); an explicit delete of a two-edge node still joins them. Merge of an end with a junction goes to
the end's place (the junction keeps its id); `"to"` (optional) places a merge (a node dropped on
another in Move). Modes are off by default, not sticky (Esc, another glyph), with a banner; only
presses on a node go to the mode (the owner had lost tracing and double-click splits to a mode left
on; two accidental saved moves in u11380 / u11392 came from that). Merge removes
an edge between the two nodes if shorter than 1.5 widths **or no longer than 1.2 × their distance**
(the analysis already joins junctions closer than BRIDGE 1.5, so the spec's 1.5 alone never fired);
a curve stays as a loop. Move bends each edge with a smoothstep falloff over min(half the edge,
3 widths) (`_bend_end`, mirrored in the editor's `duBendEnd` for the live drag). No edits: output
identical (checked: refinalize over the Ikshu project, Ikshu's own ductus.json byte-identical).
`POST …/fonts/F/graph {glyph, graph}` previews (not saved); `…/preview` takes `graph` too. Not
for units (they pick glyph edits up at Compute). ALGO not bumped: the cache holds the unedited
analysis.

**Node** (2026-12-02; the owner: A "needs a retrace", so a node in the middle of the arch): the skeleton edit `{"op": "node",
"at"}` (`graph._node`, editor tool Node, key O, ◎). On a line: cut there, a node of kind `node` with `"stop": True`, no turn
made. On a two-edge node (a corner): marked `stop`, staying a corner. On a stop node: undone (a `node` joined into its line
again). Why a new kind: the search walks `fold_corners(g)`, which folds every corner away, so a Corner on a line gave the pen
no place to turn back; `fold_corners` now skips `stop` nodes, and the final kinds keep `node` (not `corner`: the hand does not
end a movement there; compact `cn` leaves it out). `stop` is carried by rank's output and `as_graph`; compact lists stop nodes
as `sn` (the editor draws a ring); an edit's clean-up never dissolves one. The guesses start strokes at ends, so they do not
start at a node: the retrace comes from Trace (checked: a traced A.alt2 in Shantell, top -> left foot -> back up -> right foot,
then the bar, is recorded as [["e1-","e5-","e5+","e1+","e7+","e6-"],["e4+","e2+","e3-"]] and finalizes with no error). Costs of
the same walk change a little with the node in place (Shantell A.alt2 #1 0.206 -> 0.234). Glyphs without a node op: unchanged.
Written up in docs/CHANGES.md.

**Delete a line, pull apart** (2026-12-11; the owner: two lines between the same nodes, and a junction the thinning
merged "so that when I move the duplicate node I will get a short edge"): `{"op": "delete", "at", "line": true}` (the
Delete tool, a click away from nodes; `SK.hover` dashes the line) and `{"op": "pull", "at", "to", "lines"}` (`graph._pull`,
`pull_point`; Move with Shift: `duPullEnds` / `duPullPick` / `duPullLive`, then `duPullToggle` replaces the edit while
`SK.pulled`). CHANGES.md.
**Lines: splines** (2026-12-07; the owner: "the skeleton … is not editable"; the thesis laid a B-spline over the skeleton
to shape the centreline by taste; ka's top bar "basically a straight line"; I reported a full spline tool, then a lighter
one, the owner: both, the spline "as an option", and "an overall setting as well"). `spline.py`: clamped uniform
B-splines (degree min(3, n − 1); `basis` Cox–de Boor, `evaluate`, `curve(ctrl, w)` resampled every STEP 0.25 w), `fit(P,
w, tol, n=None)`: points resampled evenly, 2 control points (straight) if within tol, else 4…MAX_CTRL 16 by least squares
with the ends fixed, parameters refined ITER 3 times by projection; n: exactly that many (the editor's − / +).
`straighten / smooth (SMOOTH_TOL 0.3) / bend` shape a stretch s0..s1 (`_splice`); bend: smoothstep from the place to
both ends (ends stay). **The Line tool** (B, ⌇): graph ops `straighten {at, to?}`, `smooth {at, to?}`, `bend {at, by}`,
`spline {at, ctrl}` (`graph._line_edit`, LINE_OPS, LINE_HIT 1 w; a spline's ctrl turned round if given the other way,
its ends put on the line's nodes); nodes and ids unchanged, so the editor keeps the fix's path (`duSkelApply(ops, note,
{keepPath, stay})`: a picked guess kept as its path); `build.carry` scales `by` and `ctrl`; check_fix. Editor: `LN`,
`lnDown` / `lnLive` / `lnDrop` (SK.drag.line 'bend' | 'ctrl'), `lnApply` (a spline edit of the same line replaces the
last op: LN.op), `lnFit` (POST …/fonts/F/fit {points, w, n?} -> {ctrl, max}), `splPoint` / `splCurve` (de Boor, the
live drag; the server's curve is what is kept), `lnBend`, `lnDraw` (the line shaded, its part, the control polygon,
ends square), `lnBar` (#du-line-bar), `lnInk` (points outside the outline with no ink within 0.5 w: a note).
**Runs** (the same day; the owner: "select a bunch of nodes and straighten it to a line … with just two end nodes"):
`{"op": "run", "at": node, "to": node, "via": [nodes]}` (`graph._run`, `_route`: the shortest way along the lines through
the nodes in order, no node twice; not dots or loops): straight from the first node to the last (they stay); a node
between with two lines goes (the stretch becomes one edge, a new id, level the lowest; `edit(..., log)` gets {op, new,
from: [[id, forward]]}, build's `graphMerged`, returned by POST …/graph as `merged`, not stored), a junction or stop node
stays, moved onto the line by its share of the way, its other lines bent to it (`_bend_end`). Editor: in the Line tool a
click on a node starts `LN.run`, Shift-click adds / removes, `lnRoute` (the same route, drawn shaded with the chord
dashed), the bar's Straighten; `duRewritePath(path, merges)` (the lines in a row, either way, -> the new one; null if a
path uses only some of them or a stroke ends inside: the path dropped, guess #1, as other skeleton edits; also with split
points). Checked: ITF क bar n1 -> n3 through the junction (it stays, the stem follows), a corner on e4 then e4 + e8 -> e9
with a picked path rewritten [... "e8-", "e4-"] -> [... "e9-"]; undo / redo; Ikshu and the banner byte-identical.
**Spline mode** (the same day; the owner: the Line button "should act like a B-spline mode … show all the control points
by default", and with the habit on "only make the control points visible"): edges carry `ctrl` (a → b, rounded to 0.1:
`spline.rnd_ctrl`) from `fit_lines`, a `spline` or `fitall` edit; kept through rank's output, ductus.json, `as_graph` and
`graph.edit`, dropped where an edit changes the line's points otherwise (`edit` compares points per op) and by
`graph.split`; compact `sc` {eid: ctrl} in the editor's data only (cut=False). `spline` edit `was` (the control points
before, oriented and snapped like ctrl): `spline.local` = the line resampled + S_new(t) − S_was(t) at each point's nearest
parameter on S_was (`params`, never going back), so only the stretch the moved points govern changes (cubic, n points:
a point governs up to 4 of the n − 3 spans; with 4–6 points that is most of the line). `fitall {tol?}` (no `at`:
`OPS_ANYWHERE`; check_fix): every line ≥ MIN_LEN refitted, ctrl stored. POST `…/fit` takes `{lines: {id: points}, w}` too.
Profile key `["lines", tol, 2]` (2: lines keep ctrl; older caches recompute). Editor: `LN.all` / `LN.stored` / `LN.of` (the
`duG()` object they are for: reloaded in `lnDraw` after every edit, `lnLoadAll`: sc where its ends sit on the line's,
else fitted in one request), `lnCtrlAt` (any line's interior point, the picked line first), the drag's preview
`splParams` + `splPoint` (as `local`), drop -> `{op: spline, at, ctrl, was}`; again on the same line replaces it, keeping
the first `was` (none if the edit before made the line that spline: − / +); a node pressed: `SK.drag.ln`, dragged -> Move
(`stay`, `keepPath`; dropped on a node: merge), clicked -> `lnNode` (the run); the bar with nothing picked: "n of m lines
splines" + **Spline all** (`fitall` 0.15). Checked (scratch ITF, habit on / off): see CHANGES.md.
**Writing habits › Lines** (`Profile.lines`: None | tolerance; key(search=True) + ["lines", tol, 2] only when set, so other
fonts' caches hold): `paths.analyse` refits build_graph's lines (`fit_lines`, not dots, not < MIN_LEN 1 w) before
ranking. Measured (2026-12-07): fit 4 ms a line, median 4 control points, 99 % within 0.15 w (worst 0.34 w at 16 points);
ITF Devanagari (1,039 glyphs, no fixes) 0.15: lines moved median 0.05 w (90 % 0.12), straight lines 1,202 -> 2,623, #1
drawn differently 113 (all with #1 and #2 within 0.005 in cost: near-ties; 81 became the old #2); 0.3: 0.10 w, 4,945
straight, 124 differ. Ikshu (1,500) 0.15: 0.09 w, 1,038 -> 2,289 straight, 35 differ; 0.3: 31. Compute 17–27 s with the
pool. Off: Ikshu and the banner byte-identical. Fixed with it: the project info read ductus.json's profile key with a
regex that allowed one nested list (`_json_list_at`). Checked in the browser (scratch ITF): pick, drag a point (path
kept, one spline op replaced on a second drag), −, Straighten, Shift-click part + Smooth, bend, off-ink note, undo, Esc,
saved; Lines: Spline applied and computed; no console errors.

## Python in the browser (the default since 2026-12-10)

The owner: one version, the WebAssembly one the default ("I want to maintain just one version"). The Python is the
same; only where it runs changes. `anulekha serve` serves the pages, nothing more; the editor's
Python (server.py's Store and requests, the analysis) runs in the browser in Pyodide 314.0.8 (Python 3.14, numpy 2.4.6,
scipy 1.18.0, fontTools 4.62.1), the projects in the browser's database. `--native` runs it in the server as before,
the projects in a folder (`~/anulekha-projects`; quicker: Compute ~3× faster; and for browsers without JSPI). A static
copy (`scripts/build_site.py OUT`, 45 files, 37 MB) runs on any static host (github.io) the same way. (2026-12-11, the
owner: "we want localstorage for the files … we don't [want] a storage in the local folder"; then: "wouldn't it be better
to use the local database": IndexedDB, not OPFS. First the server kept the folder through `/fs/`, and a static copy used
OPFS or a folder picked in Chrome / Edge: all three gone.)
- **The page** (`web/runtime.js`, first in index / try / teach): `window.fetch`, `navigator.sendBeacon` and clicks on links
  to `api/…` go to the server worker (a beacon: sent, but returns false so the editor asks before leaving: the worker goes
  with the page). Needs WebAssembly JSPI (`WebAssembly.Suspending`): Chrome / Edge 137+, Firefox 153+, Safari 27+
  (caniuse; Safari not tried: this Mac has 18.6); without it a note (and `--native`). `navigator.storage.persist()`
  asked at the start. `ANULEKHA_NATIVE` (set by `--native`): it stands aside. `AnulekhaRuntime` {ready, mode, info
  {python, ms}}; the start page's `whereKept()` line (this browser, this address). anulekha serve without `--native`
  keeps no projects: `make_handler(None)`, `api/projects…` there answers 404 with a note (the browser's Python answers
  them in the worker); the CLI refuses a projects folder without `--native`.
- **The server worker** (`web/server.js`): Pyodide + packages + wheels + `lib/anulekha.zip`; `webrun.setup` patches
  `threading.Thread` (a job beside the requests, run by `callPromising`), `threading.Lock` (waits by sleeping),
  `time.sleep` (JSPI `run_sync`), `ProcessPoolExecutor` / `as_completed` (`webrun.Executor`: pickled calls to the pool),
  `os.cpu_count`, fontTools' `have_uharfbuzz` (off: the stand-in can't repack). A request: `webrun.handle` =
  `server.answer` (the Handler in memory; build_site uses it too) via `callPromising`, so while a job waits the requests
  are answered; work that never waits (composites.find, ~13 s) holds the worker. HarfBuzz: `web/py/uharfbuzz.py` on
  harfbuzzjs (imported in boot: a module that awaits its WebAssembly at the top made the worker drop the boot message).
- **The pool** (`web/pool.js`, `Pool` in server.js): workers with Python of their own, min(cores − 1, 8, deviceMemory GB);
  started at the first pool (~3–5 s); each gets the projects folder as it is (`webrun._snapshot`: a zip of everything
  but histories and dot-folders, sent again only when it changed), then the initializer per pool, then calls.
- **Storage** (`web/storage.js` `dbStore`): IndexedDB `anulekha`, store `files` keyed by `path`: {path, data, mtime ms}
  (the time as the Python wrote it, so caches keyed by it hold across visits), an empty folder `x/` with data null;
  loaded whole into `/projects` at the start (`webrun.load_entries`; not records under a dot-folder; `.removed`, where
  Remove puts a project, emptied then: Remove frees the space), written back after every request and every 3 s while a job runs (`webrun.changes()`: files written,
  folders made, files and folders gone), each write-back one transaction (`apply`; failed: `forget` the writes, written
  again next time). **One editor tab at a time** (2026-12-11, the owner): runtime.js holds a Web Lock while the editor
  is open; a second editor tab asks ("Use this tab"), the first saves (`AnulekhaRuntime.beforeHandover`), stops its
  worker and shows "stopped"; Try it / Teach (`data-reader`) write nothing back and offer a reload when the editor saves
  (BroadcastChannel). See CHANGES.md.
- **Project files** (2026-12-11, the owner: "just do the project download and import first", ahead of the Noto gallery
  whose Edit a copy will use it): `Store.export_project` -> `NAME.anulekha-project` (a zip: `anulekha-project.json`
  {format 1, name, id, algo, exported, times {path: mtime ns}} + `_project_files`: everything but dot-files, histories
  and build/ other than each font's ductus.json and glyphs.json, so a copy opens computed, not stale);
  `is_project_file` (PK + the mark + anulekha.json), `import_project` (only anulekha.json, fonts, fixes, texts,
  categories, the two build files; a path outside refused; the fonts must be in it; name " 2" if taken, folder "-2";
  times put back; removed again on failure; PROJECT_MAX 1 GB unzipped). GET `…/P/export`; POST `/api/projects` with
  X-Filename takes a project file too (`imported`). Editor: the card's Download, New accepts `.anulekha-project` (no
  Update question for it). Telugu Thin: 0.99 MB, 0.1 s; read back the same files with the same times; computed, not
  stale. Browser: downloaded from one fresh browser, read into another in 3.3 s, no Compute, the fixes the same. Per browser and
  address; cleared with the site's data. The help pictures (`make_help_shots.py`) use `--native`.
- **The service worker** (2026-12-11, the owner: "cache pyodide js and other stuff as much as possible"; github.io sends
  every file with max-age=600 and new ETags at every deploy, so each push made visitors download the ~37 MB again):
  `web/sw.js`, served at the site's root `/sw.js` (scope: the site) with `__HEAVY__` = `webbundle.heavy_version` (Pyodide's
  version, the packages, the wheels, HarfBuzz's file sizes) and `__EXTRA__` = the help pictures. lib/pyodide/, lib/wheels/,
  lib/harfbuzz/: cache first under `anulekha-bundle-HEAVY` (older ones deleted at activate); the rest: network first,
  `anulekha-pages`, the copy when offline (a page by any query); the pages, library and help pictures kept at install;
  api/ untouched. runtime.js registers it before the Python starts and on a first visit waits (≤ 6 s) until it controls
  the page, so the workers' downloads (server worker, the pool's, which it controls too) go through it. Not in --native.
  Measured: a second visit fetches none of the bundle (10 small page files, network first); offline the editor, Teach
  (never opened) and help open and Python starts; a changed bundle replaces the old copy. See CHANGES.md.
- **The pages** have one set of addresses: `index.html`, `try.html`, `teach.html`, `help.html`, `motion.html`,
  `playground.html`, `lib/…`, all relative (the old `/try`, `/help` … redirect); fonts as `FontFace` from fetched bytes
  (CSS `url()` would not go through the runtime), the Strokes print window's font as a blob.
- **Line names** (ALGO 13): `build_graph` took a line's first end from a set's order, which follows hashing, and
  wasm32's hashes are 32-bit, so the browser named lines (and their a / b) otherwise than native in 1,187 of Ikshu's
  1,500 glyphs, and a fix saved by line names read the other way (Telugu eetelu). Now sorted: Telugu 791 / 844 glyphs
  identical browser vs native, 22 drawn the same, 31 only the order of exact ties; native line names changed once (the
  owner: fixes are demo data); the banner's fixes still draw the same (all 34).
- **Measured** (12-core Mac, Chromium, 8 workers): start 2.8 s (cached), Telugu 844 glyphs ~24 s (native 6 s), Ikshu
  UFO 1,572 glyphs 31 s; compiling Ikshu's UFO (ufo2ft) 23 s. Checked: the grid, the workspace (a guess saved to the
  folder), Try it, Teach, Export package, the site kit download, a UFO added, compiled and shaped, `--native`, the
  static site (a font added, computed, still there after a reload); no console errors. Not checked: Firefox, Safari 27, a picked
  folder (needs a real click), make_help_shots in this mode.

## The editor (anulekha serve)

Projects (folders with `anulekha.json`, `fonts/`, `fixes/<font>.json`, `texts/`, `categories/`,
`build/<font>/`). **A project is one font** (2026-12-04; the owner: "a font = project … creating a new project should just
ask for a font"): the start page lists fonts (cards: name, teaser, file, Rename / Remove), **New** = choose or drop a font
(POST `/api/projects` with X-Filename: `Store.create_from_font`, named by `font_display_name`: name IDs 16/17 else 1/2,
style left out when Regular, a UFO's fontinfo; a taken name gets " 2", the folder "-2"); no project page (`#/p/ID` goes
to its first font; an empty project shows a drop zone for its font); `add_font` refuses a second font (Update font… is
the way to a new version); a font added here computes at once on opening (`AUTO_COMPUTE`, 2026-12-05, the owner); Rename = `POST …/P/name` (anulekha.json's name only); Remove = `DELETE …/P` (`Store.remove`:
the folder to `.removed/`, a time added if taken; refused while computing). Breadcrumb Fonts › name (a legacy folder
with more fonts: "also in this project: …"). `ask()` got `alt` (the Cancel button's value, so Esc only closes). Layout
on disk unchanged (every project had one font already). Try it's picker lists the fonts by name. Drop TTF / OTF /
zipped UFO; Compute (parallel, cached);
**Update font** (2026-12-03; the owner: "the glyphs that match don't get updated and the new get recomputed?"):
`Store.update_font` (POST `…/fonts/F/update`, X-Filename): the new file replaces the font's (the old file, glyphs.json and
ductus.json moved / copied to `fonts/history/<font>/<time>/`, the fixes file kept as a version), glyphs compared by outline
(`d`, what Compute's cache goes by): unchanged / changed / new / removed, written to `build/<font>/update.json` with
`pending`. The next Compute (the font page starts it when pending) redoes only changed + new, then `Store.after_update`:
`build.update_fixes` carries each changed glyph's own fix with `follow` (the miniatures' carry: old and new centrelines
measured against each other, so moved / resized letters carry; graph ops and timing through the scale, the path kept only
if it draws as the old one did, else the glyph's own guess that draws so), else the old fix goes to the fixes file's
`updateKept` (a new SECTION), partial fix (ops, timing) kept, the glyph listed in `check`; removed glyphs' fixes to
`updateKept` too; changed glyphs drop out of `reviewed`; then refinalize. `carry(small, big, fix, profile, scale, shift)` is
`follow`'s core. Editor: Update font… (`updateFont`, `UPD`, `updDone`), filters "New or changed in the update" and "Update:
to check"; the start page asks Update / Add as new when a dropped font's file name matches one font's (several: it names
them and points to Update font… on their pages). Checked on a copy of
the banner project with a font version that moved A.alt2 12 units, squashed A.alt3 to 85 %, dropped k.alt1 and added u.alt3:
3 of 33 analysed, both A fixes carried (Node ops moved / scaled; A.alt3's lines renumbered, carried by drawing), A.alt2's
Looks right cleared; in the browser both ways in. Not done: renamed glyphs (seen as removed + new). grid with one shared
scale per font (5th-95th percentile frame) and a Size slider; categories (drag selected glyphs);
**Miniatures** (2026-11-30; the owner: "use the structural forms", not names or components): `minis.find`
on the computed centrelines (an edited glyph's `base`): 160 points along each, normalised to its box; shortlist
by a 12x12 picture; mean nearest distance both ways < MAX_D 0.035 box units; smaller < 0.9 by area; aspect
0.6–1.67; dots / bars / specks left out (length < 6 w, < 2 edges, box side < 2 w). Checked on Ikshu against its
541 single scaled components: 505 / 507 findable, 39 extra (some real); right pairs d median 0.007. Grantha
(CFF, redrawn subjoined forms ~0.65, heavier strokes; the picture and outline tests found nothing): 42 in
U+E170–E1FF, plus capitals -> small letters and a few look-alikes, hence confirmation. `GET …/miniatures`
(cached by ductus.json's mtime); the Miniatures tab (✓ / ✗ / Confirm all), fixes `miniatures` {small: big},
`notMiniatures` ["small>big"]. By hand: `?glyph=NAME` (`minis.suggest`: the closest bigger shapes, no
threshold, every glyph with a centreline: `clouds(strict=False)`), `?pair=SMALL>BIG` (`minis.measure`); the
editor's `pickGlyph` dialog (suggestions + search), the workspace's line (`duMiniLine`: miniature of / its
miniatures / Miniature of…), the tab's + Add a pair and "added by hand" rows. **Following** (step 3, `build.follow`): a confirmed miniature with no own fix (`followers(doc)`, bigs first)
takes the big glyph's fix: graph ops' and split points' positions through scale + shift (`minis.measure` of the
two clouds as found); the path: each used big edge -> the small edge its carried line lies along (≤ FOLLOW_TOL
0.5 w, one to one), kept only if it **draws** like the big path (a loop's way round is only seen drawn), else
the small's own guess that draws so, else guess #1 + `followNote`. Same as its guess #1 (no splits): no fix
kept. Entry fields follows / followFix / followNote (compact fo / ff / fn). compute(): after the entries,
before units; refinalize: the followers of the names (and of changed links: server). Measured with every found
pair confirmed: Ikshu 487 / 544 carried (all checked drawn), 57 not (mostly skeletons differing: junctions
merged in the small); Grantha 60 / 98. Editor: `duEff(n)` = own fix || DU[n].ff for every display read;
`duOps` reads it too, so an edit starts from the followed fix and becomes the glyph's own. **Live, before Save**
(2026-12-02; the owner: confirmed miniatures didn't "show as linked", and a change to a big glyph didn't ask to apply
to its miniatures): `updateSaveAll` runs `miniWatch`: per miniature (linked now or before) `MS.sig` = its chain of big
glyphs + its own fix + theirs; stale ones go (200 ms debounce) to POST `…/fonts/F/follow {glyphs, fixes (the page's,
where unsaved, for the chain), miniatures}`: `Store.follow_preview` = `build.refinalize_in` (refinalize without the write;
refinalize now calls it) on deep copies of just the glyphs concerned, from `ductus_read` (parsed ductus.json cached by
mtime); entries replace DU for glyphs without an own fix in the page. Cards: ↳ as before, a big glyph's `⊃n`
(`miniKids`). A linked miniature with its own fix: "but has its own path" + Follow (drops it, one undo). `duSave` asks
when a changed big glyph has miniatures with own fixes not changed now (`ask` got a `cancel` label): Apply drops them
(duRecord each), Keep saves as is; the message counts miniatures followed. Checked (scratch Ikshu): confirm -> ↳ / ⊃1 and
the follow at once; big #3 unsaved -> the miniature's path changes; own fix -> line + no question when both changed;
Keep / Apply; Follow; × unlinks at once; Confirm all 564 -> all following in 2.6 s; no console errors. No links: output
byte-identical. Possible later: a Python port of the editor's trace snapper for the 57 that differ.
**Composites** (2026-12-05; the owner: Grantha ki / mi are drawn as one glyph whose skeleton joins where the sign touches
the consonant, "but has two pen strokes … the auto ductus gives a very weird pen-lift-less ductus"; I reported, the owner:
"do it"). Measured first (the owner's Grantha project: a PUA font, Telugu block + U+E000…, no GSUB, every syllable
precomposed): 332 glyphs held a consonant + more, 193 touching; 188 of those written in one stroke (habits: never lift),
59 consonant → sign → consonant; lifts allowed (0.16 / 0.12 / 0.08) parted none as consonant | sign (interleaved 64 /
76 / 96). `composites.py`: `find(glyphs, ligatures)`: parts from GSUB ligatures (`ligatures(font)`; kept if each is drawn
in it, share >= SIGN 0.6; a ligature whose parts are not all drawn, a subjoined form made from virama + consonant, is
skipped: not looked into by geometry), else (glyphs without a cp or with a private one; in a font with ligature rules
only private ones: its other unencoded glyphs are alternates) the largest letter of the font's own scripts (not Latin
unless only Latin; not decomposable: no ã) with COVER 0.9 of its points within TOL 0.75 w after `place` (starts at box
corners / centres, refined by the mean offset of near points 4 times), REST >= 12 % of the glyph beyond it (NEAR 1.2 w),
then marks of the script (or Zinh / Zyyy) laid the same way, scored min(on the rest, rest covered) >= SIGN, up to
MAX_PARTS 4; at least one mark (Latin h holds n: the banner had 6 such, now 0); left-over >= 2 w: "*". Order: marks
lying before the letter's left quarter first. `compose(e, parts, profile)`: each point of each line to the nearest
placed part (beyond 1.5 w: the rest), runs < RUN 1.5 w given to a neighbour, a `lift` op where a line passes to another
part (not within 0.75 w of its ends), `edited`, each edited line to its majority part, each part's lines ranked alone
(top_n >= 12; ids are kept) and the guess whose geometry is closest to the part's own chosen path moved into place
(DTW over points every w, so order and direction count; > 1.5 w: a note "drawn only roughly"), the parts' paths one
after the other (a part starting within RUN_ON 3 w of the pen, back along what is written, runs on in the same stroke:
`run_on`, 2026-12-11; derived glyphs' added ink too): fix = {graph, path}. build: `composers(doc, names)` (no own fix, not a followed miniature; composites of
composites after), `_apply_compose` (entry: follows "a + b", followFix, followNote, composedOf; compact `co`) in compute
after followers and in refinalize_in after followers (names ∪ changed: a part changed, or a big glyph of a part). Server:
SECTIONS composites {glyph: [parts]}, notComposites; check_doc; apply_doc refinalizes changed links; GET …/composites
(a thread; build/F/composites.json keyed by cache.json's mtime and size: saves rewrite ductus.json, the centrelines as
found change only at Compute; {busy} meanwhile); follow_preview takes `composites`. Editor: `COMP`, `loadComps` (polls
while busy), tab Composites (`renderComps`: glyph with its path, strokes numbered (`pathSVG`) = parts; ✓ / ✗ / ⇄ (the last
part first; before confirming kept in `COMP.order`), Confirm all), `miniSig` covers composites (parts and their chains),
`miniSync` skips batches over 30 (the save's reply brings them), the workspace's line `compLine` / `compWire` (made of …
×, Change… (2026-12-05: the same picker on a linked one; Cancel at once keeps it), Follow its parts, Made of… picking parts in order), card ⊕, chips "written as …", Save status "n composites written
part by part". Checked: scratch copy of the Grantha project (API: preview, save, a part's fix carried, unlink; browser:
the tab, confirm, ⇄, the workspace; Compute keeps them), Noto Sans Grantha (162 from GSUB, Confirm all: all composed,
~25 s save), the banner (none); no console errors. Speed: find ~45 s on 1,063 glyphs (the editor shows "Looking…").
Not done: composites in Ikshu (its marks are separate glyphs, positioned by GPOS: the opposite case, Written as one).
Then (the owner, gi: "the vowel mark stroke should be one stroke downwards coming from the junction point"; it was ga,
then the i-sign in two strokes, its first bit apart): **`place_all`** places the parts biggest first, each on the ink
the ones before leave (> NEAR from them), in find (named) and compose (d_dhi, na_virama had a sign placed on the
consonant's curve); a part may come twice (j_ja: the server no longer refuses repeats); in `_runs`, after the short runs,
a run of the rest is given to its longer named neighbour on that line if that one is longer (a part redrawn longer in
the composite: gi's i-sign starts at the junction, further left than iMatra alone), so gi = [["e2-","e3+"],["e1+"]]
with or without "*"; a ligature of which only its first part, a letter, is drawn (share >= ONE 0.8) = that letter + "*"
(na_virama.liga; without "first, a letter" every .below form matched virama). Noto 158 found / 153 composed, PUA 307 /
287. `Store.base_entry` drops follows / followFix / followNote / composedOf (Revert's /graph returned a composite still
marked as following). **Changing one's mind** (the owner: "is there a way to revert the composite"): Revert to Auto
unlinks a linked composite or miniature too (`COMP.rejected` / "small>big" in `MINI.rejected`, so not offered again),
enabled for them; `duState(n, link)` / `duRecord(n, link)` keep the glyph's links only for steps that change them (Revert
when linked, the workspace's ×, Made of…, Change…, Miniature of…), `duRestore` puts them back, undo / redo carry `link` over, so
undoing an older step leaves a link made since alone. The tab: **Unconfirm all n** (Composites ✓: back to To confirm)
and Confirm all keep `COMP.undo` (an Undo button until the next ✓ / ✗ / ⇄ or reload). Checked (scratch Noto, browser):
Revert on gi -> unlinked, Not, saved; Undo / Redo; × + Undo; Unconfirm all 3 -> saved {} -> Undo -> saved back; no
console errors. The owner's own confirmed gi (ga + i + "*") recomposes at the next Compute (or when a part changes).
**From the font's components, drawn-in parts, Start here** (2026-12-08; the owner: syllables in opposite directions from how
marks attach; Telugu letters start with a loop, the talakattu is an addendum): composites.find(…, components) (A: a glyph
built from 2+ drawn glyphs, largest first, `comp`, strong; B: the parts used after a body, `pool` minus `bodies`, found
drawn in by `place` + PLACE + `_joins` ≤ JOINS: parts ["*", part], `drawn`); the parts editor moves the rest like a part.
Start here: graph op `start` (not a centreline edit: build._edited ranks with `rank(start=True)`, search `force`
strict / near; flag "can't start at the mark"); editor tool A. Measured and checked: CHANGES.md.
**Derived** (2026-12-06; the owner: Noto Sans Grantha's aa "clearly derived from a", ma_virama.liga from ma, "the final
stroke goes around", and their guesses wrong; I reported, the owner: "do it"). Why: each glyph is ranked alone, so aa's
cheapest walk starts at the free tip of its swoosh, where the pen should finish. Linked by hand first (the owner chose: no
found list; then, the same day: "do it automatically like composite and give me a suggestion list", see **The Derived tab**
below): the workspace's **Derived from…** / derived from X × / Change… / "but has its own path" + Follow X (`dervLine`,
`dervWire`, `DERV` {links, saved}); `pickGlyph`'s `suggestDerived`: GET `…/fonts/F/derived?glyph=` (`derived.suggest`: every
glyph with a centreline, the same script where both have a character, compared coarsely (points w apart, ~3–6 s on 1,000
glyphs; finely 110 s) then the best 36 finely; `fit` (several starts: the boxes' corners / centres lined up and
composites.place's shift, each refined: nearest points, least squares per axis, scale within SCALE 0.6–1.5), share >= MATCH
0.55, added >= EXTRA 0.02 (max of the points beyond NEAR and the centreline beyond the base's: the PUA aa's loop lies within
NEAR); score share × (1 − added) × e^(−2 Σ|ln s|)). Ranks: Noto aa ← a 1st, PUA U+0C06 ← U+0C05 2nd (after U+0C34), Latin h
← n 1st; ma in ma_virama.liga ~37th (redrawn: 83 % at 0.66 × 0.91): searched by name. `derive(e, b, profile)`: the base's
path as written now, laid on by `fit`; a base stroke's end inside one of the glyph's lines that runs on through more of the
base -> a `lift` there; running on into added ink: left whole (the stroke runs on); each stroke followed along the lines
(`follow`: at each node the line whose points best explain the next stretch of the stroke, mean distance; going over a
line again +0.5 w; a loop also by the way the stroke enters it, 2026-12-11, CHANGES.md; stops past 1.5 w); the lines left over (`_attach`, per piece, ranked alone, pieces in the order of the base stroke they
touch), **always after the whole base** (2026-12-09; the owner: "it should always be A first.. that's the point of
derived"; before, also into a stroke's start, a loop where a stroke passes, or after the stroke they touch): run on
from the end of the last stroke, else strokes of their own appended, starting where they touch if they can;
checked by path_geometry (a walk covering every line), else the guess (top 40) with the least added ink before the base
is done (in tenths), then drawing most like the base with the added ink left out (DTW), note "written only roughly as
its base". Measured: Noto aa ← a: a's path then the swoosh from where it
joins (a stroke of its own: a's last stroke ends elsewhere), and it follows a's guess #2; PUA U+0C06 ← U+0C05: one stroke,
the added loop where the stroke passes; ma_virama.liga ← ma: the fit lays ma's top loop on the ligature's spiral, so it is
written from the spiral's centre: **a base redrawn this much can come out wrong** (check it; the own fix wins); its .alt:
"roughly". build: `LINKED` (the link fields an entry loses before it is worked out again), `_apply_derive` (follows /
derivedFrom = base, followFix, followNote; compact `dv`), `derivers(doc, names)` (no own fix, no miniature or composite
link), compute and refinalize_in: derived, composites, then derived from composites again; server SECTIONS `derived`
{glyph: base}, check_doc, apply_doc's changed links, follow_preview's `derived`. Editor: one link per glyph (Derived from…
takes a miniature / composite link away, Miniature of… / Made of… a derived one), `linked(n)` in place of the miniature-or-
composite tests, `miniChain` walks derived bases too (so the live follow, the save's `same`), undo / Revert carry it, card
⊂, chip "written as a + more", Save status "n derived letters written as their base". Checked (scratch Noto + PUA, browser):
suggestions, link, live follow of a's #2, Revert -> unlinked -> Undo, saved file, ⊂, Compute keeps it; no console errors.
**The Derived tab** (2026-12-06, the owner, above): `derived.find(glyphs, skip, progress, scripts)`: each glyph against
every other at once (points w apart): the candidates (0.35–0.97 × its points, scripts compatible: `scripts.glyph_info`'s
lists from build/F/glyphinfo.json, a glyph without a character counting under the scripts it is reached from; Common /
Inherited / Internal / none go with any; boxes that fit) shifted only, the two boxes' corners and centres lined up, the
share of the base on the glyph read from a distance grid of the glyph (`distance_transform_edt`, r = w/2, every candidate
in one numpy pass); the best KEEP 8 with QUICK >= 0.5 fitted (`fit(start=)`: from that shift and place's only), then the
best 3 finely (w/3, all starts); kept with share >= ON 0.9, scaled within SIZE 1.2 each way, base >= COVERS 0.5 of the
glyph, added >= EXTRA, score >= FOUND 0.45 (suggest by hand keeps its looser limits: ma in ma_virama.liga is 0.66 wide).
`fit` itself: closed-form least squares each way and the 60th percentile by partition (was lstsq + percentile, ~70 % of
the time), a start stops when it settles. Measured: Noto Sans Grantha (443 glyphs) 268 found in 16 s, the owner's PUA
Grantha (1,063) 565 in 34 s (it took > 10 min before the grid); then `proposal(glyphs, f, profile)` per pair (derive +
edited + finalize: the strokes as points w/4 apart, `same` = drawn alike: as many strokes, starts within w, DTW < w/2)
12–16 s; Noto 92 written as now, most of the rest 1 stroke -> 2 (the base, then what is added: aa) or a lift moved.
Seen: Latin accented letters (Ï ← I, Ņ ← N), Telugu ḍha ← ḍa (its third stroke the added mark), consonant + vowel sign
glyphs (khii ← kha; also offered as composites: one link per glyph, the tab says so), chains (ghii ← pii). Doubtful: the
tail (score < ~0.55, "written only roughly"), ì ← danda (Common). Server: GET `…/fonts/F/derived` (no query) a thread
like composites (`_dervs`), build/F/derived.json keyed by cache.json's mtime and size + 1 (bump when find changes), each
entry {glyph, base, share, extra, scale, score, others, strokes, same, note?, nowPath, basePath}; `?glyph=&base=` one
proposal from the saved paths; fixes section `notDerived` [glyph]. Editor: tab Derived (`loadDervs` polling while busy,
`dervAll`: found minus glyphs linked as miniatures / composites, plus hand links; `renderDervs`: rows proposal
(`strokesSVG`, numbered as `pathSVG`, both via `numStroke`; the path now no longer drawn, 2026-12-11: a tag "changes its
path"; every drawing in the link tabs opens its glyph, `mgOpen` / `openWire`) from base, or for a confirmed one its path as written (live
follow) from base; ✓ Derived / ✗ Not / Other… (the picker with suggestions); Confirm all / Unconfirm all + Undo; Hide /
Show the n written as now; 60 rows at a time, Show more; the ones changing the path first). A proposal is the search's
while `dervSig` (DU's p of the glyph and base) matches its nowPath / basePath, else asked again (`dervAsk`, 12 at a time,
`DERV.fresh` / `asked` by sig, so unsaved paths are not asked for over and over). × in the workspace and Revert to Auto
mark it Not (`DERV.rejected`, kept by duState / duRestore as `notDerv`). **Links beside the grid too** (2026-12-06; the owner: the change buttons were "only available in the workspace"):
one line for every link (`linkLineHTML(n)` + `linkWire(box, n, ctx)`, ctx {here, open, done}; replaced duMiniLine's own
buttons, compLine / compWire, dervLine / dervWire): miniature of / made of / derived from, ×, Follow, Change…, and on an
unlinked glyph Miniature of… / Made of… / Derived from…, before them what the finders found for it and nobody has
answered (`linkFound(n)`: the best of each tab's To confirm, "found: derived from X ✓ ✗", ✓ / ✗ = the tab's miniSet /
compSet / dervSet, one undo; 2026-12-08, the owner: a found glyph "doesn't show any existing information … it still asks
to pick"), and on a base its derived glyphs ("derived from it: …"); redrawn when the finders answer (`linksAgain`, the
panel's line is `lpLinks(n)`); in the workspace's head and in the letter panel's Ductus tab
(`#lp-links`; a name there picks that letter; after a change the panel's message has Undo: `letterUndoMsg`, the glyph's
own undo step). Checked (scratch Noto, browser): × / Undo, Change…, Cancel keeps, Derived from… on a free glyph, the
workspace's line as before; no console errors. **The parts editor** (the owner: picking every part again "is confusing";
"a pop up and I click on the parts that I want to change"): `editParts(n, start)` -> parts | null, dialog `#parts`: the
glyph as it would be written (POST …/follow with `composites[n]` = the parts and `fixes[n]` = null, drawn by `pathSVG`
with DU[n] / its own fix set aside for the moment; the entry's `fn`, e.g. "not composed: X not found in it", shown), =,
the parts as cards (click: `pickGlyph` for that one only, suggestions `suggest` [[name, note]]: found in it, its parts
now, the font's signs (\p{M})), ‹ › × each, the rest (always last) ×, + Part / + The rest; Done only with 2+ parts or 1 +
the rest. Change… / Made of… (workspace, letter panel) and the Composites tab's new **Parts…** open it (a To confirm row
is confirmed by Done). Checked (scratch Noto, browser): Cancel keeps, swap a part (the note when it isn't in the glyph),
move, take out, the rest out / in, Done -> saved, Undo, Parts… on a To confirm row; no console errors.
Checked (scratch Noto, browser): 268 rows, ✓ aa
(saved, followed: dv), ✗, Hide 92 / Show, Other… (suggestions, picked), Confirm all 174 -> Undo -> saved 2, Revert -> Not
-> Undo; no console errors.
**UX review, batches A and B** (2026-12-06; three persona reviewers, the owner: "do a and b"; written up in CHANGES.md).
Strong vs check each in the three link tabs (`strongMini` close && same, `strongComp` gsub || every part ≥ 0.85,
`strongDerv` `f.kin` && no note; `derived.kin(glyphs, g, b)`: same stem, NFD of g's char starts with b's, Unicode names
equal but the last word grown from b's (inherent a dropped: `_stem`), else glyph-name parts (`_grows`); the server adds
`kin` to cached derived replies, not stored), `groupedRows`, `STRONG_WHY`, `elsewhere(n, tab)` (linked / offered in another
tab), `linksNow` / `linksBack` (one Undo snapshot of all three), miniSet / compSet unlink the others like dervSet.
composites.find: `_unseen` (Cf, VARIATION SELECTOR, CONJOINER, INVISIBLE STACKER, ZERO WIDTH, JOINER) out of ligature
parts; a ligature with < 2 seen parts, or none placeable, skipped (no shape guess); cache key 4 → 5. Looks right:
`duJustMarked` (button → Next: NAME ›, Enter goes on, Undo in the status). Saving: `AS.work` (linked glyphs this save
redoes), label "Saving… redoing n" / "Saved ✓ · n linked redone". Print: writer.js keeps `.ikd-planview` in print,
elements.js hides the teach bars, teach.html print CSS + Print…. Defaults: `add_font` sets the first font's habits by
`sitekit.main_script` (Latin → LATIN) when the profile is untouched, `profileFrom` {preset, script} (cleared by
set_profile); the editor: `HAB.from`, `habName`, the compute message (habits, "your n fixes and n links kept"),
**Writing habits ▾** button, Esc closes pops (capture), Compute closes them; GOPT handForms default false (on again 2026-12-07, the owner: "keep it on by default"; `hf2` turns a saved off on once); Try it and the
site kit dialog speed 2×. Checked (scratch copies, browser): Noto 49 / 158 / 53 strong, none of the reviewer's wrong
pairs, no glyph with two links, Undo; Ikshu 445 composites; a new Latin font → Latin habits; the printed sheet; no
console errors.
**Batches C (words) and D (publishing)** (2026-12-07, the owner: "implement c an d"; CHANGES.md). C, editor: `charName(n)`
(INFO.names' first, script left out: LETTER / LIGATURE / SYLLABLE x -> x, VOWEL SIGN …, DIGIT …, Latin "small a") on
cards (`.nm.cn`, glyph name in the title), `#du-name` / `#lp-name` (glyph name in `small.gname`; loadGlyphInfo re-runs
duInfo, the names come after a direct /g/ link); `FLAG_WORDS` / `flagWords` (display only, the tooltip keeps the flag),
`editsWord` ("centreline edited"); FILTERS got a 4th field (tooltip): Worth a look ? / Still to look at; `costWord(i, c,
c0)`: best / as good (c − c0 < HAB.saved.close) / worse, numbers with **GOPT.advanced** (GRID_OPTS group Details, the
workspace View's `#du-adv`, `advancedChanged`, `body.adv`, `.adv-only` on the Edge / Node ids rows; units/s in the
letter note, the speed chart and its readout only with it; E / N keys still toggle ids); `duCheck` returns `jump: [pen
node, line's start node]` -> `duJump`, drawn in duDraw (solid ring, dashed ring, dashed line), reset with duMissing;
`matchRank(g)` 0 exact / 1 name prefix / 2 words / 9 none (whole words of Unicode names, scripts, glyph-name parts;
substring of the name only from 3 letters), `matches` = rank < 9; `gridOrder` (rank when searching, `glyphClass`: L 0,
M 1, other encoded 2, none 3; code point; font order); `#q` and `#embed-snippet` fall back to `--projfont`. Teach
(writer.js planOf): steps carry `pen` (pen stroke number) and `num` (part), both counted through the plan segment (was
per glyph: ghe showed 1, 1); a stroke's first part: the numbered ring (its pen number), later parts a ring SUB_RING 0.42
× r, no number; learnInfo {part, parts, stroke, strokes}; plan's onDraw(parts, strokes); elements.js `countWords`
("1 stroke · 8 parts"), the step "part 3 of 8" / "stroke 2 of 2 · part 9 of 13"; Practice's `num(j)` = the stroke's
`pen`. D: sitekit PAGE (`write=".line"`, `pen-exclude="h2, .letters, .note"`, letters as `<button data-ch aria-label>`
by `groups`, a click / Enter -> `Anulekha.teach`, pen on or off), LEARN (learn.html: `<anulekha-sheet>` of the main
script's letters, \p{L} only, Print…), README (hosting, file://, snippet, autoplay / loop / speed, hands, the licence
line the owner chose: neutral, the GPL FAQ, "ask the author"); snippet() mentions autoplay; server `publish` (JSON list
or comma list; the opening hand added) -> `package.from_project(hands=)`; the kit dialog: `#embed-pub` checkboxes
(unticked kept in localStorage `anulekha.unpublished.PID`, the opening hand locked in), Opens in = HAND.from;
elements.js: anulekha-text `autoplay` (IntersectionObserver, once the font's `ready()`; not under reduced motion),
`loop` (ms after `anulekha-end` ok), `speed`; a fixed `.anulekha-file-note` on file:// with a fetched package;
`.anulekha-teach-lines` overflow hidden (lines spilled out of cards).
**Batch E** (2026-12-07, the owner: "do this", after a plan per item; CHANGES.md). Page undo: `UNDO` {u, r, pending,
base, rev, busy}; `duRecord` pushes {n, st} to pending; `undoTake()` (first thing in `updateSaveAll`) makes a step of
pending glyph records that moved (records whose change is still on its way wait, ≤ 50), links that differ from
`UNDO.base` (`linksCopy`, `linkKeys`, per glyph `linkStateIn`) and Reviewed on / off; `pageUndo` / `pageRedo` pop a
glyph's record only if it is still the top of its own `hist(n)` (else that glyph is skipped: undone in the workspace),
`setLinkState` (split out of duRestore), `undoShow` re-renders; workspace duUndo / duRedo `undoRebase()`; buttons
`#g-undo` / `#g-redo` wired in the font page's render (the toolbar is a template), ⌘Z outside the workspace; the tabs'
Undo and `letterUndoMsg` call pageUndo; loadDuctus clears HIST and `undoReset()`. Accents: `KIN`, `kinOf(n)` (NFD: first
code point's glyph), `kinOpen`, `kinOffer(bases, why)` (`#kin-bar`), offered from undoTake for changed glyphs with an own
fix, and `kinAtOpen` (once per font per tab, sessionStorage); Apply = duRecord(k, true), the own fix dropped, `dervSet`.
`isSettled`, `settledShow` (in updateSaveAll), FILTER `unsettled`. Guesses: `guessWords(g, path, best)`, `GSIZE`
(localStorage anulekha.guessSize, `gsizeHTML` / `gsizeWire`, `data-size` on the lists), `duCompare(on)` (`#du-compare`
over the canvas). `WALK` {names, label} (`walkStart(name, how)`: a route = reload takes sessionStorage's; `walkList()`
in place of `shown` for ‹ ›, the position, Looks right's Next), cleared by closeWin. Hand form at rest: opacity 0.22,
paper halos under the lines, View `#du-form-on` (localStorage anulekha.wsForm). Server: `Store._links_differ`, versions'
`links` {kind: [glyphs]}; the package GET sends X-Anulekha-Glyphs / Hands / Letters; `exportPackage(pid, fid)`.
elements.js teach `fit()` (width of the parent, height left below, ≥ 45 % of the window; again on the parent's resize),
the bar wraps (≤ 700 px).
**Latin letters as taught**, in the editor **Default Latin ductus** (renamed 2026-12-07, the owner: it is specific to Latin; another font's ductus has its own row since 2026-12-08) (batch E item 1, 2026-12-07; the owner chose both models, ball-and-stick the default; CHANGES.md
has the method and numbers). `taught.py`: `TABLE` {ball, continuous} of forms per character (strokes in the letter's box,
y up), `model_of(cp, model)` (accented: NFD's base), `teach(res, cp, profile, cut)`: forms laid (`_laid`: box, then
`derived.fit`), followed (`_made`: `derived.follow(again=AGAIN, reach, first)` over `WAYS`, serifs `_spurs` out then back
in, `_run_on`, `_attach`), else cut (`_cuts`: stroke ends and turn-backs inside a line; `_cut` = `graph.split`, kind
`taught`) and followed again; compared (`distance`: DTW / diagonal + LIFT_COST + BACKWARDS) with every guess; within MATCH
0.1 -> first, `taught` on it (made: `made`, cost None), entry `taught` {model, letter, off}; else `taughtMiss` (not for
accented letters) -> flag `not as taught` (REVIEW_FLAGS). `untaught` restores the search's list (re-teaching is
idempotent). `Profile.model` (key only when set; `key(search=True)` for the search's caches), LATIN has "ball";
`build.edited(base, fix, profile, cp)` calls teach (no cuts under fix splits); `build.TAUGHT` fields kept by `_entry` /
refinalize; finalize: `taughtParts` fallback, no close call on taught #1; compact k[5], `tg` / `tx`; server `to_profile` /
`profile_json` `model`, `set_profile` keeps cut paths as splits when the model changes. Editor: `MODELS`, `#h-model`,
`TAUGHT_NAMES`, `costWord(i, c, k)` ("as taught"; best = first guess with a cost), `guessTitle`. Fonts with a model: the
cut nodes are part of the glyph's graph (ids after the analysis's), so the editor, fixes and pages see one graph. A miss carries the closest
form's strokes (`taughtMiss.strokes`, `_shown`), drawn dashed with numbered dashed rings in the workspace to trace over
(View › Taught order, `du-taught-on`); Looks right takes a letter off Worth a look (`isCheck` skips REVIEWED).
**R whose leg leaves the bowl** (2026-12-07; the owner: Noto's R "still the wrong trajectory" with ball-and-stick on): the
models' R has its leg from the stem; in Noto (and Helvetica-like designs) the leg starts at the bowl's end, so following
the model back to the stem could not reach the leg, nothing came within MATCH (off 0.176) and the cost's #1 (bar first,
bowl, stem) stayed. Each model now has a second R: ball, stem | bowl back to the stem | the leg from the bowl's end;
continuous, one stroke back along the bar to the leg. With it two fixes in following a model: `derived.follow(tail=False)`
(taught only): a stroke whose rest is under half the line it came along doesn't turn back down it (A's crossbar was
written out and back, F, P, M, u, Y …: a model laid a little past the line's end); GOOD now skips the made paths only
when a search guess is that close (a made path took the first way under 0.03 though a later one was cleaner), and
`_better`: within PREFER the made path over fewer lines. Measured over every Latin letter of the six projects, both
models (984): 109 changed, none further from the model, misses 79 -> 63 (R, Ŕ, Ř, Ŗ, Ikshu's 5), ~9 % slower. The
analysis cache is untouched (teach runs at every Compute): recompute to see it.
**Strokes** (2026-12-07; open item 13, steps 1–4, the owner: "do 1 2 3 4 and font model thingy"): `strokes.py`
`inventory(glyphs, level)` -> {pieces [[glyph, stroke, piece, rep, flat points every w/2, len/w]], reps, weight, tree
(scipy linkage over micro-groups: merges n + i), odd {piece: [other, same]}, dots}; levels LEVELS (0 pen strokes, 1
turn-backs BACK 150°, 2 corners CORNER 75°, 3 up / down = finalize's primitives), SHORT 0.8 w, K 16, MICRO 0.06 (grows
past MAX_REPS 3000), ODD_NEAR 0.22 / ODD_MIN 4 / ODD_RATIO 3. Server: GET `…/strokes?level=` (`Store.strokes`, kept by
the parsed ductus.json's id), `&odd=1` only {glyph: [[stroke, piece, other, same]]}; in the background with a progress bar (2026-12-07, the owner: "currently I have no progress bar"): the full GET is `Store.strokes_job` (ready: the inventory; else {busy, done 0..1, what}; the editor's `loadStrokes` asks every 200 ms, `strkProgShow`), `inventory(..., progress)` reports cutting (by letters), grouping, comparing, the direction check; one computation per level at a time (a lock; the direction check's call and the tab's share one progress record); kept by `paths_key` (a hash of every letter's strokes, 0.02 s), not ductus.json's time, so a save that changes no path (the tab's own level, a review, a link) keeps it (was: worked out again after every save); strokes.py is imported when server.py loads (scipy imported lazily by two
request threads at once failed with a circular import); fixes SECTION `strokes` {level,
threshold, size, levels: {"0".."3": {names {key: name}, merges [[key, key]], splits {key: threshold}}}}, key
"glyph:stroke:piece" 1-based. Editor: `STRK`, `loadStrokes`, `strkGroups` (the tree cut at t; a split blocks merges above
its threshold in the subtree holding its key; then user merges by union; keep size parts where lengths jump > 1.4×; the
example a named piece else the heaviest micro-group's), `renderStrokes` (views groups / odd / letters), `strkCard`,
`strkWire`, `strkLine` (a dot at the start, an open chevron halfway along as the ductus view marks direction; the
owner: a head at the end hid the strokes), `strkSelect` (SEL + FILTER 'selected'), `strkPrint` (a window to print); `strkUnsaved` in the save count,
`savePayload.strokes`; after a save that changed paths: `STRK.stale` (Refresh) and the odd list again
(`loadStrokeOdd(true)`); FILTER `oddstroke`, chips in the workspace and letter panel. Not done (step 4's rest): hand
settings per kind of stroke (Select letters + the letter panel covers it), carrying paths across fonts by strokes (the
font model below carries whole letters). **Join** (2026-12-07, the owner: up / down pieces are tiny, "get more fluent
strokes" by granularity): pieces carry why they start (`why`, element 6: 0 stroke start, 1 turn-back, 2 corner, 3 up /
down; `cuts(..., kinds=True)`, found twice: the sharper); `strkJoin(D, groups, min, across)` BPE over each pen stroke's
group ids (pair counted once per letter, joined left to right, ≤ STRK_JOIN_MAX 400; a boundary joins only if its
piece starts at kind 3, or 1 / 2 with `across`), `strkJoined` -> groups of units (arrays of pieces; S1… by letters,
`parts` / `partsLabel`), `strkSeqCard`, `strkPts` / `strkLetterSVG` take a unit, `STRK.units` for the Letters view's
hover; slider `STRK_JOIN` [0, 200, 100, 50, 30, 20, 12, 8, 5, 3], saved `join` / `joinAcross` (server check_doc).
Ikshu at 20+: 60 joined strokes, 6,932 / 10,858 pieces; pieces, tree and odd identical to before at all levels.
**Another font as the model** (2026-12-07, same request): `taught.FONTS` {model: {cps, names}}, `font_forms(glyphs,
only)` (pen strokes in the letter's centreline box, points w/2 apart, a dot one point), `is_font`, `font_model`;
`model_of(cp, model, name, pairs)` -> (forms, letter, accented) (`_base`: NFD with only Mn marks, or a singleton);
`teach(..., name)`, `build.edited(..., name)` pass the glyph name. Profile.font_model (since 2026-12-08 a habit of its
own, **Ductus from another font**, beside the Latin `model`; the owner: Latin "needs to be extra"; teach tries it first)
"font:PROJECT/FONT" (checked letters: fixes `reviewed` ∪ `ductus`) or "…:all"; glyphs without a character reach the
model's by **pairing.py** (both fonts shape the same syllables, glyphs paired place by place, anchored rounds, cores;
`Store.model_pairs` -> `Profile.pairs`, build/F/pairs.json; measured in CHANGES.md 2026-12-08); `Store.profile` registers it (`model_forms`, keyed by the mtimes of that
font's ductus.json and fixes); `set_profile` refuses its own project and a font without paths. A changed model font
reaches this one at its next Compute or refinalize (not live). Editor: `isFontModel`, `modelParts`, `modelName`, the
Ductus from another font row (`#h-fmodel`: None / A font…, 2026-12-08) with a project select and "checked letters only" (`HAB.projects` from GET /api/projects), "as
model" on guesses.
**Found ahead, and searchable** (2026-12-07; the owner: a search and a manual add in the three link tabs, "pre-do all
combinations … don't recompute unless I override the trajectory"). Server: `Store.found(pid, fid, kind, wait)` (kind in
`FINDERS` {miniatures, composites, derived}: versions, bump when a finder changes), `found_kept`, `_find`, keyed by
`found_key` (sha1 of the centrelines as found: `base` or the entry, setAside too, plus the font file's mtime / size; cached
by the parsed ductus.json's id), kept in build/F/KIND.json; miniatures with wait (~1 s), the others {busy} meanwhile; the
miniature clouds (suggest / pair) worked out only for those queries. `refresh_derived`: proposals redone where the paths
differ from nowPath / basePath. `keep_up(pid, fid, full, delay)`: one worker per font; Compute's end (full: the three,
then strokes 0–3), apply_doc when entries changed (KEEP_DELAY 4 s after the last save: refresh_derived, the stroke levels
already worked out; skipped while computing). Stroke inventories also in build/F/strokes-L.json ([paths_key,
STROKES_VERSION]). The three start at once (2026-12-09); derived's search is shared out over processes
(`derived.find_all`: `find(part=)` + `proposed` in a spawn pool, 18 s for the Telugu font's 1,073 glyphs, was ~3 min); a
finder's job reports {what, done, total} (`Store.finding`, the tabs' GETs' `progress`, GET …/finders), shown by the
editor's `findingHTML` / the Derived tab's %. Editor: `LQ`, `lqHit`, `lqHTML`, `lqWire` (re-render keeps focus and caret), `lqShow` (an added row:
search = it, view All), ＋ Add a pair / composite (`pickGlyph` + `editParts`) / derived glyph (`pickGlyph` twice), each
`duRecord(n, true)` + `unlinkOthers` (the tab's old Add a pair didn't unlink others); `matchRank(g, Q, SH)`; pickGlyph's
search ranked by matchRank. Checked (scratch Noto Devanagari, browser): search in each tab, Esc, the three adds, saved,
page Undo; no console errors.
**Left out** (2026-12-07; the owner: "is there a way to remove glyphs from the tracing and analysis", then "do it"):
fixes SECTION `leftOut` [glyph] (check_doc, sorted; History's versions count `leftOutDiffer`). build: `active(doc)` (links
involving a glyph left out dropped, used by compute and refinalize_in), `linked_to(doc, names)`; compute: left-out glyphs
not analysed, a cached analysis made into an entry in ductus.json's `setAside` (not `glyphs`, so packages, finders,
strokes, units, headline band never see them); `refinalize(..., leave=(out, back))` moves entries first (one back with
none stays missing). Server apply_doc: out / back from old vs new, refinalizes `linked_to` both docs, reply `missing`
(back, never analysed); GET ductus sends `aside` (the editor's DU holds them); the derived / miniatures / composites
replies drop found entries involving them (their caches, keyed by Compute's cache, are not redone: a glyph brought back
is looked for at the next Compute that analyses something). Editor: `LEFT` / `LEFT_SAVED`, FILTER `leftout`, `inView`
(every other filter and count without them), `.gcard.left` (dimmed, no badge), renderScripts' counts per view and
**Leave out all n / Bring back all n** (`[data-lo]`, ask first), the letter panel (`leaveOutHTML`, `leaveOutWire`,
`leaveOut(names, out)`, `renderLetterLeft`; Leave out (n) in renderLetterMany), page undo steps `lin` / `lout`,
duUnsavedCount, savePayload `leftOut`, settledShow skips them. A page: no pen path, the letter fades in (writer reveal's
`!pl.strokes`).
**The headline** (how a font is found to have one, step by step with its limits: DOCUMENTATION.md, "How a font is found
to have a headline"; written at the owner's request; open: scripts off the `HEAD` list are never measured, and SHARE is
all or nothing per font) (2026-12-07; the owner: Devanagari's headstroke "written at a word level?", then "a mark as headline for the
tricky bits", then "do it", with "before the word" too). `headline.py`: `band(entries, scripts)` from the letters of a
headline script (HEAD: Devanagari, Bengali, Gurmukhi, Tirhuta, Syloti Nagri, Takri, Dogra, Sharada, Nandinagari, Siddham;
`scripts_of` reads `scripts.cached_info`, the editor's glyphinfo.json; < MIN_LETTERS 8 such letters: nothing looked for,
so Ikshu / Latin cost nothing): horizontal bits (≤ FLAT 15°) weighted by length, the commonest height in w/4 bins,
refined; tol max(TOL 0.75 w, 3 × spread); kept if ≥ SHARE 50 % of the letters run 1.5 w along it. `cut(res, head)` in
`build.edited` (via `Profile.head`, a field the keys ignore: compute sets it after the analyses, `refinalize_in` from
ductus.json's `headline`, the server's previews by `Store.font_profile`): a line flat along the band for CUT_RUN 2 w
(straight within STRAIGHT 0.4 w) then away is cut there (kind "head"; `headCuts`, `headParts`, read by finalize like
taughtParts; HL.FIELDS are in build.TAUGHT). `apply(e, ...)` after links (compute: after composites; refinalize_in: the
changed glyphs): head lines (in the band, across ≥ 0.5 w and ≥ 1.5 × up, short bridges between two), then the marks
(fixes SECTION `headline` {glyph: [{at, on}]}, nearest line within HIT 1 w; kept out of the glyph's fix on purpose: the
editor writes fixes in ~18 places and links follow "no own fix"); body = the own path minus head lines when
chosen.source is "fix" (traced, picked, followed, composed, derived), else the rest ranked alone (`rank_rest`, a process
pool in compute; cached in build/F/headline_cache.json and in the entries' `key`); above = body strokes never below
Y − tol rising above Y + tol. Entry `headline` {edges, auto, body, head, above, marked?, key?}; ductus.json `headline`
{y, tol, w, glyphs (eligible)}; compact `hd` [body, head, above], `ha` (auto lines, when marked). writer.js: STYLE /
FONT_FORM `headline` 0–3 (settings.json), `headlineOrder` at the start of `reveal`: 1 a letter's strokes reordered; 2 / 3
per word (a new word at gap ≥ GAP.space) the letters' bodies, the word's head (`headOf`: pieces in page units sorted by
x, joined where within HEAD_JOIN 1.5 w, overlaps trimmed; one placement with `heads`: in font form its line is copied
into every letter's mask it runs over, translated, plus their free ends' caps; no junction narrowing), then the above
parts (2), or the head first (3). Parts carry `host`; `reveal` makes each letter's group and mask once (`groupOf`, lazy,
so a part may come before its letter). Editor: `HLM` {marks, saved, on}, `headLines(n)` (the server's auto set with the
page's marks), tool Headline (key L, `hlmToggle`, a mark only where it differs from the automatic; stays on until Esc, 2026-12-07: a headline is often several lines), shading (`--hl`, 40 px
band), `duState` keeps `hl` (undo), save payload `headline`, FILTERS `hlcheck` (`hlDoubt`: a letter of HL_SCRIPTS with
head lines under 60 % of its width or none) and `hlmarked`, the hand's choice `HEAD_CHOICES` (Speed tab; `choiceRow`
gets `wide` for four), the letter preview's `timeline` takes the parts when the path is the computed one. Measured
(2026-12-07): ITF Devanagari 917 glyphs of the script, 849 with head lines, 30 only above, 24 cut; the band's spread 0.05 w;
line walked twice per letter (share of ink) mean 0.26 → 0.23 (क 0.51 → 0.26); Kohinoor Bangla 424 with head, 0.22 →
0.15; Gurmukhi Sangam 167, 0.14 → 0.12; the bodies ranked cold in 6 s (one process: 43 s). Ikshu and the banner
recomputed byte-identical. Checked in the browser (scratch ITF project, Try it's writer and the editor): the four orders
traced and freehand (कमल नमस्ते), ध's notch unmarked, saved, recomputed, undo / redo, the choice; no console errors. Not
done: units (written as one) keep their path whole; the Strokes tab's "mark a group as headline"; carrying marks to
miniatures (they find their own).
**Getting started** (2026-12-10; the owner asked whether the UI was mature enough to release, I answered that there are
many features under names of our own and a newcomer needs one path; the owner: "a proper help page", I reported three
layers, then "do it"): `app/help.html` at `/help` (server route; `/help/` redirects so its relative pictures resolve;
`/help/NAME.webp|png` from `app/help/`; package data `app/help/*`), linked from the editor's header (**Help ↗**,
`#helplink`, every page), the start page's note ("New here? Getting started ↗") and the end of the workspace's "?".
Layer 1 **Start here**: six steps (add a font, the pen paths and Writing habits, read the grid and To be reviewed, fix a
letter: guesses, Draw over, the workspace's main tools, Looks right, autosave / Undo / History, Try it and Teach, Put on a
site), each with a picture; **the workspace's tools** (the owner asked for each side button with an example): ten cards
(Trace, Split, Start here, Node | Corner, Move, Merge, Delete, Line, Headline), each a before → after drawing of a simple
letter (k, T, U, A, V, t, X, L, a bar, a headline) drawn by the page's own script (`FIGS`: ink, centreline, path numbered
with chevrons, nodes, marks ◆ ▶ □ ◎, dashed rings for what is clicked), no pictures to keep up; **Everything else, where it is** (the owner: "see if you're missing any functionality"; checked
against DOCUMENTATION.md): folding parts per place (start page, font page, letter panel, workspace, Handwriting panel,
the link tabs, Strokes, Try it, Teach, Put on a site, on a page of your own, keys), the newcomer path left short; add a
new feature to its part; the marks on a card (? ✓ ✎ ⋔ ✎• ↳ ⊃n ⊕ ⊂); layer 3 **Words**, grouped (letters and their
paths, hands, letters that belong together, on a page), each with when you'd need it. Layer 2 (How do I…) is not
written: from the questions of the fresh-install test. Live examples from the banner package (two `anulekha-font`s of
it, hands Quick and Flowing, since a hand belongs to the font element): the word written on opening, Traced beside
Freehand, a palm leaf. The pictures: **`scripts/make_help_shots.py`** (Playwright: a copy of banner/Banner in a temp
folder, its paths computed as make_banner does, the editor on a free port, 1280 × 800 at 2×, light, reduced motion; WebP
86, ~500 KB in all; writes each picture's size into its `<img>`). **Run it again when a step's screen changes, and
change the text with it.** Found with it: at 1280 px the font page's tab row ran under the letter panel (`.ftabs` now
wraps, `.ftab` no-wrap).
**How the pen moves** (2026-12-02; the owner: "a real page with live samples in the app", not a .md): `app/motion.html` at
`/motion` (server route; links: start page, Handwriting panel "How it works ↗", playground header). Shares `app/pen-demo.js`
with the playground (served at `/lib/pen-demo.js`; static: beside the page): the shapes (`ROWS`, `shape(id)`), `ownGraph`,
the settings table (`PARAMS`, `GROUPS`, `SET_COPY`, `def(k, SET)`, `toPos` / `fromPos` / `show`), `timeline`, `penAt`,
`inkOf`, `strayOf`; the playground takes them in `start()` (checked: its tests give the same numbers). Sections: 1 the
semicircle both kinds + speed with each pulse; 2 one pulse (hline, `moves` override of σ, μ: peak 28 % at the defaults); 3
the six numbers live (movements() table, sliders per movement through `moves`, ghost = as found); 4.1 cuts (semi, a90, S in
both kinds: S 3 / 4); 4.2 timing table and formula with live numbers (a90: overlap 43 %); 5 our μ (short 150 → −2.15, long
600 → −1.46, semicircle −1.61; p, Tempo, Keep the start times); 6 Bigger takes longer (shortlong); 7 every setting (`EVERY`:
shape, tag, acts on, text, start value, kind, base), Flow (cusps) on the hairpin (the acute angle measures < 150°, so no
cusp) and Corners from on the obtuse angle with Smooth joins 1 (stray 0.37 → 0.08: a marked corner is exempt anyway).
Checked: values match the formulas, overrides redraw, opened from disk; no console errors.
Rewritten in two layers (2026-12-03; the owner: "too technical"): plain first, no formulas: 1 movements (semicircle, f1),
2 where a movement starts (f41), 3 two kinds of hand (`secKinds`: the right angle in font form and variant side by side,
Tempo + Flow (corners): font form ignores Flow), 4 the setting cards grouped as `PenDemo.GROUPS` (`EVERY` = [key, shape,
plain sentence, How (folded), start, kind, base]; tags / "acts on" / stray readout gone, times kept), 5 the three levels;
then 6 **Under the hood**, folded `details.deep` (d-model, d-six, d-chosen, d-mu, d-size): the old sections 2–6 as they
were. Then (2026-12-03, the owner's outline) **five tabs** (`showTab`, `route`; `#ductus` `#modelling` `#font` `#settings`
`#maths`, a `#d-…` opens the maths tab at that part; each tab draws when first shown, `TABS`): 1 Ductus ("the movement of a
hand to produce a character": B in three ductus, `PenDemo` shapes (`bShape`, `B_WAYS`) B1 = up the stem, both bowls, one
stroke / B2 = stem down, lift, bowls / B3 = stem down, back up it (a retrace), bowls; `ductusMarks`: numbered starts, an
arrow at the middle of each edge, beside the line (ink) the second time over an edge; then the three B's in five hands,
`HANDS`: Default, Fluent (slanted), Looped (Fluent + Retrace loop 2.2: only B3 loops), Hurried (B1's top bowl collapses),
Hurried, lifting (Landing 0.25: only B2 comes apart, 13); Fluent and Hurried have ovCusp 0.3, else B3's stem, down and back
up at 85–90 % overlap, cancelled out (a cusp needs the pen to stop); then movements: f1 + six shapes); 2 Modelling (B1 with the six basic settings, `BASIC`, and each alone low / high, `LOHI`); 3 From font to
handwriting (font form vs variant on B1, `secKinds`; where movements start, f41); 4 All settings (the cards, the three
levels); 5 The mathematics (the old parts, open). The B's are in the playground too (row "A letter, three ways"); the Retrace loop card shows on B3.
**Finding the order** (2026-12-07; the owner: Writing habits' "How it's calculated" moved "to its tab in How it works … how the
ductus prediction works with the formula … and the parameters"): the tab `#order` (second), `secOrder`: the centreline, the
cost (`#o-formula`, live), the terms, a live figure (shapes T, +, A, E, B; weight sliders as shares, writing direction ×2,
Lift the pen, Indic / Latin presets; the 6 cheapest walks drawn with `ductusMarks`, each cost's parts as a bar), pieces of
ink, the other habits. Its data (`<script id="rank-data">`, 35 KB) is every walk of each shape, from
`scripts/make_ranking_demo.py`: `paths.search` with no keep limit under several weights × lift prices (which lifts are
tried depends on them) × the 4 directions, unioned; per walk [path, extra travel, turning / (π · edges), lifts, turning°,
{direction per writing direction}]; the cost = Σ w·part + lift · lifts (asserted against the search's). Checked: the
page's three cheapest costs equal `rank`'s for every shape, never lifting and lifting readily. B has no lifted walks (no
odd nodes: the search lifts only where strokes may start or end). Run the script again if the cost changes (paths.py).
The editor's Writing habits now has only a link (`/motion#order`); the Handwriting panel no longer explains the Default.
**The playground** (2026-12-02; the owner: "a play around where people can play with the parameters", shapes from a
straight line to a T with a retrace, plus "your own shape drawn"): `app/playground.html` at `/playground` (server
route; linked from the start page and the Handwriting panel's hands-io row), the library from `/lib/` or `../` (static).
28 shapes in 6 rows (`ROWS`), each a small glyph: edges {a, b, points} (y up), path, corner nodes (`poly` marks a vertex
turning ≥ 75°, the analysis's SHARP_DEG), dots (an edge with `dot`); W = 70 (stroke width), one frame for all. Corners
are chevrons pointing right (`vee(phi)`: both arms going down) so the up/down cut doesn't hide New movement at (a V
always cut at its point: checked, the shallow bend stayed 2 movements at 40°; as chevrons: 1 at 50°, 2 at 25°; obtuse 2
at 50°, 1 at 70°). `timeline` / `penAt` / ink are the editor's (cornerPoints, segmentStroke, motion, airTime, lean, penOf,
nibPts / nibQuads), font form inked as the ideal line a stroke wide. Stray: worst distance of the free line from the
ideal (every 4th point), in widths. Own shape (`ownGraph`): resampled every 4 units, smoothed over ±12, a corner where the
turn between ±0.75 w is ≥ 75° (the sharpest of each run), then RDP 4 per piece (a closed stroke: distance from the end
point, the chord being 0); localStorage `anulekha.playground.*` (hand, own, size, speed, options). settings.json
read for the sliders, else an embedded copy (`SET_COPY`, for file://). Checked: both kinds, σ 0.7 (circle strays 2.55
w), tilt, retrace loop 1.5 (loops in the three retrace shapes), flat nib, Unsteady + Play all, font form New movement
at, an L + ∧ + circle drawn (2 corners), the hand file, reload keeps all, opened from disk; no console errors.
**Try it ↗** (2026-11-30): `app/try.html` at `/try?project=&font=` (read fresh per request; no
query: a font picker), the font's package from `…/package`, the library from `/lib/`, HarfBuzz from
`/lib/harfbuzz/` (served from the package's `vendor/harfbuzzjs`). Write
writes only the text box's output (`write="#output"`); the pen works on the letter grid too. The
font's own script = the 128-character block with most letters, Latin / Latin-1 / general
punctuation only if nothing else.
the font page (2026-11-26, the owner's layout; 2026-12-01: "make the top panel a side panel", to scroll the settings
while trying them): from 1180 px the Handwriting (`#handbar`) is a left column of its own, sticky, scrolling by itself
(folded: only its heading, the grid widens), else on top as before (settings left, sliders in columns), the grid in the middle, and beside it the letter clicked
(`#letter`: its preview, the hand's preview moved here, played at once on a click and on picking a
guess; tabs Path (first, the default: chips + guesses to pick + Save fixes) and Hand = its own
settings in the hand being edited; `HAND.from` is the saved hand last taken
up, for "Save to …"). **Laid out again** (2026-12-07, the owner's list): the font's actions in the header's `#hdr-acts`
(filled by showFont, emptied by route elsewhere; `setHH` after), `#ftabs` last in `.fhead`, the tab boxes after it, then
the grid; FILTERS are **automatic categories** in the Categories row after a "|" (`.catrow`: `#cats` | `#chips`, both
`display: contents`; `chip.auto` dashed): 5th field 'always' (Hand-fixed, Own settings `hasOwnSettings`, Empty, To be
reviewed `toReview`: isCheck || hlDoubt, not reviewed or fixed; the "stroke n runs the other way" chips are gone, the Strokes tab's Direction view keeps them), 'some' (while they have letters), none (only
while picked: unsettled, check, oddstroke, hlcheck, hlmarked); `setFilter(id)` and `setCat` keep one category at a time.
The letter panel: **both kinds** (`hp-glyph` traced, `hp-glyph-free`, one frame; the speed chart under it removed 2026-12-08, the owner: "too much information"; the note keeps strokes and
seconds):
`kindEdit(free)` / `kindDraft(free)` = the hand being edited, or the other kind's `HAND.lastOf` (Default or saved);
`renderLetterHands` = `renderLetterHand(names, body, redraw, kind)` per kind (the workspace's call, no kind: HAND.draft as
before); letterRaw / letterOwn / setLetter* / copy-paste take a draft; the other kind: `kindTouch` / `kindSave` ->
`storeHand` (memory) + `flushOther` (POST after 350 ms; editSwitch flushes first). **Trace in the panel** (`LT`, `ltStart`,
`ltDraw`, `ltCheck`, `ltWire`; `#lt-box`): the workspace's `duSnap(g, traces)` + duCheck, whole -> `duEntryFor(..., n)`,
duRecord, OWNP "Traced", letterUndoMsg; Esc / Cancel / Undo stroke; hidden for several letters. Then (the owner, the
same day): the traced preview is the font's shape (faded, inked under a `<mask>` the pen's way grows: `animate`'s `o`
{into, color, width, dot}; whole at rest), no centreline; the workspace's Traced / Freehand tabs show only the letter's
own settings in that kind (`duOwnDraw` -> renderLetterHand(…, kind); #hand no longer borrowed, `duHandHere(false)`);
the Trace tool's banner says "✎ Draw over the letter to override its ductus" (`.hint`, no pointer events); the header's
actions right-aligned; gone: Writing habits' link to /motion#order, the saved hand's note, the panel's Playground /
How it works links; link tabs leave out glyphs left out (`notLeft`, `miniAll`, `compAll`, dervAll). Then: one preview again, the kind
edited (`handPreview` on HAND.draft; `renderLetterHands` one section; editSwitch re-renders the letter panel); font form
played by `revealShape(parent, g, tl, box, shapeOf(name, g), setRaf, onTick, speed, done)`, also on a hovered card
(`cardPlay`; `.gcard.playing .cm:not(.play)` hidden). `kindDraft` / `kindSave` stay (the Own settings category reads
both kinds). **Override mode** (the owner: reuse the Handwriting panel): `HAND.over` [names] -> `renderHandOver` (heading
"Overriding", `kindTabsHTML`, rows by `renderLetterHand(names, #h-over-body, redraw, free)`; `#handbar.over`);
`overrideStart` / `overrideEnd` (Done, Esc); `setLetter` moves it; the letter panel's Hand tab = `renderLetterHands`: the
overrides listed (`overText`), Override / Done overriding / Clear. The workspace: `duOwnDraw` borrows #hand into
`#du-hand-slot` overriding duName (`HAND.wsOver`, `HAND.overPrev` put back by closeWin). **Drop to derive**: `DRAG` (cardDrag's
names; effectAllowed copyLink), `cardDropWire(c, base)` per card, `dropDerivable(base)` (not itself, not a loop by
`miniChain`, not LEFT, with a path, Glyphs tab), dragover label `data-drop` (`.gcard.over`, `.no` for a loop), drop:
duRecord(x, true) + unlinkOthers + DERV.links[x] = base, `catMsg` with Undo (pageUndo). Cards: click = that letter, double-click / Enter = the workspace, Cmd/Shift-click
= select for categories, hover = arrows on each edge walked (40 % along, so both ways show apart)
and numbered start dots, then (180 ms) it plays once in the current hand (`cardPlay`, the editor's
`animate` into a `.cm` layer; leaving stops it). A hand variant in the workbench: cards in view show
the letter as the hand draws it (`HF`: IntersectionObserver, ~14 ms slices, cached per
JSON(HAND.draft); `handPreview` calls `hfRefresh`, 250 ms debounce; switching kind re-renders the
grid). The Hand tab is titled "Overrides for NAME". **Grid ▾** (`GRID_OPTS`, one entry per setting:
group, key, label, kind check | choice, def, tip, redraw; `GOPT` in localStorage `anulekha.grid`;
Size stays `anulekha.zoom`): hover play / speed (`animate`'s `speed`) / keep playing / arrows and
dots; cards: pen path, hand forms. Add new grid settings there. The workspace's Font form / Hand tabs (H switches; the Hand drawer and its top-bar button are gone, 2026-11-30)
borrow `#hand` (`duHandHere`) and give it back to
`#handbar`. The workspace's right column: Ductus always on top, under it tabs Font form / Hand (`duWsTabs`; the tab
is HAND.draft.free, a click sets it), so a ductus picked shows in the kind chosen; the panel's own kind tabs hidden there;
"This letter only" under them (`renderLetterHand(n, body, redraw)`, the letter panel's Hand tab too, renamed
Path -> Ductus there); a hand variant's letter at rest on the canvas
(`.du-handform`, handInk of duTimeline; hidden while `duPlay` animates, back when `animate` ends with setRaf(0);
`handPreview` redraws the canvas when the workspace is open); guess hover plays (`duPeek` + duPlay; the letter
panel's `HAND.peekPath`); the letter preview keeps the letter after playing. Glyph workspace (in place of the grid, `…/g/NAME` in the address; tools Trace / Split / Move / Merge /
Delete / Corner, one-shot unless kept; one status line; one undo per glyph (`HIST`); chips; Save n fixes; "?"
holds the rules: the UI/UX review (2026-11-26) asked for little text on screen; ✓ Looks right marks a
glyph reviewed, fixes file `reviewed` list, filters "To check" / "Reviewed"), guesses with costs, Play, playback speed ½×–4× or any, edge/node ids,
speed profile; the per-movement table is the Movements tab, below); Writing habits panel;
**Pens** (2026-11-30, hand variants): STYLE penWidth (1.15 = the old HAND_PEN), flat, nibAngle, nibThin;
`penOf(style, w)` -> round {width} | flat {width, hx, hy (the nib's half vector), thin, step}; the ink of a flat nib
= `nibQuads` over `nibPts` (points ~0.1 w apart: the free line has one per ms, 246 KB of path per glyph before),
one four-sided piece per step, all wound the same way (nonzero fill), over a thin round line (nibThin); grown as
the pen goes (writer reveal, the editor's animate), at rest in handInk / hfInk (`penInkSVG`). Dots stay discs.
Not in font form (FONT_FORM). Defaults: identical ink. Fixed with it: handSave's reply no longer overwrites a
change made while it was on its way (a tick lost after a kind switch).
**Movements** (2026-11-30; the owner: "expose the 6 parameters in a separate tab", editable; hand variants only):
the workspace's third tab (`WS_MOVES`, beside either kind; `duMovesDraw`, `MV`, `mvSet`). Kept as
`letters[glyph].moves` = `[{at, n, set: {"i": {t0, D, mu, sigma, thS, thE}}}]`, one entry per stroke, found by
geometry, not by its place in the path: `at` = 5 points along it (so a closed stroke written the other way is
another), `n` = its number of movements (`movesOf`, within 0.5 w). No match = not used (the tab says so and
offers Remove); a changed Retrace loop can change n too. Values are absolute and literal (θ not wrapped; θe − θs is the turn;
t0 from the stroke's start), and each replaces only its own number: σ alone keeps μ (pure model, so the rise
changes, unlike the hand's σ slider); D, θ after tilt and curvature, without the length rebalancing; later movements
without a t0 follow by the usual rule; Tc (so Keep the start times) is unchanged by μ / σ; no peak guard on a set t0;
variation / shake come on top (not on a set t0). Font form drops `moves` (`handStyle`) and the tab is read-only. Limits:
`settings.json` `_moves` (measured over 3,679 Ikshu movements), server `check_moves`. Checked (302 stroke × hand
cases): own values typed back = the same line (1e-13 w), each typed value changes nothing else but later t0s; without
`moves` identical to before; editor's line = a page's, exactly, through save, package and Try it.
Fixed with it: pages (`normHands`) and the editor's Import dropped a hand's `letters`, so per-letter settings
never reached pages. `letterOwn` = a letter's settings without `moves` (`letterRaw` = all). The canvas's frame
(`duFrame`) takes in the hand's whole line and stays put during a trace or drag.
**Joins' timing** (2026-12-01; the owner's "B, then A"): B, **the letter's own**, part of its ductus, in every hand:
a fix's `"timing"`: `[{at, dir, nth?, flow}]` (check_fix; alone = the automatic path, source `auto`; kept by `finalize` in
`chosen.timing`, compact `tm`). flow replaces Flow at that join: > 0 an overlap (share of the shorter movement), <= 0 the pen
waits −flow × the hand's **tempo** after every earlier movement has ended (not × the movements beside the join: font form
has few long ones; measured still 570 ms in the default font form, 550 in the default variant, 175 Fluent). Named: Carry
through 0.9 (the most any hand does, so never less than the hand's own), Short pause −0.3, Full stop −1 (`JD_NAMES`). Placed by the point + the way
the pen arrives (± 60°, within 0.5 w) + `nth` pass (`passesAt`, `timedJoins`, `joinPlace`; a place the path no longer comes to
is `lost`, not used, the editor offers Remove). `withTimed` gives it to the join within 0.75 w, else makes a join there, so
every hand has it. **The shape stays**: the reference pen the free hand is fitted to writes with the same timing (`fitArcs`'s
key has it), which is why font form may take it too. Measured on 114 strokes x 8 hands: a full stop stops in all; worst stray
(median / 90 %) default variant 0.16 / 0.25 widths, full stop 0.17 / 0.26, carry 0.22 / 0.55; 17,619 joins placed and all
found again. Retrace loops: places go through `loopLine`'s measured `along` / `back` (its `corners` as before, so looped hands
draw the same). Miniatures take it through `follow` (dir through the scale); a unit takes its glyphs' (`partsTiming`, compact
`ti`; refinalize too) unless its own fix says (an empty list: none; also for a confirmed miniature). Editor: `JD`,
`duSetTiming`, `jdBar`; `duWithGraph` keeps it through traces, guesses, splits; skeleton edits too. A new join can change the
number of movements, so Movements changes of that stroke go unused.
A, **the hand's**: ovCusp (turn >= CUSP_DEG 150°; Ikshu's joins: almost none at 120–170°) and ovJunction (in place of ovSmooth within
0.75 w of a node of 3+ edges, `cornerPoints`' `.junctions`; 16 % of joins); −1 = linked to ovSharp / ovSmooth (settings.json `unset`),
hand variants, per letter too, under Speed and shape › More. C (one letter in one hand) is the Movements tab.
**ovBend** (2026-12-02; the owner asked why the S is 3 movements in font form and 4 in a variant, then two personas, a
handwriting analyst and a type designer, both said: keep font form at 3, the variant's ease at the S's middle is an artefact
of the arcs, fluent writers are fastest there (two-thirds power law); the owner: "my S can be different from another
person's", so a setting, not a rule): Flow (bends), in place of ovSmooth at a join `arcCuts` made (the 'ref' motion's
`bends`, carried by `fitArcs`; join kind `bend`), −1 linked to ovSmooth. The fit's reference uses the hand's value
(fitArcs key `|b` only when set), as timed joins do: without that the S strays 0.9 w at 0.3 (with: 0.02). Ikshu: 43 % of a
variant's joins are bends; speed there (lowest between the peaks / the higher peak) median 33 % at the default, 53 % at 0.75;
0.85+ makes the fit stray (0.37 / 0.88 w worst, 90 %): two arcs blended that much can't keep an S (at 0.75 it strays
0.7 w, its middle at 81 % speed), hence span 0–0.8. Defaults byte-identical (453 strokes x 3 hands vs HEAD). Written up
in CHANGES.md. Not tried: more movements per S, which could keep the shape and the sweep.
Nothing timed: byte-identical ductus.json, identical drawing. Fixed with it: a change of the writing habits dropped the
skeleton edits of fixes that had picked a guess (`set_profile`).
**Pen lifts** (2026-12-01; both personas' first request, Latin t f x A 4 and Tamil அ ஆ written as one stroke going back
over a line): `Profile.lift` (a cost, or None = never by choice: the thesis's walk; key unchanged when None, so caches
too) and `max_lifts` 3. `augmentations(comp, max_lifts, price)` also leaves 4, 6, 8 odd nodes unpaired (≤ LIFT_COMBOS
choices per count), ordered by W_LEN·retrace/ink + lift·k; the DFS lifts where it is stuck or at an odd node (so "bowl,
lift, the whole stem" exists), next starts at odd remaining-degree nodes; cost + lift·n + W_LEN·AIR (0.25)·air/ink + W_DIR·0.5
× each later stroke's start corner (all monotone, B&B holds); `walk_to_path(trail, breaks)`. Calibrated (Bradley Hand,
Noto Sans Tamil Thin): 0.12 lifts Latin t f x A E F H k R 4 7 1 (crossbar left → right, stems down), round letters
stay; Tamil needs 0.08 (அ ஆ: body, lift, whole stem from the top; ஞ; also க ழ in two, not checked by a reader) where y
also splits (both strokes from the top). Writing habits: Lift the pen Never / Rarely 0.16 / Sometimes 0.12 / Readily 0.08,
presets Indic (never) and Latin (readily; `profile.LATIN`). Never = identical ranking (910 Ikshu + Tamil glyphs compared
with the last commit). **Split re-plans** (Anjali: Split only cut the wrong path, "up the stem and back down"): the
skeleton edit `{"op": "lift", "at"}` (`graph._lift`): on a line, cut into two ends; at a two-edge node, parted; at a
junction, the pair of lines carrying straight on (≤ LIFT_STRAIGHT 60°) stays, the others come off (a second straight pair
gets its own node; a pass-through left turning < SMOOTH_DEG is joined); on a line within LIFT_NEAR 1.5 w of a junction,
that line comes off. Then ranked again (`build.edited`), so guesses lift there; miniatures carry it like other ops.
Editor: Split adds / removes it (◆ at `op.at`, `duSkelApply`); old fixes' `splits` still work and are removed as before;
units (written as one) keep split points.
**The start page** (2026-12-02; the owner: "the front page is bland"): the banner, "Anulekha" written on opening in font form
(~4.8 s); a click (or Enter) writes it in the hand variant Flowing (free, slant 8), again: font form; a click during writing
restarts (kept from the library, which would move the pen there). Reduced motion: shown still. Under it (2026-12-05, the owner): "From font to handwriting." (the hint "Traced: … Click it: written freehand." removed; a click still switches) in larger type, and two small boxes (`heroCards`, the owner: smaller, two shapes, only the speed curve): Playground ↗ (a circle and an angle) and How it works ↗ (/motion: the speed of one stroke, a lognormal pulse σ 0.3 μ −1.2). The word shows faint first
and is written over (outline auto: the font's letters in font form, the hand's in the variant; 2026-12-03, the owner).
It and the project cards have `still="drawn"` (elements.js `keepDrawn`: the writer's keepHand in font form too, so the
writing ends in `showHand`'s still view, the font's outlines drawn: no swap back to the page's text, which some browsers
draw bolder than the drawn outline; the owner saw the banner thicken at the end even after `-webkit-font-smoothing`).
Font form's mask got tip caps (`endsOf`, END_CAP 0.5 w at free ends; at cn corners turning ≥ SHARP_TIP 60°: CORNER_CAP
0.8 w out through the point, CORNER_ON 1.3 w straight on the way the line came from 1.2 w back, and a round patch
CORNER_DISC 1.1 w in radius; the owner: "the h still shows thickening": Shantell's h stem runs on 1.3 w below where its
centreline turns into the arch; shown when the pen gets there): the centreline stops short of the outline's tips, so they came only with
the full letters (measured on the banner by a pixel diff of the last writing frame against the still view). The font, after three tries
the owner turned down (Grantha alone; Kalam, a handwriting font, with Grantha under it; Nunito, "a sans with clean, smooth
outlines"): **Shantell Sans** (Arrow Type) at its default instance, weight 300 (static, fontTools' instancer; a 600 copy
looked unlike the chart the owner picked it from, and its k needed a fix), OFL with **no Reserved Font Name** (Quicksand,
Comfortaa and Varela Round have one, so a cut-down copy would need renaming). Its project is **internal**, in the repository
(2026-12-02; the owner: "make it internal"; first Banner-Latin in ~/anulekha-projects, now moved aside to
~/anulekha-projects/.removed): `banner/Banner`, the font cut down to the 34 glyphs of the word (10 KB; names and outlines the
font's own, so the pen paths are the same: checked against the whole font's, all 34 identical but ª's code point, not in the
cut font's cmap), Writing habits lifts readily 0.08; fixes: A, A.alt1 guess #2 = #1 with its strokes swapped (legs and arch
in one stroke, then the bar: "just swap the order of strokes for A"); A.alt2, A.alt3 traced by the owner through a Node at
the top of the arch (down the left leg, back up, down the right: a retrace); the word shapes into A.alt2, u.alt1, l.alt2,
k.alt1, h.alt2 (Shantell's contextual alternates). Edit it with `anulekha serve banner --port 8793`; build/ not in git. Nunito needed n split and written
stem first (the order of a letter's strokes is not in the cost); Flowing with more flow (ovSmooth 0.85 / ovSharp 0.55)
collapsed Nunito's a, so Flowing is now the plain free hand with slant 8. An internal **mini package** (`package.mini`: the font cut down by fontTools' subsetter to
the glyphs the text shapes into, every feature kept, name table kept; only their paths): `app/banner.anulekha` (7 KB, 34 glyphs with the alternates) +
`app/banner-OFL.txt`, made by `scripts/make_banner.py` from banner/Banner (computed first when its ductus.json is missing or
older than its font, fixes or anulekha.json, so it works from a fresh clone); served at
`/lib/banner.anulekha`. Default hand: Fluent's speed (tempo 150). `HERO_IDS` writes lines one after the other, if more are
ever wanted. The project cards: `package.teaser` (the first 5
letters of the font's own script, `sitekit.main_script`, characters named LETTER first: Tamil's ஃ is a sign), a mini package
in the library's Default (since 2026-12-04; was the project's ★ hand), cached in build/<font>/teaser.anulekha (key: ductus.json, anulekha.json, the font file); GET
`…/projects/P/teaser` -> {font, text} (the first font with paths), `…/fonts/F/teaser.anulekha`. Still on opening (the owner),
written on hover at 3× (`player.speed`; at the hand's own speed ~15 s); a click on the writing opens the font (2026-12-08, the owner: a capture listener on the `.teaser` link, before the writer's click-to-seek), a hover on another card takes over, the banner is not
interrupted; leaving the page stops the writing. Dropping a font on the start page makes its project and opens
the font (a project is one font since 2026-12-04, above). The editor now loads elements.js too. Fixed with it: elements.js's own `const CSS` (its stylesheet) shadowed the
browser's, so `font="name"` on an anulekha-text threw (`CSS.escape`) and the pen's syllable highlight never turned on (now
`global.CSS`; pages need no ::highlight rule unless they want it shown).
**The path as text** (2026-12-02; the owner: "the trajectory as plain text … when I select from the list it should update,
and I should be able to override it"): under the guesses, always shown (the View menu's "Path as text" is gone), a textarea
(`#du-path`, `DPT`, `duPathShow` / `duPathParse` / `duPathInput` / `duPathApply`): "e1- e5- e5+ e1+ | e4+ e2+" (+ along a line,
- against it, − – taken; | or a new line: a pen lift). `duPathShow` (end of `duDraw`, guess hover) writes what the canvas
shows, dimmed for a hovered guess, never while the box has focus. Typed: parsed against the glyph's edges, `duCheck`'d as a
trace is (unknown line, which way, starts at nX but the pen is at nY, lines not written: red), drawn on the canvas while whole
or only short of lines (`DPT.typed`, first in `duCurrentPath`); focused, the edge ids show and the line at the caret is
marked. Enter or leaving the box applies it (`duEntryFor` with the split points, `duSet`: one undo; a guess's path becomes
`candidate`), a bad one left is put back with "Not applied: …" in the status; Esc puts it back. Edge ids, not nodes: two
lines can join the same two nodes. Checked in the browser (scratch banner project): pick, hover, each error, Enter, undo, Esc,
leave, Save -> the fixes file; no console errors.
**Several letters, copy / paste** (2026-12-02, item 5): `renderLetterHand(names, body, redraw)` takes a list: the
first one's values shown, `≠` (`.mx`, title: each one's value) where they differ, every change (slider, typed, ↺, the
up / down and Flow links: all as the first one goes, each from its own values, Clear the overrides) made to each.
`renderLetter` -> `renderLetterMany` when the grid's selection (`SEL`) has 2+ letters with paths: Hand as above;
Ductus: small drawings (`miniSVG`, a click plays one), Revert to Auto (the /graph call for edited ones, one undo each),
Mark / Unmark reviewed, Follow (linked miniatures with an own fix), Save. `paintSel` redraws the panel; a ⌘ / Shift-click
with nothing selected takes the letter picked in too. Copy / Paste (`LCLIP`, kept in localStorage `anulekha.letterClip`
with its font): copy = `letterOwn` + `moves`; paste = the overrides in place of the target's, the moves that fit
(`movesThatFit`: the target's timeline in this hand without its own, `movesOf` on each stroke's mark; only within the
same font, only in a variant) replacing its own for that stroke, others kept; Undo paste (`LCLIP.undo`, shown on the
letters pasted on); ⌘C / ⌘V on the grid (no text selected). Checked (scratch Ikshu, a variant): copy u113D0 (tempo 300 +
a movement), paste on two others: tempo on both, movements 0 of 2 carried; on subjoinertutg (drawn alike): 1 of 1; ≠ on
σ set apart, typed σ sets both; Undo paste; Mark reviewed, Revert for two; no console errors. Fixed with it: the letter
preview in a hand variant threw for a letter with dots (`it.F` null in the framing loop), so it stopped drawing; and
`refreshCard` drew a hand variant's card from `HF.done` (kept per hand, never cleared per letter), so a changed path or a
miniature's new follow showed only after reopening: it now drops that letter's drawing and asks for it again (`hfWant`)
when the card is in view (checked: cards equal a fresh `hfInk` after a guess on the big glyph; before: both stale).
**Autosave** (2026-12-02; the owner: "is it too much to autosave everything?"): the fixes file saves itself. `AS` {t,
busy, err, own, kept, followed}; `updateSaveAll` = `miniWatch` + `autoSave` (1 s debounce; 5 s after a failure);
`saveNow` (openWin to another letter, closeWin, route leaving the font, Compute, applyHabits, ⌘S); `duSave` sends a
snapshot (`savePayload`), marks only what was sent as saved (duSaved / WAO_SAVED / REVIEWED_SAVED / MINI.saved*), puts the
server's entries in DU only for letters whose fix (and big glyphs' chain) is unchanged since; a second call while busy
chains. `saveShow`: `#saveall` / `#du-save` (Saving… / Saved ✓ / Not saved · Retry), `#as-note` / `#du-as-note`: the
miniatures with own paths of a changed big glyph (Apply drops their fixes; Keep: `AS.kept`, not again this session).
`beforeunload`: `navigator.sendBeacon` of the payload, a prompt only if it can't be sent. Gone: the letter panel's Save
buttons, "not saved" chips, the Save dialog about miniatures, "Save to keep it." in messages, Written as one's Save
(Compute saves first). Server: `Store.save_doc` -> `_keep_version`: the old file to fixes/history/<font>/<time>.json
before a change, if the last copy is older than HISTORY_EVERY 600 s; HISTORY_KEEP 50. Checked (scratch Ikshu): Saving…
-> Saved ✓ and the file; one history copy for two saves; a change during a save saved next, DU consistent; workspace pick
then → saved at once; the miniature note + Apply; Keep separate saved; a refused fix -> Not saved · Retry, fixed ->
saved on retry; leaving the page right after a change -> saved (beacon). **History…** (`openHistory`, dialog `#hist`):
GET `…/fonts/F/history` (`Store.versions`: newest first, per version the letters whose fix differs from now, Reviewed /
miniature links counts differing, unitsDiffer), POST `…/history/restore {name}` (`Store.version`, names checked against
`[0-9_-]+.json`; `Store.apply_doc(keep=True)`: the present kept as a version whatever its age, then saved and refinalized
as a Save is: the fixes POST uses apply_doc too); the editor then clears the undo stacks (`HIST`) and reloads the font's
entries. Checked: two versions listed with their differing letters; restore the oldest -> both letters back, a third
version kept; restore that -> back again.
**A letter's own path first** (2026-12-02; the owner: "show the custom ductus as the first card if it's not in the
suggest list"): `ownCard(n, g)` in both guess lists (workspace `duInfo`, letter panel `renderLetterPath`): the current
path when none of `g.k` (recorded in `OWNP[n]` = {path, how, follow, splits}: how Typed (`duPathApply`), Traced
(`duAfterTrace`, and any fix path found so), `↳ big` (following)); else the remembered one, if not a guess now and its
lines still exist (`duCheck`), as "(before)": a click = `ownEntry` (`duWithGraph({path, splits})`, or null for a
follower: follows again), one undo. Hover: `duPeek = 'own'` (`duCurrentPath`) / `HAND.peekPath`. Session only. Fixed with
it: guess #1 on a linked miniature stored as `{candidate: 1}` (null meant following; `letterPick`, `duPickGuess`,
`duEntryFor`). Checked (scratch Ikshu): saved traces show "Traced ✓" on opening (6 glyphs); typed -> "Typed ✓", #2 ->
"Typed (before)", hover shows it, click back + undo; letter panel the same; a follower "↳ pa_satutg", #1, back to
following. Next: its cost (a `walk_cost` scoring any path as the search does, checked equal on every guess).
**Font form's mask at junctions** (2026-12-02; the owner: ink "at the crossing" while A's legs were written): within
1.25 widths of a junction the mask pen is 1.05 widths, elsewhere 1.45 as before (`MASK_W`, `MASK_NARROW`, `JUNCTION_R`,
`junctionsOf`, `nearJunctions` in writer.js). Written up with its measurements in **docs/CHANGES.md** (the owner asked
for it to be documented there).
**Site kit** (2026-12-01; Tom: "a one-click embed", Anjali: a page for teaching): `sitekit.build` (GET `…/sitekit?hand=
&outline=&speed=`, zip `FONT-site/`: index.html, FONT.anulekha, anulekha/, harfbuzz/ from the package's vendor/, README.txt, anulekha/LICENSE) and
`snippet` (POST, the dialog). The page opens in the hand picked (controls' `hand` attribute, so a variant too). The font's
script: `main_script` (Unicode names' first word; named in the font's name, else the largest non-European with ≥ 20
letters, else Latin), sample: the pangram for Latin, a project text in the script, else its first letters (letters
before signs). Try it does the same in JS (`\p{Script=…}`). Every letter is shown, grouped by Unicode script, in Try it and in
the kit (`sitekit.groups`, fontTools' Script data; the owner: "pick all glyphs, just group them by Unicode script name"; the
script menu that ordered them is gone).
**The look in Put on a site, `hide`** (2026-12-08; the owner: set the surface, tool and colours, "hide the settings", autoplay):
controls `hide` (HIDE_PARTS: hand outline surface ink colors tool speed pen, settings = all but Write; `data-off`); the
dialog's Looks / On the page rows (`lookForm`, `lookRead`, `lookQuery`: only what differs from the library's own pick,
`defColor`; localStorage `anulekha.siteLook.PID`) -> sitekit `check_look` -> snippet / build (`_text_attrs`, `_controls`;
no controls: hand on the font, speed / outline on the text, autoplay forced). try.html takes surface, tint, ink, ink-color,
tool, hide from the address. Autoplay waits for the text's first `applySurface` (`_sfP`): it stopped the writing.
**The grid by script, and search** (2026-12-01; the owner: "too many glyphs"): `scripts.glyph_info` (GET `…/glyphinfo`,
cached in build/<font>/glyphinfo.json by the font file's mtime and size; a UFO compiled first): a glyph with a character
takes its Unicode script; the others the scripts whose characters (with the Common ones) the font's substitutions turn
into them (fontTools subsetter closure, all features); reached by Common characters alone: Common; none: **Internal**
(the owner's word: unused, or rules not written yet; Ikshu 150, e.g. etutg, nnnatutg.below). Ikshu 3.5 s, Tamil 0.1 s.
Editor: Scripts chips (beside Categories; the filters count within the script), and with All the grid in sections by each
glyph's first script, each folding (localStorage per font). Search (`matches`): glyph name; character; code point (U+0B95,
0x0B95, 0B95, decimal of 5+ digits or #2965); every word in the characters' Unicode names, the scripts or the name; text
with non-ASCII (or Latin in quotes) shaped by `…/syllables` (`queueShape`): the glyphs it becomes (க்ஷ -> tchatamil).
**Written as one, typed syllables** (2026-12-01; the owner: a list typed in the box "doesn't get decomposed"): Write as
one / Keep separate split what is typed into syllables as Compute shapes it (POST `…/fonts/F/syllables`: HarfBuzz
clusters of each word, with their glyphs; a UFO compiled first), so "காகிகீ" is கா, கி, கீ, not one entry skipped as "it
shapes as 3 syllables"; a syllable of one glyph (கீ, க்ஷ) is left out of Write as one (nothing to join), with a note.
Entries listed before: "List it syllable by syllable" beside the Not built line. Fixed 2026-12-02 (the owner: the hand view
"doesn't seem to work" there): the Written as one grid now follows a hand variant like the glyph grid (`unitSVG` with
`hfKey`, `renderUnitGrid` calls `hfObserve`, `hfRefresh` redraws it), the letter panel's preview with nothing picked is
the first of the grid shown (both grids), and a syllable's name is in the project font (`unitLabelHTML`; the card label's
`.gcard .cp` font shorthand had hidden `.syl`'s family).
**Fixes from the personas' reports** (2026-12-01): Try it showed Cyrillic for a Latin font and Latin for a Tamil one
(the script rule, above); "Save to …" lost after a reload (`HAND.from` kept per project in localStorage, `setFrom`);
a preset or saved hand silently replaced the letters' own settings (`handReplace`: Undo); a change to a fix clears
"reviewed" (`duRecord`); a plain click on a card only picks the letter (⌘ / Shift-click, Space select); stroke numbers
starting at one place drawn side by side; edge / node labels sized by the letter too; a variant's letter at rest at
45 % so the path and arrows show; Try it's hand menu "Default (★ name)" (`handLabel`); the stale status after a save,
"No letter picked", the Writing habits tooltips. Miniatures: also no wider or taller than MAX_AXIS 0.97 of the big one
(Ikshu: the 505 real ones all kept, 10 variants gone; Grantha 129 → 85, Tamil 69 → 36, the dropped ones variants).
**Up / down link** (2026-12-01; the owner: "have them have a link and it can be broken and they're independent"):
σ and μ each have a chain button (`linkRow`, `.lk`); linked (default) one value, broken two rows (↑ up = sigma / peak,
↓ down = sigmaDown / peakDown), neither moves the other. Linking again: both take the up value. Per letter too (0 = linked in
that letter; breaking it where the hand is broken gives the hand's down value back). Up / down is **ours** (a movement
that ends lower than it starts is down), the model only has a σ, μ per movement; the slider's σ also moves the model's μ
(keeps the rise time). The old multipliers downSigma / downMu are still drawn (library) and accepted (server), used only
where sigmaDown / peakDown is 0; the editor turns them into values when hands come in (project, import:
`unmultiplied`, letters too; left alone if a value would be out of range), saved with the next save. Checked: six
hands with the owner's own multipliers, with and without variation, identical as multipliers and as values; up
changed: 948 down-strokes unchanged. Pages need this library for hands with sigmaDown / peakDown (an older one draws them linked).
`duOwnDraw` refreshes "This letter only" when the hand changes.
**Names and tabs** (2026-12-03; the owner: "we have to simplify them a lot", then their tabs, reviewed by a type designer, a
typographer and a writing-systems enthusiast, all three independently: Freehand not Handwritten, junctions not
crossings, no "Drag", Hairline, the randomness in one tab; the owner: Flow, Easing): labels only, the stored keys stay.
Traced = font form, Freehand = hand variant (the code, these notes and the data keep the old words). Tabs (`HAND_GROUPS`,
`handGroupsHTML` with a tab bar, `wireHandTabs`, localStorage `anulekha.handTab`; Traced: Speed alone, no bar): Speed
(tempo Time per stroke, pauses, lift Air time, sizeLaw Extra time for long strokes, cutDeg Slow down at turns over, split
Hesitation), Flow (ovSmooth/ovSharp/ovCusp/ovJunction/ovBend Flow at curves/corners/reversals/junctions/inflections, sigma
Easing, peak Lag, their downward, response as a choice "When strokes slow: Run into the next / Push later"), Form (slant,
tilt Rotate, curve Roundness, cornerDeg Sharp corners at turns over, loop Retrace loops, loopSide Loop style crossed /
open, hooks; Advanced: joinSmooth Smooth joins (fit)), Irregularity (variation, shake Shakiness, landing Landing error),
Pen (flat as a choice Nib: Round / Broad, penWidth Nib width, nibAngle, nibThin Hairline; the last two only with Broad:
`NIB_ONLY`, 2026-12-07). Flow tab (2026-12-07, the owner): Easing and Lag first, under headings within the tab (a
`'#Title|words'` entry in HAND_GROUPS / pen-demo GROUPS, shown only where rows follow it). `choiceRow` for the two choices;
`turnIcon` draws the turn beside the two angle settings. pen-demo's PARAMS / GROUPS (playground, motion page) the same;
the motion page's maths tab keeps σ, μ, Tempo in its formulas. The rows, tabs and their CSS are `app/controls.js`
(`AnulekhaControls`: row, wire, choice, linkBtn, turnIcon, groups, wireTabs; `/lib/controls.js`), used by the editor
(ctlRow, ctlWire, handGroupsHTML) and the playground's renderPanel alike: change the look there, not in either page. Page controls: the hand menu's headings Traced / Freehand,
the outline menu Font / Hand / None. Not done (the writing-systems reviewer's ideas): delayed strokes (dots, marks,
headstroke after the word), teaching playback, right-to-left, other instruments, stroke-order variants, a headline guide.
**Learn → Teach** (2026-12-03 / 04). Learn (from the writing-systems reviewer's "teaching playback"; the owner named it)
first ran in the page's own text: `<anulekha-controls learn>`, one part at a time at text size. The owner (2026-12-04):
"not usable at all" (the marks crowd small letters; a whole text part by part is slow), so it was **removed from the page
controls**, Try it and the site kit (a `learn` attribute is ignored) and replaced by **Teach**, one letter large; the
machinery stays in writer.js for it. The motion page's B's keep their own (pen-demo `view.play(speed, from, until)`),
renamed Step.
- writer.js `playInline(opts.learn, opts.stops, opts.onStep)`: per segment `learnSetup` -> `planOf(g, rv, k)`: the reveal's
  `items` by t0, letters by placement (gx, gy); a step is a **part**, the stroke's primitives (`rv.partsOf`: its up / down
  strokes; under PART_MIN 0.8 w joined to the one before), ending at `rv.timeAt(it, s)`, numbered through the letter
  (since 2026-12-07: through the syllable, the rings numbering pen strokes, parts small rings; see Batches C and D). Marks
  in a `g.ikd-learn`: a **hollow ring** (Canvas at 0.6 inside, so the line shows) with the number, centred **on the line**
  where the part starts (two digits: a pill), and a **chevron on the line** just past it; a dotted air path from the stroke
  before to the ring's edge; r = max(9 px, 0.06 em). A ring that would cover an earlier ring of its letter slides along its
  own line (0.25 r steps, ≤ 2.5 r short of the part's end): the owner chose on-line rings + chevrons after a report (numbers
  on the line at text size were bad UX, at teach size the tracing apps' convention); I had proposed stacking shared starts,
  sliding was kept so the still plan shows every number. `learnMarks`: written parts fade (`done`), the next at a stop dark
  and hollow (`now`), the one being written filled (`on`); the plan view (`plan()`) marks all with `.all`. The tick stops at
  `learnStop()` (stops on); `next()`, `back()` (within the word), `learnOff()`, `setStops(on)`, `learning()`.
- elements.js `AnulekhaTeach` (`<anulekha-teach size speed lines="off" autoplay font text>`; the owner: the pen's click
  should write "the individual letter like very big and in half speed with number…", `<anulekha teach a>`, "show the plan
  and wait", "ruled lines as an option which is on by default"): `W.plan(letter)` (writer.js `plan(root, {drawn})`: a still
  layer per segment, `reveal(..., {ghost})` at 0, or drawn to the end + settle, all marks shown, the text hidden by a
  highlight, redrawn on resize), ruled lines from `W.lines(text)` (asc, desc, upem, height = median top of the glyphs with
  paths in the text's 128-block, ≥ 5, else all: Noto Sans Tamil's Latin capitals put it too high for அ), baseline from the
  text's range rect. Play = `playInline(letter, {learn, stops: false, speed 0.5, seek: false, follow: false})`, Pause =
  `setStops(true)` (stops at this part's end, then Write the rest); Next = `stops: true`; ↺ the plan; onEnd -> the plan drawn
  ("Written"). Any press cancels a pending autoplay. **Even pace** (2026-12-04; the owner: Play "very staggered"; measured:
  frames fine, the hand's pulses dip to 25–30 % every 0.3–0.4 s at half speed, lifts crawl 0.65–0.8 s): `playInline`'s
  `even` -> `evenPlan(s)` after `planOf`: per item, our time (tau) vs the hand's (mt), both rising: a lead (≤ EVEN_LEAD
  80) / a lift (EVEN_AIR 130), then the stroke sampled every w/4 (20–300 points) at the hand's average ink speed V × f(x)
  (smoothstep ramps from 0.15 over min(len/3, 2 w) at both ends, a Gaussian dip of EVEN_DIP 0.4 at each part start), each
  point's hand time by `rv.timeAt`; dots keep their tap (60–250). `handT()` = `E.at(elapsed)` feeds every `rv.update`; the
  parts' tEnd moved into our time (`E.of`), so the stops, Next / Back and the auto-numbering run on our clock unchanged.
  Measured: peak / mean ~1.3 (was ~2), total about the same. Bar widths fixed (play min 9.6em, counter 9.5em, "N strokes"
  at rest from `plan`'s `onDraw(parts)`): the card no longer moves at Play (it did ~45 px). Keys on the element (focusable) and, for the card, on the document.
- The ✎ pen: `teachCard` (in place of `W.popover`, still in the API): a fixed `.anulekha-card` under / over the syllable
  (re-placed by a ResizeObserver: it grows as the font comes), a teach at min(10rem, 24vw) with autoplay; Esc (capture, the
  pen stays on) or a click outside closes. `Anulekha.teach(text, {at, font})` opens it from a script: Try it's grid click,
  `?teach=1` (`learn=1` too), the site kit's page (each letter of its lists a
  `<span>`, a small script on the page: a click with the pen off -> `Anulekha.teach`; checked on a Tamil kit: card,
  Write still writes the spans, with the pen one card only).
- Checked on Try it (Tamil, Ikshu: plan, Next, Back, Play to the end, ↺, pen card, grid card kept in view, keys; no console
  errors). Ikshu letters of 5–9 parts read clearly; the dotted circle's composites (40+ parts) are crowded however marked.
  Not done: Back across words (in the engine).
- **The Teach page** (2026-12-04; the owner: "a demo page for anulekha learn cards … just like try it, for writing"):
  `app/teach.html` at `/teach?project=&font=[&text=]` (server route; the editor's toolbar **Teach ↗** `#teach-font`, the
  letter preview's `hp-learn` with `&text=`, Try it's header). The package as Try it loads it; one `<anulekha-teach>` in a
  stage (`show(text)`: made again for every letter or setting change; never autoplays (the owner: the plan waits for
  Play / Next / Space)), ‹ › / [ ] through `ALL` (scripts as Try it groups them, the font's own first, Common / Combining / Other
  last; within each, characters named LETTER first by code point: `GET /lib/unicode-names?c=…` -> {char: name}, so Tamil
  starts அ, not ஃ), the grid below (`aria-current` on the one shown), Write = any text (shaped). Hand select from
  `fontEl.handList` (optgroups Traced / Freehand, full names: a closed select shows "Default freehand"), Speed ¼ ½ 1, Size,
  Ruled lines: localStorage `anulekha-teach.P/F` with the last letter; `?text=` kept in the address. Keys on the page:
  Space / → / ← to the element unless typing. Checked (scratch Tamil): order அ ஆ இ…, Play to Written, Freehand plan
  6 strokes, Space / → / ←, க்ஷ typed (10 strokes), reload keeps letter / hand / lines, the picker; no console errors.
- **`<anulekha-sheet>`** (2026-12-04; the owner: "big letters with path shown, each with their own buttons to play … I
  should give it a list of letters to show as a grid"): elements.js `AnulekhaSheet`, `letters` (spaces apart, else
  graphemes by `Intl.Segmenter`; or its text), one `<anulekha-teach compact>` per letter (`_font` passed), flex-wrap;
  `size` default 9rem (6rem crowded the rings), `speed`, `lines`; attribute changes rebuild. `compact` on a teach: icon-only
  Play (aria-label kept), the count as `.anulekha-teach-count` under the bar. One plays at a time for free (`playInline`
  stops the inline before; its onEnd resets that card). Teach page: view One letter / Sheet (`setView`, `mem.view`),
  Letters box (`mem.sheet`), All of the script (its LETTERs), grid clicks toggle, size = slider × 0.7 rem, the snippet +
  Copy. Checked (8791, Tamil): 35 cards, all plans in 0.3 s; a card's Next stops another's Play (back to its plan);
  list edits, toggles, reload keeps view and list; no console errors.
- **✎ Trace: practice with marks** (2026-12-04/05; the owner: "a learn mode where one traces on top and you mark them",
  then "do everything"; built with Copy (the letter beside an empty box) and Memory, then (the owner) **removed**: "shape
  variants are possible and we cannot penalise them for that, and for a beginner it's hard to say what is correct based on
  shape comparison alone": Trace only, the learner's letter shown beside the font's at the end). elements.js `PR`
  (resample, `sub`, open-end sum-DTW `dtw(A, B, step)` -> {cost: mean distance along the path, end: px along B}, `peaks`
  (speed maxima, 10 ms, smoothed ±3, prominence 15 %), the store `anulekha-practice` {fontKey: {text: {trace: stars}}}) and
  `Practice` (one session; `pad` svg over `.anulekha-teach-box`, pointer events with coalesced points,
  `touch-action: none`). writer.js `plan()` now `{hidden, strokes(), marks(), layer, ready()}`: strokes in client px (via
  the group's getScreenCTM) with `c`, `total`, `w`, `dot`, `R`, `bounds` (where parts meet), `nums`, `name` (items carry
  the glyph / unit name now), `letter`; marks() fresh each time (the plan redraws once on its ResizeObserver's first call:
  keep no references). A line: candidates = every stroke not yet written, from its progress, forwards and backwards (dots:
  a tap < 1.5 w, its centre); the due stroke the right way wins if within 15 % of the best (retraces fit both ways); also
  "ran on into the next stroke" (a `join` fault). tol = max(1.5 w, 0.07 S, 12 px), strict max(0.8 w, 0.035 S, 7)
  (S: the letter's larger side; a thin font's letter was otherwise to be traced to a hair). Refused (each mode):
  cost > 1.25 tol (`shape`), another stroke (`order`), backwards (`direction`): red, then fades; the due stroke drawn along
  (`hint`, dash animation). Soft faults: `start` (> 1.5 tol from the stroke's start), `lift` (a line ending short, not
  within 1.5 tol of a part boundary), `join`. Marks: stars 3 = no order / direction / start / lift faults, shape ≥ 75 %;
  2 = ≤ 1 order + direction, shape ≥ 55 %; else 1; shape (2026-12-05; the owner: ஐ traced well but a little off the line
  scored 35 %, when shape was 1 − (cost − 0.15 tol) / (1.1 tol) of the DTW cost): the forms compared, not the distance.
  Each kept line records what it wrote (`line.font`: its stroke from the progress before to where it ended, plus the
  next when it ran on; `line.mine`: the learner's points, reversed if written backwards; a dot: centre ↔ centroid); the
  learner's line smoothed (resampled at 0.01 S, ±4 samples: a shaky line is longer, and pairing by the way along it
  drifted, 85–100 % for the same right trace), both cut into points every 0.02 S, the pairs laid on each other by
  `PR.similar` (shift, scale 0.6–1.6, rotation within ±20°), shape = 1 − (mean distance / S − 0.02) / 0.13, clamped.
  "On the line" (mean DTW cost ≤ 0.6 tol) is shown apart (✓ / ✗), not in the stars. Measured (synthetic, S 300):
  offsets, 0.8×, 10° cost nothing, 30° 61 %; a wobble of 3 % of S 91 %, 5 % 78 %, 8 % 55 %; in the browser (ஐ, 178 px)
  right 100 % (4 runs), 20 px off and 0.9× 88 %, a wobble of 20 px 54 %; A (134 px) off 25 px
  100 %, off + a wobble of 8 px 84 %, a wobble of 20 px 0 %; the earlier checks (order, direction, lifts, end mode) unchanged. fluency = mean min(1, parts / peaks). `compare()`: the kept lines (red where faulted) and the font's strokes
  (width w, dots as discs) in two svgs with one viewBox. (A note "not checked by the font's maker" for letters
  neither reviewed nor fixed, from a manifest `checked` list, was added and removed again, 2026-12-05: the owner.) Teach element: `practising` attribute, `.anulekha-practice-bar`
  (Again, Close / Esc), `.anulekha-practice-msg`, `.anulekha-teach-result`; `check`, `strict` (the sheet passes them on);
  count at rest + best stars. Teach page: Check, Strict, stars on the grid (`data-stars`). Checked with drawn lines
  (Playwright mouse; banner A / k, two strokes each; Tamil அ க ஈ): right → 3 stars; wrong order, backwards, 2.2 tol away
  refused with the right message; end mode with two faults → 1 star; அ lifted at
  30 % → a lift fault, at 42 % (12 px from a part boundary) none; a sheet card; no console errors. Fluency from synthetic
  mouse input means nothing (even speed): try on a tablet.
- **✍ Copy, unmarked** (2026-12-05; I had proposed a checked Copy (fit the whole letter, then order / direction / structure:
  loops, closure, crossings); the owner: "is it really worth it … indic letters can differ only slightly even in handwriting";
  agreed: tolerant checks miss ப / வ-like differences, strict ones flag real handwriting, and a beginner can't tell a false
  alarm; recognition would need handwriting data Tulu-Tigalari doesn't have). elements.js `Copy` (same interface as
  `Practice`: begin, stop; plus undo, done): `.anulekha-copy-area` after the letter inside `.anulekha-teach-box` (width
  max(1.25 × the letter's, 0.7 × its height), dashed left border; the ruled lines span both), the plan on the letter as
  usual; the teach element's `copying` attribute shows the practice bar's Undo / Done (`data-copy`, disabled after Done,
  focus moved to Watch both so Esc still closes). Done: two figures at one scale (130 px, compact 72), the letter left, the
  learner's right (the owner), rings numbered at each line's start (the font's by stroke, `j + 1`, not the plan's part
  numbers); `replay` one after the other (the owner: "first play the correct one … then the drawn one"): the letter's strokes
  at a stroke as long as the letter is tall per 0.8 s (≥ 0.3 s each, 250 ms gaps, dots 150 ms), 0.6 s, then the learner's
  points by their own times (gaps 120–400 ms) (dash offset; unwritten paths hidden: a zero dash drew both round caps). Event `anulekha-copy` {text, lines}. No stars, nothing stored. `penInput(pad,
  ink, width, can, onLine)` is shared with Trace (its `wire`). Checked (scratch Banner A written bar first, Tamil அ, a sheet
  card): order visible in the replay, Undo, Done, Esc, Again; Trace unchanged; no console errors.
**Setting ranges** (2026-11-30; before: picked by eye, two lists that disagreed): `settings.json` (package data)
is the one table: hard (server's `HANDWRITING`, derived), span (the slider), step, log, scale / unit / prefix /
words, why. Measured with a sweep (scratch `sweep.js`: 80 Ikshu strokes, a variant, each setting alone; the
free-hand points are relative to the stroke's start: add it). Span: worst stray ≲ 1–1.5 w and timing ≲ ×2;
hard a little past. Literature found nothing handwriting-specific for σ / μ (speech fits σ 0.12–0.15, μ −1.5;
a calligraphy model fixes σ 0.1), so the measurement decides. **Measured** (2026-12-03, a literature check, sources in
settings.json's why): fast pen strokes σ 0.27 ± 0.06 (Laurent, Plamondon & Begon 2020); handwriting strokes peak at ~48 %
of their time (Caligiuri et al. 2014); strokes 100–200 ms (van Galen 1991), ~120 ms for 7 mm (Bisio et al. 2017);
within words duration ~ length^0.35–0.42 (Miranda et al. 2018); the two-thirds power law β 0.339 on drawn ellipses
(Viviani & Schneider 1991), none found for handwriting itself. No sigma-lognormal fits of whole letters found. Found with
it: where the speed peaks within a pulse (as a share of its time to 99 %) depends on σ alone (28 % at 0.45, 49 % at 0.27);
the μ setting p only stretches the pulse against the planned time (the motion page had said it set the peak; corrected).
The preset **Measured** (a hand variant: tempo 180, σ 0.27, sizeLaw 0.4, the rest default) is there to try; the defaults
are unchanged (480 ms kept on purpose, readable animation). Curvature keeps hard 0 (Grantha's workbench has
it). Editor: `ctlRow` / `ctlWire` (slider over the span, log where marked; the value typed, to a tenth of the
step; beyond the span: slider pinned, `.beyond`), `/lib/settings.json` loaded with the font page.
Handwriting panel (settings in `HAND_GROUPS`: Speed / Speed and shape / Shape, each its More, by what they
change: measured 2026-11-30, a variant's line and timing per setting; add a new setting to its group; the
letter panel's overrides use them too) (tabs Font form / Hand variants, each with its presets and saved hands, ★ on
font form only, keep the start times on variants, preview with attempts); Written as one (texts -> joins); Export package. Monochrome
light/dark, own dialogs.

## Ikshu (the first user)

- `~/personal/ikshu-tulu-tigalari`; its own `CLAUDE.md` rules apply there. Its pen paths come from
  **its own pipeline** (`tools/generate_ductus.py` -> `tools/ductus.json`, using Anulekha's
  analysis); a change in Anulekha must keep Ikshu's `ductus.json` identical unless meant to
  change it (diff it).
- `tools/compile_test_page.py` builds `Ikshu.anulekha` + `ikshu.html` (served; loads the package)
  + `ikshu-offline.html` (package inside). Hands (and formerly the ★ Default) come from the editor's
  **Ikshu** project (`~/anulekha-projects/Ikshu`, or `$ANULEKHA_PROJECT`), snapshotted to
  `tools/hands.json`. `ikshu.html` no longer works from `file://`; use the offline one.
- Baselines for regression checks: Sample Texts **12,541 syllables, 0 empty**; Basic tab at 8×
  in the default hand **31.6 s**; Basic tab pixel-identical across builds.
- The editor's Ikshu project computes its own paths too (1,500 glyphs, no joined units) — **two
  sources of truth** for Ikshu's ductus; only hands are taken from the project so far.
- ALGO 10 (corners, 2026-11-26) changes Ikshu's ductus.json (above); Ikshu's own `ductus.json`
  and pages were **not** regenerated (its pipeline was run on a scratch copy only). The editor's
  Ikshu project has two fixes the apex rule affects: `ma_matutg` (path over old ids: now falls back
  to guess #1; same order without the spur trip = `[["e1+","e3-","e6+","e8+","e5-","e3+","e2+",
  "e4+","e7+"]]`) and `u113AA` (`candidate: 2` = inner side first, now guess #3).
- Hand kinds (2026-11-25): Ikshu's saved hand "natural" (σ 0.67, μ 0.9, no `free`) is now font form,
  so its σ/μ don't apply; mark it a variant in the editor if they should. Ikshu's pages inline the
  library: rebuild them (`compile_test_page.py`) to get hand kinds (not done).
- The Input tab takes phonetic typing ("namaskaara"), not Tigalari directly.

## How we verified things (reuse)

- Node: load `writer.js` with `new Function(src).call(ctx)`; run `motion()` over all Ikshu
  strokes (compact data from `anulekha.compact.compact(ductus, lambda n,g: n, cut=False)`);
  compare with `git show HEAD:src/anulekha/writer.js` for identity of the default hand.
- Metrics used: speed jumps at meeting points; kinks (turns > 35° within ¼ width beyond the
  font's own); free-hand distance from the centreline in stroke widths; fit time.
- Browser: Playwright (python, the venv) on the demo (8790), the editor (8792 scratch copy) and
  Ikshu's offline page; check console errors; screenshot and look.
- Pitfalls hit: a local `const style` in `playInline` shadowed the hand (now `hand`);
  `[hidden]` overridden by `display` rules (add `[hidden]{display:none!important}`);
  `Math.max(...bigArray)` overflows; Python classmethod using `self`; the demo's plain server
  cached old scripts (scripts now load with `?v=`).

## Open items / ideas (not started unless noted)

1. **Glyphs plugin** (assessed as worthwhile, and new: no ductus plugin exists; Tegaki
   (tegaki.ink) animates fonts but has no correcting, no motion model, no hands, no generation).
   Plan: a "paths" input mode in the core (open paths -> graph directly, no scipy), a Reporter
   showing order/direction on paths, Export package; then Play (web view with writer.js),
   Handwriting palette, joins. RoboFont is an equally natural host.
2. One source of truth for Ikshu's ductus (the project vs Ikshu's pipeline).
3. Ductus variants per font (several stroke orders shipped in one package, a second menu).
4. "Load hands…" inside the library's hand menu (the demo has its own button).
5. Per-letter ranking weights (the Path tab only picks guesses): assessed 2026-12-02, left for now (Rank with the panel's
   settings + a click covers it; it would mean searching the letter again at Compute / Save). Done 2026-12-02: copy /
   paste of a letter's own settings and movements, and one letter panel for several selected letters (below).
6. Pens: ink thinner at speed, nib angle; slant/tilt exist.
7. A font export of a hand (stroked free-hand paths -> OTF), skipped for now.
8. Ikshu: add `uni25CC` (dotted circle) to its glyph list so it gets 16 taps; teach Ikshu's own
   glyph viewer to draw dots; move Ikshu's page data (collisions 4.9 MB, sample texts 2.4 MB) out
   of the served page.
9. Joining letters (cursive), tremor (outside the model) — only if wanted.
10. **A test suite** (there is none; checks so far were scripts in a scratch folder). Deferred by the owner
    (2026-12-02: "we can do it later"), wanted before outside contributions. Start with three: analyse a small
    OFL font and compare with a stored result; the compact format byte-identical; writer.js `motion()` over a
    few strokes in Node against stored output. Then CI on the GitHub remote.
11. Pen lifts as a choice: done (2026-12-01, see **Pen lifts** above).
12. Retrace loop: done (`loop`, above). Separated retraces (a pen lift instead) are item 11.
13. **Stroke inventory of a script** (2026-12-01, the owner's idea; steps 1–4 done 2026-12-07 as the Strokes tab, see
    **Strokes** above; per-template hand settings and stroke-wise carrying across fonts not started): decompose a script into its
    basic template strokes (as Chinese strokes, or Latin stem / arch / bowl / crossbar / dot: n = stem + arch), each
    letter a sequence of them. How: cut each letter into elements (the thesis's up / down primitives plus corners and pen
    lifts; loops and arches may need to stay whole), compare shapes independent of place and size but keeping direction
    and turn, group them (Ikshu: ~7,000 elements), the owner names / merges / splits the groups (like miniatures). Uses:
    finding ductus errors (a loop the other way round from all its kind), hand settings per template stroke, carrying
    ductus across fonts of a script (strokes match better than whole letters), a stroke chart for teaching / research
    (extends the thesis). Risk: where to cut; groups may not match how the script is taught. Plan, in order, each only if
    the one before pays off: (a) a consistency check alone, ~1 day: each stroke against the most similar strokes of other
    letters, flagged when its direction or way round disagrees with nearly all, as a "To check" filter; count the real
    errors it finds on Ikshu and Tamil; (b) the grouping prototype, ~2 days, a page of groups / members / outliers for the
    owner to judge; (c) the editor features (naming, per-template settings), ~1 week. Verdict: worth it as an error check
14. **A teaching (pedagogic) ductus model** (2026-12-01, the owner's idea; done 2026-12-07 for Latin as Latin letters
    as taught, both models, see Batch E; another project's letters as the model done 2026-12-07, see **Another font as
    the model**): Latin letter formation
    is taught, so a built-in model would fix the cost's wrong guesses (R's stem up, 5 backwards) and give a real "To
    check" list. No single model: ball-and-stick (US), continuous (D'Nealian, UK, German school print) differ in t f E A 7
    Z, starts, exit strokes, so a chosen model, starting with one "common print" and the letters where models disagree
    marked. Model = per character (A–Z a–z 0–9, accents follow: base, then the mark) the strokes in order as sketches in
    the letter's box, with variants (one / two-storey a g, k, 4). Matching: more guesses (lifts allowed), pick the one
    that draws like the model (the miniatures' "draws like" check), the cost only breaking ties; none close: cost #1 and
    a "doesn't match the model" flag. Same mechanism later: "save a project's letters as the model" (Ikshu ->
    Tulu-Tigalari, Tamil): the repertoire idea in its simplest form, and a start for item 13. Effort: model ~1 day
    (written from common practice, reviewed by the owner, shown as small numbered drawings), matching + flag + choice in
    Writing habits ~2 days, save-as-model ~1–2 days. Risk: script / italic fonts stray from print forms (more fall back,
    flagged). Open question for the owner: which model "common print" follows where they differ.
    and for research, not yet as a feature for designers.
15. **Ink showing early at junctions in the traced view** (2026-12-11, the owner saw it; not started): the mask's
    narrow zone (1.25 w round a junction) misses lines leaving at sharp angles, tight counters and centrelines bending
    into a junction, worse in heavier weights (the gallery will be Noto Sans Regular). Causes, a measurement to make
    first and two fixes (narrow the pen wherever other ink is close; or give each piece of ink to one line):
    **docs/JUNCTION-BLEED.md**.
