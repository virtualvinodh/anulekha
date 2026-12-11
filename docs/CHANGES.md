# Changes

Changes to how Anulekha behaves: what changed, why, how, and what was measured. Newest first.
Pages carry their own copy of the library (`writer.js`, `elements.js`), so a page gets a change only
when it is rebuilt or its copy replaced.

## 2026-12-11 · Delete a line; pull a junction apart

- **What**: the Delete tool takes a line clicked away from its nodes (only that line; the one nearer the click where
  two lines join the same two nodes). In Move, Shift-drag on a junction pulls it apart: a new node where it is dropped,
  joined back by a short straight line, the lines on the side dragged towards going with it; a click on a line by the
  two nodes then moves it to the other one (the edit replaced).
- **Why**: the owner: two lines between the same nodes could not be taken apart (deleting either node took the other
  lines too), and where the thinning has made one junction of two (a stem crossing a bar just where a curve joins it)
  there was no way to get the short line between them back.
- **How**: graph.py `{"op": "delete", "at", "line": true}` (the nearest line within LINE_HIT 1 w goes; its nodes tidied
  as after other edits: none left, gone; two running straight on, joined; else kept, a corner or an end) and
  `{"op": "pull", "at", "to", "lines"}` (`_pull`: each line named by `pull_point`, 1.5 w out from the node or half way,
  matched within 1 w; the lines named bent onto the new node as Move bends them; refused when none or all would go, for a
  dot, or under 0.25 w). Junctions close together are joined only when the centreline is first found
  (geometry.BRIDGE), so the pulled-apart line stays through ranking. build.check_fix and `carry` (miniatures, font
  updates) take both. Editor: `duPullEnds`, `duPullPick` (within 60° of the drag, never all), `duPullLive`,
  `duPullToggle`; the Delete tool's hover (`SK.hover`).
- **Checked**: on a made-up skeleton (a five-line junction: the two lines named go, the rest stay; all or none refused;
  of two lines between the same nodes the clicked one goes; a node left with two straight lines joined) and in the
  browser (Shantell's A: Shift-drag the crossing, the leg goes along, a click adds the bar's left part; a line deleted by
  a click, dashed on hover; undo; saved; no console errors). Without these edits nothing changes.

## 2026-12-11 · The Python and the pages kept in the browser (a service worker)

- **What**: the first visit's Python bundle (Pyodide, its packages, the wheels, HarfBuzz: ~37 MB) is kept in the
  browser and later visits take it from there; the pages, the library and the help pictures are kept too, so the editor,
  Try it, Teach and the help open offline (the projects are in the browser already).
- **Why**: the owner asked to cache Pyodide and the rest as much as possible. github.io sends every file with
  `max-age=600` and, the site being built again at every push, new ETags: every deploy made each visitor download the
  whole bundle again.
- **How**: `web/sw.js`, served at `/sw.js` (the site's scope) with the bundle's version (`webbundle.heavy_version`) and
  the help pictures filled in. The bundle: cache first, under its version (an older copy deleted when the service worker
  of a new bundle activates). Everything else: network first (a change shows at the next load), the kept copy offline.
  Kept at install: the pages, the library, Anulekha's own Python, the help pictures (~1 MB). api/ is not touched.
  runtime.js registers it before starting the Python and, on a first visit, waits until it controls the page (≤ 6 s), so
  the workers' downloads go through it from the start. Not with `--native`. build_site.py includes `/sw.js`.
- **Checked** (Chromium, a persistent profile; anulekha serve on a port and the static site under `/anulekha/` as on
  github.io): the first visit fetches the bundle once (16 files; the pool's eight workers then take it from the cache); a
  second visit fetches none of it, only the 10 small page files (network first); offline: the start page with its
  projects, Teach never opened before and the help with its pictures, Python started; a new bundle version replaced the
  old copy; no console errors. Python's start locally about the same (2.7–3.0 s: the local server is quick); on github.io
  the 37 MB after each deploy is what goes.

## 2026-12-11 · Composites and derived glyphs run on where the next part starts close to the pen

- **What**: where a composite's next part (or what a derived glyph adds) starts within 3 stroke widths of the pen, back
  along the lines already written, the pen goes back over them and on in the same stroke, instead of lifting. ளு
  (llauvowelsigntamil) as llatamil + the rest: ள, back up the stem's foot 2.5 w, round the sign, one stroke (before: a
  lift and 12.4 w through the air to the sign's far end). A part far from the pen keeps its lift (Grantha mi's i-sign,
  10.5 w away).
- **Why**: the owner: "for Grantha ki/mi the new stroke is far far away, but ளு… the stroke is so close": distance
  decides, not always lifting (composites so far lifted between every two parts).
- **How**: composites.py `run_on(edges, path, bounds, w, turn)` (RUN_ON 3.0): at each stroke where a part begins, the
  shortest way from the pen to its start over the lines already written; within RUN_ON·w it is joined (the retrace, then
  the stroke). `turn`: may be written the other way round to start there: the rest of a composite and what a derived
  glyph adds; a named part keeps its own way (else it lifts). `compose` records where each part begins; `derive` runs on
  what `_attach` added. The Derived tab's search version 4 -> 5.
- **Measured** (a simulation first, then the change; every link the finders found in scratch Noto Sans Tamil, Telugu,
  Grantha Regular and the owner's PUA Grantha font): lifts between parts / before what is added, how far back the next
  starts: most can't be joined (another piece of ink); of the rest, up to ~3 w looks like a hand (ளு, E + ogonek, a
  virama or e-sign from the consonant's end, a circumflex's second arm), beyond it not (ð's bar 4.4 w up the stem, ṭṭī
  4.6 w back along the base). Changed, all to fewer strokes, none to more: derived Tamil 15, Telugu 16, Noto Grantha 3,
  PUA 11; composites Tamil 25, Telugu 42, Noto Grantha 17, PUA 17. Noto Grantha's ci, khi, d_vi join (the i-sign starts
  exactly where the consonant ends: 0 w); the PUA font's i-signs keep their lift (not joined by written lines, or 10 w
  and more). Every path reads; the links that can't be worked out are the same as before.

## 2026-12-11 · The link tabs: a drawing opens its glyph; Derived without the "now" drawing

- **What**: in Miniatures, Composites and Derived, a click on any drawing in a row (or Enter / Space on it) opens that
  glyph in the workspace, as its name below did (a composite's parts each open their own; the rest, ＊, doesn't). A
  Derived row shows the glyph as it would be written, then its base: the drawing of its path now is gone, with a tag
  "changes its path" beside the "written as now" one; two rows to a line, the drawings at their old size.
- **Why**: the owner: clicking the glyph did nothing, only its name below; and the Derived rows showed the same glyph
  twice (now and as it would be), which read as the base shown twice.
- **How**: index.html `mgOpen(n)` (data-open, role button, tabindex) on the rows' drawings, `openWire(box)` in place of
  each tab's own wiring of names (keys on the drawings); `#derv .mini-list` columns from 260 px.
- **Checked** (scratch Noto Sans Tamil Regular, the editor, Chromium): a Derived glyph's drawing and, by Enter, its
  base's open them; a composite's part and a miniature's drawing open theirs; tags shown; no console errors.

## 2026-12-11 · Derived glyphs go round a loop the way their base does

- **What**: a derived glyph (ஆ from அ) now goes round each loop the way its base does. Before, which way round was left
  to chance: ஆ derived from அ reversed a loop for three of அ's first four guesses.
- **Why**: the owner saw ஆ's first loop not match அ's in Noto Sans Tamil Regular. A derived glyph follows its base's
  pen path line by line (`derived.follow`), at each node taking the line that lies closest to where the base's pen goes.
  Leaving a node along an ordinary line there is one way; a loop (a line from a node back to it) leaves both ways and
  lies on the same points, so the distance scored both alike and rounding decided.
- **How**: for a loop, `follow` also looks at which way the base's pen enters it: the first half of the stretch it
  compares, its points on the loop (within 0.75 w), their positions along the line; going backwards by more than an
  eighth of the loop costs a stroke width. The first half, the points on the loop and the eighth: where a base fits
  the glyph less well (an out-and-back of the base that the glyph has as a small loop, a base that goes round only part
  of it), the whole stretch's direction is noise. The Derived tab's search version 3 -> 4 (its proposals worked out
  again); confirmed derived glyphs are written again at the next Compute.
- **Measured** (scratch projects of Noto Sans Tamil, Telugu and Grantha Regular, every proposal of the Derived tab,
  1,061; and Shantell Sans as taught): ஆ ← அ for each of அ's first four guesses: அ's path exactly, then the added
  stroke (before: a loop reversed in three). Proposals changed 176 (Grantha 65, Tamil 39, Telugu 72), all the same
  strokes with a loop going the other way; 174 now closer to the base's pen in order (DTW over the base's ink), 2 a
  little further (Telugu thai / dhai length marks from ssai's, 1.36 -> 1.42 and 1.31 -> 1.33 w: a base that fits only
  roughly, drawn and checked: the pen goes along the loop's bottom the new way there). Latin letters as taught (which
  follow their model with the same function): no path changed. Glyphs' own paths: none changed.

## 2026-12-11 · One editor tab at a time

- **What**: a second tab of the editor asks first: "Anulekha is open in another tab … Use this tab". Using it, the first
  tab saves what it has (fixes, the hand being edited), stops its Python and says "This tab has stopped, so nothing is
  overwritten", with its own Use this tab (a reload that takes over without asking again). A tab that doesn't answer in
  10 s can be taken over anyway (what it hasn't saved is lost). Try it and Teach open beside the editor freely: they
  only read, and offer "Changed in the editor · Reload" when it saves.
- **Why**: the projects are one database per browser and address; two editor tabs each kept their own copy in memory
  and wrote it back, so the last write won and the other tab's work was overwritten. The owner asked for a warning
  that has the user work in the current tab.
- **How**: web/runtime.js holds a Web Lock (`anulekha-editor`) for as long as the editor is open, asked for before the
  Python starts; the hand-over over a BroadcastChannel (`anulekha`): `handover` -> the page's
  `AnulekhaRuntime.beforeHandover` (index.html: handSaveNow, flushOther, saveNow), requests answered, the worker's last
  write-back (`stop`), the worker ended (a Compute with it: carried on from its cache), the lock released; the new tab
  then loads the database. Taken by force (`steal`): the old tab stops without saving. A stopped tab's requests answer
  503, and leaving it asks nothing. try.html / teach.html load the runtime with `data-reader`: their worker writes
  nothing back (its caches are made again when needed); the writer's worker reports each write (`wrote`), sent on as
  `saved`. `--native` is unchanged (one Python on the computer).
- **Checked** (Playwright, one browser, four tabs): the editor alone and Try it beside it: no question; a second editor
  tab: asked, took over, the first stopped; a guess picked in the first tab just before (not yet autosaved) was in the
  database when the second loaded; the stopped tab's fetch 503; Try it showed the reload note after a save; the first
  tab back in one click; a tab whose saving never ends: "hasn't answered" after 10 s, taken over anyway, the other
  stopped; leaving a stopped tab: no prompt; no console errors.

## 2026-12-11 · A project as one file

- **What**: a font card's **Download** saves the project as `NAME.anulekha-project` (a zip: the font, anulekha.json,
  fixes, texts, categories and its pen paths); **New** takes the file back as a new project (a number added if the
  name is taken), in any browser or with `--native`.
- **Why**: projects are kept in one browser at one address; this is their backup and the way to move them. It is also
  what the planned Noto gallery's "Edit a copy" will use.
- **How**: `Store.export_project` / `import_project` (server.py), GET `…/projects/P/export`, POST `/api/projects`
  recognising a project file; each file's time kept in `anulekha-project.json`, so the copy's pen paths are not seen as
  older than its fixes; caches, histories and the finders' results left out (worked out again).
- **Measured / checked**: Noto Sans Telugu Thin 0.99 MB (14 MB on disk, mostly caches), made in 0.1 s, read back with
  the same files and times, computed and not stale; paths outside the project refused (`../`, absolute); in the
  browser, downloaded in one fresh browser and opened in another in 3.3 s with nothing computed, the fixes the same,
  a second copy named "… 2"; no console errors.

## 2026-12-10 · The editor's Python runs in the browser

- **What**: `anulekha serve` serves the pages; the editor's Python (the analysis, the
  server's handling of projects, fixes, packages, the finders) runs in the browser, in Pyodide (Python 3.14 compiled to
  WebAssembly, with numpy, scipy, fontTools, ufoLib2 and ufo2ft). `anulekha serve --native` runs it in the server as
  before. `scripts/build_site.py OUT` makes the same editor as static files for any host (github.io). The projects
  are kept in the browser's own database (IndexedDB), per browser and address; with `--native` in a folder,
  `~/anulekha-projects` as before. The pages have one set of addresses
  (`try.html`, `teach.html`, `help.html`, …; the old ones redirect). Line names: a line's first end is now the first in
  sorted order (ALGO 13), so the browser and native name lines alike; native names changed once.
