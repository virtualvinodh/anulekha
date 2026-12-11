# Anulekha (अनुलेख): documentation

The full reference. For what Anulekha is and how to start, see the [README](../README.md); for the
decisions behind it and where things stand, [NOTES](NOTES.md); for every correction the analysis makes
to a centreline, [CORRECTIONS](CORRECTIONS.md).

**Font ductus: reconstruct, and correct, the pen path of every glyph in a font.**

*Anulekha*: tracing, writing after (Sanskrit *anu-likh*). Given a font, it works out how each
glyph is written: the centreline of the outline, every way to walk it, ranked by effort and by
the script's writing habits, the best guesses kept. Signs that the font places with GPOS
(marks) can be written as one with the letter they touch. Any guess can be corrected by hand.
The result can be played back: any text, written stroke by stroke in the font.
The pen's speed follows Plamondon's sigma-lognormal model of handwriting: each stroke a lognormal
speed pulse, overlapping pulses added as vectors, so the pen slows at turns, stops at cusps and
moves through the air between strokes (`writer.js`, `motion()`; Ikshu's tools/DUCTUS.md §8). In the editor's
glyph window, tick **speed profile** to see it under the glyph: the pen's speed over time, each
pulse, where they meet, the pen-up moves; hover the chart to see where the pen is.
The side panel's **Handwriting** section sets how the pen moves, for the whole project, in two
tabs, two kinds of hand:

- **Font form**: the font's outline, traced. Only what changes the speed and never the shape:
  tempo, the turn that starts a new movement, pieces per movement, pen-up time, pauses
  (`Anulekha.FONT_FORM`). The rest (flow, σ, μ, …) would change the shape in a real pen, so a
  font-form hand leaves them at the library's (the hand the free hand is fitted to): the pen moves
  as one that writes exactly the outline. Presets Fluent, Careful; the library's own is "Default".
- **Hand variants** (`free: true`): every setting, and the model draws the letter: how much longer
  bigger movements take, flow (how early the next movement starts, on smooth joins and at
  corners), σ and μ of the pulses, variation, shakiness, curvature, tilt, slant, …; presets Unsteady and Measured (values from published
  measurements of handwriting: natural speed, σ 0.27, durations growing as length^0.4).

A preview with its speed profile. Saved in `anulekha.json` (`handwriting`); a page passes the same
settings to the writer as `Anulekha.create({ style })` (defaults: `Anulekha.STYLE`;
`Anulekha.handStyle(settings)` is what a font-form hand comes to).
In a hand variant the model draws the letter itself instead of following the font. Its parameters
are fitted to each stroke once (the default hand gives the font back, within a fraction of a stroke
width); change the hand and see how the letter would look:
more flow rounds corners, Curvature makes the bends tighter or wider (the stroke keeps its length),
Variation makes every attempt its own, wandering slowly rather than jerking, Shakiness makes the
line wobble movement by movement without leaving its course (four attempts are shown side by
side). **Packages** (`.anulekha`): one zip per font with everything a page needs: the font, its pen paths,
the project's hands (the Handwriting panel's settings are the workbench and are never published). A page offers
them beside the library's two defaults, **Default** (traced) and **Default freehand**, and writes in the one it names
(`hand="…"` on `<anulekha-font>` or `<anulekha-controls>`; the site kit's Hand), else Default (`manifest.json`, `font.ttf`,
`ductus.json`, `hands.json`). The editor's **Export package** (per font) makes one, or
`anulekha package --project DIR --font ID -o X.anulekha`, or `anulekha package FONT DUCTUS_JSON -o
X.anulekha [--hands FILE]`. A page loads it with `<anulekha-font package="X.anulekha"
register="Family" harfbuzz="…/index.mjs">`; the library unzips it itself (the browser's own
decompression), registers the font for the page's text, shapes with its bytes and fills the hand
menu. A page opened from disk cannot fetch: it carries the zip inside, base64 in a script element,
and says `package="#that-id"` (Ikshu's `ikshu-offline.html` does).

**Put on a site…** (the font page's toolbar) makes a **site kit**: one zip with a page that writes the font as it
is (`index.html`: a line of text in the font's own script, which Write writes, and every letter, each a button: a click,
or Enter, shows it large with its strokes numbered, in the teach card, named for screen readers by its Unicode name),
`learn.html` (the script's letters as an `<anulekha-sheet>`, large, numbered, with Print…), the package, the library
(`anulekha/writer.js`, `anulekha/elements.js`), HarfBuzz (`harfbuzz/`, from a source checkout) and a README written for
people who don't program: put the folder on any web host (GitHub Pages, Netlify), paste the snippet into a page of your
own, write without buttons (`autoplay`, `loop`, `speed`, below), the licences. Pick the hand it opens in (a hand variant
too; the hand last taken up in the editor at first), its outline and speed, and **the hands readers can pick**: every
saved hand is ticked at first, untick test hands (remembered per project in the browser; the one it opens in always goes
in). **Looks**: what it is written on, its colour, the ink, the ink's colour (the library's names, or a colour of your
own) and whether the tool is shown writing. **On the page**: the controls (all the settings; only the Write button, as
`hide="settings"`; or none, so it writes by itself), Writes by itself (`autoplay`: once the font is loaded and the text is
on screen) and Again (`loop`: after 2, 5 or 10 s). Your picks are remembered per project in the browser; Try it ↗ opens
with the same look. The dialog also shows the snippet. A page opened by double-clicking can't load its package: it says so on the page;
open it from a web server.

**Miniatures** (a tab beside Glyphs): glyphs whose centreline is another's, smaller (a subjoined
consonant, a small form), found from the shapes alone (`anulekha.minis`: the centrelines normalised to their
boxes and compared both ways; names and components are not used, so redrawn miniatures with their own stroke
weight are found too). Each pair: the bigger glyph and the smaller, scale, how close, whether the skeleton
matches edge for edge; ✓ Miniature / ✗ Not, **Confirm the n strong** (see below); saved with the fixes (`miniatures`: {small: big},
`notMiniatures`). A pair the search missed: **Miniature of…** in the glyph workspace (under its name), or
**+ Add a pair** in the tab: a picker with the glyphs most like it and bigger first, then a search by name or
character; such pairs are listed as "added by hand". A letter's own line (letter panel, workspace) shows what the three tabs found
for it and nobody has answered yet ("found: derived from a ✓ ✗"), so it can be answered there too. A confirmed miniature with no fix of its own **follows** the
bigger glyph: its skeleton edits and split points carried through the pair's scale and shift, its path mapped
edge for edge, else the miniature's own guess drawn the same way; every carried path is checked to draw like the
big glyph's (within half a stroke width), and where none does it keeps guess #1, saying so ("⚠ path not
carried"). The editor shows it at once, before Save: confirming a pair, or changing the bigger glyph (a guess, a
trace, a skeleton edit, undo), works its miniatures out again on screen; Save keeps it (and Compute), so packages have
it. The workspace shows "follows ‹glyph›", the miniature's card ↳, the bigger glyph's card ⊃ and how many follow it.
Editing a miniature gives it its own fix (starting from the followed one), and then it no longer follows: its
workspace says "but has its own path", with **Follow ‹glyph›** to drop it (Revert to Auto does the same). When you
save a change to a bigger glyph whose miniatures have paths of their own, Save asks: **Apply to them too** (their own
paths go, they follow) or **Keep their own**. The Save message counts the miniatures that followed.