- **Why**: the owner wants one version that people can use online without installing Python, the WebAssembly one the
  default; and the projects in the browser, not a folder (2026-12-11; a first version kept them in anulekha serve's
  folder, or OPFS / a picked folder on a static site). IndexedDB rather than OPFS: the Python loads everything at the
  start and writes back what changed, so a table of path → bytes and time is all it needs; a file's time can be kept
  (OPFS can't set one: a side file kept them); a save is one transaction; every browser has it.
- **How**: `webrun.py` (the server's threads, locks, sleeps and process pools on the browser's workers through JSPI,
  requests answered in memory by the server's own Handler: `server.answer`), `web/` (runtime.js in the pages, the server
  and pool workers, storage.js), `webbundle.py` (the download, `lib/anulekha.zip` from the sources), a uharfbuzz stand-in
  on harfbuzzjs; server routes `/lib/web/`, `/lib/pyodide/`, `/lib/wheels/`, `/lib/anulekha.zip`; see NOTES.md,
  "Python in the browser".
- **Measured** (12-core Mac, Chromium): the editor ready in 2.8 s; Compute of Noto Sans Telugu Thin (844 glyphs) 24 s
  in the browser, 6 s native; Ikshu's UFO (1,572 glyphs) 31 s; compiling it with ufo2ft 23 s. Browser vs native, the
  same project: 791 of 844 glyphs identical, 22 drawn the same, 31 differ only in the order of guesses of exactly equal
  cost. Before sorting the line ends: 146 identical, and a traced fix (eetelu) read the other way round.
- **Checked**: the grid, the workspace (a guess picked, saved; after a reload Compute analysed 0 of 34: the times
  held), Remove (gone after a reload), a second tab sees the projects, Try it, Teach, Export package, the site
  kit download, a zipped UFO added, compiled and shaped, `--native` (its folder), the static site (a font added, computed, kept
  after a reload), the banner rebuilt (all 34 letters drawn as before); no console errors.

## 2026-12-09 · The finders' searches quicker, and how far they have got shown

- **What**: after a Compute the searches the Miniatures, Composites and Derived tabs show run at once (were one after
  another), and the derived glyphs' search is shared out over processes: on Noto Sans Telugu Thin (1,073 glyphs, 822 pairs
  found) all three are ready ~21 s after they start (were ~3 min). While they look, the Derived tab's label shows how far
  it has got (a %), the Composites tab's count pulses, both say what they are doing in a tooltip, and the open tab shows
  "comparing the letters, 340 of 1,073" / "working out how each would be written, 240 of 822" with a bar.
- **Why**: the owner opened the Derived tab after a Compute and it was "still running for the first time": it had started
  with Compute but was queued behind the other two and took ~2 minutes; the tab didn't say so.
- **How**: `derived.find(part=(i, n))` looks into every n-th glyph only (same results, shared out);
  `derived.find_all(glyphs, profile, scripts, progress, workers)`: a spawn pool (min(FIND_WORKERS 8, cores − 1)), each
  worker given the glyphs once (`_winit`), the comparing in 4 × workers parts, then `proposed` (moved from the server's
  `_proposed`) PROPOSE_BATCH 6 pairs at a time, progress(what, done, total). Server: a finder's job carries {what, done,
  total} (`Store.finding`), `keep_up(full)` starts the three then waits for each, GET …/composites and …/derived send
  `progress` while busy, GET …/fonts/F/finders (`Store.finders`) each one's state. Editor: `findShare`, `findWords`,
  `findingHTML`, polled every 1.5 s (was 3).
- **Measured**: derived alone 51 s comparing + 120 s proposals → 18 s with 8 workers, the results identical (the JSON
  compared). Composites (13 s, one process) now runs beside it.
- **Checked** (8792, a scratch copy of the Telugu project, the saved results removed, a fresh server): the font page
  opened, the tabs counting up to Miniatures 88 / Composites 651 / Derived 822 in ~21 s, the Derived tab's bar and words;
  no console errors.

## 2026-12-09 · Palm leaf: a stylus's cut

- **What**: on Palm leaf the pen writes a thin, even cut along the centreline (0.3 × the stroke, at least 1.2 px), pale
  with a fine dark edge above and left of it and a faint light one below and right, then blackened at the end as before;
  in place of the font's outline uncovered under a mask with a soft emboss. Traced and freehand hands alike (a freehand
  hand's own line, at the cut's width, no nib). Writing on palm is slower (pace 0.6) and at an even speed (Teach's even
  pace: no quick-slow pulses, quick glides between strokes). Palm now shows the letter's path, not its weight.
- **Why**: the owner: the palm leaf "doesn't feel like scratching". A stylus cuts a hairline whatever the letter's weight,
  and is dragged through the leaf steadily; the masked outline with an emboss looked like a pressed or painted letter,
  and the pulses of the hand's model like a pen.
- **How**: writer.js SURFACES.palm: `cut: [0.3, dark, its opacity, light, its opacity]` (in place of `groove`), `scratch`
  0.32 (the line lighter than the leaf; was −0.27, darker), `pace: 0.6`, `even: true`. `cutOpt(S, k)` -> reveal's
  `opts.cut` {f, min} (playInline and showHand's still view): no mask, no ink outline, no junction pieces, caps or headline
  copies; each stroke a visible polyline of `cutW(w)` drawn as it grows (`own` = free || cut where the code drew either a
  hand's line or the mask), dots a disc of max(0.5 R, the cut), settle shows them all. `filterFor('cut', spec, px)`: the
  source's alpha offset ±o (o = 0.45 × the line's px, ≥ 0.5) minus itself, flooded dark / light, merged under the line;
  `dress` uses it for a surface with `cut`. `evenPlan` works without Learn's plan (the reveal's items by start time, no
  part dips); playInline calls it for a surface with `even`. Stone's checks of `groove` (the faint outline apart, 0.3 for
  the words to come) also take `cut` (`carved`).
- **Fixed with it**: the tool's glide to a word's first stroke went NaN on every surface with a tool (`(s.toolFrom = …,
  s.toolT = now)` gave `now`, a number, as the place to glide from), and the tool's lean stayed NaN from then on: ~950
  console errors per writing, the stylus / chisel drawn unturned. Now the glide starts where the tool was; `place` ignores
  a position that isn't a number.
- **Checked** (8791, Try it, Arishtanemi Tamil "அஆ" at 110 px and a sentence at the page's size, Default and Default
  freehand; Stone): the cut drawn as the stylus goes, the tool at the line's end, blackened at the end and kept in the
  still view; Stone as before; no console errors. Page and the other surfaces take the same code as before (`own` is
  `free` without a cut).

## 2026-12-09 · The outline on stone and palm leaf; a surface kept when the text is replaced

- **What**: (1) On Stone and Palm leaf, with the outline on Font, the word being written now shows faint under the
  pen, as on the other surfaces; there and for the words to come the faint outline is 0.3 (was 0.13 / 0.16, lost in the
  texture). (2) A surface stays when a page replaces its text's content (Try it showed Stone with no stone).