**Composites** (a tab beside Miniatures): glyphs drawn as one piece of ink but written as two or more of the font's
own glyphs, the pen lifted in between: a consonant and its vowel sign touching (Grantha ki, mi), a consonant with a
sign before it. Their centrelines join where the parts touch, so on its own the analysis writes them in one stroke,
from the sign into the consonant and back (with pen lifts allowed it still doesn't part them: it can't know which
lines belong together). Found (`anulekha.composites`, in the background, once per Compute; a large font takes a
minute): where the font builds a glyph from two or more of its own drawn glyphs (its components: Telugu katelu =
kaalttelu + hattelu, the talakattu; Latin é = e + acute), those, the largest first (strong: the font says so); then the
parts those use after the body (a talakattu, a sign, an accent) where another glyph has them drawn into its outline
instead (Telugu catelu: the rest, then hattelu), if they lie at the same place in it and join the rest at one place at
most (a curve of the letter that merely looks like a sign runs on at both ends); where the font's ligature rules (GSUB) name a glyph's parts, those, if each is drawn in it; else, in glyphs
without a character or with a private-use one (precomposed syllables), a letter of the font's script whose
centreline lies in it, moved but not scaled, with the rest matched to the font's marks (what no mark explains is
"the rest", written last with its own guess). Each: the glyph with its pen path now = its parts with theirs, each
stroke numbered where it starts; ✓ Composite / ✗ Not, **Confirm the n strong**, **⇄** another order, **Parts…** (change a part, add, take out, reorder, with a preview) (a sign that lies before
the consonant comes first: change it if it is written after). A confirmed composite with no fix of its own is
**written part by part**: its lines parted where one part meets another (a Split point, ◆), each part's lines
written as that glyph's own pen path draws (of their guesses, the one most like it, in order and direction), the
parts one after the other. It follows its parts like a miniature: change ka and every composite made of ka changes,
on screen at once and on Save (for a batch, like Confirm all, on Save: some seconds per hundred). The workspace says
"written as ka + i" and "made of ka + i ×"; **Made of…** there links one by hand (pick the parts in writing order; **Change…** on a linked one picks them again);
the card shows ⊕. Editing it gives it its own fix ("but has its own path", **Follow its parts** drops it). A part
drawn longer in the composite than on its own (Grantha gi: the i-sign starts at the junction with ga) is written as
one stroke, the extra length taken with it. **Changing your mind**: × on the workspace's line, ✗ Not in the tab, or
**Revert to Auto** (it also unlinks a composite or a miniature, marked Not so it isn't offered again) — Undo (⌘Z)
brings each back; **Unconfirm all** in the Composites ✓ list puts them all back to To confirm, with an Undo button
beside it (Confirm all has one too). Saved with the fixes (`composites`: {glyph: [parts in order, "*" for the
rest]}, `notComposites`).

**Derived from…** (in the glyph's workspace): a glyph that is another with more written on (Grantha aa is a with a
swoosh; Latin h is n with a taller stem). Pick the glyph it is derived from (the picker suggests the glyphs whose shape
lies in it, best first, after a few seconds; or search by name). It is then written as that glyph is written now, the
whole of it first, then what is added: the pen runs on into it from the end of the last stroke where it joins there,
else it is written as strokes of its own after the base (starting where it touches the base, if it can). Where the base
can't be followed on the glyph's lines, the guess that writes the base first and most like it is taken ("written only
roughly as its base"). It follows its base: fix a and aa
follows. Its own fix wins ("but has its own path", **Follow** drops it); × or **Revert to Auto** unlinks it, and Undo
brings it back. A glyph has one link: derived, a miniature or a composite. Where the base was redrawn a lot inside the
derived glyph, check the result. Saved with the fixes (`derived`: {glyph: base}); the card shows ⊂.

The **Derived** tab lists the glyphs found to be another with more written on, for the whole font (looked for in the
background after Compute, about a minute on a large font). Each row shows the glyph's path now → the path it would get,
and the base it comes from (the numbers mark where each stroke starts). **✓ Derived** links it, **✗ Not** turns it
down (not offered again), **Other…** picks another base. Rows that would change the path come first; **Hide the n
written as now** leaves out those whose path would stay as it is (linking them still makes them follow their base).
**Confirm the n strong** / **Unconfirm all** have an Undo button beside them. Glyphs already linked as miniatures or composites
are left out; a row also offered as a composite says so (a glyph has one link: pick one).

**What Confirm takes, in all three tabs.** Shapes alone can match different letters (thi in yi, gha in pa), so each tab
lists its suggestions in two groups: **Strong**, where more than the shapes says so, and **Check each**, to look at one
by one. Strong: a miniature that matches closely with the same skeleton; a composite whose parts the font's own ligature
rules name, or whose every part fits at least 85 %; a derived glyph named as its base with more (aa from a, khii from
kha, Ï from I, ha.flat from ha) and written closely as it. **✓ Confirm the n strong** takes those, not linked
otherwise. A glyph has one link: a row says when it is linked in another tab ("✓ here replaces it") or offered there,
and confirming takes the other link away. Every tab has Undo after Confirm and Unconfirm all. Composites are not looked
for in a font's alternates (a ligature of one letter and a variation selector), and joiners, conjoiners and variation
selectors are never parts. The search only suggests
bases drawn nearly the same size (within 1.2× each way); for a base redrawn more, use **Derived from…** (`notDerived`
in the fixes file lists the ones turned down).

The **Strokes** tab cuts every letter's pen path into pieces and groups the pieces by shape (where they are and how
big left out, which way they go kept), so the script's kinds of stroke show: stems, arches, loops, hooks. Two settings,
both yours: the **level**, where strokes are cut (pen strokes: only where the pen lifts; turn-backs: also where it goes
back on itself; corners: also at sharp turns, the default; up / down: also where it turns from going up to down, the
thesis's primitives), and **Alike**, how alike pieces must be to share a group (left: near-identical; right: broad
kinds; it regroups at once). **keep size** keeps pieces of very different lengths apart. Each group shows its pieces
laid on each other (the dot where the pen starts, a chevron halfway the way it goes), how many, and its letters with the piece
marked (a click opens the letter). Name a group in its title (the name stays with it as Alike changes); **Split** parts
it where its pieces are least alike (**Join back** undoes); **Merge…** then **Merge here** puts two together
(**Unmerge**); **Select letters** selects its letters in the grid, so their hand settings can be set together in the
letter panel. **Direction** lists the pieces that run the other way from most pieces shaped like them (at least 4 the
other way, three times as many as run their way): worth a look, not always wrong; the grid's chip **Stroke direction
differs** lists those letters (at the saved level), and the letter's chips say "stroke 2 runs the other way".
**Letters** reads each letter as its groups in order (| where the pen lifts): A = #113 + #52 + #31, or by your names.
**Join** builds longer strokes from the pieces, bottom up: the two groups that most often come one after the other
in a pen stroke (counted in letters) are joined into one stroke, then the next pair (a joined stroke can be joined
again), while a pair comes in at least as many letters as the slider says (off, 200, 100 … 3 letters). Cut fine (up /
down), then join: the small pieces become the longer, fluent strokes the script repeats (Ikshu at 20+ letters: 60 joined
strokes, such as S3 = #9 + #1 + #3 + #6, a loop and an arch in 154 letters). By default only pieces meeting at a smooth
turn are joined; **across corners** joins across sharp corners and turn-backs too. Groups then shows the joined
strokes first (S1, S2…, each with what it is made of, how often, its letters), then the pieces left as they were, and
the joins in the order made; Letters reads each letter by them. Names, merges and splits are made on the pieces (Join
off); the joins follow from them and from Alike.

**The headline** (fonts of Devanagari, Bengali, Gurmukhi and other scripts written from a headline): Compute finds the
font's headline height and, in each letter of such a script, the lines lying along it; each letter's path is then kept in
three parts, its **body** (the letter without its headline: your own path with the headline lines taken out, else the rest
of the letter planned on its own), its **head** (left to right) and what lies **above** it (e and ai signs, anusvara,
reph). In the workspace the headline's lines are shaded; the **Headline** tool (▔, key L) makes a line headline, or not,
with a click. Where the headline ends partway along a line, put a **Node** there first. The marks are kept apart from the
letter's path (the fixes file's `headline`), so marking never unlinks a letter or replaces its path. The chip **Headline to
check** lists the letters whose headline was found short (under 60 % of their width) or not at all, until Looks right;
**Headline marked ▔** the ones marked by hand. When the headline is written is the hand's choice, below.

*How a font is found to have a headline* (`headline.py`), in two steps:

1. **A headline script.** Only letters of Devanagari, Bengali, Gurmukhi, Tirhuta, Syloti Nagri, Takri, Dogra, Sharada,
   Nandinagari and Siddham count (a fixed list, `HEAD`). A glyph's script is its character's, or, for a glyph without one,
   the scripts whose characters the font's substitutions turn into it (the same as the Scripts chips). A font with fewer
   than **8** such letters (`MIN_LETTERS`) is not looked at: Latin, Tamil or Tulu-Tigalari fonts never get a headline and
   cost nothing.
2. **Measured, not assumed.** In those letters, every piece of centreline within **15°** of horizontal (`FLAT`) is
   collected, weighted by its length; the commonest height of that ink (in bins a quarter of a stroke width tall, then
   refined) is the headline's height, with a tolerance of 0.75 stroke widths (`TOL`) or 3 × the spread of those heights,
   if wider. The font has a headline only if at least **half** of those letters (`SHARE` 0.5) run along that height for
   1.5 stroke widths or more; otherwise none, even in a Devanagari font (one drawn without a joined top line, say).

Then each such letter's lines along the band are its head lines (cut where a line runs flat along it for 2 stroke widths
and then leaves it), and the Headline tool, the shading, the hand's Headline choice and Headline to check appear in the
editor. Known limits: a script with a headline that is not on the list (Bhaiksuki, Soyombo…) is never measured; and the
50 % line is all or nothing for the font, so a font with a headline on only some letters gets none below it, while above
it, letters without one are simply left as they are.
**Print chart…** opens the groups as a chart to print. Saved with the fixes (`strokes`: the level, Alike, keep size, and
per level the names, merges and splits, each kept by a piece of the group, "glyph:stroke:piece").

The grid's **Scripts** chips show one script's glyphs (a glyph without a character of its own counts under the scripts
whose characters the font's substitutions turn into it; Common: digits and punctuation; Internal: glyphs no character
reaches); with All the grid is in sections by script, each one folding. Within each the letters come first in code order
(so vowels, then consonants, as Unicode orders the script), then signs, then digits and the rest, then glyphs without a
character in the font's order; each card is named by its character (GHA, VOWEL SIGN AA, small a; the glyph's name in its
tooltip). **Search** takes a glyph name (by its start, or anywhere from three letters), a character, a code
point (U+0B95, 0B95, 0x0B95, 2965), whole words of the Unicode name (letter ka; "ga" finds GA, not every TIGALARI letter),
a script, or a syllable typed in the font's script (the glyphs it shapes into; Latin in quotes); exact matches first. The
search box and the site kit's snippet fall back to the project's font, so a script the system has no font for shows.

**Try it ↗** (the font page's toolbar) opens a sample page for the font, `/try?project=ID&font=ID`: the
font as Export package makes it (saved pen paths, fixes and hands), your own text (remembered per font, or one
of the project's texts) written by the library's elements with the control panel, the ✎ pen, every letter with
a pen path, grouped by Unicode script (most letters first; then Common: digits and punctuation, private use, combining
marks). The sample line is in the font's own script: the one named in the font's name, else the largest other than
Latin, Greek and Cyrillic, else Latin. Save in the editor, then Reload font.

**Teach ↗** (beside Try it; also in the letter preview, for that letter) opens a copybook for the font,
`/teach?project=ID&font=ID[&text=…]`: one letter large in `<anulekha-teach>` (its plan, each pen stroke numbered where it
starts, a small ring where it turns up or down, on ruled lines, waiting for the reader), Play at the speed set, Next / ◀ one part at a time, ‹ › (or [ and ]) the letter before and
after, every letter below grouped by script (the letters Unicode names LETTER first, in code order, so a script's
alphabet runs in order), or any letter, syllable or short word typed in Write. Hand (Traced / Freehand), Speed (¼×–1×),
Size and Ruled lines are remembered per font in the browser, and the letter is in the address, so it can be linked.
**Sheet** (beside One letter) shows a list of letters as an `<anulekha-sheet>`: every letter of the script at first,
the list edited in Letters or by clicking letters below (in / out), with the snippet for a page of your own.
**Check** (each stroke / at the end) and **Strict** set how Trace checks; the letters' best stars show on the grid.

**On a page** (the elements): `<anulekha-font … hands="hands.json" presets>` offers hands (the
editor's Export hands file; `presets`: the library's Fluent, Careful, Unsteady, Measured too), and
`<anulekha-controls>` then has a hand menu beside the speed: Default, then **Traced** and **Freehand**. Picking a variant shows the text in the hand, still, in place of the font (the text stays
underneath for selecting and copying), drawn a few words at a time, those on screen first, with a
thin bar along the controls for how far it is (event `anulekha-show-progress`); a hand drawn once
comes back quickly. Writing in a variant draws the model's pen line and leaves the text in the hand.
The **outline** menu beside it: what shows faint under the pen and of the words to come: Font form (the
font's outline) or None, and with a hand variant also Hand (its own line); by default Font form for a
font-form hand, Hand for a variant. Both menus are the controls' own, in their colours. Defaults from
the page: `<anulekha-controls hand="Fluent" outline="auto|font|hand|off" speed="2">` (a hand the
reader picked before wins, remembered), and from script `controls.hand`, `.outline`, `.speed`;
`<anulekha-text outline>` sets a text's default too (`guide`, its older name, still works). The demo (`demo/`) has all of it, and Load hands…
for a file; `build_demo.py … --hands FILE` builds one in.

**What it is written on** (the **on** menu, `surface`): Page (the default: the page as it is), **Ruled paper**, **Palm
leaf**, **Papyrus**, **Vellum**, **Stone**. A surface is the page's choice, not the hand's: any hand writes on any of them.
`<anulekha-text surface="palm">` (or `surface` on the controls, the text's default unless it says its own; `.surface` from
script; the reader's pick in the menu wins). The surface is drawn behind the text (a generated texture, nothing to
download; the text does not move) and sets the text's colour.
- **Ruled paper**: under each line of text, the font's baseline (solid), the top of its body (dashed: x-height in Latin,
  the headline in Devanagari), and the usual top and bottom of the letters that rise above and fall below; redrawn when
  the text or its size changes. Blue-black ink.
- **Palm leaf**: the stylus cuts each word, pale; when the text is written, soot is rubbed over the leaf and wiped off,
  left to right, and the cuts turn black (as palm-leaf manuscripts of South India, Tulu-Tigalari and Grantha among them,
  were made).
- **Papyrus** and **Vellum**: wet ink. Each stroke is lighter towards its end as the pen runs dry, the pen pauses to dip
  again every so often (papyrus: after about 45 stroke widths of line, vellum 70), and ink pools where the pen is slow:
  where it sets down, turns and lifts (from the hand's own speed). Papyrus's ink feathers a little into the fibres. How
  full the pen is at a word's start is fixed for that word, so a text redrawn looks the same.
- **Stone**: each line is cut in, a groove lit from the top left, in steps (half a stroke width each, with chips flying),
  at half the speed.
On a palm leaf, papyrus, vellum or stone the letters stay as drawn when written (as `still="drawn"`), since they don't
look like the page's text.

**The tool that writes**: on text of 28 px or more, the pen's dot becomes the surface's tool: a pencil (ruled paper), an
iron stylus (palm leaf), a reed pen (papyrus), a quill (vellum; on a broad nib, held square to the nib's edge), a chisel and
mallet (stone: the mallet strikes at each cut). It is held as a right-handed writer holds it, leans a little the way it
moves, lifts between strokes and glides to the next word. With an ink on paper, that ink's tool (a ballpoint, a fountain
pen, a felt tip, a dip pen). `tool="dot"` on `<anulekha-text>` keeps the dot (the controls: untick **tool**);
`tool="pencil|ballpoint|fountain|marker|dippen|stylus|reed|quill|chisel"` picks any; `.tool` from script.

**Colours and inks**: every surface comes in colours of its own (`tint`, the on menu's Colour): paper (the page's own,
white, cream, aged, blue), ruled paper (white, cream, aged, blue), palm leaf (fresh, pale, dark), papyrus (natural, light,
dark), vellum (cream, white, purple), stone (grey, sandstone, granite, marble), or any `#rrggbb`. What it is written with
(`ink`, the **with** menu): on paper and ruled paper a pencil, a ballpoint, a fountain pen, a felt tip or a dip pen (paper
without an ink keeps the page's own text and colour; ruled paper's default is the pencil); the palm leaf's stylus, the
reed on papyrus, the quill on vellum, the chisel on stone. Each ink writes in its own way (a pencil's grain, a ballpoint's
blobs, a fountain pen's wet line, a dip pen running dry) and has its tool drawn writing. Its colour (`ink-color`, with ›
Colour): black, blue-black, blue, brown (iron gall), red, green, as the ink allows; on vellum also gold and silver, laid
on (raised and lit); on stone the cut alone, or painted red, black or gold; or any CSS colour. Purple vellum writes in gold
unless told otherwise. `<anulekha-text surface="vellum" tint="purple">`, `<anulekha-text ink="fountain"
ink-color="blue-black">`; from script `.tint`, `.ink`, `.inkColor`, and `.look` (all of it as drawn). The ink colours are
CSS custom properties on the text too (`color: var(--anulekha-ink-red)` for a heading in red). Text with an ink stays as
drawn when written.

**Saved hands**: Save as… keeps the current settings under a name of your own, beside the presets;
click one to use it, ✎ to rename, × to delete; Export hands / Import… move them between projects as
a file. Each tab has its own hands (a font-form hand keeps only its speed settings; a variant every
setting and `free: true`). A project has no Default of its own: a page picks its hand. "When strokes slow" is not part of a hand.
Saved in `anulekha.json` (`hands`).

**Two kinds of hand: Traced and Freehand** (called font form and hand variants in the code, the notes and older
versions). Traced: the pen follows the font's own line, only the speed changes. Freehand: a model of a moving hand draws
the letter itself, and every setting applies.

The settings are in five tabs (a Traced hand has only Speed), each value with its unit, typed or slid (click a value: Enter,
Esc, ↑ / ↓ a step, Shift ten), past the slider's range up to what is accepted:

| Tab | Setting (the model's term, where it is one) | What it does |
|---|---|---|
| **Speed** | Time per stroke (Tempo) | how long a stroke of 300 font units takes: higher is slower |
| | Pauses · Air time | between letters, syllables, words and lines · the pen lifted, moving to the next stroke |
| | Extra time for long strokes | how much more time a long stroke gets (0: all the same time; 1: the same speed) |
| | Slow down at turns over · Hesitation | Traced only: where the pen slows and starts a new movement (the drawing shows the turn) · each movement broken into pieces |
| | Headline | fonts with a headline only: written with each letter (as its path goes), after each letter (body, headline, then what lies above), after each word (the letters, then the word's headline in one stroke across them, then what lies above), or before each word (the headline first, the letters hung from it). Traced and Freehand |
| **Flow** | Flow at curves / corners / reversals / junctions / inflections | how early the next movement starts at each kind of join: high, the pen carries through and joins round; low, it slows, nearly stopping at corners (reversals, junctions and inflections follow curves or corners until set apart) |
| | Easing (σ) · Lag (μ) | how each movement ends (snappy ↔ gentle) · how long it lingers past its planned time; each can be set apart for the downward movements (the link) |
| | When strokes slow | run into the next (as in the model: slower strokes overlap more, joins round) or push later (they only slow the writing) |
| **Form** | Slant · Rotate · Roundness | the letter leans (a shear) · turns · its bends tighter or rounder |
| | Sharp corners at turns over | where a join stays a sharp corner |
| | Retrace loops · Loop style · Hooks | where the pen goes back over a line, a loop this many widths wide, crossed (as in a cursive l) or open (a hairpin) · stroke ends bend toward the next stroke |
| | Advanced: Smooth joins (fit) | how the model is fitted to the font: true to its line ↔ smooth joins |
| **Irregularity** | Variation · Shakiness · Landing error | every letter a little different · a small wobble at every join · after a pen lift the next stroke lands off its place (a hurried B like 13) |
| **Pen** | Nib (round / broad) · Nib width · Nib angle · Hairline | an even line, or a broad nib thin along it and thick across it |

The letter panel's overrides use the same tabs. The ranges are one table, `settings.json` in the package (the server's
check and the sliders): the slider covers the useful part (measured: the letter within about 1–1.5 stroke widths of the
font, the timing within about ×2), the accepted range a little beyond; each setting's tooltip says what it does and, for
the model's own, its name there (σ, μ, θ). A letter can also time some of its joins itself, as part of how it is
written, in every hand: in the workspace's speed profile (P) click a join's marker and pick Carry through, Short
pause or Full stop, or drag it (left: the next movement starts earlier, right: later). A pause goes by the hand's
Tempo, so a fast hand pauses briefly, and the letter keeps its shape. It is saved with the glyph's fix
(`"timing": [{"at": [x, y], "dir": degrees, "flow": f}]`), followed by its miniatures and by the letters written as
one with it, and travels in packages. The glyph window's **Movements** tab lists every movement's six values in
the model (t₀ from its stroke's start, D, μ, σ, θs, θe; hover a row to see it on the glyph and the speed
profile). In a hand variant each can be typed over, or stepped with ↑ ↓ (Shift: ×10), and is kept for that
letter in that hand (empty the box, or ↺, for the hand's own value). Only that number changes; later movements
without a t₀ of their own move along. After a new path the changes to its strokes are no longer used, and the tab
offers to remove them. Font form only shows the values: its line is the font's. Smooth joins sets how strictly two movements share their direction where they meet (against
following the font as closely as possible), Corners from the angle at which a join stays a corner. A plain pen line for now; other pens later.

## Status

The core and the writer are here, taken out of the
[Ikshu Tulu-Tigalari font](https://github.com/virtualvinodh/ikshu-tulu-tigalari), which uses this
package for its pen paths (its `ductus.json` came out byte-identical after the move). Ikshu keeps
its Tulu-Tigalari side: which glyphs, their names, how its glyphs are built from each other, the
texts its join check shapes. It has its own editor (`anulekha serve`, below) for any TTF / OTF / UFO.

```
pip install -e .          # numpy, scipy, fonttools  (pip install -e ".[ufo]" for UFOs: ufoLib2)
```

### The editor

```
anulekha serve [--port 8791]                       # projects in the browser
anulekha serve --native [PROJECTS_DIR] [--port 8791]   # projects in a folder, default ~/anulekha-projects
```

**Where the Python runs.** The editor's Python (the analysis, and the server's handling of projects, fixes and
packages) runs in the browser, in Pyodide (Python compiled to WebAssembly, with numpy, scipy and fontTools): the
server only serves the pages. The first start downloads Pyodide once (about 30 MB, into
`~/.cache/anulekha/pyodide-VERSION`, or `$ANULEKHA_PYODIDE`), each file checked against its checksum; after that
nothing comes from the internet. Opening the editor starts it (about 3 s); Compute shares the letters out over
workers of its own (a worker per core but one, at most 8). It needs a browser with WebAssembly JSPI: Chrome or Edge 137+,
Firefox 153+, Safari 27+. **`--native`** runs the Python in the server instead, as before: Compute is about three times faster
(Noto Sans Telugu Thin, 844 glyphs: 6 s against 24 s), and for a browser too old to run it. Both work out the same pen
paths (letters whose guesses cost exactly the same may come in another order).

**Where the projects are kept.** In the browser: its own database (IndexedDB), one for each browser and each address
(`http://127.0.0.1:8791` and `http://localhost:8791` are two, and so is another port), kept across visits; every save is
written whole or not at all. Another browser starts empty, and clearing the site's data removes them. A card's **Download** saves a project as one file, `NAME.anulekha-project` (a zip: the
font, anulekha.json, fixes, texts, categories, and the pen paths, so it opens without computing; not histories or
caches; each file's time kept); drop it on **New** (here, in another browser, with `--native`) to have it as a new
project, numbered if the name is taken. With `--native`: a folder, `~/anulekha-projects` or the one given; the two don't
see each other's projects.

**One editor tab at a time.** Two tabs editing the same projects would overwrite each other's work, so a second tab of
the editor asks first. **Use this tab** there: the other tab saves what it has and stops (it says so, with its own Use
this tab to come back). Try it and Teach can be open beside the editor: they only read, and offer to reload when the
editor saves.

**Kept in the browser.** The first visit downloads the Python (about 37 MB); the browser then keeps it, with the pages
(a service worker), so later visits start without downloading it again, and the editor, Try it, Teach and the help work
offline. A new version of the pages shows at the next load; a new Python bundle replaces the copy kept.

**Without a server.** `python3 scripts/build_site.py OUT` makes the same editor as a folder of static files (about
37 MB) for any web host, github.io among them, the projects kept in the browser as above.

Open http://127.0.0.1:8791/. The start page writes Anulekha's name (click it: the hand draws it) and lists the
fonts, each card with the first letters of the font's own script, written on hover in the library's Default hand (at 3×).
**New**: choose or drop a `.ttf`, an `.otf`, or a `.zip` of a `.ufo` on the start page: it is opened, its glyph grid at once
(outlines, the characters they map to). Each font is a **project** of its own (a folder of the projects holding the
font, its pen paths, your fixes, hands, writing habits and texts), named by the font's own name (family and style from its
name table; a second of the same name gets a number). A card's **Rename** changes the name shown (the folder and links stay);
**Remove** moves the folder aside to `.removed/` (with `--native`, move it back to have it again). **Download** saves
the project as one file; **New** takes such a file back. **Compute pen
paths** analyses every glyph in parallel with a progress bar (Ikshu's 1,500 glyphs: about 15 s; again after a change: only
what changed). **Update font…** (on the font page, or dropping a font of the same file name on the start page and choosing
Update) takes a new version of the font: its file replaces the old one (kept in the project's history), the
letters are compared by outline, and Compute redoes only the changed and new ones. Your fixes on changed letters are
carried over by where their lines run, so a letter moved, resized or slightly redrawn keeps its path; where a path no
longer fits, the letter goes back to its guess, its old fix is kept aside, and it is listed under the category "Update: to
check" ("New or changed in the update" lists them all). Fixes of glyphs no longer in the font are kept aside too. The cards then
show each glyph's path and start, `?` on the ones worth a look. The toolbar has **↶ Undo / ↷ Redo** for the whole page
(⌘Z / ⇧⌘Z outside the workspace: paths, links, Looks right marks, the last change first, named in the tooltip) and
**Settled n / total** (letters marked Looks right, fixed, or linked without a problem; a click lists the others, also the
category **Not settled**). **Leave out**: glyphs you don't want traced (unused alternates, internal pieces, a glyph the
analysis can't make sense of): **Leave out of the tracing** in the letter panel (one letter, or Leave out (n) for a
selection), or **Leave out all n** beside the Scripts chips with one script picked (Internal: the glyphs no character
reaches). They are not analysed at Compute, not in the package (a page shows such a letter when the pen gets there,
without writing it), not offered or followed as miniatures, composites or derived bases; their fixes and links stay in
the fixes file for when they are back. The grid hides them; the category **Left out** shows them, dimmed, with **Bring
back** (one, a selection, or the script's all); undo covers both. A glyph brought back that was analysed before is back
at once; one never analysed needs Compute. After a letter's path changes (or on opening a font whose fixed letters have them), its
accented forms not linked yet are offered in a bar: **Apply** writes them as the letter, then the accent (derived links),
Not now, Never. Drag a letter onto another card to make it **derived** from that one (ā onto a: written as a, then
what is added; several selected: each of them; the card says what a drop will do, or why it can't; Undo in the
message). Cards `?` on the ones worth a look. After your categories, past a "|", come the **automatic
categories**: **Hand-fixed ✎**, **Own settings** (letters with settings of their own in a hand), **Empty**, **To be
reviewed** (the guess may be wrong, or the headline was found only in part,
and the letter is not yet marked Looks right or fixed), and while they have letters New or changed in the update,
Update: to check, Selected, Left out. One category is shown at a time; All shows every glyph. Hovering a card shows which way its pen goes (an arrow on every edge it walks) and
where each stroke starts (numbered), and plays it in the current hand. With a hand variant, every
card in view shows the letter as that hand draws it (drawn a few at a time, again whenever a setting
changes), so a change shows across the whole grid. **Grid ▾** (beside the search) holds how the grid
shows them: Size; on hover, Play it, its speed (½×–8×), Keep playing, Arrows and start dots; on the
cards, Pen path (font form) and Hand forms (hand variants); **Advanced** (also in the workspace's View): the guesses' costs
in numbers, the edge and node ids, speeds in units per second (off: words, and none of these). Kept in the browser, not the project. The **Handwriting** sits above the grid (Hide folds it to one
line: the kind of hand, which hand, how many letters have their own settings). A click on a glyph
shows it beside the grid, written at once in the hand being edited (traced: the font's own shape, inked as the pen goes;
freehand: the hand's own line; Play again, its speed profile). **✎ Draw over the letter to override its ductus** under
it: draw the letter's strokes over it, from where the pen starts, the way it goes, lifting where it lifts; once every
line is written it becomes the letter's path (or the guess it matches), with Undo (Undo stroke while drawing, Esc
cancels). Two tabs: **Ductus** (first: its fix in chips and its guesses as small drawings; a click picks one and writes it
in the preview) and **Hand**: what the letter overrides in the hand being edited (its value beside the hand's), and
**Override for this letter** (with several selected: these n letters): the Handwriting panel then changes that letter
alone ("Overriding …", Done or Esc to go back to the hand; picking another letter moves the override to it; an override
is bold, ↺ gives it the hand's again; kept with that hand, so each hand has its own). **Copy** there (or ⌘C on the grid) takes a letter's own settings and its changed
movements in this hand; **Paste** (⌘V) puts them on the letter picked or on every selected one: its settings in place of
theirs, its movements only onto a stroke drawn the same (an alternate drawn alike), saying how many carried; Undo paste.
**Several letters**: select them on the grid (⌘-click, Shift-click; the letter picked joins in) and the panel is for all
of them: Hand sets a setting in all (≠ marks one that differs between them; ↺ and Clear the overrides act on all),
Ductus shows them small (a click plays one) with Revert to Auto, Mark reviewed and Follow (miniatures with a path of
their own) for all at once. A double-click (or Enter, or Workspace ↗) opens the **glyph workspace** in place of the grid (its address,
`#/p/…/f/…/g/NAME`, reopens it; Back returns to the grid): the canvas always fits the glyph; a bar
with the list being walked ("Worth a look 12 / 393", ← →; the grid's list as it was when the workspace opened, kept
while it is open and over a reload), Play and its speed, Undo / Redo (one
history per glyph: strokes, guesses, splits, centreline edits), View (Advanced; with it, edge ids and node ids; the speed
profile) and "?" (the rules); tools down the side: **Trace** (the default: draw
it as written, fitted onto the centreline; double-click the line to split it), **Split** (a tap where the pen lifts: the
letter is planned again around the lift, so the guesses change; at a junction the lines carrying straight on stay one
stroke and the others come off, a tap on a line just by a junction takes that line off it; a ◆ again takes it away),
**Move** (Shift-drag a junction: pulled apart, a new node joined back by a short line, the lines on the side
dragged towards going with it; then a click on a line by the two nodes moves it to the other one; kept as
`{"op": "pull", "at", "to", "lines": [a point on each line that goes]}`), **Merge**, **Delete** (a node, or a line
clicked away from its nodes: that line alone, `{"op": "delete", "at", "line": true}`), **Corner** (make a turn sharp, mark a junction sharp, or undo a corner), **Node** (O: a
place on the line where the pen may start, end or turn back over the line, a retrace, without lifting; trace the letter
through it; click it again to take it away), **Start here** (A, ▶: where the pen starts the letter: it is planned
again with every guess starting there, at the nearest place a stroke can start (an end, a junction, a loop's node);
a mark where none can (a corner partway along a line) starts at the nearest one that can, and says so; the letter's
other pieces of ink come after; click the mark again to take it away; a miniature following the letter takes it along;
kept in the fix as `{"op": "start", "at": [x, y]}`), **Line** (B: the centreline as B-splines; every line's control points
show: stored where the line is one (Writing habits › Lines: Spline, an edit here, or **Spline all**, offered when no line
is picked), else fitted to it within 0.15 stroke widths; drag a control point of any line and the line changes only along
the stretch that point governs (a line of few points: most of it; the rest keeps its own points); drag a node to move it;
click a line to pick it, then drag the line to bend it, its ends staying on their nodes; − / + for fewer or more points,
2 being a straight line (the line becomes that spline); **Straighten** and **Smooth** act on the whole line, or, after a Shift-click at a
second place, on the part between; click a node and Shift-click another (and nodes between, to choose the way):
**Straighten** makes the lines from the first to the last one straight line, the nodes between going (the lines become
one; a traced path is rewritten over it) or, where other lines meet them, moving onto it with those lines following; the
lines keep their ids, so a traced or picked path stays; it stays on until Esc,
and says so when a line strays outside the ink, where a traced hand would uncover the outline late); one status line under the canvas; on the right the character's name (GHA; the glyph's name, u11395, small beside it) and
character, chips for its state (Auto, Guess #2, Traced, splits, centreline edited, and the analysis's flags in words:
"two ways almost equally good", "two lines joined where they cross", "a closed loop: where it starts is a guess"), **Ductus** at the top
(always shown, below), and under it three tabs, **Traced**, **Freehand** and **Movements** (its movements, above; the first
two: the Handwriting panel overriding this letter in the hand of that kind, every change the letter's alone; picking one
shows the canvas that way, the font traced or the hand's own form). With the Trace tool (✎, the tool at rest) the canvas says what it does: draw over the letter to override its
ductus; with a hand
variant the letter is shown as the hand draws it, at rest (hidden while it plays, back after; redrawn when the hand
changes); hovering a guess plays it (the letter panel's guesses too),
the guesses as small drawings (where each stroke starts, which way it goes, what is walked twice,
dashed; S / M / L sets their size, and from M each says how it differs from the best ("stroke 2 the other way",
"starts bottom left", "strokes in another order"); **Compare all ⊞** shows them all large in place of the canvas; under each **best**, **as good** (within the habits' close margin of the best) or **worse**, the cost itself
with Advanced; hover shows one on the canvas; click or 1–9 picks; a path that is none of them, traced,
typed or followed from a bigger glyph, comes first as its own card, **Traced** / **Typed** / **↳ glyph**, and stays
there after a guess is picked, as "(before)", a click bringing it back, until the page is reloaded), under them **the path as text**
(always the path the canvas shows, a hovered guess dimmed: `e1- e5- e5+ e1+ | e4+ e2+`, the lines in the order written,
`+` along a line, `-` against it, `|` a pen lift; type over it: the line ids show on the canvas, the one at the caret
marked, what is typed is checked and drawn as you go, Enter or leaving the box applies it as the glyph's fix, one undo step;
Esc puts it back; a line that starts away from where the pen is: "The pen can't jump to e6+ without lifting", both
places ringed on the canvas, the pen's solid, the line's dashed), Revert to Auto, **✓ Looks right** (Enter: marks the glyph reviewed and stays;
the button turns into **Next: NAME ›**, and Enter again goes on; Undo in the status line unmarks it; the grid's "To be reviewed" lists those worth a look that are neither reviewed nor fixed; saved with the fixes as `reviewed`) and the save status (Saved ✓; ⌘S saves at once). Keys: T S V M X C tools (Shift keeps
one), Space play, Esc (back to Trace, drop an unfinished trace, then to the grid), ⌘Z / ⇧⌘Z.
**Skeleton** (the Move, Merge, Delete tools; each acts once, then it is Trace again, unless kept;
the canvas is framed and a pill names the tool): Delete a node (an end takes its spur, a
junction all its edges, a dot the dot), Merge two (a crossing found as two junctions: halfway; an
end with a junction: the corner goes to the end; a gap between two ends), Move one (drag it; its
edges bend near it; dropped on another node, the two merge there). Where an edit leaves two edges
meeting at a turn (45° or more) the node stays, a corner; a smooth run-on becomes one edge. The
status line names the edges an edit took away or made. The edits are part of the glyph's fix (`"graph": [{"op": "delete" | "merge" |
"move", "at": [x, y], "with" | "to": [x, y]}]`, nodes named by where they are), applied to the
centreline as found before split points and the choice of path, and the glyph is ranked again; a
traced path or picked guess named the old edges, so an edit takes it back to guess #1 (split points
stay). The card shows ✎⋔ for a glyph with skeleton edits.
**Dots** (a full stop, the dot of i or !, a colon, an ellipsis, a nukta, the dots of a dotted circle)
are written as taps: the pen comes down at the dot's centre and the ink grows to its size in one
short pulse (`DOT_TIME` × a short movement's time, about 0.1 s). They come after the strokes of
their glyph, several of them in reading order, dots set round a centre going round it from the
top. Before, such glyphs had no pen path and a dot within a glyph was left out.
**Fixes save by themselves**: a second after the last change (and at once on leaving a letter, the font or the
page; ⌘S, or a click on the status, at once too) they are written to `fixes/<font>.json` in the project and applied.
The status beside Try it ↗ (and at the foot of the workspace) says Saving… / Saved ✓, or **Not saved · Retry** with the
reason (it tries again after the next change). Before the file changes, its earlier version is kept in
`fixes/history/<font>/` (a copy at most every ten minutes, the latest 50). **History…** (beside the status) lists them,
newest first, each with what differs from now (which letters, Reviewed marks, miniature links, Written as one), and
**Restore** puts one back; what there is now is kept as a version first, so a restore is undone the same way. Undo in the workspace works as before, for the session. Saved this way: each letter's path (guess, trace, typed
path, split points, skeleton edits, timed joins), Reviewed marks, miniature links, and Written as one's signs and
syllables (Compute builds them). When a bigger glyph changes and a miniature of it keeps a path of its own, the status
says so, with **Apply to it too** and **Keep**. Saved at once as before: the Handwriting, saved hands, categories,
texts. Explicit: Writing habits (Apply recomputes the font), Compute, Save to ‹hand›.

Every card is drawn at one scale (the frame spans the font's 5th–95th percentile of glyph bottoms
and tops, with the baseline drawn), so a subscript or a below-base form stays small and low next to
a full letter; Size enlarges them all together. A glyph too big for the frame is shown whole, smaller.

**Categories** are your own groups of a font's glyphs; every glyph is in All, and a glyph can be in
several. Select glyphs (Cmd/Ctrl-click one more, Shift-click a run, Cmd/Ctrl-A all shown, Esc clears)
and drag them onto a category's name, or onto **+ New category** to start one with them. The bar
also offers Add to…, Take out of (in a category), ✎ rename and × delete (the glyphs stay in the
font). Saved at once in `categories/<font>.json`.

```
<project>/anulekha.json        name, fonts, profile (writing direction, cost weights)
<project>/fonts/               the fonts as dropped (a UFO unzipped)
<project>/fixes/<font>.json    hand fixes and what is written as one: {"version": 1, "ductus": {glyph or unit: fix},
                               "joins": {mark: {"except": [...]}}, "together": [...], "apart": [...], "paths": {syllable: fix}}
<project>/categories/<font>.json  {"version": 1, "categories": [{"name", "glyphs": [...]}]}
<project>/build/<font>/        glyphs.json (the grid), ductus.json (the paths), cache.json
```

**Writing habits** (the button beside Compute, for the whole project; a new project's habits follow its font's script:
Latin lifts the pen readily, other scripts never by choice, and the message after Compute names them): writing direction (left →
right or right → left, top → bottom or bottom → top), the three weights of the cost, how many
guesses to keep, **Lift the pen** (Never, the thesis's walk, which goes back over a line where the centreline
branches; Rarely, Sometimes, Readily: a lift costs 0.16, 0.12, 0.08, and the pen's way through the air a quarter of
its length, so the pen lifts where that is cheaper than going back), **Lines** (As found; **Spline**: every line of the
centreline refitted as a B-spline with as few control points as stay within 0.15 stroke widths of it, a line that close
to straight made straight, as the thesis lays a spline over the skeleton: thinning's small wobbles go, curves stay;
**Spline, loose**: within 0.3; the guesses are ranked on the fitted lines, so near-ties can change; the control points
are kept, so the Line tool shows exactly those; one glyph: the Line tool's Spline all; one line: the Line tool), **Default Latin ductus** (Off,
Ball-and-stick, Continuous: A–Z, a–z, 0–9 and their accented forms written as children are taught, that order of
strokes made guess #1 and marked "as taught" wherever the font's letter allows it; a letter it can't be matched to keeps
the cost's order and is marked Worth a look, "not as taught", with its taught order drawn dashed in the workspace to
trace over; Looks right takes it off the list), **Ductus from another font** (None, or A font…: another project's
font's letters as the model, in any script, each letter here written as it is written there, "as model"; matched by
character, else an accented letter's base, else by what the two fonts write with the glyph, else the same glyph name;
**checked letters only** (the default) takes only its letters marked Looks right or fixed by hand: an earlier version of
the font, or a font you have checked, carries its ductus over; both can be on: where the other font has a letter it
comes first, the Latin ductus where it hasn't or can't be matched), an Indic and a Latin preset (Latin: lifts
readily, the default Latin ductus ball-and-stick; a font picked as the model stays), and a link to "How the order is worked out" (the How it works page's Finding the order tab: the cost, every habit, and shapes to try them on). The glyph window shows each guess's
cost and its three parts, and **Preview with the panel's settings** re-ranks the open glyph before
anything is applied. **Apply** recomputes the font; a fix naming a guess ("#2") is first kept as
the path it stands for.

*How a glyph without a character finds its counterpart in the model font.* Glyph names differ from font to font (Noto
Sans Telugu's `kivoweltelu` is another font's `ka_i` or `tlKI`), so both fonts write the same text with HarfBuzz, for
each script they share: every letter alone, each consonant with each sign (vowel signs, virama, nukta…), every consonant
+ virama + consonant, alone and with each sign (Telugu: about 34,000 syllables, 0.2 s). Where both write a syllable in
as many glyphs, the glyphs are paired place by place, and each glyph takes the model glyph it stood beside in at least
60 % of its syllables. Then again three times with the pairs already sure taken out of both first, so a syllable whose
glyphs the two fonts put in another order (a vowel sign before or after a subscript), or cut differently, pairs what is
left. A vote counts only where the two glyphs could write the same thing: the characters in every syllable one is in
are among the other's (so Kohinoor's కు, one glyph, is not paired with Noto's క్ష just because క్షు is two glyphs in
both). An alternate never reached (`X.spacing`) takes X's pair. Kept in `build/<font>/pairs.json` while both font files
are the same. Not paired: a glyph one font writes as one and the other as two (Kohinoor's కై as one, Noto's as two),
and a glyph standing for several of the other's (one ra-subscript for Noto's per-consonant ones).

**Written as one** (a tab beside Glyphs): signs that GPOS hangs on a letter (GDEF marks) written in
one go with it where their centrelines touch. Add **texts** to the project (paste, or drop a
`.txt`: a passage, a word list, syllables): only the syllables in them are checked. Switch a sign
on to join it to every letter it touches, untick a letter to leave it out; list syllables to write
as one or keep separate. The joined units get their own cards and open in the same window. Needs
`pip install -e ".[joins]"` (uharfbuzz; for a UFO also ufo2ft, which compiles it to get its GPOS).

```
<project>/texts/*.txt          what the join check reads (for every font in the project)
```

Not yet in the editor: "built from" start hints.

```python
from fontTools.ttLib import TTFont
from anulekha import analyse, finalize, IDENT, INDIC

font = TTFont("Font.ttf")
res = analyse(font.getGlyphSet(), "ka", [("ka", IDENT)], hint=None, profile=INDIC)
chosen, strokes, flags = finalize(res, fix=None, profile=INDIC)
```

| Module | What |
|---|---|
| `anulekha.geometry` | outline → raster → skeleton → centreline graph (nodes, edges, stroke width; dots: a piece of ink with no centreline, or one shorter than a stroke width, round enough, is a dot, a tiny edge carrying its radius); affine transforms |
| `anulekha.paths` | every walk of the graph (Euler walks + retraces), ranked by the thesis cost, top guesses; hand fixes; up/down segmentation |
| `anulekha.graph` | split points (pen lifts), joining two glyphs' centrelines where they touch, and the centreline edited by hand (`edit`: delete, merge, move nodes) |
| `anulekha.compact` | the compact format a page loads |
| `anulekha.profile` | a script's writing habits: direction (`ltr` / `rtl`, `ttb` / `btt`), cost weights, guesses kept, pen lifts; presets `INDIC`, `LATIN` |
| `writer.js` (`anulekha.writer_js()`) | writes text stroke by stroke in a web page with HarfBuzz and the font: `Anulekha.create({data, harfbuzz, script})` |
| `elements.js` (with the writer in `writer_js()`) | the same as custom elements: `<anulekha-font>`, `<anulekha-text>`, `<anulekha-controls>` (below) |
| `page_data(font, ductus)` | what the writer loads for one font (by glyph id) |
| `anulekha.fontfile`, `anulekha.build`, `anulekha.units`, `anulekha.server`, `app/` | the editor: reading TTF / OTF / UFO, Compute, written as one, fixes, the local app |

In a page:

```html
<anulekha-font name="f" data="data.json" src="MyFont.ttf" harfbuzz="harfbuzzjs/index.mjs" family="MyFont"></anulekha-font>
<anulekha-controls for="t"></anulekha-controls>          <!-- [▶ Write | 1× | ✎] -->
<anulekha-text id="t" pen exclude="h2">…any content in the font…</anulekha-text>
<script src="writer.js"></script><script src="elements.js"></script>
```

Write writes the text where it stands (click a word to jump there); with the ✎ pen, a click on a
syllable opens a card with it large, written at once at half speed with its plan (as `<anulekha-teach>` below; Esc or a click
outside closes it). `hide` on the controls leaves parts out: `hide="settings"` shows only Write; or name them, from hand,
outline, surface, ink, colors, tool, speed, pen (`hide="surface ink colors"`); what the page set on the text still applies.
Beside the on and with menus, two colour boxes take any colour: the background (the surface's tint)
and the pen (the ink's colour; on the page's own ink the text's colour); the **tool** checkbox shows the ink's tool writing
(ticked by default) or a dot. Keys W and E; theme with `--anulekha-controls-bg` / `-fg` (the card: `--anulekha-card-bg` / `-fg`).
`write=".line"` on `<anulekha-text>`: Write writes only what the selector picks (the site kit's sample line).

Without controls, an `<anulekha-text>` can write by itself: `autoplay` (once the font is ready and the text is on screen),
`loop` (again and again; `loop="2500"`: the pause in ms, default 2000), `speed="2"` (its own speed, ½ to 8, else the
controls'). Readers who ask for reduced motion see the text still.

```html
<anulekha-text autoplay loop="2500" speed="2" style="font-family: 'MyFont'">Your text</anulekha-text>
```

**Teach** (`<anulekha-teach>`, a letter as a copybook teaches it):

```html
<anulekha-teach size="12rem">அ</anulekha-teach>        <!-- or text="அ"; font="name" picks the anulekha-font -->
```

It shows the letter (or syllable) large, with its plan, over ruled lines (ascender, letter height, baseline, descender;
the letter height measured on the font's letters of the same script). Each stroke is taken in its parts (where the pen
turns from going down to going up: the up and down strokes of the ductus), and each pen stroke (from touching down to lifting) has a hollow ring with its number on the line where it starts, each
later part of it a small ring without one, and every part a chevron on the line after it, pointing the way to go; a dotted
line shows each pen lift. Strokes are numbered through the syllable (ghe: 1 for gha, 2 for the sign).
It waits. **▶ Play** writes it following the numbers, at an even teaching pace (the hand's strokes and shape, but each
stroke at the hand's average speed, easing only at its ends and a little where a part starts, and a quick glide for each
pen lift: the hand's own rhythm, slowed down, looked stop-go): the ring of the part being written fills, and fades once the part
is written (Pause stops at the end of that part, then Write the rest). **Next ▶** (Space or →) writes one part at a time,
the next one's ring dark; **◀** (←) takes one back; **↺** shows the plan again. Written, it stays with its numbers. A counter
says how many ("1 stroke · 8 parts") and where it is ("Next: part 3 of 8", "stroke 2 of 2 · part 9 of 13"), read out by
screen readers. Attributes: `size` (any CSS length, default 12rem),
`speed` (default 0.5), `lines="off"` (no ruled lines), `autoplay` (plays once when ready), `font`. Events `anulekha-step`, `anulekha-end`. It writes in the font's current hand, Traced or Freehand.
**✎ Trace** (under every `<anulekha-teach>`, so in sheets, the pen's card and the Teach page): the learner writes over
the faint letter with a finger, pen or mouse. Each line is matched against the strokes still to write: which stroke it
is (order), which way it goes (direction), where it starts, how close it keeps, and whether the pen lifted where
it should (a lift where a stroke's parts meet, at a turn, is fine). With `check` unset (each stroke) a wrong line is
shown in red, the right stroke is drawn along, and the learner writes it again; `check="end"` lets the learner finish
and shows every mistake at the end. `strict` keeps lines closer (about 0.8 stroke widths instead of 1.5, or 3.5 % of the letter's size instead of 7 %). At the end:
up to three stars (three: order, direction, starts and lifts right and shape at least 75 %), each check with ✓ or ✗,
the shape in per cent (the learner's letter against the font's as forms: where, how large and a little tilted it was
written do not count; 100 % within about 2 % of the letter's size, nothing from 15 %), on the line or beside it (shown,
not counted in the stars), how smooth the writing was (how often the pen slowed and sped up again, against the parts of the
letter), and the learner's letter beside the font's, at one scale. Again (↺) starts over, Close (✕, Esc) goes back to the
lesson. The best stars per letter are kept in the browser (`Anulekha.practiceMarks(font)`) and shown beside the count at
rest; the event `anulekha-practice` carries the marks. Theme: `--anulekha-wrong`.

**✍ Copy** (beside ✎ Trace): an empty space opens beside the letter, on the same ruled lines, and the learner writes the
letter there, following the numbers. ↶ Undo takes back the last line, ✓ Done shows the two side by side, the letter on the
left and the learner's on the right, each line numbered where it starts (the font's by stroke, the learner's in the
order written), and writes both again, one after the other (▶ Watch both): first the letter, its strokes in order at an
even pace, then the learner's lines at their own pace. **Nothing is
marked**: a learner's own form of a letter can be right and still differ from the font's, and in many scripts letters
differ in details a shape comparison can't judge, so the comparison is left to the learner or a teacher. The event
`anulekha-copy` carries the text and the lines (`[[x, y, ms], ...]` each, in the space's pixels).

**A sheet of letters**: `<anulekha-sheet font="f" letters="அ ஆ இ ஈ"></anulekha-sheet>` lays out each letter of the list
(apart by spaces, so syllables too: `letters="கா கி கீ"`; without spaces, one per character) in its own `<anulekha-teach>`,
side by side and wrapping: each shows its plan and has its own small bar (▶, ◀, Next ▶, ↺, the count under it); one
plays at a time. `size` (default 9rem), `speed`, `lines="off"` go to every letter; `.letters = [...]` changes the list.
Theme: `--anulekha-sheet-gap`, `--anulekha-sheet-bg`, `--anulekha-sheet-line`. One `<anulekha-teach compact>` has the small bar too.

In Try it a click on a letter in the grid opens it so; the editor's **Teach ↗** opens the Teach page (above); from a script, `Anulekha.teach(text, {at, font})` opens the card.

See `demo/` (`python3 demo/build_demo.py FONT DUCTUS_JSON`, then serve the repository and open `/demo/`).
The Ikshu Tulu-Tigalari test page uses these elements for all its Write rows and its pen.

### The playground

`/playground` (linked from the start page and the Handwriting panel; `app/playground.html`, which also works as a
static page beside `writer.js`) writes simple shapes with any settings, so you can see what each setting does without a
font in the way: lines (horizontal, down, up, diagonal, a short and a long one), curves (semicircle, circle, S, spiral,
a loop crossing itself), corners (a shallow bend, obtuse, right, sharp and acute angles, a hairpin, a zigzag), closed
shapes (triangle, square, rectangle, D), retraces and junctions (a T and an inverted T each with a retrace, a line with a
retrace, a plus) and pen lifts and dots (equals, a dot, a stroke and a dot). Each row says which settings it shows. The
shapes are drawn as letters are (lines, the pen's path over them, corners from a turn of 75°), at one scale, a stroke
70 units wide. **Your own shape**: Draw, then draw on the card (mouse, pen or finger; lift between strokes); each stroke
is smoothed and cut at its sharp turns, as a letter's line would be; kept in the browser.

Beside them the hand's settings, as in the editor (Font form / Hand variant, presets, the same groups). Every shape
redraws as you move a slider: the ideal line faint underneath and its centre dashed on top with a ring where the pen
starts (Ideal line), a ring where each movement starts (Movements), the pen's speed under it with a tick at each
movement, and its time, number of movements and, in a hand variant, how far it strays from the ideal line at its worst,
in stroke widths. Hover a shape (or Enter) to write it; Play all writes them all; Keep playing; ¼× to 4×; Size.
**Save as a hand file** downloads the settings as a hands file for the editor's Handwriting › Import….

### Getting started

`/help` (the editor's **Help ↗**, top right; `app/help.html`): from a font to a page in six steps, the marks on a letter's
card, and the editor's own words, each with what it is for. Its pictures are made by `scripts/make_help_shots.py` from the
banner project.

### How the pen moves (an explainer)

`/motion` (from the start page, the Handwriting panel's "How it works ↗" and the playground; `app/motion.html`)
explains the motion with live figures drawn by the library, in five tabs (each has its own address, e.g. `/motion#font`):
**Ductus** (a B written in three ductus, the same hands giving each its own variants, and how a letter is written in
overlapping movements), **Modelling handwriting** (the B with the six basic settings, and each alone, low and high),
**From font to handwriting** (font form and hand variants side by side, and where movements start in each), **All
settings** (every setting with its own example, grouped as in the Handwriting panel, each with a folded How; changing them
for one letter or one movement) and **The mathematics** (one movement as a lognormal speed pulse, the six numbers of each
movement, each overridable as in the Movements tab, how Anulekha chooses them, our μ and the model's μ, longer strokes).

## Planned

1. **Profile**: retrace policy, one pen stroke or several, the order of pen strokes, the
   direction of closed loops; more presets.
2. **Inputs**: TTF / OTF / UFO; every glyph with an outline; start hints from components and
   shaping; text for the join check from the font's own characters and any text given.
3. **The editor, next**: "built from" start hints from components. Further ideas: [NOTES](NOTES.md), Open items.

Works best for monoline or low-contrast designs. High-contrast serif and broad-nib / brush
designs, and cursive joining by attachment, are out of scope at first.

## Background

The method follows chapter 3 of Vinodh Rajan Sampath, *Quantifying Scribal Behavior: A Novel
Approach to Digital Paleography*, PhD thesis, University of St Andrews, 2016
(hdl.handle.net/10023/9429): graph-based trajectory recovery after Jäger (1996), Euler paths
ranked by length, curvature and direction, with per-script weights and direction heuristics.