- **Why**: the owner: on stone the font outline was not shown although the menu said Font.
- **How**: writer.js playInline: on a groove surface the outline goes in its own group (`.ikd-guide`) under the cut's
  filter (the reveal's ghost was off there because inside the filter it came out embossed); `::highlight(ikd-wait)` 0.3
  on a groove. `surface()`: a MutationObserver puts the background layer back when it is taken out (Try it's `render`
  sets the output's textContent), for every surface with a background (before: one only watched ruled paper's lines).
- **Checked** (8791, Try it, Noto Sans Telugu Thin, three words): Stone and Palm leaf at rest keep their texture after
  typing, and while writing show the rest of the word and the words to come faint; Page as before (no guide group, the
  same faint text); no console errors.

## 2026-12-09 · Derived glyphs: the base always first

- **What**: a derived glyph (B derived from A) is written as A is written, all of it, then what B adds. Before, the
  added ink went where it joined: it could be written into the start of one of A's strokes, as a loop in the middle of
  one, or after the A stroke it touched, so before the rest of A.
- **Why**: the owner: "it should always be A first.. that's the point of derived".
- **How**: `derived._attach`: each piece of added lines (in the order of the base stroke they touch) runs on from the
  end of the last stroke where it joins there, else is appended as strokes of its own, starting where it touches the base
  if it can. The fallback (A can't be followed on B's lines: "written only roughly") takes, of the top 40 guesses, the one
  with the least added ink before the base is done (in tenths), then the one drawing most like A. FINDERS derived 2 → 3
  (the Derived tab's proposals worked out again).
- **Measured / checked**: every pair the Derived tab finds in Noto Sans Grantha and the PUA Grantha font (833) and the
  owner's one link (Noto Sans Telugu eetelu ← etelu): 658 built from the base, 161 of them add no lines; of the rest 92
  wrote added lines before the base was done, now 0 (by the lines A's strokes use); 210 proposals changed; the 175
  fallbacks are as many as before. eetelu ← etelu unchanged. Drawn and checked: j_ji ← j_ja (the added loop now last, was
  in the middle), ddhi ← ddi (the small loop after, was inside the stroke), di ← da (the i-sign after da, was first),
  nya ← ta.flat (ta first, then the left loop). A loop that a fluent hand would write on the way (ddhi) is now a stroke of
  its own after the base: as asked.

## 2026-12-08 · Ductus from another font, a habit of its own; glyphs paired by what they write

- **What**: (1) Writing habits has two rows where it had one: **Default Latin ductus** (Off, Ball-and-stick, Continuous:
  Latin letters, as before) and **Ductus from another font** (None, A font…: any script, with "checked letters only").
  Both can be on: where the other font has the letter and it can be matched, it comes first; else the Latin ductus. The
  Indic / Latin presets keep a font picked. (2) The model font's forms reach glyphs without a character of their own:
  both fonts write the same syllables (HarfBuzz) and glyphs are paired by what they write, not by name (Noto Sans
  Telugu's `kivoweltelu` ↔ Kohinoor Telugu's `tlKI`); before, only a glyph of the same name was found.
- **Why**: the owner: the default Latin ductus "remains separate … latin have a different writing mode", and a Telugu
  font saved as the model should carry to other Telugu fonts "even with different glyph models and components".
- **How**: `Profile.font_model` ("font:PROJECT/FONT[:all]"; the key gets it after `model`, so a font model alone keeps
  the key it had), an old profile's `model: "font:…"` moved there (`Profile.__post_init__`, `Store.to_profile`;
  anulekha.json's profile as the editor reads it: `Store.profile_out`, key `fontModel`). `taught.teach` tries
  `font_model` then `model` (`_teach` per model: the first that matches wins, else the first miss). `Profile.pairs`
  (not in the key) = `Store.model_pairs` (per project font, `build/<font>/pairs.json` keyed by `pairing.VERSION` and
  both files' mtime and size), set by `Store.with_model` in `profile()` and `font_profile()` (previews);
  `taught.model_of(cp, model, name, pairs)`: character, accented base, pair, name. `pairing.py`: `texts` (per shared
  script with 10+ letters: letters; consonant + each sign; consonant + virama + consonant, alone and + each sign; a
  consonant is a LETTER whose name's last word ends in A and is not a vowel's), `_vote` (equal-length syllables place by
  place; with anchors: sure pairs taken out of both first, the rest paired if as many), `_cores` (the characters in every
  syllable a glyph is in; a vote counts only if one core is within the other), `_choose` (SHARE 0.6 of a glyph's votes,
  or of its pair's name without the last suffix: tlKAc2 / tlKAc2.spacing), ROUNDS 3 with SURE 3, then alternates
  (`X.spacing`: X's pair). Editor: `#h-model` (Latin only), `#h-fmodel` + the font select, `HAB.draft.fontModel`,
  `describe`, `habName` ignores it.
- **Measured / checked**: pairing Noto Sans Telugu Thin with Kohinoor Telugu and Telugu Sangam MN (macOS), both ways,
  0.2 s each: Noto → Kohinoor 543 paired (+ 26 alternates), 503 of Noto's 634 glyphs without a character; Noto → Sangam
  490 (+ 35), 458; Kohinoor → Noto 495 (+ 24). The first round alone paired Noto's u / uu spacing forms with Sangam's
  `uni0C5A` (the fonts order హ్ౚూ differently): the anchored rounds fix them; the cores check took out exactly the 4
  wrong pairs left (Kohinoor tlKU, tlKUU → kassatelu, tlCU, tlCUU → tsatelu), nothing else. Kohinoor computed with Noto
  (all letters) as its font model: 454 glyphs reached through pairs written as Noto writes them (158 with a new first
  guess; a sheet of 24 checked by eye: each pair the same letter, the new paths starting and turning as Noto's), 1
  pair-reached miss; 174 by character. Unchanged without a font model: Ikshu's and the banner's fixed letters identical to
  HEAD; `teach` on Arial with ball-and-stick, continuous and (old form) a Bradley Hand font model identical to HEAD
  (candidates, taught, misses, cuts). Both models at once on Arial (half of Bradley's letters checked): 34 from the font,
  34 ball-and-stick, 6 neither. The editor (scratch): the two rows, None / A font…, checked letters only, Undo; no console
  errors.
- **Not done**: a glyph one font writes as one and the other as two (Kohinoor's కై is one glyph, Noto's two) is not
  paired; nor one glyph standing for several (Kohinoor's ra-subscript, Noto's per consonant). Hand-made decisions (Start
  here marks, composites, headline marks) are not carried from the model font.

## 2026-12-08 · Composites from the font's components and drawn-in parts; Start here

- **What**: (A) the Composites tab also finds glyphs the font builds from two or more of its own drawn glyphs (TrueType
  composite glyphs, a UFO's components): Noto Sans Telugu katelu = kaalttelu + hattelu (the talakattu), matelu =
  vaalttelu + uvowelsigntelu + hattelu, Latin é = e + acute; the largest part first (the font's own order is not the
  writing order: matelu lists its talakattu first), strong (Confirm all takes them; "built from these in the font").
  (B) the parts those composites use after their body (the talakattu, signs, accents; never a part that is a body
  somewhere) are looked for where other glyphs have them drawn into their outlines: at least DRAWN 0.85 of the part on
  the glyph, its centre within PLACE 0.3 of where it sits in the glyphs built from it, joined to the rest at JOINS 1 place
  at most: the rest (its own guess) first, then the part ("drawn in: the rest, then the part"). The parts editor lets
  the rest move like a part (it was always last). (C) **Start here** (the workspace's tool A, ▶): a mark where the pen
  starts the letter; the letter is ranked again with every guess starting there.
- **Why**: the owner: syllables written in opposite directions because of how the marks attach; in Telugu "the start is
  a loop", "the talakattu is addendum": "do A and B and the start here mark".
- **How**: `composites.components(font)`, `find(..., components)`: A before the main loop (`comp`, the parts' places
  kept per part, `bodies` the firsts), B after it (`drawn`, `_joins`: runs along each line on / off the part, RUN-smoothed,
  plus nodes where both meet). FINDERS composites 6 → 7. Start: graph op `start` (`graph.OPS`, skipped by `graph.edit`;
  check_fix), `build._edited` takes the last one out of the ops, ranks `rank(..., start, start=True)` (the centreline
  edited only if other ops; no model put first), the entry keeps `base` as for edits (graphEdits counts the other ops);
  `paths.rank(start=)` puts the piece of ink nearest the mark first (no other order offered), `search(force="strict")`
  starts only at nodes where a stroke can start within START_HIT 1.5 w of it (an augmentation, a retrace, that leaves none:
  skipped), unordered next, then `force="near"` (the nearest such node; searchFlag "can't start at the mark", a problem
  shown). Editor: tool `start`, key A, `duSkelApply` (one undo), a dashed ring round the stroke's number with ▶, chip
  "starts at ▶" (`skelOps`, `hasStart`: the mark is not counted as a centreline edit). Miniatures carry it as other ops.
- **Measured / checked**: Noto Sans Telugu Thin: 439 found (277 from components, 24 drawn in, 138 from ligatures), ~8 s;
  of its 36 consonants 18 built from hattelu, 6 more with it drawn in (ca, cha, ta, lla, sha, tsa), one doubtful (ya:
  the u-sign); before the joins check the u-sign was "found" in ca, na, ya, tta, bha (their curves). Ikshu: 625 (was 445),
  8 s (was 2 s). Composed: katelu = kaalttelu's path, then hattelu's; catelu = its body, then the talakattu. Start here on
  every node of catelu, katelu: starts there (at corners: the nearest end, with the note); in the browser (scratch Telugu):
  the tool, the mark, all guesses starting there, taken away, undo, saved, the entry keeping base; Composites ✓ saved and
  written part by part. Letters without the mark: Ikshu's and the banner's fixed letters identical to HEAD (candidates,
  chosen, strokes). No console errors.

## 2026-12-08 · The look in Put on a site, hiding the controls, autoplay with a surface

- **What**: `<anulekha-controls hide="…">` leaves parts out: hand, outline, surface (on ▾ and the background box), ink
  (with ▾, the pen colour box, the tool checkbox), colors, tool, speed, pen, or settings (all but Write). What the page set
  still applies. Put on a site… has two new rows: **Looks** (written on, its colour, with, ink colour, each from the
  library's lists or a colour of your own; show the tool) and **On the page** (controls: all / only Write / none; writes
  by itself; again after 2 / 5 / 10 s); remembered per project; the snippet and the kit's page carry them (`surface`,
  `tint`, `ink`, `ink-color`, `tool`, `autoplay`, `loop` on the text; `hide` on the controls; with no controls the hand goes
  on `<anulekha-font>`, speed and outline on the text, autoplay always on, and the footer no longer says "press Write");
  Try it ↗ opens in the same look (try.html reads them from the address, and `hide`).
- **Why**: the owner: "a setting in the plugin where I can set all the surface and implement and colors and hide the
  settings … also have autoplay on".
- **Fixed with it**: autoplay on a text with a surface or ink stopped at once (putting the surface on, once the font is
  ready, stops a writing, and it came just after autoplay had started): autoplay now waits for it.
- **How**: elements.js `HIDE_PARTS`, controls `hide` (observed), `hides(part)`, `applyHide` (`data-off`, CSS
  `display: none !important`, so refresh's own `hidden` doesn't fight it), the E key skips a hidden pen; text `_sfP`.
  sitekit `check_look(q)` (names checked: surface from SURFACE_NAMES, the rest a word or #rrggbb, hide from HIDE_NAMES,
  loop 1–60000 ms), `_text_attrs`, `_controls`; `snippet(..., look)`, `build(..., look=)`; `_attrs` writes True as a bare
  attribute. server: the sitekit route passes `check_look(q)` (GET and POST). The editor: `lookForm` / `lookRead` /
  `lookQuery` (only what differs from what the library would pick: purple vellum's gold is not written out), `defColor`,
  localStorage `anulekha.siteLook.PID`.
- **Checked**: the dialog (lists follow the surface and the ink; purple → Gold; none → autoplay ticked and locked); two
  kits downloaded and served: vellum / purple / only Write / autoplay writes once in gold with the quill, Write alone
  showing; fountain pen / blue-black / no controls / loop 3000 writes, then again 3 s after; Try it with stone, marble,
  gold, hide=surface ink; removing hide brings the parts back. No look: the snippet as before but its comment line, the
  kit's page as before. No console errors.

## 2026-12-08 · Colour boxes and a tool checkbox in the controls

- **What**: `<anulekha-controls>` has a colour box after **on** (any background colour: the surface's tint) and one after
  **with** (any pen colour: the ink's colour), and a **tool** checkbox (ticked by default) for whether the ink's tool is
  shown writing or the dot. The with menu's Shown writing section is gone (the checkbox replaces it). The pen colour also
  works on the page's own ink (no ink chosen): the text is drawn in that colour. A colour of one's own stays when the ink
  changes (a named colour still belongs to its ink).
- **Why**: the owner asked for colour selection boxes for the pen and background colours, and a checkbox to show or hide
  the tool, shown by default.
- **How**: elements.js: `<input type="color">` in `.anulekha-bgcolor` / `.anulekha-inkcolor` (`pickLook({ tint })` /
  `pickLook({ color })`, 150 ms behind while dragging), `.anulekha-toolshow` (`pickTool('auto' | 'dot')`; disabled on the
  page's own ink, which has no tool); `refresh` shows the look's colours (`toHex`: a canvas 2d context to read a colour, the
  nearest background behind the text when there is no tint). writer.js `resolveLook`: with no ink, a colour asked for is
  kept; `surface` no longer returns early when there is one. A first `toHex` put a probe element inside the text, which
  the writer saw as a change and stopped every writing; it reads colours without touching the page now.
- **Checked**: Chromium (Playwright) on the demo: the boxes and checkbox follow the look; red on the page's own ink writes
  red; background cream draws the paper layer; fountain pen in blue writes blue with the fountain pen shown; unticked: no
  tool, the dot; writing plays as at the last commit. No console errors.

## 2026-12-08 · Colours of the surface, inks and their colours

- **What**: each surface comes in colours of its own (`tint`; the on menu's Colour): paper (the page's own, white, cream,
  aged, blue), ruled (white, cream, aged, blue), palm leaf (fresh, pale, dark), papyrus (natural, light, dark), vellum
  (cream, white, purple), stone (grey, sandstone, granite, marble), or any `#rrggbb`. The texture is made from the colour
  (each noise layer a shade of it), so every colour keeps its grain. On paper and ruled paper the text can be written in an
  ink (`ink`; the new **with** menu): pencil (grey, grainy: the line breaks up), ballpoint (even, with a blob now and then),
  fountain pen (a wet line, a little darker where slow, soaking slightly into the paper), felt tip (flat, even), dip pen
  (runs dry and is dipped, as on papyrus). Each has its tool drawn writing (a ballpoint, a fountain pen, a marker, a dip pen
  join the pencil, stylus, reed, quill, chisel). Every ink comes in colours (`ink-color`; with › Colour): black,
  blue-black, blue, brown (iron gall), red, green, and on vellum gold and silver, laid on: drawn raised and lit, not flat;
  stone can be painted (red, black, gold) or left as cut; a reed writes black or red; any CSS colour too. Purple vellum
  writes in gold by default (the purple codices). The page's own text stays as it is (paper with no ink: "The page's own").
  The colours are also CSS custom properties on the text (`--anulekha-ink-red` …) for a page's own rubrics.
- **Why**: the owner: "add colour to papyrus / vellum / paper, and different ink types for paper (fountain, ballpoint)".
- **How**: writer.js `SURFACES[s].tints` / `.inks`, `INKS` (label, tool, colours, base opacity, pool, blob, grain, wet
  {cap, fade, dip, bleed}, multiply), `INK_COLORS`, `METAL`; `resolveLook(name, {tint, ink, color})` -> the look the
  writer keeps per element (`lookOf`); `surface(root, name, o)`; `inkFor(look, text)`; `filterFor(kind, …)` with kinds
  groove, bleed and grain; inks that soak in are drawn with `mix-blend-mode: multiply` (not on a dark surface or metal).
  elements.js: `tint`, `ink`, `ink-color` attributes (observed), `.tint`, `.ink`, `.inkColor`, `pickLook`, `.look`; the
  controls' on menu gets Colour, the new with ▾ menu has the inks, Colour and Shown writing (the tool / A dot; moved from
  the on menu). Text with an ink stays as drawn when written. Fixed with it: a custom colour was refused, since writer.js's
  own `CSS` (its stylesheet) hid the browser's `CSS.supports`.
- **Checked**: Page unchanged (`reveal`'s SVG identical to the last commit's, Shantell and Ikshu, traced and freehand);
  in Try it: each ink on paper and ruled paper, a cream / aged / white / custom pink tint, purple vellum in gold, red on
  vellum and papyrus, red and gold on stone, a custom violet ballpoint, the menus (ticks, Colour only where there is a
  choice), each tool while writing, back to the page's own; no console errors.

## 2026-12-08 · The tool that writes

- **What**: on a surface, the pen's dot is replaced by the tool that writes on it: a pencil on ruled paper, an iron stylus
  on a palm leaf, a reed pen on papyrus, a quill on vellum (on a broad nib held square to the nib's edge), a chisel and
  mallet on stone (the mallet strikes at each step). Held as a right-handed writer holds it, the shaft running down to the
  right; it leans a little the way it moves, lifts between strokes (larger, its shadow further off) and higher to dip.
  One tool for the whole writing: between words it glides, lifted, to where the next one starts. Shown on text of 28 px or
  more (smaller: the dot). `tool="dot"` (or the on menu's Writing with › A dot) keeps the dot; `tool="quill"` etc. any tool.
- **Why**: the owner: "show the implement … a chisel or pen or pencil or a long scratch stylus for the palm leaf".
- **Checked**: Page unchanged (`reveal`'s SVG identical to the last commit's, as above); each surface in Try it at 72 px,
  traced (Shantell) and freehand (Ikshu): the tool on the pen's tip, gliding between words, the mallet; dot when asked;
  no console errors.

## 2026-12-08 · Surfaces: ruled paper, palm leaf, papyrus, vellum, stone

- **What**: a text can be written on something other than the page: `<anulekha-text surface="…">` or the controls' new
  **on** menu (Page, Ruled paper, Palm leaf, Papyrus, Vellum, Stone). Ruled paper: lines under each line of text from the
  font's own metrics (baseline, body top, the usual tops and bottoms of letters above and below the body). Palm leaf: each
  word cut pale with a stylus; at the end soot is wiped across, left to right, and the cuts turn black. Papyrus, vellum:
  wet ink, each stroke lighter towards its end as the pen runs dry, a pause to dip it again every 45 / 70 stroke widths of
  line, pools where the pen is slow (from the hand's own speed: where it sets down, turns, lifts); papyrus's ink feathers.
  Stone: cut in, a groove lit from the top left, in steps of half a stroke width with chips, at half speed. Any hand, both
  kinds. On a leaf, papyrus, vellum or stone the letters stay as drawn when written.
- **Why**: the owner asked whether the writing could be shown as engraving on stone, scratching on a palm leaf, ink on
  vellum or papyrus, and on ruled paper ("do it all").
- **How**: the surface is a layer behind the text (z-index −1, the element made a stacking context; an SVG noise texture
  as a data URL, nothing to download, no layout change) and the text's colour; the drawn words get an SVG filter (the
  groove: inner shadow and light by offset alpha; the bleed: turbulence displacement), sized to the font's median stroke
  at the text's size. Wet ink is in `reveal` (`opts.ink`: a gradient along each stroke, pools as circles shown as the pen
  passes, dips as pauses before a stroke; in font form the mask is drawn in it and kept at the end); the chisel quantises
  how far a stroke is shown. How full the pen is when a word starts comes from the word's text, so the still view (redrawn
  on resize) looks as the writing did.
- **Measured / checked**: Page (the default) draws exactly as before: `reveal`'s SVG at five moments and after settling,
  font form and freehand, Ikshu and Shantell, identical to the last commit's writer.js. In the browser (scratch copies,
  Try it): all six on Shantell (Latin) and Ikshu (Tigalari), traced and freehand; the menu; the palm leaf's wipe; papyrus
  freehand redrawn after a resize; back to Page leaves nothing behind; no console errors. Not tried: Safari and Firefox
  (`::highlight`, `:has()` and SVG filters are needed; without `:has()` stone's text at rest has no carved look).
- **Then** (the owner: stone "too light on small sizes"; measured at 16, 24, 36, 72 px: at 16–24 px the cut letters were
  lighter and thinner than the text before cutting, the walls, at least half a pixel each, covering most of a ~2 px
  stroke, the lit one near white): the walls now thin with the stroke (down to a quarter pixel), the lit wall fades below
  a stroke of 8 px (opacity × f², f = (stroke px − 2) / 6), the shadowed one to 60 %; stone's groove darker (#57524b →
  #45403a). Small text reads as dark cuts the weight of the text at rest; large text keeps its walls. The palm leaf's
  cuts follow the same rule.

## 2026-12-08 · The links line shows what was found; no speed chart beside the grid

- **What**: the line under a letter's chips (letter panel, workspace) showed only links already confirmed; a letter the
  Miniatures, Composites or Derived tab had found but nobody had answered showed only Miniature of… / Made of… / Derived
  from…, as if nothing were known. It now shows "found: derived from अ ✓ ✗" (the best of each tab's To confirm), ✓ links
  it, ✗ turns it down (as in the tab, one Undo), and a base lists the letters derived from it. The line is redrawn when
  the finders' answers arrive (they come after the page opens). The speed chart under the letter panel's preview is gone;
  the note under it says strokes and seconds.
- **Why**: the owner: "if an existing card is derived it should simply display it", and the chart was "too much
  information".
- **Checked** (scratch Noto Sans Grantha, browser): ha_gran "found: derived from ha_gran.flat" ✓ → linked, Undo → found
  again, ✗ → turned down; bi_gran shows its composite and a derived find; pacomb_gran in the workspace: miniature ✓ /
  Undo; a_gran "derived from it: aa_gran"; no console errors.

## 2026-12-07 · A letter dropped on another: derived from it

- **What**: in the Glyphs grid, drag a letter onto another card and it is derived from that one (आ dropped on अ: written
  as अ, then what is added), as the Derived tab's ✓ or Derived from… link it; with several selected, each of them. While
  dragging, the card under the pointer says "Derive AA from A", or, where it would make a loop, "No: A is written as AA"
  (dashed, no drop). A miniature or composite link of the letter goes (one link per glyph; the message says so). The
  message has Undo (one page Undo step for all of them). Not onto itself, nor with glyphs left out or without a path.
  Dropping on a category works as before.
- **Why**: the owner: "drop a letter on another letter to make it derived in the grid".
- **Checked** (scratch Noto Devanagari, browser): आ onto अ linked, saved (`derived`), ⊂ on the card, followed at once;
  अ onto आ refused with the label; onto itself nothing; two selected onto अ both linked; Undo (the message's and the
  page's) back to as it was in the file; no console errors.

## 2026-12-07 · The font page laid out again; the letter panel in both kinds, and traced there

- **What**: the font's actions (Saved ✓, Update font…, History…, Try it ↗, Teach ↗, Export package, Put on a site…) are in
  the top bar beside its name; the tabs (Glyphs, Written as one, Miniatures, Composites, Derived, Strokes) just above the
  grid. The filter chips are gone: after the categories, past a "|", four **automatic categories**, Hand-fixed ✎, Own
  settings, Empty, To be reviewed (dashed, so they read as made by the editor), plus while they have letters: New or
  changed in the update, Update: to check, Selected, Left out. One category at a time: an automatic one, one of yours, or
  All. To be reviewed = not marked Looks right, not fixed, and worth a look for any reason (a near tie, a loop's start, not
  as taught, a headline found in part). The letter panel shows the letter **traced
  and freehand** side by side (the hand of each kind last edited: the font's Default or a saved hand); its Hand tab has
  this letter's own settings in each, and a change there is this letter's alone, saved to that hand. **✎ Trace a new
  path** under the previews: draw the letter's strokes over it, in the panel; once every line is written it is the
  letter's path (or the guess it matches), one Undo. Gone: the guesses' explanation under them, the selection's how-to.
- **Why**: the owner's layout list: the tabs above the grid, the buttons top left, "only all, hand-fixed, empty, to be
  reviewed … separated by | to show they are autogenerated", both kinds in the side bar with individual overrides (marked
  by a category rather than a colour: Own settings), and drawing a path "without opening the workspace".
- **How**: the Settled bar and the Strokes tab's Select letters still set their categories (Not settled, Selected). The
  other kind's hand is kept in memory at each change and sent after 350 ms (its own save, beside the edited hand's);
  a save's reply now updates only its own kind, so the two can't overwrite each other. The panel's trace snaps with the
  workspace's code (`duSnap(g, traces)`).
- **Checked** (scratch Ikshu and Noto Devanagari, browser): the header on the font page only; overrides in each kind
  saved to `defaults.traced` / `defaults.free` letters, Own settings lists the letter; guess #2 traced → `{candidate: 2}`,
  both strokes reversed → a new path, saved, shown first as Traced ✓, in Hand-fixed; Undo (the message's and the page's);
  Undo stroke, Esc; the workspace's trace unchanged; no console errors.
- **Then** (the owner, the same day): the action buttons right-aligned in the top bar; the traced preview shows the
  font's own shape, faded, inked as the pen goes (no centreline), whole at rest; the workspace's Traced / Freehand tabs
  hold only this letter's own settings in that kind (no hand settings, no "This letter only"); the pencil says what it
  does ("Draw over the letter to override its ductus": the panel's button, the workspace's Trace tool on the canvas);
  Miniatures, Composites and Derived no longer list glyphs left out (Noto Devanagari: Derived 733 → 732 with one left
  out, back on Undo); gone: the link to How the order is worked out, a saved hand's "a page writes in it…" note, and
  Playground / How it works in the Handwriting panel (the start page has them); the "stroke n runs the other way" chips in
  the letter panel and the workspace (too much noise, the owner), and with them those letters from To be reviewed (the
  Strokes tab's Direction view still lists them).
- **Then**: the letter panel shows **one** preview again, in the kind being edited (as the grid shows it), and its Hand tab
  only that kind's settings for the letter; switching kind in the Handwriting panel switches both. Hovering a card in
  Traced now writes the **font's own shape** (faded, inked under the pen as a page writes it) instead of a thin line along
  the centreline; the arrows and start dots hide while it plays. Freehand cards as before (the hand's own ink).
- **Then**: a letter's own settings are changed **in the Handwriting panel**, in override mode, instead of a second set
  of sliders. The letter panel's Hand tab lists the letter's overrides (its value and the hand's) with **Override for this
  letter** (or these n letters) and Clear; the button turns the panel into "Overriding KA, this letter only · Done"
  (marked with the accent; which hand, Start from, New hand and Export are hidden; the kind tabs stay). Picking another
  letter moves the override to it; Done or Esc goes back to the hand. The workspace's Traced / Freehand tab shows the
  same panel, overriding its letter, and gives it back as it was when the workspace closes. Checked (scratch Noto
  Devanagari): one letter, the other kind, another letter, two letters (≠), the workspace; the values saved to the hand's
  `letters`; no console errors.

## 2026-12-07 · How the order is worked out: its own tab, with examples to try

- **What**: Writing habits' "How it's calculated" is now a tab of the How it works page, **Finding the order**
  (`/motion#order`; the panel links to it): the centreline, the cost and its terms, the pieces of ink, every writing
  habit, and a live figure: T, +, A, E and B with every way of writing each, the six cheapest drawn and numbered, re-ranked
  as the weights, the writing direction and Lift the pen change. Also: the Handwriting panel no longer says what the
  Default is for; a little space between the Categories and Scripts rows.
- **Why**: the owner: show how the prediction works, the formula and the parameters, on the How it works page.
- **How**: the cost's parts depend only on the walk and the writing direction, so each walk's parts (found by the real
  search, `scripts/make_ranking_demo.py`) are weighed again on the page: exact for any weights and lift price.
- **Measured**: the page's three cheapest costs equal the search's for all five shapes, never lifting and lifting readily.

## 2026-12-07 · The link tabs searchable, with ＋ Add; their searches ready after Compute

- **What**: Miniatures, Composites and Derived each have a search box (a glyph name, a character, a code point or words
  of its Unicode name, as the grid's search; a row shows when any glyph in it matches, the counts are of those rows;
  Esc clears it) and a ＋ Add (＋ Add a pair, ＋ Add a composite: the glyph then its parts, ＋ Add a derived glyph: the
  glyph then its base). Adding one already listed confirms it; an added one is shown at once (the search set to it),
  saved, one Undo. After a Compute, the three searches and the stroke inventory at all four levels are worked out in the
  background, so the tabs open ready; they are kept while the centrelines are the same, so a Compute that changes
  nothing and saves (paths, links, reviews) redo none of it. A save that changes paths redoes, once saves stop for 4 s,
  the derived proposals of the glyphs whose path or base's path changed, and the stroke levels.
- **Why**: the owner: a search and a manual way of adding in the three tabs, and "pre-do all combinations … and don't
  recompute unless I override the trajectory". Before, composites and derived were found when their tab was first
  opened (tens of seconds), keyed by Compute's cache file, so any Compute found them again; miniatures were found
  again after every save (keyed by ductus.json's time); the stroke inventory was kept only in memory.
- **How**: server `Store.found(pid, fid, kind, wait)` for the three (`FINDERS` versions), keyed by `found_key`: a
  fingerprint of the centrelines as found (an edited glyph's base, glyphs left out too) and the font file; kept in
  build/F/KIND.json; `refresh_derived` (proposals redone where nowPath / basePath differ); `keep_up(pid, fid, full,
  delay)`: one worker per font, after Compute (full) and after a save that changed entries (`KEEP_DELAY` 4 s); stroke
  inventories kept in build/F/strokes-L.json by the paths' fingerprint. Editor: `LQ`, `lqHit`, `lqHTML`, `lqWire`,
  `lqShow`; `matchRank(g, Q, SH)` takes a query; the glyph picker ranks as the grid's search (the exact name first: "A"
  had been cut off behind 40 names holding "a").
- **Measured** (scratch Noto Sans Devanagari Thin, 1,082 glyphs): after Compute all of it ready in about 2 minutes; the tabs then
  answer in 0.01 s; a second Compute rewrote none of it; a saved change to a base's guess redid its 3 derived proposals
  and the 4 stroke levels ~4 s later. The first visit after this change finds composites and derived once more (the key
  is new).

## 2026-12-07 · R written as taught where its leg leaves the bowl; "Default Latin ductus"

- **What**: with a Latin model on (Writing habits), R, Ŕ, Ř, Ŗ in Noto-style fonts are now written as taught (stem down;
  from the top round the bowl back to the stem; the leg) instead of the cost's order (the bar first, round the bowl, down
  the stem). Strokes that followed the model no longer go out and back at their end (A's crossbar, F, P, M, u, Y and
  their accented forms). The Writing habits row "Letters as taught" is now **Default Latin ductus**.
- **Why**: the owner saw R wrong in Noto Sans Devanagari with ball-and-stick on. The models' R has its leg from the
  stem; Noto's leg starts at the bowl's end, so the model, followed along the letter's lines, could not reach the leg,
  and no way of writing it came within the limit (off 0.176, limit 0.1). The rename: the models are Latin only.
- **How**: a second R in each model (ball: stem | bowl back to the stem | the leg from the bowl's end; continuous: one
  stroke, back along the bar to the leg). Following a model, a stroke whose rest is shorter than half the line it came
  along stops instead of turning back down it; the four ways of following are all tried unless a guess of the search is
  already close (the first way could win with a stray turn-back); ties go to the path over fewer lines.
- **Measured**: every Latin letter of the six projects in both models (984): 109 changed, none further from the model;
  letters no way came close to 79 -> 63; about 9 % slower. The analysis cache is unchanged: Compute to see it.

## 2026-12-07 · The Strokes tab shows how far it has got

- **What**: while the stroke inventory is worked out, the Strokes tab shows a progress bar with what it is doing
  ("Cutting the pen paths into pieces: 600 of 1,500 letters", "Grouping 10,858 pieces by shape", "Checking which way
  each piece runs"). And it is kept while the paths are the same: a save that changes no path (choosing a level, a
  review, a link) no longer makes it start over. Why: the owner had no progress bar; choosing a level saved it, which
  rewrote the pen-path file and threw the inventory away halfway (seen while testing: level 3 started over at 58 %).
- **How**: the server works it out in the background (`Store.strokes_job`); the tab asks every 200 ms. Kept by a
  fingerprint of every letter's strokes (0.02 s on Ikshu) instead of the file's time. The pieces and groups are as
  before.
- **Checked** (scratch copy of Ikshu, browser): levels 2 and 3 from cold with the bar going up through every stage (2.5–7
  s), the groups shown after; the file rewritten with the same paths: ready again in 0.14 s; no console errors.

## 2026-12-07 · The Handwriting panel edits the font's own Default

- **What**: what you change in the Handwriting panel is now the font's own Default (one for Traced, one for Freehand),
  and Try it, Teach, the site kit, packages, the start page's cards and pages write in it. Before, the panel edited a
  copy nothing else used (the workbench), presets stayed "selected" until a slider moved, and a page wrote in the
  library's Default whatever the panel showed. The panel names the hand being edited (**Editing**: Default, your own
  hands of that kind, ＋ New hand…), **Start from** the presets (their settings in place, Undo), a dot on each setting
  changed from the library's and "n changed · Reset". A hand of your own is edited the same way (no more "Save to …").
  Try it and Teach open in the hand last edited. Why: the owner set "After word" for the headline and Try it did not
  follow; "the whole overriding thing is confusing".
- **How**: anulekha.json `defaults` {traced, free}, only what differs from the library's; packages carry them as the
  hands "Default" and "Default freehand", which the page library puts in place of its own two (an older library keeps
  its own). Each project's old panel settings were moved into its Defaults, except **Ikshu's** (they had once made its
  page 75 % slower): its Defaults are the library's until changed. Saved hands now keep the headline order and "When
  strokes slow" (they were dropped).
- **Checked** (scratch copies, browser): the panel's Default and a new hand saved as edited (traced and freehand), Start
  from + Undo, Reset + Undo, the workspace's Font form / Hand tabs, a letter's own setting kept in the Default, reload,
  the package's hands, Try it opening in the Default with its tempo and headline order; no console errors.

## 2026-12-07 · The Headline tool stays on

- **What**: in the workspace, the Headline tool (L) stays on after a click, so several lines (a headline cut by the
  stems' junctions into pieces) can be marked one after the other; Esc or the tool ends it. Why: the owner could not
  mark a second line: the tool went back to Trace after one click, as the one-shot skeleton tools do. A mark changes
  no path, so a tool left on does no harm. Checked (scratch copy, क): both halves off and on again in one go, Esc.
- While the tool is on, the headline's lines are drawn as a thick dark line over the thin one (light in the dark theme),
  so a line just marked or unmarked shows at once; the shading under them is darker too (the owner: hard to see).

## 2026-12-07 · Pieces of ink side by side are written in the writing direction (ALGO 12)

- **What**: a letter made of separate pieces of ink side by side is written left to right (in a right-to-left habit,
  right to left): Grantha ai and au, Tamil ொ ோ ௌ (the left part first), Tigalari letters of two parts, quotes,
  guillemets, ™, digit ligatures. A piece over or under another (a mark, a dot) still comes after it: ï is the stem,
  then the dots; ij is i, its dot, j, its dot; a colon and visarga top dot first. The old order is guess #2, same cost.
  Why: the owner asked why Grantha ai was written in the wrong order: the order between pieces was not searched but
  fixed, longer first, so the long right part of ai came first and no guess offered otherwise.
- **How**: `paths.side_by_side` after the old sort (lower build level first, then longer). Pieces of one level are
  grouped when one is over or under another: their ink (the centreline ± half a stroke, a dot's radius) overlaps across
  more than SIDE 25 % of the narrower, or one lies above / below the other within its width, or a piece left alone
  lies above / below longer ones (then: the nearest; ï's dots in a thin font are off the stem's width). Groups go in
  the writing direction; within one, strokes longer first, then dots as read (rows from the top, each in the writing
  direction). The dotted circle is still written round from the top. The old order is added as a guess right after #1
  where it differs; a runner-up that is only #1's strokes in another order is not a close call.
- **Measured** (guess #1 against the old rule, every glyph): Grantha (478 glyphs) 6 change, Noto Sans Tamil Thin
  (531) 12, Noto Sans Devanagari Thin (1,090) 29, Ikshu (1,513) 23, the banner none; close calls unchanged in all.
  Three of the owner's hand fixes are exactly the new #1 (Grantha ai, au; Ikshu u113D5) and a fourth (Grantha ii)
  has its order. Every changed letter looked at, old beside new: all read left to right or keep their marks after;
  dotted squares (Ikshu's dotted-circle forms, their dots short dashes, not dots) were in no clear order before and
  still are. Saved fixes on changed letters are all paths, not guess numbers, so none moves. Ikshu's own ductus.json
  will change in these 23 glyphs when it is next generated (not done).

## 2026-12-07 · The Flow tab starts with Easing and Lag; a round nib shows no angle

- **What**: the Flow tab now opens with **Easing and lag** ("Easing: how gently a movement comes to a stop. Lag: how
  long it takes"), with When strokes slow beside them, then **Flow** ("how much one movement runs into the next"). With
  a round nib, the Pen tab no longer shows Nib angle and Hairline (they only change a broad nib). The same in the
  playground and in a letter's overrides. Why: the owner asked for both.
- **The playground's controls are the editor's** (the owner asked whether their different look was meant: it was not;
  the playground had its own copy). Both now use one module, `app/controls.js` (`AnulekhaControls`, served at
  `/lib/controls.js`, beside the page when opened from disk): the row (label, slider, typed value, unit), typed values
  and arrow keys, the hard limits, the choices (Nib, When strokes slow), the up / down link button, the turn icons, the
  tabs with their headings and Advanced, and their CSS. So the playground now has the tabs, typed values and the up /
  down links as the editor does; its own settings (tab, Advanced open) are kept with its others. The up-stroke row,
  when the link is broken, reads "Easing, upward" (was "Easing"). Checked: the editor's Handwriting panel, the
  workspace and a letter's overrides as before (typed values, links, tabs kept); the playground's rows typed and linked,
  the nib rows; the motion page; no console errors. The playground opened from disk was not checked.

## 2026-12-07 · Glyphs left out of the tracing

- **What**: a glyph can be left out: not analysed, not traced, not published, not linked. In the letter panel **Leave
  out of the tracing** (or **Leave out (n)** for a selection); beside the Scripts chips **Leave out all n** of the script
  picked (Internal, say: glyphs no character reaches). The grid hides them; the filter **Left out** shows them, dimmed,
  with **Bring back**. Undo covers it. Why: the owner asked for a way to remove glyphs from the tracing and analysis.
- **How**: the fixes file's `leftOut` list. Compute skips them (an analysis already cached is kept, set aside in
  ductus.json's `setAside`), so they are not in ductus.json's glyphs, the package, the link finders or the stroke
  inventory; links involving them are ignored while they are out (`build.active`) and kept in the file. A save moves
  entries between glyphs and setAside and writes the glyphs linked to them again (a miniature of a glyph left out writes
  its own guess; back, it follows again). Brought back with no analysis: the editor says to Compute. On a page such a
  letter fades in, unwritten (as any glyph without a pen path).
- **Checked**: banner copy (leave out, package without them, Compute with them out, back: the same content as a fresh
  Compute; a derived link unlinked and linked again), ITF Devanagari in the browser (one letter, undo, Internal's 50 at
  once, the Left out view, one and all back, the package's count; no console errors). Nothing left out: Ikshu and the
  banner byte-identical.

## 2026-12-07 · The grid draws freehand hands again by default

- **What**: with a Freehand hand in the Handwriting panel, the grid's cards show the letters as that hand draws them
  (Grid ▾ › Hand forms, on by default again; it was turned off on 2026-12-06 with the review's defaults). A browser that
  had saved it off gets it on once. Why: the owner switched the panel to Freehand and the grid did not follow.

## 2026-12-07 · Lines you can shape: the Line tool and Lines: spline

- **What**: the centreline's lines can be shaped, as in the thesis, which laid a B-spline over the skeleton. In the
  workspace, the **Line** tool (B): click a line to see its spline's control points; drag the line to bend it (its ends
  stay); drag a control point to reshape it; − / + for fewer or more points (2: straight); **Straighten** and
  **Smooth**, on the whole line or, after a Shift-click, on a part of it. In Writing habits, **Lines**: As found (as
  before), **Spline** (every line refitted with as few control points as stay within 0.15 stroke widths; a line that
  close to straight made straight) or **Spline, loose** (0.3). Why: the owner: thinning leaves lines wobbly or bent where
  the letter is plainly straight (ka's top bar), and the skeleton could not be shaped.
- **How**: `spline.py` fits clamped B-splines (least squares, the ends fixed, the parameters refined by projection). The
  edits are skeleton edits found by position (`straighten`, `smooth`, `bend`, `spline`); a line keeps its id, so a traced
  or picked path is kept. The habit refits every line before the ranking, so the guesses are ranked on the fitted lines.
  The editor warns when a line is drawn outside the ink (a traced hand uncovers the outline only near its line).
- **Measured**: the fit: median 4 control points, 99 % of Ikshu's 8,378 lines within 0.15 w, 4 ms a line. Lines: Spline on
  ITF Devanagari moves lines a median 0.05 stroke widths, makes 2,623 lines straight (1,202 before), and changes 113 of
  1,039 guesses #1, all near-ties (#1 and #2 within 0.005); on Ikshu 35 of 1,500. Off by default: Ikshu and the banner
  recompute byte-identical.
- **Runs of nodes**: in the Line tool, click a node and Shift-click another (and nodes between, to choose the way):
  **Straighten** makes the lines between them one straight line from the first node to the last. Nodes between that
  only join two lines go (the lines become one, and a traced path is rewritten to use it); a junction stays, moved onto
  the line, and the lines meeting it follow. For a bar broken into pieces by thinning.
- **Spline mode**: the Line tool now shows every line's control points at once and works on the spline. With Lines:
  Spline on, the points are the stored ones (each line kept with its control points, so the tool shows exactly the
  spline the line is); otherwise each line is fitted when the tool opens (0.15 stroke widths). Dragging a control point
  moves only the stretch of the line that point governs: the line moves by how much its spline moved where it is
  nearest, so a line that was never a spline keeps its own points elsewhere (on ka's 6-point lower curve, dragging the
  middle point left a fifth of it untouched; a 4-point line has little to spare, as one point shapes most of it). A
  node dragged moves (Move). **Spline all** (nothing picked) makes every line of the glyph its spline, the habit for
  one glyph. Why: the owner: the Line button "should act like a B-spline mode … show all the control points by
  default", and with the habit on "only make the control points visible". How: edges carry `ctrl`; the `spline` edit
  takes `was` (the control points before) for the local change; a new edit `fitall`; the editor's preview is the same
  computation (within 0.02 w of the server's). Analyses cached with Lines on before this are computed again (their
  key changed); with Lines off nothing changes (Ikshu and the banner byte-identical, the banner analysed afresh too).
- **Fixed with it**: a font's "computed with other settings" check misread a settings key holding more than one list.

Checked (scratch ITF Devanagari, browser): every edit, undo, a picked guess kept as its path, the off-ink note, Lines:
Spline applied and computed; spline mode with the habit on (7 of 7 lines stored) and off (fitted): a point dragged, the
same line dragged again (one edit, its first `was` kept), a node dragged and clicked, Spline all, undo, saved; no console
errors.

## 2026-12-07 · Strokes: small pieces joined into the strokes a script repeats

- **What**: the Strokes tab's **Join** slider. Pieces cut fine (up / down) are joined bottom-up into longer strokes:
  the pair of groups that most often follows one another in a pen stroke, counted in letters, becomes one stroke (S1,
  S2…), then the next pair, while a pair comes in at least the slider's number of letters (off, 200 … 3). **across
  corners** also joins across sharp corners and turn-backs (off: smooth turns only). Why: the owner: up / down pieces
  are very small; "if need be, by granularity, get more fluent strokes".
- **How**: like byte-pair encoding over each pen stroke's sequence of groups (`strkJoin` in the editor, from the groups
  at the current Alike, so it regroups at once: 24 ms on Ikshu's 10,858 pieces). The server now tells why each piece
  starts where it does (a pen stroke's start, a turn-back, a corner, up / down: the pieces' 7th field); pieces, groups
  and the direction check are otherwise unchanged (checked at all four levels on Ikshu). Saved: the fixes file's
  `strokes` `join` (letters, 0 off) and `joinAcross`.
- **Measured** (Ikshu, up / down, Alike 0.3, smooth turns only): at 100+ letters 11 joined strokes hold 3,840 of the
  10,858 pieces; 50+: 24 / 5,518; 20+: 60 / 6,932; 5+: 195 / 8,483; 3+: 282 / 8,850. Commonest: #9 + #1 in 294
  letters; S3 = #9 + #1 + #3 + #6 (loop then arch) in 154 letters.
- **Not yet**: names on joined strokes (they follow from the pieces' groups, so name those).

Checked (scratch Ikshu, browser): every step of the slider, across corners, Letters by joined strokes with hover, the
printed chart, reload keeps the setting, level "pen strokes" disables it; no console errors.

## 2026-12-07 · The headline written apart (Devanagari, Bengali, Gurmukhi…)

- **What**: a hand can write the headline (shirorekha) with each letter as before, **after each letter**, **after each
  word** (the letters, then one stroke along the word's headline, then what sits above it: e and ai signs, anusvara,
  reph) or **before each word** (the line first, the letters hung from it). Handwriting › Speed › Headline, both kinds of
  hand. Why: the owner asked whether the headstroke could be written at word level; many hands do.
- **How** (`headline.py`): the font's headline height is found from its letters (the commonest height of their nearly
  horizontal lines); lines lying along it are each letter's head, and a line that runs along it and then curves away
  (अ's head into its bowl) is cut where it leaves. Each letter's path is kept in three parts: the body (your own path
  with the headline taken out; else the rest of the letter planned on its own, which walks less ink twice), the head
  (left to right) and what lies above. The page writer reorders the strokes; a word's headline is one stroke across all
  its letters, uncovering each letter's outline as it passes.
- **By hand**: the workspace shades the headline's lines; the **Headline** tool (L) makes a line headline or not (kept in
  the fixes file's `headline`, apart from the letter's path, so it never unlinks a letter). Chips **Headline to check**
  (found short or not at all) and **Headline marked**.
- **Measured**: ITF Devanagari: the band within 0.05 stroke widths, 77 of 80 letters with a headline (not ऽ ॽ ॐ), 849 of
  917 glyphs of the script; the share of a letter's ink walked twice drops when the head is written apart (mean 0.26 →
  0.23, क 0.51 → 0.26); Kohinoor Bangla 0.22 → 0.15; Gurmukhi Sangam 0.14 → 0.12. Compute: the bodies ranked in
  parallel, 6 s cold for ITF, 1 s after. Fonts without a headline script are untouched: Ikshu (1,500 glyphs) and the
  banner recompute byte-identical.
- **Not yet**: syllables written as one (units) keep their path whole; marking a whole Strokes group as headline.

Checked (scratch ITF Devanagari project): Try it's writer in the four orders, traced and freehand, no console errors; the
editor: shading, the tool on ध, saved, recomputed, undo / redo, the hand's choice, the chips.

## 2026-12-07 · A stroke inventory (the Strokes tab), and another font's letters as the model

- **The Strokes tab** (new): every letter's pen path cut into pieces, the pieces grouped by shape, so a script's kinds of
  stroke show and can be named. Why: the owner's idea of a script's stroke inventory (Chinese strokes; Latin stem, arch,
  bowl), taken in steps, each one only if the one before pays off. How (`strokes.py`): pieces cut at one of four levels
  (pen strokes; + turn-backs ≥ 150°; + corners ≥ 75° over a stroke width each way; + the up / down primitives), pieces
  under 0.8 w joined; each piece's shape is 16 points along it, centred and scaled (direction kept); near-identical
  pieces (RMS 0.06) are one micro-group, average linkage over those; the server sends the pieces and the tree once per
  level, the browser cuts it at the threshold (instant). Names, merges and splits per level in the fixes file
  (`strokes`), each kept by a piece of the group, so a named group keeps its name across thresholds. Measured on Ikshu
  (1,500 glyphs): pen strokes 1,911 pieces, turn-backs 2,831, corners 4,444, up / down 10,858; at Alike 0.30, corners:
  462 groups (352 of two or more); the server's cut and compare under a second, 1.7 MB a level.
- **Direction check**: a piece is flagged when pieces like it (RMS 0.22) run the other way at least 4 times and 3 times as
  often as its way. At corners on Ikshu: 141 letters, 178 pieces (found earlier: 7 and y's diagonals written up, real
  errors; most others horizontal strokes written right to left, worth a look). At up / down it is too noisy (795), so the
  chip and filter use the saved level, corners by default.
- **Letters** reads each letter as its groups (A = #113 + #52 + #31); **Print chart…**; **Select letters** (a group's
  letters selected in the grid, for setting their hand together in the letter panel; a new chip **Selected**).
- **Another font's letters as the model** (Writing habits › Letters as taught › Another font): `taught.py`'s model, laid
  on and followed as the Latin school models are, can now be another project's font: its chosen paths' pen strokes in
  each letter's box, matched by character, else an accented letter's base, else glyph name; by default only its checked
  letters (Looks right or an own fix), else all (`font:PROJECT/FONT[:all]` in the profile). The server registers the
  forms (`Store.model_forms`, read again when that font's paths or fixes change); a font can't be its own model.
  Measured: Ikshu's 15 checked letters as the model for Ikshu-old: all 15 written as in Ikshu, 11 of them changing
  Ikshu-old's guess #1 (its fixes carried to the other version); every letter of Ikshu: 1,485 of 1,493 written as
  model, 8 not, 35 s for the font; Arial's letters for Bradley Hand: 342 taught, 14 not. Fixed with it: a letter with a
  spacing vowel sign (Tigalari aa = a + aa-sign by NFD) was taken as an accented a; only non-spacing marks (or a
  singleton, the Kelvin sign) make a base now. Latin as taught: identical to before on Arial and Bradley Hand (1,600
  glyphs).

Checked (scratch Ikshu and Ikshu-old, browser): the tab at each level, Alike, keep size, name, Split / Join back, Merge /
Unmerge, Direction, Letters, Print chart, Select letters, saved and read back; Another font in Writing habits, Apply,
"as model" on the guesses; no console errors.

## 2026-12-07 · Undo everywhere, accented letters, a settled meter, bigger guesses (the review's batch E)

- **Undo on the font page.** ⌘Z did nothing outside the workspace (a guess picked beside the grid could not be undone),
  and each tab had its own Undo or none. Now **↶ Undo / ↷ Redo** sit in the toolbar (⌘Z / ⇧⌘Z outside the workspace),
  one list for the page: each step is what changed between two saves of the page's state (the editor already marks
  every change): paths (the glyphs' own undo steps), links of the three tabs and Looks right marks, named in the
  tooltip ("Undo: links of 25 letters"). The tabs' Undo and the letter panel's go through it. The workspace's Undo
  stays the letter's own, now labelled (↶ Undo, ↷ Redo: the icons alone looked disabled).
- **Accented letters follow their base.** After a letter's path changes, or on opening a font whose fixed letters have
  unlinked accented forms, a bar lists them (characters that decompose to it: É È Ê Ë … from E, ť ţ ț … from t),
  ticked unless they have their own path or another link: **Apply** links them as derived (written as the base, then the
  accent, following it from then on), one undo step; **Not now**; **Never** (marked Not derived). Bradley Hand with E
  and t fixed: 25 letters, all written as their base + the mark.
- **Settled n / total** beside Undo: letters marked Looks right, fixed, or linked without a problem, with a bar; a click
  filters to the rest (**Not settled**, also a chip).
- **Guesses**: S / M / L (3, 2 or 1 to a row; M at first, was S), and in words how each differs from the best: "stroke 2
  the other way", "starts bottom left", "strokes in another order", "goes back over a line" (the best: "2 strokes ·
  starts top left"). **Compare all ⊞** in the workspace shows every guess large in place of the canvas; a click takes
  one, Esc closes.
- **The workspace keeps its list.** It walked the grid's current list, which changed under it (a letter marked or fixed
  dropped out of "Still to look at", so the next one moved); now the list is fixed when the workspace opens, and kept
  over a reload of the tab.
- **The freehand form at rest** no longer hides the centreline: paler, each line on a halo; View › Hand form at rest
  turns it off.
- **History** names the composite and derived links that differ, not only miniatures.
- **Export package** is a button: it saves first, then says what it downloaded ("1,496 characters, 1,526 glyphs with
  pen paths, 1 saved hand, 601 KB") or why not.
- **Teach on a tablet**: the letter is made smaller where it would not fit the width, or the height left below it, so
  its buttons stay on the screen (iPad, largest Size: the bar was 7 px below the screen in landscape); on narrow screens
  the bar wraps, the count on a row of its own.

Checked (scratch copies, browser): Bradley Hand (accent bar, Apply, Undo / Redo by button and key, a guess picked beside
the grid undone by ⌘Z, Not settled, export, the list kept after Looks right and a reload, guess words, Compare), Ikshu
Teach at 768 × 1024 and 1024 × 768; no console errors.

## 2026-12-07 · Fixing a letter not written as taught by hand

**What.** A Latin letter flagged "not as taught" now shows its taught order in the workspace, to trace over: the model's
strokes as laid on the letter (the closest form), dashed, an arrow on each, their numbers in dashed italic rings (so they
can't be taken for the path's own numbers). View › **Taught order** turns it off. **Looks right** now takes a letter off
**Worth a look** too, for every flag (before, a close call stayed listed after it was looked at); the filter's tooltip
names "not as taught". The 9 has a second form, its tail sweeping left.

**Why.** The owner: not every font can be matched automatically, so the miss has to be easy to fix by hand; the flag said
it missed but not what "as taught" meant for that letter.

**How.** `taught.teach` keeps the strokes of the form laid closest on a miss (`taughtMiss.strokes`, points every half
stroke width: a few hundred bytes, only on missed letters; compact `tx`); the editor draws them in `duDraw`
(`.du-taught`, localStorage `anulekha.wsTaught`); `isCheck` leaves out reviewed letters.

Checked (scratch Bradley Hand, ball-and-stick: 5 misses, now 4 with the new 9, which comes out bowl first from the
junction, then the tail): d, 7 and 9 drawn with their taught order, Looks right on d: Worth a look 791 → 790; no console
errors. Arial, Arial Rounded, Comic Sans and Georgia: the same results as before in both models.

## 2026-12-07 · Latin letters as taught (the review's batch E, item 1)

**What.** Writing habits › **Latin letters as taught**: Off / **Ball-and-stick** / **Continuous**. With a model on, each
of A–Z, a–z, 0–9 (and their accented forms, by their base letter) gets that school model's order of strokes as guess #1,
labelled **as taught**; a letter none of whose ways comes close keeps the cost's order and is flagged **not as taught**
(Worth a look). The Latin preset, and so every new Latin font, has Ball-and-stick on; projects already made are unchanged
until a model is chosen.

**Why.** The cost finds the cheapest walk, which is often not how the letter is taught: R's stem written up, 5 from its
bar, E in one stroke going back over its bars, n written from its end in a handwriting font. And the search can't lift
the pen at a corner at all (corners are folded away), so "E: stem, then three bars" was never among the guesses. The
owner chose both models, ball-and-stick first.

**How** (`taught.py`). The models: strokes as polylines in the letter's box, one or more forms per letter (a and g with one
or two storeys, open or closed 4, I with or without bars, 1 with or without flag and base). Ball-and-stick (Zaner-Bloser
manuscript): the pen lifts between a letter's ball and stick (a d g q: ball, then stick; b p: stick, then ball), a stem
and its bowls (B D P R) or bars (E F), M (two stems, then the V); n h m r u are one stroke going back up the stem.
Continuous print (D'Nealian, the UK's) differs only where the pen goes back up a stem instead of lifting (a b d g p q, B D
P R, M N, k) and in E / F (from the top bar round, then the middle bar).
1. A form's strokes are laid on the letter's lines: their box, then fitted (a scale and shift each way, `derived.fit`).
   An accented letter: on its base letter's lines (the largest piece and the pieces beside it), the mark after.
2. Each stroke is followed along the lines (`derived.follow`, with two new options: `again`, going back over a line cheap
   since the model means it; `first`, the first pass near a line's end, for B's middle bar written out and back) from its
   nearest node or, if its places are rough, a node up to 2 widths away; lines a stroke carries straight on into, to a
   free end, are added to it (A's foot); serifs the model doesn't draw are left out and written in where they hang (from a
   stroke's start, on from its end, out and back where it passes); other lines left over as derived letters' are.
3. Where that doesn't come close, the lines are cut where a model stroke starts, ends or turns back inside a line
   (`graph.split`, node kind `taught`; E's stem and bar where Bradley Hand's corner is rounded, Q's tail), and followed
   again. The cuts are kept with the entry (`taughtCuts`, `taughtParts`); all guesses' paths are rewritten into the cut
   lines (same walks, same costs).
4. That path and every guess of the search are compared with the model drawn (DTW over points 1/40 of the box's diagonal
   apart, as a share of the diagonal; + 0.04 per pen stroke more or fewer; + 0.05 per stroke starting clearly nearer the
   model's end: one long stroke written backwards otherwise hides in the mean). The closest is #1 if within 0.1; a guess
   of the search is preferred on a near tie (it has a cost). A path made here has no cost (`k` null; the editor: "as
   taught").

Wiring: `Profile.model` (in `key()` only when set; the search's cache uses `key(search=True)`, so turning a model on or
off recomputes in seconds); `build.edited` applies it (so Compute, refinalize, previews and links all see one graph; not
cutting under a fix's own split points); `finalize` reads a fix path saved before the cuts through `taughtParts`, gives
no close call when #1 is taught, flags `not as taught` only when the path is automatic; compact `k`'s 6th element (the
model), `tg` / `tx`; `set_profile`, when the model changes, keeps a fix path over cut lines with the cuts as its split
points (the same points cut in the same order give the same ids).

**Measured** (68 letters: A–Z a–z 0–9 + 6 accented; misses, ball-and-stick / continuous): Arial 0 / 0, Arial Rounded
Bold 1 (8) / 2 (8, b), Comic Sans 1 (8) / 1 (8), Georgia (serif) 4 (A Q g r) / 6; Bradley Hand Bold (a handwriting font,
458 Latin glyphs) 5 of 62 plain letters (7 9 d y, k or P), 75 accented forms left as they were (no flag). Drawn and
looked at, stroke by stroke, for every letter of Arial, Arial Rounded, Comic Sans and Bradley Hand: what is matched is the
taught order (Arial: E stem then three bars, B / D / P / R stem then bowls, a d q ball then stick, T stem then bar, 4
closed: the diagonal and bar, then the stem). Time: ~30 ms a letter, ~45 ms in a font with many accented forms (Bradley
Hand: 21 s for 458). No model: Ikshu's (1,500) and Noto Sans Grantha's (443) entries refinalize byte-identical.

Checked (scratch Arial subset on 8795): a new Latin font computes with Ball-and-stick on; Writing habits shows the
choice; B's #1 "as taught · 2 strokes · starts top left", Continuous: one stroke; a fix saved without the model read
through the cuts with it on; a fix over cut lines (Q) keeps its cuts as split points when the model is turned off, and
stays valid with Continuous; no console errors. Not done: the dotted circle and other Common signs; serifs fonts' g and r;
8 (its two loops meet in a bar in most sans fonts).

## 2026-12-07 · Plain words, and publishing (the review's batches C and D)

The same three reviewers had stumbled over the editor's engineering words, and over getting a font onto a website.

**Words.**
- **Characters by name.** Cards and the workspace's and letter panel's heads name the character (GHA, VOWEL SIGN AA,
  small a), the glyph name small beside it (u11395) or in the tooltip; glyphs without a character keep their name.
- **Flags in words**: "close call" → "two ways almost equally good", "crossing merged" → "two lines joined where they
  cross", "closed loop (start guessed)" → "a closed loop: where it starts is a guess", "retrace" → "a line written
  twice"; "skeleton edits" → "centreline edited". The flags themselves are unchanged (files, filters).
- **Filters**: "Worth checking" / "To check", side by side with nearly the same count, are now **Worth a look** (the guess
  may be wrong) and **Still to look at** (of those, not yet marked Looks right or fixed), each with a tooltip.
- **A path that jumps** ("e2- starts at n4, but the pen is at n3") now reads "The pen can't jump to e2- without lifting:
  it starts somewhere else", and the two places are ringed on the canvas (the pen's solid, the line's dashed); typed, it
  adds "Type | before it for a pen lift".
- **Advanced** (Grid ▾, and View in the workspace), off at first: the guesses read **best / as good / worse** (as good:
  within the habits' close margin, 0.03) instead of costs (0.147); edge and node ids and speeds in units/s show only with it.
- **Strokes mean pen strokes.** Teach said A had "8 strokes" when the pen never lifts: the 8 were its up and down parts.
  Now a ring with a number marks where each pen stroke starts, a small ring each later part, numbered through the
  syllable (ghe: 1 and 2, not 1 and 1); the count reads "1 stroke · 8 parts", the step "Next: part 3 of 8" (with more
  strokes "stroke 2 of 2 · part 9 of 13"). Trace's messages name pen strokes too.
- **Search** matches whole words ("ga": GA and glyph names starting ga, 54 in Ikshu, not the 1,222 Tulu-Tigalari letters);
  glyph names by their start, or anywhere from three letters; exact matches (name, character, code point, the
  character's short name) first. The search box and the snippet fall back to the project's font (Tulu-Tigalari no longer
  shows empty boxes).
- **The grid in the script's order**: letters by code point (vowels, then consonants), then signs, then digits and the
  rest, then unencoded glyphs in the font's order (a reviewer's Grantha grid began with candrabindu and virama before A).

**Publishing** (the site kit).
- **Write writes only the sample line** (`write=".line"`); it also wrote the whole letter list (1,534 glyphs for a Latin
  font, 6 % after 30 s).
- **Letters are buttons**, one per character (vowel signs no longer pile onto the letter before them), reachable by Tab,
  named by their Unicode name; a click or Enter shows the letter large with its strokes numbered, with or without the pen.
- **Which hands readers see**: the kit dialog ticks every saved hand; untick test hands (remembered per project); the
  hand it opens in always goes in, and is the hand last taken up in the editor at first. `GET …/sitekit?publish=["A","B"]`,
  `package.from_project(…, hands=)`.
- **learn.html** in the kit: the script's letters as `<anulekha-sheet>`, large with numbered strokes, Print….
- **A README for people who don't program**: upload the folder (GitHub Pages, Netlify), why a double-clicked page can't
  load the font and how to try it locally, the snippet, writing without buttons, the licences ("The library (anulekha/)
  is … GPL, version 3 or later … The font keeps its own licence. If you are unsure what the GPL means for your site, read
  the GPL FAQ or ask the author.").
- **Writing without buttons**: `<anulekha-text autoplay loop="2500" speed="2">` writes once the font is ready and the text
  on screen, again after the pause; reduced motion: still.
- **Opened from disk**, a page with a package it can't fetch says so at the top, pointing to README.txt.
- The teach cards' ruled lines no longer run outside their box (Ikshu's tall ascender line crossed the page).

Checked (scratch copy of Ikshu, browser): the kit with Fast + test3 only (package `hands` = those two), Write writes 4
layers in the sample and none in the letters, Enter on a letter opens its card, learn.html 53 cards, autoplay with loop 8
times in 9 s, the disk notice; the editor's cards, chips, search, Advanced on / off, the jump marks; Teach's count and
steps; no console errors.

## 2026-12-06 · After a review by three personas: trust in the link tabs, and better defaults

Three reviewers (a type designer animating a Latin font, a scholar teaching Tulu-Tigalari, a type engineer checking a
whole Grantha font) used the app in a browser. What they hit first is changed here.

- **Confirm all took look-alikes.** Miniatures' Confirm all linked different letters (thi in yi), Derived's took ta from
  na, and the score did not tell them apart (aa ← a and gha ← pa both 0.68). Now each tab has **Strong** and **Check
  each** groups and **Confirm the n strong**: miniatures close with the same skeleton (Noto Sans Grantha: 49 of 85, none
  of the five wrong pairs the reviewer found); composites named by the font's ligature rules or every part fitting ≥ 85 %
  (Noto 158 of 158); derived glyphs named as their base with more (`derived.kin`: the same glyph's forms, a character
  decomposing to the base's, a name growing out of the base's; Noto 53 of 271, none of the seven wrong ones). Undo on
  every tab (Miniatures had none).
- **The tabs overrode each other.** Confirming now takes the glyph's other link away, and rows say when the glyph is
  linked or offered in another tab.
- **Composites in Ikshu split an independent vowel and used the conjoiner as a part.** A ligature of one drawn character
  (the rest a variation selector or conjoiner) is an alternate, not a composite; joiners, conjoiners and variation
  selectors are never parts; a ligature the search cannot place is skipped, not guessed by shape. Ikshu 578 → 445
  (aatutg.alt3 and 159 others gone, ba_ba = ba + ba); Noto Sans Grantha and the PUA Grantha unchanged (158, 307).
- **Looks right jumped to the next glyph unannounced** (a reviewer typed into the wrong one). It now stays; the button
  becomes Next: NAME › and Enter goes on.
- **Saves seemed stuck.** While saving: "Saving… redoing n linked glyphs"; after: "Saved ✓ · n linked redone" (this
  save's, the kinds in its title), shorter, so the toolbar moves less.
- **Printed worksheets were blank** (the plan's layer was hidden in print). Teach › Sheet has Print…; printed: the
  letters and their numbered strokes, no buttons, dark on white.
- **Defaults.** A new project's writing habits follow its font's script (Latin: the pen lifts readily; before, A, E, t, x
  came out as one stroke going back over lines); **Writing habits** is a labelled button (it was a ▾), Esc closes it;
  the message after Compute names the habits and says the fixes and links were kept; the grid shows the font's letters,
  not hand forms, unless turned on (Grid ▾); Try it and the site kit open at 2×.

## 2026-12-06 · Derived: a glyph written as another, then what is added

**Before.** A glyph that is another with more written on (Grantha aa from a; a ligature whose last stroke runs on round)
was ranked on its own, and its cheapest walk often started at the free tip of what was added, the place where the pen
should finish (Noto Sans Grantha's aa: started at the swoosh's tip and went round backwards).

**Now.** **Derived from…** in the glyph's workspace links it to its base (suggestions: the glyphs whose shape lies in it).
It is then written as its base is written now, and what is added where it joins: running on from a stroke, into a
stroke's start, as a loop where a stroke passes, or as a stroke of its own after the one it touches. It follows its base
like a miniature its big glyph; its own fix wins; Revert to Auto or × unlinks it (Undo brings it back).

**How.** `anulekha.derived`: the base laid on the glyph (shifted and scaled each way, from several starts), the base's
strokes followed along the glyph's lines, the lines left over attached where they join; checked to be a walk over every
line, else the guess that, without the added ink, draws most like the base. Fixes file: `derived` {glyph: base}; entries:
`derivedFrom` (compact `dv`), with the miniatures' `follows` / `followFix` / `followNote`.

**Measured.** Noto Sans Grantha aa ← a: a's path, then the swoosh from the joint; a's guess changed → aa followed.
The owner's PUA Grantha U+0C06 ← U+0C05: one stroke, the added loop written where the stroke passes. Suggestions: the base
1st or 2nd for these and Latin h ← n, in 3–6 s. Not good: ma_virama.liga ← ma (ma redrawn: its top loop is laid on the
ligature's spiral, so the result starts there): a base redrawn that much needs checking, and fixing by hand.
No links: output unchanged.

**Then, found for the whole font** (the same day). The **Derived** tab lists every glyph found to be another with more
written on, each with its path now, the path it would get and its base: ✓ Derived, ✗ Not, Other… (another base),
Confirm all / Unconfirm all with Undo, and Hide the ones whose path would stay the same. How: `derived.find` compares
every pair, first only shifted (the glyph's distance from its centreline on a grid, every candidate in one pass), then
fits the best eight per glyph and the best three finely; kept when at least 90 % of the base lies on the glyph, scaled
at most 1.2× either way. `derived.proposal` works out each pair's path. The server runs both in the background after
Compute and keeps them in build/F/derived.json; the editor asks again for a row whose glyph or base has changed since.
Turned down: `notDerived` in the fixes file. **Measured**: Noto Sans Grantha, 443 glyphs: 268 found in 16 s (`fit`
made about 3× faster: closed-form least squares), proposals 12 s, 92 of them the same path as now; the owner's PUA
Grantha, 1,063 glyphs: 565 in 34 s + 16 s. Right at the top (Ï ← I, ḍha ← ḍa, khii ← kha, aa ← a); the low-score
end has doubtful ones (marked "written only roughly as its base").

## 2026-12-05 · Composites: a consonant and its sign, touching, written as two

**Before.** A glyph drawn as one piece of ink, a consonant and its vowel sign touching (Grantha ki, mi, the owner's
PUA Grantha font: every syllable precomposed), has one centreline, so the analysis wrote it in one stroke: in the
owner's Grantha font 188 of 193 such glyphs in one stroke, 59 going consonant → sign → back into the consonant, many
starting with the sign. Allowing pen lifts didn't help: at "readily" 125 lifted, none parted as consonant | sign, and
more interleaved (96): the cost can't know which lines belong together.

**Now.** The Composites tab finds them and, once confirmed, writes them part by part: each part's lines (parted with a
Split point where they meet) as that glyph's own pen path, the parts one after the other, the pen lifted between.
They follow their parts (fix ka: every ka + sign follows), like miniatures their big glyph.

**How.** `anulekha.composites`: find (the font's ligature rules name the parts where it has them; else a letter of the
font's script whose centreline lies in the glyph, moved not scaled, at least 90 % of its points within 0.75 stroke
widths, and at least 12 % more ink, matched to the font's marks) and compose (each line to the part it lies along,
cut where it passes to another; of each part's guesses, the one that draws most like the part's own path, compared
as a sequence so order and direction count). The parts are placed one after the other, biggest first, each on the
ink the ones before don't cover (else a small sign could land on the consonant's own curve). Ink of "the rest" between
or after a part's stretch along a line, shorter than that stretch, is the part's: Grantha gi's i-sign starts at the
junction with ga, further left than the sign alone, and was written as two strokes, the extra bit apart; now one
stroke down from the junction. A ligature of which only the first part, a letter, is drawn as itself (na + virama
joined on) is that letter, then the rest. Fixes file: `composites`, `notComposites`; entries: `composedOf` (compact
`co`), with the miniatures' `follows` / `followFix` / `followNote`.

**Measured.** The owner's Grantha font (1,063 glyphs with paths, no GSUB): 307 found (177 touching), in about 45 s
(kept until the next Compute); all 187 touching ones of an earlier run composed, in 12 s. Noto Sans Grantha (GSUB):
162 found from its ligature rules, all 162 composed; a few say "drawn only roughly as its own" (the part redrawn in
the ligature). A Latin font (Shantell, the banner): none (h holds n's shape: a letter with ink no mark explains is
not suggested). No composites confirmed: output unchanged. After the rules for gi (above): Noto Sans Grantha 158
found, 153 composed (5: "virama_gran not found in it"), 136 of them in two strokes; the owner's font 307 found, 287
composed.

Undoing: Revert to Auto unlinks a composite or a miniature as well (marked Not), × on the workspace's line and Made
of… / Miniature of… are undo steps too (a step that changes a link keeps it; undoing an older step leaves a link made
since alone), and Unconfirm all (Composites ✓) / Confirm all have an Undo button.

## 2026-12-05 · Trace: write over the letter and get marked

**Before.** Teach showed how a letter is written; the learner could only watch.

**Now.** ✎ Trace, under every Teach card and sheet letter: the learner writes over the letter with a finger, pen or
mouse. Each stroke is checked as it is written: which stroke (order), which way, where it starts, how close it keeps,
where the pen lifts. A wrong stroke is shown and the right one drawn along (or, with `check="end"`, every mistake at the
end). At the end: up to three stars, each check, the shape in per cent (the forms compared, wherever and however
large the learner wrote), whether it kept on the line, how smooth the writing was, and the learner's
letter beside the font's. The best per letter is kept in the browser and shown on the Teach page's grid. Writing beside the letter or
from memory with marks was tried and left out: a learner's own form can be right and still differ from the font's.

**✍ Copy**, beside it, unmarked: the learner writes the letter in an empty space beside it, on the same ruled lines;
Done shows the two side by side, numbered, and writes both again: first the letter, then the learner's. Nothing is marked: in Indic scripts letters
can differ only slightly, in handwriting more so, and a wrong mark costs a beginner more than none.

## 2026-12-04 · A Teach page: a copybook for the font

**Before.** A letter could be taught large only in a card: the ✎ pen's, or a click on Try it's letter grid; the editor's
Teach ↗ opened Try it with the letter's card on top.

**Now.** `/teach` (the editor's **Teach ↗**, beside Try it and in the letter preview) is a page of its own: one letter
large with its numbered plan on ruled lines, Play / Next / Back, the letter before and after (‹ ›, [ ]), every letter
below grouped by script with each alphabet in order, and any syllable typed. Hand, speed, size and ruled lines are
remembered per font; the letter is in the address. **Sheet** shows a list of letters together, each with its plan
and its own buttons: the new `<anulekha-sheet font="f" letters="அ ஆ இ">` element, for any page.

## 2026-12-04 · A font is a project

**Before.** The start page listed projects, folders meant to hold one or more fonts; a new one was named first, then a
font added, or a dropped font made one named after its file. Every project held one font anyway, and a project could
not be removed or renamed from the editor.

**Now.** The start page lists fonts. **New** asks only for a font (choose or drop it): its project is made, named by the
font's own name (family and style from its name table), and opened. There is no project page; the breadcrumb is Fonts ›
name. A card has **Rename** (the name shown; folder and links stay) and **Remove** (the folder moved aside to `.removed/`,
nothing deleted). A second font can't be added to a project: a new version goes through Update font…, which a dropped font
of the same file name offers too. Nothing on disk changed; a folder from before holding several fonts opens its first,
the others linked beside the name.

## 2026-12-04 · A page picks its hand; two library defaults

**Before.** A project could mark one saved hand ★ as the Default of its pages, only a traced one; the star showed only
on saved traced hands, so it was easy to miss (no project had one). Freehand had no default at all.

**Now.** The library always offers two hands of its own: **Default** (traced) and **Default freehand** (the plain
hand variant), each first under its heading in the hand menu. A page writes in the hand it names (`hand="…"` on
`<anulekha-font>`, new, or on `<anulekha-controls>`; the site kit's Hand menu sets it), else Default; a reader's own
pick still wins. The ★ is gone from the editor, and packages no longer carry a project Default (the manifest fields
stay, unused, for older pages). The start page's banner names its two hands (Quick, Flowing); its pen paths are
unchanged.

## 2026-12-04 · Teach: a letter large, with its plan, in place of Learn

**Before.** Learn (a button on a page's controls, 2026-12-03) wrote the page's own text one part at a time, at text size.
Not usable: the numbered marks crowded small letters, and going through a whole text part by part was slow.

**Now.** `<anulekha-teach>` shows one letter (or syllable) large, as a copybook does: faint over ruled lines (on by
default, `lines="off"`), each part (an up or down stroke) a hollow ring with its number on the line where it starts and a
chevron on the line after it pointing the way to go, dotted lines for pen lifts. It waits for Play (the pen follows the
numbers at half speed: the ring being written fills, written ones fade) or Next (one part at a time); ◀ back, ↺ the plan
again; `size`, `speed`, `autoplay`. The ✎ pen's click opens such a card, playing at once (before: the syllable written
enlarged in a popover, without its plan), in either kind of hand; so does a click in Try it's letter grid, and the editor's
Teach ↗ (was Learn ↗). Learn's button, steps and keys are gone from `<anulekha-controls>` (a `learn` attribute is ignored),
from Try it and the site kit; the motion page's B's keep theirs, renamed Step. The site kit's page lists each letter
in a span of its own, so a click on one (the pen off) opens the teach card, as Try it's grid does. A ring that would cover an earlier one (a
part starting where the one before ended) slides along its own line until clear. Writer API: `plan(root, {drawn})`,
`lines(text)`, `playInline`'s `stops` and `player.setStops`; `Anulekha.teach(text, {at, font})`.

**An even pace.** Teach first played the hand's own rhythm at half speed, which looked staggered: in அ the speed fell to
25–30 % of its peak every 0.3–0.4 s (the model's pulses), and each pen lift crawled for 0.65–0.8 s. Now teach maps the
player's clock onto the hand's (`playInline`'s `even`): each stroke at the hand's average speed (ink over writing time),
easing in and out at its ends and to 60 % where a numbered part starts, a pen lift a 130 ms glide (×2 at half speed), dots
their tap. Same strokes, order and shape; only the timing. Measured (அ, க at half speed): peak / mean speed per part
~1.3 (was ~2), no crawling at lifts, total time about the same (அ 5.6 s, was 5.3). The bar keeps one width (the counter
shows "6 strokes" at rest), so the card no longer jumps when Play starts. Pages writing text keep the hand's rhythm.

**Checked** in Try it (Tamil, Ikshu): plan, Next, Back, Play to the end, ↺, the pen's card, the grid's card (kept in view),
keys; letters of 5–9 parts read clearly. The dotted circle's composites (40+ parts) are crowded however marked.

## 2026-12-03 · Learn: one stroke at a time

A Learn button on a page's controls (`learn`): the text written one stroke at a time, at half speed, a stroke being
each part of a pen stroke between its turns from down to up (so a letter written in one go is taken in its parts). The
letter's whole plan shows first, faint: every part numbered where it starts, with an arrow, and a dotted line for each pen
lift. In Try it, a click on a letter learns it alone, large. Next (Space, →), Back (←), Write the rest, a counter. On in Try it and the site kit's page; the editor's
letter preview opens it (Learn ↗); the explainer's B's have it. Pages without `learn`: unchanged.

## 2026-12-03 · Plainer names, and the settings in tabs

**Before.** 31 controls in four groups, several named after the model (σ, μ, "Flow (cusps)", "Keep the start times").

**Now.** Five tabs, Speed, Flow, Form, Irregularity, Pen (a Traced hand: Speed only), and plain names (Time per stroke,
Flow at curves / corners / reversals / junctions / inflections, Easing, Lag, Roundness, Rotate, Landing error, Nib, Hairline…),
the model's terms in the tooltips. The two kinds of hand are called Traced and Freehand (font form and hand variants
before), on pages' hand menus too. Only labels changed: saved hands, packages and pages work as before.

## 2026-12-03 · Update a font; one-font projects open straight into the font

**Before.** A new version of a font could only be added as another font, with no fixes; a project's card opened the
project page even when it held one font.

**Now.** Update font… replaces the font's file (the old one kept), compares the letters by outline and computes only the
changed and new ones; fixes on changed letters are carried over by where their lines run (moved or resized letters too),
and the ones that no longer fit are listed to check, their old fixes kept aside. A card of a project with one font opens
that font.

## 2026-12-03 · No thickening when the writing ends; the start page

**Before.** Text written in font form got visibly bolder the moment the writing ended: while the pen writes, the
letters are the font's outline drawn as a shape; at the end the page's own text comes back, and macOS draws text a
little bolder than the same outline drawn as a shape (measured on the banner: 38.8 → 42.0 average ink, +8 %).

**Now.** Three changes. (1) The library's stylesheet gives `anulekha-text` the same smoothing as the ink
(`-webkit-font-smoothing: antialiased`; text in an `anulekha-text` looks a little lighter on macOS, other systems
unaffected); measured 39.1 → 39.2 in Chromium, but the owner still saw it thicken in their browser. (2) `still="drawn"` on
an `anulekha-text`: the letters stay as the pen drew them (font form too; the text underneath, invisible, still
selectable), redrawn when the layout changes; the start page's banner and project cards use it. (3) Font form drew
every stroke short of its tips: the pen's mask follows the centreline, which stops short of the outline's tip at a free
end, and its round join doesn't reach a sharp corner's point (the foot of an n), so those tips only came with the full
letters at the end. Now a short piece of mask (0.5 widths at a free end; at a corner turning 60° or more, 0.8 out through the point, 1.3
straight on the way the line came, and a round patch 1.1 in radius) shows each tip when the pen gets there; the h's
foot, whose stem runs on below where its centreline turns into the arch, needed the last two. Banner: last frame of the writing 39.24, after 39.2 (the pen's dot leaving).

Also on the start page: the banner shows the word faint first and writes over it; the project cards' sample letters
shrink to fit the card (Tulu-Tigalari's were cut off); the intro's links take the page's colour; an empty project says
"No fonts yet".

## 2026-12-03 · A Measured preset, from the literature

A hand variant preset with values from published measurements of handwriting: Tempo 180 (strokes of 100–200 ms), σ 0.27
(fast pen strokes; the speed then peaks at 49 % of a movement, as measured ~48 %), Bigger takes longer 0.4 (durations within
words). The defaults are unchanged. The motion page's account of the μ setting is corrected: it sets how long each pulse
lasts, while where the speed peaks within it is σ's alone. Sources in settings.json and NOTES.

## 2026-12-03 · Retrace loop crosses itself, as in a cursive l

**Before.** Where the pen went back over a line, the hand's Retrace loop came back on the side the pen turned to next,
so the loop was a hairpin opening towards what followed.

**Why.** The owner: unnatural. Written loops (a cursive l, b, h, a looped B's stem) come back on the other side and cross
the way out to get where the pen goes next.

**Now.** The way back runs on the side away from where the pen goes next and crosses over to it. At the end of a stroke
(nothing follows) it is as before. Hands without Retrace loop: unchanged. Writers differ, so a new setting, **Loop**
(Shape, beside Retrace loop, per letter too): crossing (the default) or open (the hairpin of before, drawing exactly as
before).

## 2026-12-03 · Landing and Hooks: the pen's move through the air

**Before.** Between two strokes the pen only took time: a hand variant's next stroke started exactly where the font's
did (from where the last one ended), and every stroke began and ended at rest.

**Why.** Real writing does neither: after a pen lift the next stroke lands a little off target (in hurried writing a B
comes apart, like 13), and the pen leaves and meets the paper still moving, so strokes end and start with small hooks
towards each other. Both come from the same thing, the pen's move through the air, which in the model is a movement like
any other.

**Now.** That move is a movement of the model, with two settings under Shape › More (hand variants only, off by
default): **Landing**, how far off it lands (a share of the distance, half in the writing direction, half at random;
each stroke aimed anew, so errors don't add up), and **Hooks**, how much it overlaps the strokes on either side (a stroke's
end bends towards the next; on a page, a letter's last stroke towards the next letter of the word).

**Measured.** Ikshu: Landing 10 % moves strokes after a lift by 0.5 stroke widths (median; 90 %: 1.9), 30 %: 1.5 (5.6);
Hooks 0.5 moves a stroke's end 0.56 widths (90 %: 1.05), 1: 1.86 (2.35), the writing 3–6 % quicker. Off: identical drawing
(checked on pages, in the editor and on the demo pages).

## 2026-12-03 · How the pen moves, in five tabs

The explainer page is now five tabs, plain first: **Ductus** (a B in three ductus, the same hands giving each its own
variants: only the retraced one loops, only the lifted one comes apart, a letter written in overlapping movements), **Modelling handwriting** (six basic settings on the B), **From font
to handwriting** (font form and hand variants), **All settings** (every setting in one plain sentence with its example)
and **The mathematics** (the model's numbers and Anulekha's rules, as before). The playground has the three B's too.

## 2026-12-02 · Flow (bends): how the pen passes the seams between a hand variant's arcs

**Before.** The model draws each movement as one circular arc, so a hand variant cuts a stroke wherever one arc can't
follow it: where a bend reverses (the middle of an S) or tightens. Those cuts were timed like any smooth join, by Flow
(smooth): on the S the pen slowed to about 60 % of its top speed in its middle. Font form doesn't cut there (it times
the font's own line, which can bend any way) and was left as it is.

**Why.** Fluent writers are fastest where a line is straightest (the two-thirds power law), so an ease in the middle of an
S reads as hesitation; careful and learning writers do ease there. Writers differ, and without recordings there is no one
right value, so it is a setting.

**Now.** Flow (bends), under Speed and shape › More, hand variants only, per letter too: the overlap at those cuts.
Linked to Flow (smooth) by default, so every hand is unchanged until it is set apart. The line is fitted to the font with
the hand's own value (as with timed joins), so changing it keeps the letter's shape where the model can.

**Measured.** Ikshu (451 strokes): 43 % of a variant's joins are such cuts; the speed there, the lowest between the two
movements' peaks as a share of the higher, median 33 % at the default, 16 % at 0.5, 53 % at 0.75; the worst point of the
line 0.19–0.21 stroke widths (90 %: 0.30–0.32) from 0 to 0.75, the timing ×1.39 to ×0.95. Above 0.8 the line strays (0.37,
90 %: 0.88 at 0.85): two arcs overlapping that much can't keep an S's shape (the S at 0.75: its middle at 81 % of the top
speed, the line 0.7 widths off; at 0.3: 0.02). The slider stops at 0.8. Defaults: identical drawing (checked against the
previous library on 453 strokes in three hands).

## 2026-12-02 · How the pen moves: an explainer page

`/motion`: how the trajectory is made, with live figures drawn by the library: the sigma-lognormal model, the six numbers
of each movement on a semicircle and a right angle (each can be changed, as in the Movements tab), how Anulekha chooses
them by default, how they can be overridden, Anulekha's μ against the model's, and every setting with its own example.
The playground's shapes and drawing code moved into `app/pen-demo.js`, shared by both pages (no change in what it draws).

## 2026-12-02 · The playground

A new page, `/playground` (from the start page and the Handwriting panel; also a static page beside `writer.js`):
28 simple shapes, lines, curves, corners of six sharpnesses, closed shapes, retraces and junctions, pen lifts and dots,
written by the pen with the settings beside them, plus a shape you draw yourself. Each shows the ideal line, where each
movement starts, the pen's speed, the time, and in a hand variant how far it strays from the ideal line. Its settings
can be saved as a hands file for the editor's Import…. Nothing else changes.

## 2026-12-02 · Fixes save by themselves, with earlier versions kept

**Before.** Fixes, Reviewed marks, miniature links and Written as one's lists waited for Save fixes (⌘S); leaving with
changes asked "Leave without saving?", Compute asked whether to compute with unsaved fixes, Writing habits refused to
apply until they were saved, and Save asked about miniatures with paths of their own.

**Now.** They save a second after the last change, and at once on leaving a letter, the font or the page (a last save
sent as the page closes). The Save fixes buttons became a status: Saving… / Saved ✓ / Not saved · Retry (with the
reason; it tries again after the next change). Compute and Writing habits save first. The miniatures question became a
note beside the status: "‹miniature› keeps its own path, not ‹glyph›'s. Apply to it too · Keep" (Keep: not asked again
in this session). Written as one has Compute in place of Save / Save & compute. A change made while a save is on its way
is saved next and is not overwritten by the server's answer.

**The safety net.** A mistake now saves too, so before the fixes file changes the server copies its earlier version to
`fixes/history/<font>/<date>_<time>.json`: at most one copy per ten minutes, the latest 50 kept. **History…** beside the
status lists them with what differs from now (the letters by name, Reviewed marks, miniature links, Written as one) and
restores one; the present is kept as a version first, so a restore can be undone there too. Undo works as before within
a session.

**Unchanged.** Handwriting, saved hands, categories and texts already saved at once; Writing habits' Apply (it
recomputes), Compute and Save to ‹hand› stay explicit.

## 2026-12-02 · A letter's own path as the first of its guesses

**Before.** A path that was none of the guesses (traced, typed in the path box, followed from a bigger glyph) had no
card: the list showed nothing picked, and after picking a guess the only way back was Undo.

**Now.** It comes first, drawn like the guesses and named for where it came from: **Traced**, **Typed** or **↳ glyph**
(a miniature following it); hovering plays it. Pick a guess and it stays, as "Traced (before)" (dashed), until the page is
reloaded: a click brings it back, as one undo step; for a miniature, "↳ glyph (before)" makes it follow again. Shown in
the workspace and in the letter panel's Ductus tab. Its cost is not shown yet (the search scores only the walks it finds).

**Fixed.** On a linked miniature, picking guess #1 did nothing: #1 was kept as "no fix", which for a miniature means
following its bigger glyph. It is kept as `{"candidate": 1}` there.

## 2026-12-02 · Several letters in the letter panel; copy and paste a letter's own settings

**Several letters.** Select letters on the grid (⌘-click, Shift-click; the letter already picked joins in) and the
panel beside the grid is for all of them. Hand: a setting changed is set in all of them; one that differs between them
is marked ≠ (its tooltip lists each letter's value); ↺ and Clear the overrides act on all. Ductus: the letters small (a
click plays one), and Revert to Auto, Mark reviewed and Follow (miniatures with a path of their own) for all at once.

**Copy and paste.** Copy (in a letter's Hand tab, or ⌘C on the grid) takes its own settings in the hand being edited and
its changed movements; Paste (⌘V) puts them on the letter picked or on every selected one. The settings replace the
target's own. Movements are kept per stroke, found by where the stroke runs, so they carry only onto a stroke drawn the
same (an alternate drawn alike); the message says how many carried. Undo paste puts everything back.

**Fixed.** In a hand variant, the letter preview stopped drawing for a letter with dots (an error in framing the line).
And the grid's cards in a hand variant kept drawing a letter's old path after its path changed (a guess picked, a trace,
a miniature following its bigger glyph): each card's drawing was kept per hand and never redrawn for one letter, so it
took reopening the project. Now a card is drawn again whenever its letter changes.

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
