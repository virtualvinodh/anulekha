/* Anulekha elements: the writer (writer.js, load it first) as three custom elements.
   Copyright (C) 2026 Vinodh Rajan Sampath. Free software under the GNU GPL, version 3 or later
   (SPDX-License-Identifier: GPL-3.0-or-later); see LICENSE. No warranty.

     <anulekha-font name="f" data="#json-script-id | url" script="\u{11380}-\u{113FF}" family="MyFont"
                    src="MyFont.ttf" harfbuzz="harfbuzzjs/index.mjs"></anulekha-font>
         once per font: the compact data (anulekha.page_data, inline in a JSON <script> or a URL),
         the script's characters (or the data's "script"), the CSS font family the page shows the text in (only text in it is
         written). HarfBuzz: either set the element's `harfbuzz` property to a function returning a
         Promise of {hb, font} (a page that already loads HarfBuzz), or give src (the font file)
         and harfbuzz (harfbuzzjs's index.mjs) and the element loads them.
         hands="hands.json | #json-script-id": hands to offer (the editor's Export hands file, or a
         list of {name, settings}); presets: offer the library's ready-made hands too. hand="NAME":
         the hand the page writes in (any hand on offer; default: Default; the controls' hand
         attribute does the same, and a reader's own pick wins). Script: .hands (the list), .hand
         (the one in use, by name), .setHand(name). Two kinds of hand: Traced (font form: it traces
         the font; only its speed, pen lifts, pauses and cuts apply) and Freehand (hand variants,
         settings with free: true: the model draws the letters, and the texts are shown in the hand,
         drawn a few words at a time). Always on offer: the library's own of each kind, "Default"
         (traced) and "Default freehand". .variant (the hand in use is one), .fontForm (a variant shown in the
         font's form anyway), .free (the letters drawn by the hand: variant and not fontForm).
     <anulekha-font name="f" package="Ikshu.anulekha | #script-id" register="Ikshu" harfbuzz="…/index.mjs">
         or all of it from one package (anulekha package / the editor's Export package: a zip of the
         font, its pen paths and hands); #script-id: the zip, base64,
         inside the page (a page opened from disk cannot fetch). The library unzips it itself.
         register: the CSS family to register the package's font as (for the page's text).
         .fontBytes(): the font file's bytes (for a page running its own HarfBuzz).

     <anulekha-text font="f" pen write="selector" exclude="selector" unit="selector" pen-exclude="selector" outline="font|hand|off" surface="palm">
         …any content…
     </anulekha-text>
         an area that can be written. Write writes it where it stands (the words to come faint, each
         drawn over in turn; a click on a word jumps the pen there). write: only this part of it
         (querySelector inside, evaluated each time, e.g. ":scope > .tab.active"); exclude: parts
         never written; unit: what a word may not cross. With pen, the ✎ pen works anywhere in it:
         the syllable under the pointer is highlighted, a click opens it large in a card, as
         <anulekha-teach autoplay> (written at once, numbered; Esc or a click outside closes it);
         pen-exclude: parts the pen ignores. font: an anulekha-font's name (default: the first).
         outline: what shows faint under the pen and of the words to come: font (the font's outline,
         the default), hand (a hand variant's own line) or off. With a hand variant the text is
         shown in the hand, still (.shown, .showHand(on), .progress while it is being drawn).
         still="drawn": in font form too, the letters stay as the pen drew them when the writing ends
         (the text underneath, invisible), instead of the page's own text coming back: no change at all
         between the last moment of the writing and after (browsers draw text a little differently
         from the same outline drawn as a shape). For short texts: banners, headings.
         autoplay: written by itself once the font is ready and the text is in view (no controls
         needed); loop: written again and again (loop="3000": the pause in ms, default 2000);
         speed="2": its own speed (½ … 8; else the controls'). Readers who ask for reduced motion
         see the text still.
         surface: what it is written on (Anulekha.SURFACES): paper (the page, the default), ruled
         (ruled paper: the font's baseline, body and the letters' tops and bottoms under each line),
         palm (a palm leaf: cut with a stylus, then blackened with soot at the end), papyrus and
         vellum (wet ink: lighter as the pen runs dry, darker where it is slow, a pause to dip it
         again), stone (cut in, step by step, at half speed). The surface is drawn behind the text
         (no layout change) and sets the text's colour; on all but paper and ruled the letters stay
         as drawn when written (as still="drawn"). .surface (the reader's pick wins).
         tint: the surface's colour, one of its own (Anulekha.SURFACES[s].tints: paper page (none) |
         white | cream | aged | blue, ruled white | cream | aged | blue, palm fresh | pale | dark, papyrus
         natural | light | dark, vellum cream | white | purple (gold ink), stone grey | sandstone |
         granite | marble) or a #rrggbb; default the first. .tint
         ink: what it is written with, one of the surface's (Anulekha.INKS): on paper and ruled pencil |
         ballpoint | fountain (a fountain pen) | felt (a felt tip) | dip (a dip pen), on the page none
         by default (the page's own text and colour); palm stylus, papyrus reed, vellum quill, stone
         chisel. Each writes in its own way (a pencil's grain, a ballpoint's blobs, a fountain pen's
         flow, a dip pen running dry). .ink
         ink-color: the ink's colour, one it comes in (Anulekha.INKS[i].colors: black, blue-black, blue,
         brown, red, green, gold, silver; on stone cut (the groove alone), red, black, gold) or any CSS
         colour; gold and silver are laid on (raised, shining). Default the ink's first, or the
         tint's own (purple vellum: gold). The colours are also CSS custom properties on the text
         (--anulekha-ink-red …), for a page's own rubrics. .inkColor; .look: all of it as drawn now.
         Text with an ink stays as drawn when written.
         tool: what is shown writing, in place of the pen's dot, on text of 28 px or more: auto (the
         default: the ink's: a pencil, a ballpoint, a fountain pen, a felt tip (marker), a dip pen, a
         stylus on a palm leaf, a reed pen on papyrus, a quill on vellum (square to a broad nib's
         edge), a chisel and mallet on stone; the dot on the page's own ink), dot, or a name
         (Anulekha.TOOLS). .tool
         Events (bubbling): anulekha-start, anulekha-progress {written, runs}, anulekha-end {ok},
         anulekha-show-progress {done, total} (the text being drawn in the hand).

     <anulekha-controls for="text-id" label="Write" hand="Fluent" outline="auto" speed="2" surface="paper"></anulekha-controls>
         the control panel [▶ Write | 1× | hand ▾ | outline ▾ | on ▾ | with ▾ | ✎] for an anulekha-text (by id;
         default: the one it is in). ▶ turns into ■ Stop with how far it is; the speed part cycles
         ½× … 8×; the hand menu shows when the font offers more than its default hand (Default, then
         Font form and Hand variants); the outline menu: Font form or None, with a hand variant also
         Hand (its own line); on: the surface (Page, Ruled paper, Palm leaf, Papyrus, Vellum, Stone;
         surface: the text's default, unless it says its own) and its colour, then a colour box (any
         background colour); with: the ink and its colour, then a colour box (any pen colour; on the
         page's own ink too) and a tool checkbox (its tool shown writing, the default, or a dot); ✎ the pen. Menus are the controls' own (themed). A thin bar along the
         bottom: how far the text has been drawn in the hand. Defaults from the page: hand (unless
         the reader picked one before, remembered), outline (auto: Font form in font form, Hand in a
         variant; or font | hand | off), speed (½ … 8). Script: .hand, .outline (for the kind of hand
         in use), .speed. (The old free attribute is no longer needed.)
         hide: the parts not shown, by name: hand, outline, surface (on ▾ and the background box),
         ink (with ▾, the pen colour box, the tool checkbox), colors (both boxes), tool, speed, pen; or
         settings: all but Write (hide="settings": a Write button alone). What the page set still
         applies; the reader just can't change it.
         Keys: W writes / stops, E toggles the pen (not when the pen is hidden), on the controls that are visible (not while
         typing); Esc turns the pen off. Theme: --anulekha-controls-bg, --anulekha-controls-fg,
         --anulekha-controls-font, --anulekha-radius. Placement and margins are the page's.

     <anulekha-teach size="12rem" speed="0.5" lines="off" autoplay font="f" text="அ">அ</anulekha-teach>
         one letter (or syllable) large, as a copybook teaches it: faint over ruled lines (lines="off":
         none), each part of each stroke (its up and down strokes) a ring with its number where it
         starts and a chevron on the line the way to go, a dotted line for each pen lift. ▶ Play: the pen
         follows the numbers (Pause, Write the rest); Next ▶ / ◀ (Space, →, ←): one part at a time; ↺: the
         plan again. Events anulekha-step, anulekha-end. The pen's card is one (Anulekha.teach(text,
         {at, font}) opens it from a script); theme: --anulekha-card-bg, --anulekha-card-fg.
         compact: a small bar (▶ ◀ Next ▶ ↺, the count under it), as in a sheet.
         ✎ Trace: the learner writes over the letter (finger, pen, mouse); each line is checked (order,
         direction, start, shape, pen lifts), a wrong one shown and the right stroke drawn along
         (check="end": every mistake at the end; strict: closer lines). Then up to three stars, the checks,
         and the learner's letter beside the font's. Event anulekha-practice; Anulekha.practiceMarks(font)
         gives the best stars per letter (kept in the browser).
         ✍ Copy: an empty space beside the letter, on the same ruled lines; the learner writes the letter
         there, Done shows the two side by side, each line numbered, and replays both together. Nothing is
         marked (a learner's own form can be right and differ from the font's). Event anulekha-copy
         (detail: text, lines: [[x, y, ms], ...] each).

     <anulekha-sheet font="f" letters="அ ஆ இ ஈ" size="9rem" speed="0.5" lines="off"></anulekha-sheet>
         a copybook sheet: each letter of the list (apart by spaces; without spaces, one per character) in its
         own compact <anulekha-teach>, side by side, wrapping; each with its plan and its own buttons, one
         playing at a time. .letters (a list or a string) changes them.

   One writing at a time and one pen per page; the speed is shared. Script API:
     Anulekha.stop()          stop writing
     Anulekha.setPen(on)      the pen on / off;  Anulekha.penOn
     Anulekha.writing         the anulekha-text being written, or null; Anulekha.player its player (stats)
     element.write() / element.stop() on an anulekha-text; anulekha-font.writer (the writer). */
(function (global) {
  'use strict';
  const A = global.Anulekha;
  if (!A || !global.customElements || customElements.get('anulekha-text')) return;

  const FREE_DEFAULT = 'Default freehand';           // the library's plain hand variant (Default: its traced hand)
  const PEN_CURSOR = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24'%3E%3Cpath d='M3 21l1.2-4.6L16.8 3.8a1.6 1.6 0 0 1 2.3 0l1.1 1.1a1.6 1.6 0 0 1 0 2.3L7.6 19.8z' fill='%23fff' stroke='%23222' stroke-width='1.5' stroke-linejoin='round'/%3E%3C/svg%3E") 3 21, crosshair`;
  const BG = 'var(--anulekha-controls-bg, #222)', FG = 'var(--anulekha-controls-fg, #fff)';
  const CSS = `
:where(anulekha-text, anulekha-controls) { display: block; }
/* the text as thin as the pen's ink: macOS draws text a little bolder than the same outline drawn as a shape, so the
   letters thickened (+8 % ink) the moment the writing ended and the text came back */
:where(anulekha-text) { -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }
:where(anulekha-font) { display: none; }
.anulekha-group { display: inline-flex; align-items: stretch; border-radius: var(--anulekha-radius, 6px); overflow: hidden; user-select: none;
  background: ${BG}; color: ${FG}; font: var(--anulekha-controls-font, 600 0.88rem/1 system-ui, -apple-system, sans-serif); }
.anulekha-group button { all: unset; box-sizing: border-box; cursor: pointer; display: inline-flex; align-items: center; gap: 7px; padding: 8px 13px; color: inherit; }
.anulekha-group button:hover { background: color-mix(in srgb, ${FG} 16%, transparent); }
.anulekha-group button:focus-visible { outline: 2px solid ${FG}; outline-offset: -4px; }
.anulekha-group .anulekha-play { padding-left: 15px; }
.anulekha-group .anulekha-play .ico { font-size: 0.8em; }
.anulekha-group .anulekha-play .prog { font-weight: 400; opacity: 0.75; font-size: 0.85em; font-variant-numeric: tabular-nums; }
.anulekha-group .anulekha-speed { min-width: 3em; justify-content: center; font-variant-numeric: tabular-nums; }
.anulekha-group .anulekha-pen { padding-right: 15px; }
.anulekha-group .anulekha-lcount { display: inline-flex; align-items: center; padding: 0 12px; font-weight: 400; font-variant-numeric: tabular-nums; white-space: nowrap;
  border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); }
.anulekha-group [hidden] { display: none !important; }
.anulekha-group .anulekha-speed, .anulekha-group .anulekha-pen { border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); }
.anulekha-group .anulekha-pen[aria-pressed="true"] { background: ${FG}; color: ${BG}; box-shadow: inset 0 0 0 2px ${BG}; }
.anulekha-group .anulekha-menubtn { border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); padding-right: 24px; font-weight: 500; gap: 6px;
  background: linear-gradient(45deg, transparent 50%, currentColor 50%) right 12px center / 5px 5px no-repeat, linear-gradient(-45deg, transparent 50%, currentColor 50%) right 7px center / 5px 5px no-repeat; }
.anulekha-group .anulekha-menubtn:hover, .anulekha-group .anulekha-menubtn[aria-expanded="true"] { background: linear-gradient(45deg, transparent 50%, currentColor 50%) right 12px center / 5px 5px no-repeat, linear-gradient(-45deg, transparent 50%, currentColor 50%) right 7px center / 5px 5px no-repeat, color-mix(in srgb, ${FG} 16%, transparent); }
.anulekha-group .anulekha-menubtn .cap { font-size: 0.72em; font-weight: 400; opacity: 0.7; text-transform: lowercase; }
.anulekha-menu { position: fixed; z-index: 2147483000; min-width: 9em; max-height: 60vh; overflow: auto; padding: 4px 0; box-sizing: border-box;
  border-radius: var(--anulekha-radius, 6px); background: ${BG}; color: ${FG}; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28);
  font: var(--anulekha-controls-font, 600 0.88rem/1 system-ui, -apple-system, sans-serif); font-weight: 500; }
.anulekha-menu[hidden] { display: none !important; }
anulekha-teach { display: inline-flex; flex-direction: column; align-items: center; gap: 10px; outline: none; max-width: 100%; }
anulekha-teach:focus-visible { outline: 2px solid currentColor; outline-offset: 6px; border-radius: 4px; }
.anulekha-teach-box { position: relative; align-self: stretch; display: flex; justify-content: center; padding: 0 0.5em; }
.anulekha-teach-lines { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: hidden; pointer-events: none; }
.anulekha-teach-letter { position: relative; line-height: 1.6; white-space: nowrap; }
.anulekha-teach-bar { white-space: nowrap; max-width: 100%; flex-wrap: wrap; justify-content: center; }
@media (max-width: 700px) {   /* a phone or a tablet upright: the bar wraps instead of running off the screen */
  anulekha-teach:not([compact]) .anulekha-teach-bar [data-t="play"], anulekha-teach:not([compact]) .anulekha-teach-bar .anulekha-lcount { min-width: 0; }
  anulekha-teach:not([compact]) .anulekha-teach-bar .anulekha-lcount { flex-basis: 100%; border-left: none; border-top: 1px solid color-mix(in srgb, ${FG} 28%, transparent); }
}
.anulekha-teach-bar button + button, .anulekha-teach-bar .anulekha-lcount { border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); }
.anulekha-teach-bar button:disabled { opacity: 0.4; cursor: default; background: none; }
.anulekha-teach-bar [data-t="play"] { min-width: 9.6em; justify-content: center; }
.anulekha-teach-bar .anulekha-lcount { min-width: 9.5em; justify-content: center; }
anulekha-teach[compact] .anulekha-teach-bar { font-size: 0.8rem; }
anulekha-teach[compact] .anulekha-teach-bar [data-t="play"] { min-width: 2.6em; }
anulekha-teach[compact] .anulekha-teach-bar [data-t="play"] .lbl, anulekha-teach[compact] .anulekha-lcount { display: none; }
anulekha-teach[compact] .anulekha-teach-count { font-size: 0.75rem; opacity: 0.6; margin-top: -4px; min-height: 1.2em; font-variant-numeric: tabular-nums; }
anulekha-sheet { display: flex; flex-wrap: wrap; gap: var(--anulekha-sheet-gap, 14px); }
anulekha-sheet > anulekha-teach { padding: 12px 14px 10px; border-radius: var(--anulekha-radius, 10px); background: var(--anulekha-sheet-bg, Canvas);
  border: 1px solid var(--anulekha-sheet-line, color-mix(in srgb, currentColor 14%, transparent)); }
.anulekha-pad { position: absolute; left: 0; top: 0; width: 100%; height: 100%; z-index: 3; touch-action: none; cursor: crosshair; overflow: visible; }
.anulekha-pad .line { fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; opacity: 0.85; transition: opacity 0.4s; }
.anulekha-pad .line.bad { stroke: var(--anulekha-wrong, #d23f31); }
.anulekha-pad .line.gone { opacity: 0; }
.anulekha-pad .hint path { fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; opacity: 0.45; }
anulekha-teach[practising] .anulekha-lesson-bar, anulekha-teach:not([practising]) .anulekha-practice-bar, anulekha-teach:not([practising]) .anulekha-practice-msg,
anulekha-teach[practising] .anulekha-teach-count { display: none; }
.anulekha-practice-msg { font: 0.85rem/1.4 system-ui, -apple-system, sans-serif; min-height: 1.4em; text-align: center; margin-top: -4px; }
/* the message and the marks take the card's width and never set it: a wider card would move the letter under the ink */
.anulekha-practice-msg, .anulekha-teach-result { align-self: stretch; width: 0; min-width: 100%; box-sizing: border-box; }
anulekha-teach[compact] .anulekha-practice-bar .lbl { display: none; }
.anulekha-compare { display: flex; justify-content: center; gap: 18px; margin-top: 8px; }
.anulekha-compare figure { margin: 0; display: flex; flex-direction: column; align-items: center; gap: 2px; }
.anulekha-compare svg { height: 7.5em; width: auto; max-width: 14em; overflow: visible; }
.anulekha-compare path { fill: none; stroke: currentColor; stroke-linecap: round; stroke-linejoin: round; }
.anulekha-compare path.bad { stroke: var(--anulekha-wrong, #d23f31); }
.anulekha-compare circle { fill: currentColor; }
.anulekha-compare figcaption { font-size: 0.85em; opacity: 0.65; }
anulekha-teach[compact] .anulekha-compare svg { height: 4.5em; }
anulekha-teach[compact] .anulekha-lesson-bar :is([data-t="practice"], [data-t="copy"]) .lbl { display: none; }
anulekha-teach:not([copying]) .anulekha-practice-bar [data-copy] { display: none !important; }
.anulekha-teach-result .anulekha-compare { align-items: flex-end; }
.anulekha-copy-area { position: relative; flex: none; margin-left: 0.25em; border-left: 1px dashed color-mix(in srgb, currentColor 30%, transparent); }
.anulekha-copy-area .anulekha-pad { cursor: crosshair; }
.anulekha-compare .num { font: 600 1px/1 system-ui, sans-serif; fill: currentColor; text-anchor: middle; dominant-baseline: central; }
.anulekha-compare circle.ring { fill: Canvas; stroke: currentColor; }
.anulekha-compare-play { all: unset; cursor: pointer; padding: 3px 10px; border-radius: 6px; border: 1px solid color-mix(in srgb, currentColor 30%, transparent); margin-top: 6px; }
.anulekha-compare-play:hover, .anulekha-compare-play:focus-visible { background: color-mix(in srgb, currentColor 10%, transparent); }
.anulekha-teach-result { text-align: center; font: 0.85rem/1.5 system-ui, -apple-system, sans-serif; }
.anulekha-teach-result .stars { font-size: 1.5em; letter-spacing: 0.12em; line-height: 1.2; }
.anulekha-teach-result .checks { display: flex; flex-wrap: wrap; justify-content: center; gap: 2px 12px; }
.anulekha-teach-result .no { color: var(--anulekha-wrong, #d23f31); }
anulekha-teach[compact] .anulekha-teach-result { font-size: 0.75rem; }
.anulekha-card { width: max-content; position: fixed; z-index: 2147482000; box-sizing: border-box; max-width: calc(100vw - 16px); padding: 16px 20px 14px;
  background: var(--anulekha-card-bg, Canvas); color: var(--anulekha-card-fg, CanvasText); border-radius: 12px; box-shadow: 0 10px 36px rgba(0, 0, 0, 0.3); }
.anulekha-card-x { all: unset; position: absolute; right: 8px; top: 6px; padding: 2px 6px; cursor: pointer; font: 22px/1 system-ui, sans-serif; opacity: 0.55; }
.anulekha-card-x:hover, .anulekha-card-x:focus-visible { opacity: 1; }
.anulekha-menu .head { padding: 9px 14px 4px; font-size: 0.72em; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; opacity: 0.6; }
.anulekha-menu [role="option"] { all: unset; box-sizing: border-box; display: block; width: 100%; padding: 7px 14px 7px 28px; cursor: pointer; white-space: nowrap; position: relative; }
.anulekha-menu [role="option"]:hover, .anulekha-menu [role="option"]:focus-visible { background: color-mix(in srgb, ${FG} 16%, transparent); }
.anulekha-menu [role="option"][aria-selected="true"]::before { content: "✓"; position: absolute; left: 11px; }
.anulekha-menu .head + [role="option"], .anulekha-menu [role="option"] + .head { margin-top: 2px; }
.anulekha-group { position: relative; }
.anulekha-group .anulekha-busy { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: color-mix(in srgb, ${FG} 22%, transparent); pointer-events: none; }
.anulekha-group .anulekha-busy > span { display: block; height: 100%; width: 0; background: ${FG}; transition: width 0.15s linear; }
.anulekha-group [hidden], .anulekha-group [data-off] { display: none !important; }
.anulekha-group :is(.anulekha-swatch, .anulekha-toolshow) { display: inline-flex; align-items: center; gap: 6px; padding: 0 10px; cursor: pointer;
  border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); font-weight: 500; }
.anulekha-group :is(.anulekha-swatch, .anulekha-toolshow):hover { background: color-mix(in srgb, ${FG} 16%, transparent); }
.anulekha-group :is(.anulekha-swatch, .anulekha-toolshow):focus-within { outline: 2px solid ${FG}; outline-offset: -4px; }
.anulekha-group .anulekha-swatch input { appearance: none; -webkit-appearance: none; width: 18px; height: 18px; padding: 0; margin: 0; cursor: pointer;
  border: 1px solid color-mix(in srgb, ${FG} 55%, transparent); border-radius: 4px; background: none; outline: none; }
.anulekha-group .anulekha-swatch input::-webkit-color-swatch-wrapper { padding: 0; }
.anulekha-group .anulekha-swatch input::-webkit-color-swatch { border: none; border-radius: 3px; }
.anulekha-group .anulekha-swatch input::-moz-color-swatch { border: none; border-radius: 3px; }
.anulekha-group .anulekha-toolshow input { margin: 0; accent-color: ${FG}; cursor: inherit; outline: none; }
.anulekha-group .anulekha-toolshow.off { opacity: 0.5; cursor: default; }
body.anulekha-pen-mode anulekha-text[pen] { cursor: ${PEN_CURSOR}; }
body.anulekha-pen-mode anulekha-text[pen] :is(button, input, select, textarea, label, summary, a) { cursor: pointer; }
body.anulekha-pen-mode anulekha-text[pen] :is(input[type="text"], textarea) { cursor: text; }
@media print { anulekha-controls, .anulekha-menu, .anulekha-teach-bar, .anulekha-practice-bar, .anulekha-practice-msg, .anulekha-copy-area { display: none !important; }
  anulekha-teach { break-inside: avoid; overflow: hidden; } }
`;
  function injectCss() {
    if (document.getElementById('anulekha-elements-css')) return;
    const s = document.createElement('style');
    s.id = 'anulekha-elements-css';
    s.textContent = CSS;
    // first in <head>, so the page's own rules win over these defaults
    (document.head || document.documentElement).insertBefore(s, (document.head || document.documentElement).firstChild);
  }
  injectCss();

  const state = { speedIdx: 1, pen: false, playing: null, current: null, progT: 0 };
  const SPEEDS = A.SPEEDS;

  // ---- a zip (the .anulekha package): read with the browser's own decompression ----
  async function unzip(buf) {
    const b = new Uint8Array(buf), dv = new DataView(b.buffer, b.byteOffset, b.byteLength), out = new Map();
    let e = b.length - 22;
    while (e >= Math.max(0, b.length - 65557) && dv.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0 || dv.getUint32(e, true) !== 0x06054b50) throw new Error('not a zip file');
    const count = dv.getUint16(e + 10, true);
    let p = dv.getUint32(e + 16, true);
    const td = new TextDecoder();
    for (let i = 0; i < count; i++) {
      if (dv.getUint32(p, true) !== 0x02014b50) throw new Error('a damaged zip file');
      const method = dv.getUint16(p + 10, true), size = dv.getUint32(p + 20, true);
      const nl = dv.getUint16(p + 28, true), xl = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), local = dv.getUint32(p + 42, true);
      const name = td.decode(b.subarray(p + 46, p + 46 + nl));
      const start = local + 30 + dv.getUint16(local + 26, true) + dv.getUint16(local + 28, true);
      const raw = b.subarray(start, start + size);
      if (method === 0) out.set(name, raw.slice());
      else if (method === 8) out.set(name, new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()));
      else throw new Error(`zip: ${name}: compression ${method} not supported`);
      p += 46 + nl + xl + cl;
    }
    return out;
  }
  const b64bytes = s => Uint8Array.from(atob(s.replace(/\s+/g, '')), c => c.charCodeAt(0));

  // ---- <anulekha-font> ----
  const hbCache = new WeakMap();
  async function loadHarfBuzz(el) {
    const mod = el.getAttribute('harfbuzz'), src = el.getAttribute('src');
    if (!mod || !(src || el.hasAttribute('package'))) throw new Error('anulekha-font: give harfbuzz (harfbuzzjs index.mjs) and src (the font file) or a package, or set its harfbuzz property');
    const hb = await import(new URL(mod, document.baseURI).href);
    const bytes = await el.fontBytes();
    return { hb, font: new hb.Font(new hb.Face(new hb.Blob(bytes), 0)) };
  }
  class AnulekhaFont extends HTMLElement {
    connectedCallback() {
      if (!this.hasAttribute('package')) return;
      this.ready().catch(err => {
        console.error('anulekha-font: package', err);
        // a page opened from disk cannot fetch its package: say so where a reader sees it
        if (location.protocol === 'file:' && !this.getAttribute('package').startsWith('#') && !document.querySelector('.anulekha-file-note')) {
          const n = document.createElement('div');
          n.className = 'anulekha-file-note'; n.setAttribute('role', 'alert');
          n.style.cssText = 'position:fixed;left:12px;right:12px;bottom:12px;z-index:2147483647;padding:12px 16px;border-radius:10px;background:#222;color:#fff;font:14px/1.45 system-ui,sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.3)';
          n.textContent = 'This page writes its font only when opened from a web server, not as a file. Put the folder on your site, or see README.txt for trying it on your computer.';
          (document.body || document.documentElement).appendChild(n);
        }
      });
    }
    // the package: its font, pen paths, hands and default hand, once
    loadPackage() {
      if (!this._pkgP) {
        this._pkgP = (async () => {
          const src = this.getAttribute('package');
          let buf;
          if (src.startsWith('#')) { const el = document.getElementById(src.slice(1)); if (!el) throw new Error(`no element ${src}`); buf = b64bytes(el.textContent); }
          else { const r = await fetch(new URL(src, document.baseURI).href); if (!r.ok) throw new Error(`${src}: ${r.status}`); buf = await r.arrayBuffer(); }
          const files = await unzip(buf), td = new TextDecoder(), json = n => JSON.parse(td.decode(files.get(n)));
          const manifest = json('manifest.json');
          if (manifest.format !== 'anulekha-package') throw new Error(`${src}: not an Anulekha package`);
          this._manifest = manifest;
          this._fontBytes = files.get(manifest.font);
          if (!this._data) this._data = json('ductus.json');
          this._pkgHands = normHands(files.has('hands.json') ? json('hands.json') : []);
          const fam = this.getAttribute('register');
          if (fam && this._fontBytes) {
            const ff = new FontFace(fam, this._fontBytes);
            await ff.load(); document.fonts.add(ff);
          }
          this.dispatchEvent(new CustomEvent('anulekha-package', { bubbles: true, detail: { manifest } }));
          return manifest;
        })();
      }
      return this._pkgP;
    }
    get manifest() { return this._manifest || null; }
    // the font file's bytes: the package's, or src's
    async fontBytes() {
      if (this.hasAttribute('package')) { await this.loadPackage(); return this._fontBytes; }
      if (!this._srcBytes) { const src = this.getAttribute('src'); this._srcBytes = fetch(new URL(src, document.baseURI).href).then(r => r.arrayBuffer()).then(b => new Uint8Array(b)); }
      return this._srcBytes;
    }
    set harfbuzz(f) { this._hb = f; }
    get harfbuzz() { return this._hb; }
    set data(d) { this._data = d; this._w = null; }
    get data() {
      if (this._data) return this._data;
      const src = this.getAttribute('data');
      if (src && src.startsWith('#')) {
        const el = document.getElementById(src.slice(1));
        if (el) { try { this._data = JSON.parse(el.textContent); } catch (e) { /* not JSON */ } }
      }
      return this._data || null;
    }
    // the data from a URL (data="ductus.json") or the package: fetched once
    load() {
      if (this.data) return Promise.resolve(this.data);
      if (this.hasAttribute('package')) return this.loadPackage().then(() => this._data);
      if (!this._loadP) {
        const src = this.getAttribute('data');
        this._loadP = src ? fetch(new URL(src, document.baseURI).href).then(r => r.json()).then(d => { this._data = d; return d; })
                          : Promise.resolve(null);
      }
      return this._loadP;
    }
    get family() { return this.getAttribute('family') || ''; }
    get writer() {
      if (this._w) return this._w;
      const data = this.data;
      if (!data || !data.glyphs) return null;
      const hb = this._hb || (() => { if (!hbCache.has(this)) hbCache.set(this, loadHarfBuzz(this)); return hbCache.get(this); });
      this._w = A.create({ data, harfbuzz: hb, script: this.getAttribute('script') || data.script || undefined, style: this.styleNow() });
      return this._w;
    }
    async ready() { await this.load(); await this.loadHands(); return this.writer; }
    // hands: [{name, settings}], from the hands attribute (a URL or #id) or set by script
    set hands(list) { this._hands = normHands(list); this._handsP = Promise.resolve(this._hands); this.handsChanged(); }
    get hands() { return (this._pkgHands || []).concat(this._hands || []); }
    loadHands() {
      if (!this._handsP) {
        const src = this.getAttribute('hands');
        if (this.hasAttribute('package') && !src) this._handsP = this.loadPackage().then(() => []).catch(() => []);
        else if (!src) this._handsP = Promise.resolve([]);
        else if (src.startsWith('#')) { const el = document.getElementById(src.slice(1)); this._handsP = Promise.resolve(el ? JSON.parse(el.textContent) : []); }
        else this._handsP = fetch(new URL(src, document.baseURI).href).then(r => (r.ok ? r.json() : [])).catch(() => []);
        this._handsP = this._handsP.then(d => { if (!this._hands) this._hands = normHands(d); this.handsChanged(); return this._hands; });
      }
      return this._handsP;
    }
    // every hand on offer: the two defaults (Default traces the font, Default freehand is the plain hand variant: the
    // library's, or the font's own where the package or page has hands of those names), the presets (presets
    // attribute), the package's and the page's. Which one a page writes in is the page's choice: the hand attribute
    // (here or on the controls), else Default. (A package's own "default" is not used.)
    get handList() {
      const mine = n => this.hands.find(h => h.name === n);
      const own = [{ name: 'Default', settings: {} }, { name: FREE_DEFAULT, settings: { free: true } }].map(h => {
        const m = mine(h.name);
        if (!m) return h;
        const settings = Object.assign({}, m.settings);
        if (h.settings.free) settings.free = true; else delete settings.free;
        return { name: h.name, settings };
      });
      const pre = this.hasAttribute('presets') ? Object.entries(A.PRESETS || {}).map(([name, settings]) => ({ name, settings })) : [];
      const seen = new Set(), out = [];
      for (const h of own.concat(pre, this.hands)) if (!seen.has(h.name)) { seen.add(h.name); out.push(h); }   // first of a name wins
      return out;
    }
    get hand() { return this._hand || 'Default'; }
    // a hand's name as shown (inMenu: under its kind's heading, where both defaults are just "Default")
    handLabel(name, inMenu) { return name === FREE_DEFAULT && inMenu ? 'Default' : name; }
    set hand(name) { this.setHand(name); }
    setHand(name) {
      const h = this.handList.find(x => x.name === name);
      this._hand = h ? h.name : 'Default';
      this._picked = true;
      this.apply();
    }
    // a hand variant (its settings have free: true): the model draws the letters, and the texts are
    // shown in the hand; else the hand traces the font (font form)
    get variant() { const h = this.handList.find(x => x.name === this.hand); return !!(h && h.settings.free === true); }
    // fontForm: a variant shown in the font's form anyway (its speed, pen lifts and pauses), to compare
    get fontForm() { return !!this._fontForm; }
    set fontForm(on) { this._fontForm = !!on; this.apply(); }
    // free: the hand in use draws the letters itself (a variant, not turned to the font's form)
    get free() { return this.variant && !this.fontForm; }
    set free(on) { this.fontForm = !on; }             // (pages from before hand variants)
    styleNow() {
      const h = this.handList.find(x => x.name === this.hand) || { settings: {} };
      return Object.assign({}, A.STYLE, h.settings, { free: this.free });
    }
    apply() {
      if (this._w) this._w.setStyle(this.styleNow());
      this.dispatchEvent(new CustomEvent('anulekha-hand', { bubbles: true, detail: { hand: this.hand, free: this.free, variant: this.variant } }));
      document.querySelectorAll('anulekha-text').forEach(t => { if (t.fontEl === this && t.syncHand) t.syncHand(); });
    }
    handsChanged() {
      const want = !this._picked && this.getAttribute('hand');          // the page's pick, once its hands are known
      if (want && this.handList.some(h => h.name === want)) this._hand = want;
      if (!this.handList.some(h => h.name === this.hand)) this._hand = 'Default';
      this.apply();
    }
  }
  // a hands list from the editor's export ({anulekha: "hands", hands: [...]}) or a plain list
  function normHands(d) {
    const list = Array.isArray(d) ? d : d && Array.isArray(d.hands) ? d.hands : [];
    return list.filter(h => h && typeof h.name === 'string' && h.name.trim() && h.settings && typeof h.settings === 'object')
      .map(h => {
        const settings = Object.fromEntries(Object.entries(h.settings).filter(([k]) => k in A.STYLE && k !== 'free'));
        if (h.settings.free === true) settings.free = true;          // a hand variant
        const L = h.settings.letters;                                // its own settings for single letters
        if (L && typeof L === 'object' && !Array.isArray(L)) settings.letters = L;
        return { name: h.name.trim(), settings };
      });
  }
  const fontFor = el => {
    const n = el.getAttribute('font');
    return n ? document.querySelector(`anulekha-font[name="${global.CSS.escape(n)}"]`) : document.querySelector('anulekha-font');
  };

  // ---- <anulekha-text> ----
  class AnulekhaText extends HTMLElement {
    get fontEl() { return fontFor(this); }
    // autoplay: written once the font is ready and the text in view; loop: again after a pause
    connectedCallback() {
      if (['surface', 'tint', 'ink', 'ink-color'].some(a => this.hasAttribute(a)) && !this._sfInit) { this._sfInit = true; this._sfP = this.applySurface(); }
      if (!this.hasAttribute('autoplay') || this._autoInit) return;
      this._autoInit = true;
      if (global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      const go = async () => {
        const f = this.fontEl;
        if (!f || !this.isConnected) return;
        try { await (f.writer ? Promise.resolve(f.writer) : f.ready()); await this._sfP; } catch (e) { return; }   // (the surface first: putting it on stops a writing)
        if (!state.playing) write(this);
      };
      this.addEventListener('anulekha-end', e => {
        if (!this.hasAttribute('loop') || !(e.detail && e.detail.ok)) return;
        clearTimeout(this._loopT);
        this._loopT = setTimeout(go, Math.max(0, parseFloat(this.getAttribute('loop')) || 2000));
      });
      if (typeof IntersectionObserver === 'undefined') { setTimeout(go, 0); return; }
      const io = new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) { io.disconnect(); go(); } });
      io.observe(this);
    }
    disconnectedCallback() { clearTimeout(this._loopT); }
    writeRoot() {
      const sel = this.getAttribute('write');
      return sel ? this.querySelector(sel) : this;
    }
    options() {
      const o = { exclude: ['anulekha-controls', this.getAttribute('exclude')].filter(Boolean).join(', ') };
      if (this.hasAttribute('unit')) o.unit = this.getAttribute('unit');
      const f = this.fontEl;
      if (f && f.family) o.family = f.family;
      o.guide = this.outline;
      o.surface = this.surface;
      o.tool = this.tool;
      return o;
    }
    // the tool shown writing (on text large enough): auto (the surface's: a pencil on ruled paper, a stylus on a palm leaf, a
    // reed pen on papyrus, a quill on vellum, a chisel on stone; the dot on the page), dot, or one of Anulekha.TOOLS
    get tool() { const v = this._toolPick || this.getAttribute('tool'); return v === 'dot' || (A.TOOLS && A.TOOLS[v]) ? v : 'auto'; }
    set tool(v) { this.pickTool(v); }
    pickTool(v) { this._toolPick = v === 'dot' || (A.TOOLS && A.TOOLS[v]) ? v : 'auto'; refresh(); }
    // the surface it is written on (Anulekha.SURFACES: paper, ruled, palm, papyrus, vellum, stone): the surface attribute,
    // or the reader's pick (the controls' menu, .surface = …)
    get surface() { const v = this._surfPick || this.getAttribute('surface'); return A.SURFACES && A.SURFACES[v] ? v : 'paper'; }
    set surface(v) { this.pickSurface(v); }
    pickSurface(v) {
      if (!A.SURFACES || !A.SURFACES[v]) return;
      this._surfPick = v;
      this.applySurface();
      refresh();
    }
    // the surface's colour (tint: one of its own, e.g. cream, purple, sandstone, or a #rrggbb), the ink (ink: one that fits the
    // surface, e.g. fountain, ballpoint; on the page none, its own text) and the ink's colour (ink-color: black, blue, red, gold…,
    // or any CSS colour); the reader's picks win
    get tint() { return this._tintPick || this.getAttribute('tint') || ''; }
    get ink() { return this._inkPick || this.getAttribute('ink') || ''; }
    get inkColor() { return this._colorPick || this.getAttribute('ink-color') || ''; }
    set tint(v) { this.pickLook({ tint: v }); }
    set ink(v) { this.pickLook({ ink: v }); }
    set inkColor(v) { this.pickLook({ color: v }); }
    pickLook(o) {
      if ('tint' in o) this._tintPick = o.tint;
      if ('ink' in o) { this._inkPick = o.ink; if (!/^#/.test(this._colorPick || '')) this._colorPick = null; }
      if ('color' in o) this._colorPick = o.color;
      this.applySurface();
      refresh();
    }
    // what it is drawn as now (the writer's look: surface, tint, ink, colour), once the font is ready
    get look() { return this._look || null; }
    async applySurface() {
      const f = this.fontEl, W = f && (f.writer || await f.ready().catch(() => null));
      if (!W || !W.surface) return;
      const root = this.writeRoot();
      if (!root) return;
      if (this.writing) this.stop();
      W.surface(root, this.surface, { tint: this.tint, ink: this.ink, color: this.inkColor });
      this._look = W.lookOf ? W.lookOf(root) : null;
      if (this._shown || this.keepDrawn !== !!this._kept) this.showHand(!!(f.free || (this.keepDrawn && this._shown)));
      this._kept = this.keepDrawn;
      refresh();
    }
    // the outline (the writer's guide): what shows faint under the pen and of the words to come: font
    // (the font's outline), hand (a hand variant's own line; in font form that is the font) or off.
    // Default: the outline attribute (font | hand | off; the older guide attribute too), else auto:
    // the font in font form, the hand's own line in a variant. A pick (the controls' menu,
    // .outline = …) holds for that kind of hand.
    get guideKind() { const f = this.fontEl; return f && f.free ? 'variant' : 'font'; }
    guideFor(kind) {
      const pick = this._guidePick && this._guidePick[kind], a = (this.getAttribute('outline') || this.getAttribute('guide'));
      const g = pick || (a === 'font' || a === 'hand' || a === 'off' ? a : kind === 'variant' ? 'hand' : 'font');
      return kind === 'font' && g === 'hand' ? 'font' : g;
    }
    get outline() { return this.guideFor(this.guideKind); }
    set outline(v) { this.pickGuide(v); }
    get guide() { return this.outline; }               // (the older name)
    set guide(v) { this.pickGuide(v); }
    pickGuide(v, kind = this.guideKind) {
      if (!['font', 'hand', 'off'].includes(v)) return;
      (this._guidePick = this._guidePick || {})[kind] = v;
      if (this._shown) this.showHand(true);
      refresh();
    }
    static get observedAttributes() { return ['outline', 'guide', 'surface', 'tint', 'ink', 'ink-color']; }
    attributeChangedCallback(name) {
      if (['surface', 'tint', 'ink', 'ink-color'].includes(name)) { if (this.isConnected) this.applySurface(); return; }
      if (this._shown) this.showHand(true);
    }
    // still="drawn": the letters stay drawn when the writing ends, in font form too (and on a surface whose look is not the
    // page text's: a palm leaf, papyrus, vellum, stone)
    get keepDrawn() { return this.getAttribute('still') === 'drawn' || !!(this._look && this._look.keep); }
    // the hand changed: a hand variant shows the text in the hand, a font-form hand the font itself
    // (still="drawn": drawn, once it has been written)
    syncHand() {
      if (this.writing) return;
      const f = this.fontEl, want = !!(f && f.free) || (this.keepDrawn && !!this._shown);
      if (want || this._shown) this.showHand(want);
    }
    // how far the text in the hand has been drawn (0..1), null when done
    get progress() { return this._progress === undefined ? null : this._progress; }
    write() { return write(this); }
    stop() { if (state.playing && state.current === this) state.playing.stop(); }
    get writing() { return !!state.playing && state.current === this; }
    // the text shown in the hand (still), in place of the font
    get shown() { return !!this._shown; }
    async showHand(on = true) {
      this._shown = !!on;
      const f = this.fontEl, W = f && (f.writer || await f.ready());
      if (!W) return;
      const root = this.writeRoot();
      if (!root) return;
      if (this._shown && !this.writing) {
        const emit = (n, total) => {
          this._progress = n < total ? n / total : null;
          this.dispatchEvent(new CustomEvent('anulekha-show-progress', { bubbles: true, detail: { done: n, total } }));
          refresh();
        };
        this._view = W.showHand(root, Object.assign(this.options(), { onProgress: emit }));
      } else { W.hideHand(root); this._view = null; this._progress = null; }
      refresh();
    }
  }

  // ---- writing ----
  const allControls = () => document.querySelectorAll('anulekha-controls');
  function refresh(pct) {
    allControls().forEach(c => c.refresh && c.refresh(pct));
  }
  async function write(textEl) {
    if (state.playing) { state.playing.stop(); return; }
    const f = textEl && textEl.fontEl;
    if (!f) return;
    const W = f.writer || await f.ready();
    if (!W) return;
    const root = textEl.writeRoot();
    if (!root) return;
    const emit = (type, detail) => textEl.dispatchEvent(new CustomEvent(type, { bubbles: true, detail }));
    const p = W.playInline(root, Object.assign({
      speed: parseFloat(textEl.getAttribute('speed')) || SPEEDS[state.speedIdx][1], canSeek: () => !state.pen, keepHand: f.free || textEl.keepDrawn,
      onEnd: ok => {
        clearInterval(state.progT);
        if (state.playing === p) { state.playing = null; state.current = null; }
        // a hand variant: the text stays in the hand (stopped early: shown in it again); the hand may
        // have changed meanwhile
        if (f.free || textEl.keepDrawn) textEl.showHand(true); else if (textEl.shown) textEl.showHand(false);
        refresh(); emit('anulekha-end', { ok });
      },
      onError: err => { allControls().forEach(c => c.showError && c.showError(err)); },
    }, textEl.options()));
    if (p.stopped) return;
    state.playing = p; state.current = textEl; refresh('');
    emit('anulekha-start', {});
    clearInterval(state.progT);
    state.progT = setInterval(() => {
      const s = p.stats;
      if (state.playing !== p) return;
      refresh(s.runs ? Math.min(99, Math.floor(100 * s.written / s.runs)) + '%' : '');
      emit('anulekha-progress', { written: s.written, runs: s.runs });
    }, 400);
  }
  function stop() { if (state.playing) state.playing.stop(); }

  // ---- the pen ----
  const PEN_SKIP = 'button, input, select, textarea, label, summary, a, anulekha-controls, .ikd-pop';
  const penHl = (global.CSS && global.CSS.highlights && typeof Highlight !== 'undefined') ? new Highlight() : null;
  const writers = () => [...document.querySelectorAll('anulekha-font')].map(f => f._w).filter(Boolean);
  function setPen(on) {
    state.pen = !!on;
    document.body.classList.toggle('anulekha-pen-mode', state.pen);
    refresh();
    if (state.pen) {
      document.querySelectorAll('anulekha-font').forEach(f => { const W = f.writer; if (W) W.ready().catch(() => {}); });
      if (penHl) global.CSS.highlights.set('ikd-pen', penHl);
    } else {
      if (penHl) { penHl.clear(); global.CSS.highlights.delete('ikd-pen'); }
      writers().forEach(W => W.closePopover());
    }
  }
  function penTarget(x, y, target) {
    if (!state.pen || !target || !target.closest) return null;
    const t = target.closest('anulekha-text[pen]');
    if (!t) return null;
    const skip = [PEN_SKIP, t.getAttribute('pen-exclude')].filter(Boolean).join(', ');
    if (target.closest(skip)) return null;
    const f = t.fontEl, W = f && f.writer;
    if (!W) return null;
    const s = W.syllableAt(x, y, { within: t, exclude: skip });
    return s ? Object.assign(s, { W, fontEl: f }) : null;
  }
  let penRaf = 0, penAt = null;
  document.addEventListener('pointermove', e => {
    if (!state.pen || e.pointerType === 'touch') return;
    cancelAnimationFrame(penRaf);
    penRaf = requestAnimationFrame(() => {
      const s = penTarget(e.clientX, e.clientY, e.target);
      const key = s ? s.node.data + '|' + s.start : null;
      if (key === penAt) return;
      penAt = key;
      if (penHl) { penHl.clear(); if (s) penHl.add(s.range); }
    });
  }, true);
  document.addEventListener('click', e => {
    const s = penTarget(e.clientX, e.clientY, e.target);
    if (!s) return;
    e.stopPropagation(); e.preventDefault();          // not the text's own click
    teachCard(s.range, s.text, s.fontEl);
  }, true);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && state.pen && !document.querySelector('.ikd-pop')) { setPen(false); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || (t.closest && t.closest('.anulekha-menu')))) return;
    const key = e.key.toLowerCase();
    if (key !== 'w' && key !== 'e') return;
    const c = [...allControls()].find(x => x.getClientRects().length && !x.hidden);
    if (!c) return;
    e.preventDefault();
    if (key === 'w') write(c.textEl); else if (!c.hides('pen')) setPen(!state.pen);
  });
  // the parts of the controls a page can hide (hide="surface ink …"; settings: all but Write)
  const HIDE_PARTS = { hand: ['.anulekha-hand'], outline: ['.anulekha-guide'], surface: ['.anulekha-surface', '.anulekha-bgcolor'],
                       ink: ['.anulekha-ink', '.anulekha-inkcolor', '.anulekha-toolshow'], colors: ['.anulekha-bgcolor', '.anulekha-inkcolor'],
                       tool: ['.anulekha-toolshow'], speed: ['.anulekha-speed'], pen: ['.anulekha-pen'] };

  // the outlines (the writer's guide): [value, on the button, in the menu]
  const GUIDES = [['font', 'Font', 'Font: the font\'s own letters, faint'], ['hand', 'Hand', 'Hand: the hand\'s own letters, faint'], ['off', 'None', 'None']];
  // A menu of the controls' own (a <select>'s list is the browser's and takes no theme): the button
  // opens a list in the controls' colours under it; arrows, Enter, Esc; a click outside closes it.
  // items() -> [{value, label, on} | {head}], pick(value)
  function menu(host, btn, items, pick) {
    const pop = document.createElement('div');
    pop.className = 'anulekha-menu'; pop.setAttribute('role', 'listbox'); pop.hidden = true;
    host.appendChild(pop);
    const opts = () => [...pop.querySelectorAll('[role="option"]')];
    const close = (focus) => {
      if (pop.hidden) return;
      pop.hidden = true; btn.setAttribute('aria-expanded', 'false');
      document.removeEventListener('pointerdown', outside, true);
      window.removeEventListener('scroll', onScroll, true); window.removeEventListener('resize', onScroll);
      if (focus) btn.focus();
    };
    const outside = e => { if (!pop.contains(e.target) && !btn.contains(e.target)) close(); };
    const onScroll = e => { if (!pop.contains(e.target)) close(); };
    const open = () => {
      pop.textContent = '';
      items().forEach(it => {
        if (it.head) { const h = document.createElement('div'); h.className = 'head'; h.setAttribute('role', 'presentation'); h.textContent = it.head; pop.appendChild(h); return; }
        const o = document.createElement('button');
        o.type = 'button'; o.setAttribute('role', 'option'); o.setAttribute('aria-selected', String(!!it.on));
        o.textContent = it.label; o.dataset.value = it.value;
        o.addEventListener('click', () => { close(true); pick(it.value); });
        pop.appendChild(o);
      });
      pop.hidden = false; btn.setAttribute('aria-expanded', 'true');
      const r = btn.getBoundingClientRect(), h = pop.offsetHeight, w = pop.offsetWidth;
      pop.style.left = Math.max(4, Math.min(r.left, innerWidth - w - 4)) + 'px';
      pop.style.top = (r.bottom + 4 + h > innerHeight && r.top - 4 - h > 0 ? r.top - 4 - h : r.bottom + 4) + 'px';
      (opts().find(o => o.getAttribute('aria-selected') === 'true') || opts()[0] || btn).focus();
      document.addEventListener('pointerdown', outside, true);
      window.addEventListener('scroll', onScroll, true); window.addEventListener('resize', onScroll);
    };
    btn.addEventListener('click', () => (pop.hidden ? open() : close()));
    btn.addEventListener('keydown', e => { if (e.key === 'ArrowDown' && pop.hidden) { e.preventDefault(); open(); } });
    pop.addEventListener('keydown', e => {
      const list = opts(), i = list.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(true); }
      else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const n = list[(i + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % list.length]; if (n) n.focus(); }
      else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); const n = e.key === 'Home' ? list[0] : list[list.length - 1]; if (n) n.focus(); }
      else if (e.key === 'Tab') close();
    });
  }

  // a CSS colour as #rrggbb for a colour box; none given: el's own (prop of its computed style; a transparent background: none).
  // Read without touching the page (a probe element in the text would be seen as a change to it and stop a writing).
  let colorCtx = null;
  function toHex(c, el, prop) {
    if (c && /^#[0-9a-f]{6}$/i.test(c)) return c.toLowerCase();
    let v;
    if (c) {
      if (!colorCtx) colorCtx = document.createElement('canvas').getContext('2d');
      if (!colorCtx) return null;
      colorCtx.fillStyle = '#000'; colorCtx.fillStyle = c; v = colorCtx.fillStyle;
      if (/^#[0-9a-f]{6}$/i.test(v)) return v.toLowerCase();
    } else if (prop === 'color') v = el ? getComputedStyle(el).color : '';
    else {                                       // (the nearest background behind it: a text's own is usually transparent)
      for (let e = el; e; e = e.parentElement) {
        v = getComputedStyle(e).backgroundColor;
        if (!/^(transparent|rgba\([^)]*,\s*0\))$/.test(v)) break;
      }
    }
    const m = /rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?/.exec(v || '');
    if (!m || (m[4] !== undefined && parseFloat(m[4]) === 0)) return null;
    return '#' + [m[1], m[2], m[3]].map(x => Math.round(+x).toString(16).padStart(2, '0')).join('');
  }

  // ---- <anulekha-controls> ----
  const INK_LABELS = { black: 'Black', 'blue-black': 'Blue-black', blue: 'Blue', brown: 'Brown (iron gall)', red: 'Red', green: 'Green', gold: 'Gold',
                       silver: 'Silver', graphite: 'Graphite', soot: 'Soot', cut: 'Uncoloured' };
  class AnulekhaControls extends HTMLElement {
    connectedCallback() {
      if (this._built) return;
      this._built = true;
      this.innerHTML = '<span class="anulekha-group" role="group" aria-label="Writing">' +
        '<button type="button" class="anulekha-play" title="Watch this being written, stroke by stroke (W). Click a word while it writes to jump there."><span class="ico">▶</span><span class="lbl"></span><span class="prog"></span></button>' +
        '<button type="button" class="anulekha-speed" title="Writing speed (click to change)"></button>' +
        '<button type="button" class="anulekha-hand anulekha-menubtn" hidden aria-haspopup="listbox" aria-expanded="false" title="The hand that writes"><span class="cap">hand</span><span class="v"></span></button>' +
        '<button type="button" class="anulekha-guide anulekha-menubtn" aria-haspopup="listbox" aria-expanded="false" title="The outline: what shows faint under the pen and of the words still to come"><span class="cap">outline</span><span class="v"></span></button>' +
        '<button type="button" class="anulekha-surface anulekha-menubtn" aria-haspopup="listbox" aria-expanded="false" title="What it is written on"><span class="cap">on</span><span class="v"></span></button>' +
        '<label class="anulekha-swatch anulekha-bgcolor" title="Background colour: any colour for what it is written on"><input type="color" aria-label="Background colour"></label>' +
        '<button type="button" class="anulekha-ink anulekha-menubtn" aria-haspopup="listbox" aria-expanded="false" title="What it is written with, in what colour"><span class="cap">with</span><span class="v"></span></button>' +
        '<label class="anulekha-swatch anulekha-inkcolor" title="Pen colour: any colour for the ink"><input type="color" aria-label="Pen colour"></label>' +
        '<label class="anulekha-toolshow" title="Show what writes (a pencil, a pen, a quill, a chisel…) in place of the dot, on text of 28 px or more"><input type="checkbox" checked><span>tool</span></label>' +
        '<button type="button" class="anulekha-pen" aria-pressed="false" title="Pen: click any syllable to see it written large, numbered stroke by stroke (E; Esc to stop)">✎</button>' +
        '<span class="anulekha-busy" hidden role="progressbar" aria-label="Drawing the text in the hand"><span></span></span></span>';
      this.querySelector('.anulekha-play').addEventListener('click', () => write(this.textEl));
      this.querySelector('.anulekha-speed').addEventListener('click', () => {
        state.speedIdx = (state.speedIdx + 1) % SPEEDS.length;
        if (state.playing) state.playing.speed = SPEEDS[state.speedIdx][1];
        refresh();
      });
      this.querySelector('.anulekha-pen').addEventListener('click', () => setPen(!state.pen));
      // the hand menu: Traced, then Freehand, each with its Default first
      menu(this, this.querySelector('.anulekha-hand'), () => {
        const f = this.fontEl, list = f ? f.handList : [], isVar = h => h.settings.free === true;
        const item = h => ({ value: h.name, label: f.handLabel(h.name, true), on: h.name === f.hand });
        return [{ head: 'Traced' }].concat(list.filter(h => !isVar(h)).map(item), [{ head: 'Freehand' }], list.filter(isVar).map(item));
      }, v => { const f = this.fontEl; if (f) { f.setHand(v); try { localStorage.setItem('anulekha.hand.' + (f.getAttribute('name') || ''), v); } catch (e) { } } });
      // the outline menu: font form (the font's outline) or none; a hand variant also its own line
      menu(this, this.querySelector('.anulekha-guide'), () => {
        const t = this.textEl, f = this.fontEl, g = t ? t.outline : 'font';
        return GUIDES.filter(([v]) => v !== 'hand' || (f && f.free)).map(([value, , label]) => ({ value, label, on: value === g }));
      }, v => { const t = this.textEl; if (t) t.pickGuide(v); });
      // the surface menu: what it is written on
      // the surface menu: what it is written on, and its colour
      menu(this, this.querySelector('.anulekha-surface'), () => {
        const t = this.textEl, cur = t ? t.surface : 'paper', S = (A.SURFACES || {})[cur] || {}, L = t && t.look;
        const items = Object.entries(A.SURFACES || {}).map(([value, x]) => ({ value, label: x.label, on: value === cur }));
        const tints = Object.keys(S.tints || {}), tnow = L && L.tint;
        if (tints.length > 1) items.push({ head: 'Colour' }, ...tints.map(k => {
          const c = S.tints[k], hex = c && typeof c === 'object' ? c.bg : c;
          return { value: 'tint:' + k, label: k === 'page' ? 'The page’s own' : k[0].toUpperCase() + k.slice(1), on: (hex || null) === (tnow || null) };
        }));
        return items;
      }, v => { const t = this.textEl; if (!t) return; if (v.startsWith('tint:')) t.pickLook({ tint: v.slice(5) }); else t.pickSurface(v); });
      // the ink menu: what it is written with and its colour
      menu(this, this.querySelector('.anulekha-ink'), () => {
        const t = this.textEl, cur = t ? t.surface : 'paper', S = (A.SURFACES || {})[cur] || {}, L = t && t.look, I = L && L.ink;
        const items = [];
        if (S.plain) items.push({ value: 'ink:none', label: 'The page’s own', on: !I });
        (S.inks || []).forEach(k => items.push({ value: 'ink:' + k, label: A.INKS[k].label, on: !!L && L.inkName === k }));
        if (I && I.colors.length > 1) items.push({ head: 'Colour' }, ...I.colors.map(c => ({ value: 'color:' + c, label: INK_LABELS[c] || c, on: L.colorName === c })));
        return items;
      }, v => {
        const t = this.textEl; if (!t) return;
        const [k, x] = [v.slice(0, v.indexOf(':')), v.slice(v.indexOf(':') + 1)];
        if (k === 'ink') t.pickLook({ ink: x }); else if (k === 'color') t.pickLook({ color: x });
      });
      // the colour boxes (any colour: the background, the pen's ink; live while the colour is picked, a little behind) and
      // whether the tool is shown writing
      const pick = (sel, key) => {
        const inp = this.querySelector(sel + ' input');
        let tm = 0;
        const go = () => { clearTimeout(tm); const t = this.textEl; if (t) t.pickLook({ [key]: inp.value }); };
        inp.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(go, 150); });
        inp.addEventListener('change', go);
      };
      pick('.anulekha-bgcolor', 'tint');
      pick('.anulekha-inkcolor', 'color');
      this.querySelector('.anulekha-toolshow input').addEventListener('change', e => { const t = this.textEl; if (t) t.pickTool(e.target.checked ? 'auto' : 'dot'); });
      const sd = this.getAttribute('surface'), ts = this.textEl;     // (the page's default, unless the text says its own)
      if (ts && sd && !ts.hasAttribute('surface')) ts.setAttribute('surface', sd);
      // defaults from the page: outline (for the text, unless it says its own), speed, hand
      const t0 = this.textEl, gd = this.getAttribute('outline') || this.getAttribute('guide');
      if (t0 && gd && !t0.hasAttribute('outline') && !t0.hasAttribute('guide') && gd !== 'auto') t0.setAttribute('outline', gd);
      if (this.hasAttribute('speed')) this.speed = this.getAttribute('speed');
      this.applyHide();
      // the font's hands, once known (a change of hand redraws the texts: anulekha-font); the
      // reader's last pick, else the page's hand attribute
      const f = this.fontEl;
      if (f) {
        f.addEventListener('anulekha-hand', () => this.refresh());
        f.loadHands().then(() => {
          let want = null; try { want = localStorage.getItem('anulekha.hand.' + (f.getAttribute('name') || '')); } catch (e) { }
          if (!(want && f.handList.some(h => h.name === want))) want = this.getAttribute('hand');
          if (want && f.handList.some(h => h.name === want) && want !== f.hand) f.setHand(want);
          this.refresh();
        });
      }
      this.refresh();
    }
    // script: the panel's settings (hand: a name the font offers; outline: font | hand | off, for the
    // kind of hand in use; speed: ½ … 8, the nearest step, shared by the page)
    get hand() { const f = this.fontEl; return f ? f.hand : 'Default'; }
    set hand(name) { const f = this.fontEl; if (f) f.loadHands().then(() => f.setHand(name)); }
    get outline() { const t = this.textEl; return t ? t.outline : 'font'; }
    set outline(v) { const t = this.textEl; if (t) t.pickGuide(v); }
    get speed() { return SPEEDS[state.speedIdx][1]; }
    set speed(v) {
      const x = parseFloat(String(v).replace('½', '0.5'));
      if (!isFinite(x)) return;
      let k = 0;
      SPEEDS.forEach(([, s], i) => { if (Math.abs(Math.log(s / x)) < Math.abs(Math.log(SPEEDS[k][1] / x))) k = i; });
      state.speedIdx = k;
      if (state.playing) state.playing.speed = SPEEDS[k][1];
      refresh();
    }
    get fontEl() { const t = this.textEl; return t ? t.fontEl : fontFor(this); }
    get textEl() {
      const id = this.getAttribute('for');
      return id ? document.getElementById(id) : this.closest('anulekha-text');
    }
    get label() { return this.getAttribute('label') || 'Write'; }
    // hide: the parts not shown (hand outline surface ink colors tool speed pen, or settings: all of them, Write stays); what
    // the page set still applies, the reader just can't change it
    static get observedAttributes() { return ['hide']; }
    attributeChangedCallback(name) { if (name === 'hide' && this._built) this.applyHide(); }
    hides(part) {
      const h = (this.getAttribute('hide') || '').toLowerCase().split(/[\s,]+/);
      return h.includes('settings') || h.includes('all') || h.includes(part);
    }
    applyHide() {
      const off = new Set();
      for (const [part, sels] of Object.entries(HIDE_PARTS)) if (this.hides(part)) sels.forEach(x => off.add(x));
      for (const sels of Object.values(HIDE_PARTS)) sels.forEach(x => { const el = this.querySelector(x); if (el) el.toggleAttribute('data-off', off.has(x)); });
      if (this.hides('pen') && state.pen) setPen(false);
    }
    refresh(pct) {
      const play = this.querySelector('.anulekha-play');
      if (!play) return;
      const on = !!state.playing;
      play.querySelector('.ico').textContent = on ? '■' : '▶';
      play.querySelector('.lbl').textContent = on ? 'Stop' : this.label;
      play.querySelector('.prog').textContent = on && pct ? pct : '';
      this.querySelector('.anulekha-speed').textContent = SPEEDS[state.speedIdx][0];
      this.querySelector('.anulekha-pen').setAttribute('aria-pressed', String(state.pen));
      const f = this.fontEl, t = this.textEl, list = f ? f.handList : [];
      const hb = this.querySelector('.anulekha-hand');
      hb.hidden = list.length < 2;
      hb.querySelector('.v').textContent = f ? f.handLabel(f.hand) : '';
      hb.setAttribute('aria-label', 'Hand: ' + (f ? f.hand : ''));
      const g = t ? t.outline : 'font', gl = (GUIDES.find(x => x[0] === g) || GUIDES[0])[1];
      const gb = this.querySelector('.anulekha-guide');
      gb.querySelector('.v').textContent = gl;
      gb.setAttribute('aria-label', 'Outline: ' + gl);
      const sb = this.querySelector('.anulekha-surface'), sl = ((A.SURFACES || {})[t ? t.surface : 'paper'] || { label: 'Page' }).label;
      sb.hidden = !A.SURFACES;
      sb.querySelector('.v').textContent = sl;
      sb.setAttribute('aria-label', 'Written on: ' + sl);
      const ib = this.querySelector('.anulekha-ink'), L = t && t.look, il = L && L.ink ? L.ink.label : 'Page';
      ib.hidden = !A.INKS;
      ib.querySelector('.v').textContent = il;
      ib.setAttribute('aria-label', 'Written with: ' + il);
      const bgIn = this.querySelector('.anulekha-bgcolor input'), inkIn = this.querySelector('.anulekha-inkcolor input');
      bgIn.parentElement.hidden = inkIn.parentElement.hidden = !A.SURFACES;
      if (t && document.activeElement !== bgIn) bgIn.value = toHex(L && L.tint, t, 'background-color') || '#ffffff';
      if (t && document.activeElement !== inkIn) inkIn.value = toHex(L && L.color, t, 'color') || '#000000';
      const tb = this.querySelector('.anulekha-toolshow'), tcb = tb.querySelector('input'), I = L && L.ink, tl = I && I.tool && A.TOOLS && A.TOOLS[I.tool];
      tb.hidden = !A.TOOLS;
      tcb.checked = !t || t.tool !== 'dot';
      tcb.disabled = !tl;
      tb.classList.toggle('off', !tl);
      tb.title = tl ? 'Show the ' + tl.label.toLowerCase() + ' writing, in place of the dot (on text of 28 px or more)'
                    : 'The page’s own ink is written with a dot: pick an ink (with ▾) to see its tool';
      const busy = this.querySelector('.anulekha-busy'), pr = t ? t.progress : null;
      busy.hidden = pr === null;
      if (pr !== null) { busy.firstChild.style.width = (100 * pr).toFixed(1) + '%'; busy.setAttribute('aria-valuenow', String(Math.round(100 * pr))); }
    }
    showError(err) {
      const play = this.querySelector('.anulekha-play');
      if (play) play.title = "Couldn't load the shaping engine: " + err.message;
    }
  }

  // ---- practice (✎ Trace): the learner writes over the letter, each line checked against its plan ----
  // Each line is matched against the strokes still to write (dynamic time warping of the line against the stroke,
  // forwards and backwards, open at the end so a stroke may be written in pieces): which stroke it is (order), which way
  // (direction), where it starts (start), how close (shape), where the pen lifted (lifts) and how many times it sped up
  // and slowed (fluency). The learner's letter is shown beside the font's at the end. (Copy and write-from-memory were
  // tried and dropped: a learner's own form of a letter may be right and still differ from the font's, and a beginner
  // can't be told right from wrong by comparing shapes alone.)
  const PR = {
    // px: how far a line may stray: by the stroke's width, but at least a share of the letter's size (S: its larger side),
    // so a thin font's letter is not traced to a hair
    tol: (w, strict, S = 0) => strict ? Math.max(0.8 * w, 0.035 * S, 7) : Math.max(1.5 * w, 0.07 * S, 12),
    len(P) { let L = 0; for (let i = 1; i < P.length; i++) L += Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); return L; },
    // points every `step` along a polyline (the last kept)
    resample(P, step) {
      if (P.length < 2) return P.map(p => [p[0], p[1]]);
      const out = [[P[0][0], P[0][1]]];
      let need = step;
      for (let i = 1; i < P.length; i++) {
        let a = P[i - 1], b = P[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
        while (d >= need && d > 0) {
          const u = need / d, q = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
          out.push(q); a = q; d -= need; need = step;
        }
        need -= d;
      }
      const z = P[P.length - 1], y = out[out.length - 1];
      if (Math.hypot(z[0] - y[0], z[1] - y[1]) > 0.3 * step) out.push([z[0], z[1]]);
      return out;
    },
    // n points evenly along
    even(P, n) {
      const c = [0];
      for (let i = 1; i < P.length; i++) c.push(c[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
      const L = c[c.length - 1], out = [];
      for (let s = 0, i = 1; s < n; s++) {
        const t = L * s / (n - 1);
        while (i < P.length - 1 && c[i] < t) i++;
        const a = P[Math.max(0, i - 1)], b = P[Math.min(i, P.length - 1)], d = c[Math.min(i, P.length - 1)] - c[Math.max(0, i - 1)];
        const u = d > 0 ? Math.max(0, Math.min(1, (t - c[i - 1]) / d)) : 0;
        out.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]);
      }
      return out;
    },
    // the learner's letter against the font's, as forms: the rotation (within ±20°), scale (0.6–1.6) and shift that best
    // lay the learner's points (pairs [[learner, font], ...]) on the font's, then the mean distance left
    similar(pairs) {
      const n = pairs.length;
      if (n < 2) return { res: 0 };
      let ax = 0, ay = 0, bx = 0, by = 0;
      pairs.forEach(([a, b]) => { ax += a[0]; ay += a[1]; bx += b[0]; by += b[1]; });
      ax /= n; ay /= n; bx /= n; by /= n;
      let sxx = 0, sxy = 0, aa = 0;
      pairs.forEach(([a, b]) => { const u = a[0] - ax, v = a[1] - ay, p = b[0] - bx, q = b[1] - by; sxx += u * p + v * q; sxy += u * q - v * p; aa += u * u + v * v; });
      const lim = 20 * Math.PI / 180, th = Math.max(-lim, Math.min(lim, Math.atan2(sxy, sxx)));
      const c = Math.cos(th), si = Math.sin(th);
      let num = 0; pairs.forEach(([a, b]) => { const u = a[0] - ax, v = a[1] - ay; num += (c * u - si * v) * (b[0] - bx) + (si * u + c * v) * (b[1] - by); });
      const k = Math.max(0.6, Math.min(1.6, aa > 1e-9 ? num / aa : 1));
      let res = 0;
      pairs.forEach(([a, b]) => { const u = a[0] - ax, v = a[1] - ay; res += Math.hypot(bx + k * (c * u - si * v) - b[0], by + k * (si * u + c * v) - b[1]); });
      return { res: res / n, k, th };
    },
    // the part of a stroke from arc length a to b
    sub(st, a, b) {
      const out = [], c = st.c, P = st.pts, at = s => { let i = 1; while (i < c.length - 1 && c[i] < s) i++; const u = c[i] > c[i - 1] ? (s - c[i - 1]) / (c[i] - c[i - 1]) : 0;
        return [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * u, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * u]; };
      out.push(at(a));
      for (let i = 0; i < c.length; i++) if (c[i] > a && c[i] < b) out.push([P[i][0], P[i][1]]);
      out.push(at(b));
      return out;
    },
    // A (the learner's line) against B (the stroke from where the learner is due): A's start with B's start, A's end
    // anywhere along B. -> { cost: mean distance along the warping path, end: how far along B (px) }
    dtw(A, B, step) {
      const n = A.length, m = B.length, INF = 1e18;
      if (!n || !m) return { cost: INF, end: 0 };
      const D = new Float64Array(n * m).fill(INF), C = new Float64Array(n * m);
      const d = (i, j) => Math.hypot(A[i][0] - B[j][0], A[i][1] - B[j][1]);
      for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) {
        const here = d(i, j), at = i * m + j;
        if (!i && !j) { D[0] = here; C[0] = 1; continue; }
        let p = -1;                                    // the cheapest way here: from above, the left or the diagonal
        if (i && (p < 0 || D[at - m] < D[p])) p = at - m;
        if (j && (p < 0 || D[at - 1] < D[p])) p = at - 1;
        if (i && j && D[at - m - 1] <= D[p]) p = at - m - 1;
        D[at] = D[p] + here; C[at] = C[p] + 1;
      }
      let bj = 0, bm = INF;
      for (let j = 0; j < m; j++) { const v = D[(n - 1) * m + j] / C[(n - 1) * m + j]; if (v < bm) { bm = v; bj = j; } }
      return { cost: bm, end: Math.min(bj * step, PR.len(B)) };
    },
    // how many times the pen sped up and slowed again in a line (points [x, y, t ms]): peaks of its speed, smoothed
    peaks(P) {
      if (P.length < 4) return 1;
      const T0 = P[0][2], T1 = P[P.length - 1][2];
      if (!(T1 - T0 > 30)) return 1;
      const v = [];
      for (let t = T0, i = 1; t <= T1; t += 10) {
        while (i < P.length - 1 && P[i][2] < t) i++;
        const a = P[Math.max(0, i - 1)], b = P[i], dt = Math.max(1, b[2] - a[2]);
        v.push(Math.hypot(b[0] - a[0], b[1] - a[1]) / dt);
      }
      const sm = v.map((_, i) => { let s = 0, n = 0; for (let j = i - 3; j <= i + 3; j++) if (j >= 0 && j < v.length) { s += v[j]; n++; } return s / n; });
      const top = Math.max(...sm, 1e-9);
      let peaks = 0, low = Infinity, up = false, hi = 0;
      sm.forEach(x => {
        if (!up && x > low + 0.15 * top && x > 0.2 * top) { up = true; hi = x; }
        if (up) { hi = Math.max(hi, x); if (x < hi - 0.15 * top) { peaks++; up = false; low = x; } }
        else low = Math.min(low, x);
      });
      return Math.max(1, peaks + (up ? 1 : 0));
    },
    key(fontEl) {
      const m = fontEl && fontEl.manifest;
      return m && m.name ? (m.project || '') + '/' + m.name : (fontEl && (fontEl.getAttribute('package') || fontEl.family)) || 'page';
    },
    store() { try { return JSON.parse(localStorage.getItem('anulekha-practice') || '{}'); } catch (e) { return {}; } },
    // the best marks so far for the letters of a font: { text: { trace: stars, copy: stars, memory: stars } }
    marksOf(fontEl) { return PR.store()[PR.key(fontEl)] || {}; },
    save(fontEl, text, level, stars) {
      const all = PR.store(), k = PR.key(fontEl), mine = all[k] = all[k] || {}, m = mine[text] = mine[text] || {};
      m[level] = Math.max(m[level] || 0, stars);
      try { localStorage.setItem('anulekha-practice', JSON.stringify(all)); } catch (e) { }
    },
  };
  A.practiceMarks = fontEl => PR.marksOf(fontEl || fontFor(document.body));
  const STARS = n => '★'.repeat(n) + '☆'.repeat(3 - n);

  // one practice session on an <anulekha-teach>: the learner traces the letter, each line checked
  class Practice {
    constructor(t) {
      this.t = t; this.each = t.getAttribute('check') !== 'end'; this.strict = t.hasAttribute('strict');
      this.lines = []; this.faults = []; this.over = false;
      const box = t.querySelector('.anulekha-teach-box');
      this.pad = svgEl('svg', { class: 'anulekha-pad', 'aria-label': 'Write here' });
      this.ink = svgEl('g', { class: 'ink' }); this.hintG = svgEl('g', { class: 'hint' });
      this.pad.append(this.hintG, this.ink);
      box.appendChild(this.pad);
      this.wire();
    }
    async begin() {
      const t = this.t;
      this.plan = t.W.plan(t.letterEl, {});
      await this.plan.ready();
      if (this.gone) return;
      this.measure();
      this.progress = this.exp.map(() => 0);
      this.showMarks();
      this.say('Write over the letter, starting at 1');
    }
    // the strokes in the pad's own coordinates (the page may scroll or the box move between strokes)
    measure() {
      const r = this.pad.getBoundingClientRect();
      this.exp = this.plan.strokes().map(e => Object.assign({}, e, { pts: e.pts.map(p => [p[0] - r.left, p[1] - r.top]) }));
      this.w = Math.max(2, ...this.exp.map(e => e.w));
      const xs = this.exp.flatMap(e => e.pts.map(p => p[0])), ys = this.exp.flatMap(e => e.pts.map(p => p[1]));
      this.S = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), 4 * this.w);
      this.tol = PR.tol(this.w, this.strict, this.S);
      this.step = Math.max(2.5, this.w / 3);
    }
    say(text) { const m = this.t.querySelector('.anulekha-practice-msg'); if (m) m.textContent = text || ' '; }
    get next() { return this.progress.findIndex((p, j) => p < this.exp[j].total - 1e-6); }
    done(j) { return this.progress[j] >= this.exp[j].total - 1e-6; }
    showMarks() {
      if (!this.plan) return;
      this.marks = this.plan.marks();                  // (the plan redraws when its box changes size: its marks are new then)
      const e = this.next;
      // written strokes' marks fade, the part due is dark
      const due = e < 0 ? null : this.marks.find(y => y.stroke === e && !this.partDone(y));
      this.marks.forEach(x => {
        x.mk.classList.toggle('done', e < 0 || x.stroke < e || (x.stroke === e && this.partDone(x)));
        x.mk.classList.toggle('now', x === due);
        if (x.air) x.air.style.opacity = e >= 0 && x.stroke <= e ? '' : '0.3';
      });
    }
    partDone(x) {                                     // a part is written when the stroke's progress passed its end
      const e = this.exp[x.stroke], k = this.marks.filter(y => y.stroke === x.stroke).indexOf(x);
      return this.progress[x.stroke] >= (k < e.bounds.length ? e.bounds[k] : e.total) - this.tol * 0.5;
    }
    wire() { penInput(this.pad, this.ink, () => 0.85 * this.w, () => !this.over && !!this.exp, c => this.lineDone(c)); }
    // one line written: which stroke it is, and how it was written
    lineDone(c) {
      this.measure();
      const raw = c.pts, L0 = raw.map(p => [p[0], p[1]]), len = PR.len(L0);
      const e = this.next;
      if (e < 0) { c.el.remove(); return; }
      const cand = [], tap = len < Math.max(1.5 * this.w, 14);        // a tap: for a dot
      for (const j of this.exp.map((x, j) => j).filter(j => !this.done(j))) {
        const st = this.exp[j];
        if (st.dot) {
          if (!tap && len > 3 * this.w) continue;
          const ctr = st.pts[0], cx = L0.reduce((a, p) => a + p[0], 0) / L0.length, cy = L0.reduce((a, p) => a + p[1], 0) / L0.length;
          cand.push({ j, rev: false, cost: Math.hypot(cx - ctr[0], cy - ctr[1]), end: st.total, startErr: 0, dot: true });
          continue;
        }
        if (tap) continue;
        const from = this.progress[j], B = PR.resample(PR.sub(st, from, st.total), this.step);
        for (const rev of [false, true]) {
          const A = PR.resample(rev ? L0.slice().reverse() : L0, this.step), r = PR.dtw(A, B, this.step);
          cand.push({ j, rev, cost: r.cost, end: from + r.end, startErr: Math.hypot(A[0][0] - B[0][0], A[0][1] - B[0][1]) });
        }
        // the line runs on into the next stroke (the pen not lifted where it should be)
        const k = j + 1;
        if (j === e && k < this.exp.length && !this.exp[k].dot && !this.done(k)) {
          const B2 = PR.resample(PR.sub(st, from, st.total).concat(PR.sub(this.exp[k], 0, this.exp[k].total)), this.step);
          const A = PR.resample(L0, this.step), r = PR.dtw(A, B2, this.step), first = st.total - from;
          if (r.end > first + this.tol) cand.push({ j, rev: false, cost: r.cost, end: st.total, joined: { k, end: Math.min(this.exp[k].total, r.end - first - PR.len([st.pts[st.pts.length - 1], this.exp[k].pts[0]])) }, startErr: Math.hypot(A[0][0] - B2[0][0], A[0][1] - B2[0][1]) });
        }
      }
      cand.sort((a, b) => a.cost - b.cost);
      let best = cand[0];
      // the due stroke, the right way, nearly as good as the best: taken (a retrace fits both ways)
      const due = cand.filter(x => x.j === e && !x.rev).sort((a, b) => a.cost - b.cost)[0];
      if (best && due && best !== due && due.cost <= Math.max(best.cost * 1.15, best.cost + 0.15 * this.tol) && due.cost <= this.tol) best = due;
      const line = { pts: raw, el: c.el };
      this.lines.push(line);
      const num = j => this.exp[j].pen || j + 1;
      const fault = (kind, j) => { this.faults.push({ kind, stroke: j }); line.bad = true; c.el.classList.add('bad'); };
      const refuse = (kind, msg, j) => {               // each stroke: shown, the right one drawn along, written again
        this.faults.push({ kind, stroke: j });
        c.el.classList.add('bad');
        this.say(msg);
        this.hint(e);
        setTimeout(() => { c.el.classList.add('gone'); setTimeout(() => c.el.remove(), 400); }, 650);
        this.lines.pop();
      };
      if (!best || best.cost > 1.25 * this.tol || (best.dot && best.cost > 2 * this.tol)) {
        if (this.each) return refuse('shape', best && best.j === e ? `Stay closer to the line: stroke ${num(e)} again` : `Not quite: write stroke ${num(e)}, starting at its number`, e);
        fault('shape', e); return this.after();
      }
      if (best.j !== e) { if (this.each) return refuse('order', `That is stroke ${num(best.j)}: stroke ${num(e)} comes first`, best.j); fault('order', best.j); }
      if (best.rev) { if (this.each) return refuse('direction', `Stroke ${num(best.j)} goes the other way: start at its number`, best.j); fault('direction', best.j); }
      // taken: how far along the stroke, where it started, how close
      const j = best.j, st = this.exp[j];
      line.stroke = j; line.cost = best.cost; line.dot = !!best.dot;
      // what of the letter this line wrote (for comparing the forms at the end): its stroke from where the learner was
      // to where the line ended (and on into the next one, when it ran on)
      const L1 = best.rev ? L0.slice().reverse() : L0;
      line.font = best.dot ? [st.pts[0]] : PR.sub(st, this.progress[j], Math.min(st.total, best.end));
      if (best.joined) line.font = line.font.concat(PR.sub(this.exp[best.joined.k], 0, Math.max(1e-6, best.joined.end)));
      line.mine = best.dot ? [[L0.reduce((a, p) => a + p[0], 0) / L0.length, L0.reduce((a, p) => a + p[1], 0) / L0.length]] : L1;
      if (!best.dot && best.startErr > 1.5 * this.tol && this.progress[j] === 0) this.faults.push({ kind: 'start', stroke: j });
      // a line stopping short of a stroke's end, away from a turn where its parts meet, is a lift in the wrong place
      const end = best.end;
      if (!best.dot && end < st.total - this.tol && !st.bounds.some(s => Math.abs(end - s) < 1.5 * this.tol)) this.faults.push({ kind: 'lift', stroke: j });
      this.progress[j] = end >= st.total - this.tol ? st.total : Math.max(this.progress[j], end);
      if (best.joined) {
        this.faults.push({ kind: 'join', stroke: j });
        const k = best.joined.k; this.progress[k] = Math.max(this.progress[k], best.joined.end >= this.exp[k].total - this.tol ? this.exp[k].total : best.joined.end);
      }
      line.peaks = PR.peaks(raw); line.parts = Math.max(1, (st.bounds || []).length + 1);
      if (this.each) this.say(this.next < 0 ? '' : `Good: now stroke ${num(this.next)}`);
      this.after();
    }
    after() {
      this.showMarks();
      if (this.next < 0) this.finish();
    }
    // show the stroke due: drawn along, from where the learner is
    hint(j) {
      if (j < 0) return;
      this.hintG.textContent = '';
      const st = this.exp[j], P = PR.sub(st, this.progress[j], st.total);
      const path = svgEl('path', { d: pathD(P) });
      path.setAttribute('stroke-width', (0.6 * this.w).toFixed(1));
      this.hintG.appendChild(path);
      const L = PR.len(P) || 1;
      path.style.strokeDasharray = L; path.style.strokeDashoffset = L;
      path.getBoundingClientRect();
      path.style.transition = `stroke-dashoffset ${Math.min(1.4, 0.4 + L / 600)}s ease-in-out`;
      path.style.strokeDashoffset = 0;
      clearTimeout(this._hint); this._hint = setTimeout(() => { path.style.transition = 'opacity 0.6s'; path.style.opacity = 0; }, 2200);
    }
    // the marks (kept: the best stars per letter), and the learner's letter beside the font's
    finish() {
      if (this.over) return;
      this.over = true;
      const exp = this.exp, n = exp.length;
      const count = k => this.faults.filter(f => f.kind === k);
      const strokesBy = k => new Set(count(k).map(f => f.stroke)).size;
      const good = this.lines.filter(l => l.stroke !== undefined && !l.dot);
      // shape: the forms compared, the learner's letter laid on the font's first (where, how large, how tilted don't count);
      // what is left, as a share of the letter's size: 2 % or less is full marks, 15 % or more none
      const pairs = [];
      this.lines.filter(l => l.font && l.mine).forEach(l => {
        if (l.font.length === 1) { pairs.push([l.mine[0], l.font[0]]); return; }
        const m = Math.max(4, Math.round(PR.len(l.font) / (0.02 * this.S)));
        // the learner's line smoothed over ±4 % of the letter first: a shaky line is longer, and points paired by the way
        // along it would drift out of step with the font's
        const R = PR.resample(l.mine, 0.01 * this.S), k = 4;
        const sm = R.map((p, i) => { let x = 0, y = 0, c = 0; for (let q = Math.max(0, i - k); q <= Math.min(R.length - 1, i + k); q++) { x += R[q][0]; y += R[q][1]; c++; } return [x / c, y / c]; });
        if (sm.length > 1) { sm[0] = R[0]; sm[sm.length - 1] = R[R.length - 1]; }
        const a = PR.even(sm, m), b = PR.even(l.font, m);
        a.forEach((p, i) => pairs.push([p, b[i]]));
      });
      const fit = PR.similar(pairs), shape = pairs.length ? Math.max(0, Math.min(1, 1 - (fit.res / this.S - 0.02) / 0.13)) : 0;
      // on the line: how far the lines kept from the letter where it is (tracing), apart from their form
      const off = good.length ? good.reduce((a, l) => a + l.cost, 0) / good.length : 0, onLine = off <= 0.6 * this.tol;
      const flu = good.length ? good.reduce((a, l) => a + Math.min(1, l.parts / l.peaks), 0) / good.length : 0;
      const order = strokesBy('order'), dir = strokesBy('direction'), start = strokesBy('start'), lifts = count('lift').length + count('join').length;
      const stars = (order + dir + start + lifts === 0 && shape >= 0.75) ? 3 : (order + dir <= 1 && shape >= 0.55) ? 2 : 1;
      const res = { text: this.t.text, stars, order, direction: dir, start, shape, onLine, off: off / this.S, fluency: flu, lifts, strokes: n,
                    tries: this.each ? this.faults.length : 0 };
      this.result = res;
      PR.save(this.t.f, this.t.text, 'trace', stars);
      this.t.showResult(res, this.compare());
      this.t.dispatchEvent(new CustomEvent('anulekha-practice', { bubbles: true, detail: res }));
    }
    // the learner's lines and the font's strokes, side by side at one scale
    compare() {
      const lt = this.exp, all = this.lines.flatMap(l => l.pts).concat(lt.flatMap(e => e.pts));
      if (!all.length) return null;
      const pad = 1.2 * this.w, x0 = Math.min(...all.map(p => p[0])) - pad, x1 = Math.max(...all.map(p => p[0])) + pad;
      const y0 = Math.min(...all.map(p => p[1])) - pad, y1 = Math.max(...all.map(p => p[1])) + pad;
      const vb = `${x0.toFixed(1)} ${y0.toFixed(1)} ${(x1 - x0).toFixed(1)} ${(y1 - y0).toFixed(1)}`;
      const fig = (cap, paths) => `<figure><svg viewBox="${vb}" aria-hidden="true">${paths}</svg><figcaption>${cap}</figcaption></figure>`;
      const yours = this.lines.map(l => `<path class="${l.bad ? 'bad' : ''}" d="${pathD(l.pts)}" stroke-width="${(0.85 * this.w).toFixed(1)}"/>`).join('');
      const font = lt.map(e => e.dot ? `<circle cx="${e.pts[0][0].toFixed(1)}" cy="${e.pts[0][1].toFixed(1)}" r="${Math.max(e.R, 0.5 * e.w).toFixed(1)}"/>`
        : `<path d="${pathD(e.pts)}" stroke-width="${e.w.toFixed(1)}"/>`).join('');
      return `<div class="anulekha-compare">${fig('Yours', yours)}${fig('The letter', font)}</div>`;
    }
    stop() {
      this.gone = true; this.over = true;
      clearTimeout(this._hint);
      if (this.plan) this.plan.remove();
      this.pad.remove();
    }
  }
  // ✍ Copy: the letter with its plan, an empty space beside it on the same lines; the learner writes there, then sees
  // the two side by side, numbered, and both written again: the letter, then the learner's. Nothing is marked.
  class Copy {
    constructor(t) {
      this.t = t; this.lines = []; this.over = false;
      const letter = t.letterEl, r = letter.getBoundingClientRect();
      this.area = document.createElement('div');
      this.area.className = 'anulekha-copy-area';
      this.area.style.width = Math.max(r.width * 1.25, r.height * 0.7).toFixed(0) + 'px';
      this.area.style.alignSelf = 'stretch';
      letter.after(this.area);
      this.pad = svgEl('svg', { class: 'anulekha-pad', 'aria-label': 'Write the letter here' });
      this.ink = svgEl('g', { class: 'ink' });
      this.pad.appendChild(this.ink);
      this.area.appendChild(this.pad);
      t.drawLines();
      this.buttons(false);
      penInput(this.pad, this.ink, () => 0.85 * (this.w || 3), () => !this.over && !!this.w, c => { this.lines.push(c); this.say(); });
    }
    async begin() {
      const t = this.t;
      this.plan = t.W.plan(t.letterEl, {});
      await this.plan.ready();
      if (this.gone) return;
      const st = this.plan.strokes();
      this.font = st;
      this.w = Math.max(2, ...st.map(e => e.w));
      this.say('Write it in the space beside it, following the numbers');
    }
    say(text) {
      const m = this.t.querySelector('.anulekha-practice-msg');
      if (m) m.textContent = text || (this.lines.length ? `${this.lines.length} line${this.lines.length === 1 ? '' : 's'}: Done when it is written` : ' ');
    }
    buttons(off) { this.t.querySelectorAll('.anulekha-practice-bar [data-copy]').forEach(b => { b.disabled = off; }); }
    undo() { if (this.over) return; const c = this.lines.pop(); if (c) c.el.remove(); this.say(); }
    done() {
      if (this.over || !this.lines.length) return;
      this.over = true;
      this.buttons(true);
      const t = this.t, el = t.querySelector('.anulekha-teach-result');
      const k = t.hasAttribute('compact') ? 72 : 130;
      const pr = this.pad.getBoundingClientRect();
      const mine = this.lines.map(l => ({ pts: l.pts.map(p => [p[0], p[1], p[2]]) }));
      const fontS = this.font.map((e, j) => ({ pts: e.pts.map(p => [p[0] - pr.left, p[1] - pr.top]), dot: e.dot, R: e.R, num: j + 1 }));   // by stroke, as the learner's lines
      const box = P => { const xs = P.map(p => p[0]), ys = P.map(p => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
      const bm = box(mine.flatMap(l => l.pts)), bf = box(fontS.flatMap(e => e.pts));
      const H = Math.max(bm[3] - bm[1], bf[3] - bf[1], 4 * this.w), f = k / H, r = Math.max(0.9 * this.w, (k < 100 ? 0.09 : 0.065) * H), pad = Math.max(1.4 * this.w, 1.2 * r);
      const fig = (cap, b, body) => {
        const vb = [b[0] - pad, b[1] - pad, b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad];
        return `<figure><svg viewBox="${vb.map(v => v.toFixed(1)).join(' ')}" style="height:${(vb[3] * f).toFixed(0)}px;width:${(vb[2] * f).toFixed(0)}px;max-width:none" aria-hidden="true">${body}</svg><figcaption>${cap}</figcaption></figure>`;
      };
      const num = (p, n) => `<g class="mark"><circle class="ring" cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="${r.toFixed(1)}" stroke-width="${(0.12 * r).toFixed(2)}"/><text class="num" x="${p[0].toFixed(1)}" y="${p[1].toFixed(1)}" style="font-size:${(1.2 * r).toFixed(1)}px">${n}</text></g>`;
      const yours = mine.map((l, i) => `<path d="${pathD(l.pts)}" stroke-width="${(0.85 * this.w).toFixed(1)}"/>`).join('') + mine.map((l, i) => num(l.pts[0], i + 1)).join('');
      const theirs = fontS.map(e => e.dot ? `<circle cx="${e.pts[0][0].toFixed(1)}" cy="${e.pts[0][1].toFixed(1)}" r="${Math.max(e.R || 0, 0.5 * this.w).toFixed(1)}"/>`
        : `<path d="${pathD(e.pts)}" stroke-width="${this.w.toFixed(1)}"/>`).join('') + fontS.filter(e => !e.dot).map(e => num(e.pts[0], e.num)).join('');
      el.innerHTML = `<div class="anulekha-compare">${fig('The letter', bf, theirs)}${fig('Yours', bm, yours)}</div>` +
        '<button type="button" class="anulekha-compare-play">▶ Watch both</button>';
      el.hidden = false;
      const play = el.querySelector('.anulekha-compare-play');
      play.addEventListener('click', () => this.replay(el, mine, fontS));
      if (t.contains(document.activeElement) || document.activeElement === document.body) play.focus({ preventScroll: true });   // Done is disabled now: keys (Esc) stay with the card
      this.say('Compare them: the order, the way each line goes, the form');
      this.replay(el, mine, fontS);
      t.dispatchEvent(new CustomEvent('anulekha-copy', { bubbles: true, detail: { text: t.text, lines: mine.map(l => l.pts) } }));
    }
    // both written again, one after the other: first the letter (left), its strokes in order at an even pace, then the
    // learner's (right), at their own pace (pauses between lines at most 0.4 s)
    replay(el, mine, fontS) {
      cancelAnimationFrame(this._raf);
      const [svB, svA] = el.querySelectorAll('.anulekha-compare svg');
      const pA = [...svA.querySelectorAll('path')], pB = [...svB.querySelectorAll('path, circle:not(.ring)')];
      const mkA = [...svA.querySelectorAll('.mark')], mkB = [...svB.querySelectorAll('.mark')];
      // the letter's: a stroke as long as the letter is tall in 0.8 s (at least 0.3 s), 250 ms between strokes, a dot a tap
      const fp = fontS.flatMap(e => e.pts), ext = Math.max(4 * this.w, ...[0, 1].map(d => Math.max(...fp.map(p => p[d])) - Math.min(...fp.map(p => p[d]))));
      const lens = fontS.map(e => e.dot ? 0 : PR.len(e.pts)), v = ext / 800;
      let u = 0;
      const B = fontS.map((e, i) => { if (i) u += 250; const it = { start: u, dur: e.dot ? 150 : Math.max(300, lens[i] / v), L: lens[i] || 0.01 }; u += it.dur; return it; });
      // then the learner's: each line's points by time, the gaps shortened
      let T = u + 600;
      const A = mine.map((l, i) => {
        const t0 = l.pts[0][2], c = [0];
        for (let q = 1; q < l.pts.length; q++) c.push(c[q - 1] + Math.hypot(l.pts[q][0] - l.pts[q - 1][0], l.pts[q][1] - l.pts[q - 1][1]));
        if (i) T += Math.min(400, Math.max(120, t0 - (mine[i - 1].pts[mine[i - 1].pts.length - 1][2])));
        const it = { start: T, times: l.pts.map(p => T + (p[2] - t0)), c, L: c[c.length - 1] || 0.01 };
        T = it.times[it.times.length - 1];
        return it;
      });
      const show = (path, frac, L) => { if (path.tagName === 'circle') { path.style.opacity = frac > 0 ? 1 : 0; return; } path.style.opacity = frac > 0 ? '' : 0; path.style.strokeDasharray = `${L} ${L}`; path.style.strokeDashoffset = (L * (1 - frac)).toFixed(2); };
      const t0 = performance.now();
      const tick = now => {
        const t = now - t0;
        A.forEach((it, i) => {
          let s = 0;
          if (t >= it.times[it.times.length - 1]) s = it.L;
          else if (t > it.start) { let q = 1; while (q < it.times.length - 1 && it.times[q] < t) q++; const d = it.times[q] - it.times[q - 1]; s = it.c[q - 1] + (it.c[q] - it.c[q - 1]) * (d > 0 ? (t - it.times[q - 1]) / d : 1); }
          show(pA[i], s / it.L, it.L); if (mkA[i]) mkA[i].style.opacity = t >= it.start ? 1 : 0;
        });
        let k = 0;
        B.forEach((it, i) => { show(pB[i], Math.max(0, Math.min(1, (t - it.start) / it.dur)), it.L); if (!fontS[i].dot && mkB[k]) mkB[k++].style.opacity = t >= it.start ? 1 : 0; });
        if (t < T + 50 && el.isConnected) this._raf = requestAnimationFrame(tick);
      };
      this._raf = requestAnimationFrame(tick);
    }
    stop() {
      this.gone = true; this.over = true;
      cancelAnimationFrame(this._raf);
      if (this.plan) this.plan.remove();
      this.area.remove();
      this.t.drawLines();
    }
  }
  // a pen on an svg: each line drawn as it is written (coalesced points, ms times), onLine(line) when lifted
  function penInput(pad, ink, width, can, onLine) {
    let cur = null;
    const pt = e => { const r = pad.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top, e.timeStamp || performance.now()]; };
    pad.addEventListener('pointerdown', e => {
      if (!can() || e.button > 0) return;
      e.preventDefault();
      pad.setPointerCapture(e.pointerId);
      cur = { pts: [pt(e)], el: svgEl('path', { class: 'line' }) };
      cur.el.setAttribute('stroke-width', width().toFixed(1));
      ink.appendChild(cur.el);
      cur.el.setAttribute('d', pathD(cur.pts));
    });
    pad.addEventListener('pointermove', e => {
      if (!cur) return;
      const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : [e];
      (evs.length ? evs : [e]).forEach(x => { const q = pt(x), l = cur.pts[cur.pts.length - 1]; if (Math.hypot(q[0] - l[0], q[1] - l[1]) >= 1) cur.pts.push(q); });
      cur.el.setAttribute('d', pathD(cur.pts));
    });
    pad.addEventListener('pointerup', () => { if (!cur) return; const c = cur; cur = null; onLine(c); });
    pad.addEventListener('pointercancel', () => { if (cur) { cur.el.remove(); cur = null; } });
  }
  const pathD = P => P.length === 1 ? `M${P[0][0].toFixed(1)},${P[0][1].toFixed(1)}l0.01,0` : 'M' + P.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L');
  const SVGNS = 'http://www.w3.org/2000/svg';
  // "1 stroke · 8 parts": a pen stroke goes from touching down to lifting; its parts are where it turns up or down
  const countWords = (strokes, parts) => (strokes === 1 ? '1 stroke' : strokes + ' strokes') + (parts > strokes ? ` · ${parts} parts` : '');
  function svgEl(tag, attrs = {}) { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }

  // ---- <anulekha-teach>: one letter (or syllable), large, as a copybook teaches it ----
  // <anulekha-teach font="name" size="12rem" speed="0.5" lines="off" autoplay>அ</anulekha-teach> (or text="அ").
  // Shows its plan first: the letter faint, its strokes numbered where they start, with arrows, a dotted line for each
  // pen lift (W.plan), over ruled lines (ascender, letter height, baseline, descender; lines="off": none). Underneath:
  // ▶ Play (the pen follows the numbers), ◀ / Next ▶ (one stroke at a time; Space, →, ←), ↺ (the plan again).
  // Events anulekha-step, anulekha-end. autoplay: plays once when ready (the ✎ pen's card does).
  class AnulekhaTeach extends HTMLElement {
    connectedCallback() {
      if (this._built) return;
      this._built = true;
      const text = (this.getAttribute('text') || this.textContent).trim();
      this.text = text;
      this.innerHTML = '<div class="anulekha-teach-box"><svg class="anulekha-teach-lines" aria-hidden="true"></svg><div class="anulekha-teach-letter"></div></div>' +
        '<div class="anulekha-group anulekha-teach-bar anulekha-lesson-bar" role="group">' +
        '<button type="button" data-t="play" title="Write it, following the numbers"><span class="ico">▶</span> <span class="lbl">Play</span></button>' +
        '<button type="button" data-t="back" title="Back one stroke (←)" aria-label="Back one stroke">◀</button>' +
        '<button type="button" data-t="next" title="One stroke at a time (Space or →)">Next ▶</button>' +
        '<button type="button" data-t="again" title="From the start: the plan" aria-label="From the start">↺</button>' +
        '<button type="button" data-t="practice" title="Trace it yourself, over the letter, and see how it went"><span class="ico">✎</span> <span class="lbl">Trace</span></button>' +
        '<button type="button" data-t="copy" title="Write it yourself beside the letter, then see the two side by side"><span class="ico">✍</span> <span class="lbl">Copy</span></button>' +
        '<span class="anulekha-lcount" aria-live="polite"></span></div>' +
        '<div class="anulekha-group anulekha-teach-bar anulekha-practice-bar" role="group" aria-label="Practice">' +
        '<button type="button" data-p="undo" data-copy title="Take back the last line"><span class="ico">↶</span> <span class="lbl">Undo</span></button>' +
        '<button type="button" data-p="done" data-copy title="Show yours beside the letter"><span class="ico">✓</span> <span class="lbl">Done</span></button>' +
        '<button type="button" data-p="again" title="Start again"><span class="ico">↺</span> <span class="lbl">Again</span></button>' +
        '<button type="button" data-p="close" title="Back to the lesson (Esc)"><span class="ico">✕</span> <span class="lbl">Close</span></button></div>' +
        '<div class="anulekha-practice-msg" aria-live="polite"></div>' +
        (this.hasAttribute('compact') ? '<div class="anulekha-teach-count" aria-hidden="true"></div>' : '') +
        '<div class="anulekha-teach-result" aria-live="polite" hidden></div>';
      const box = this.letterEl;
      box.textContent = text;
      box.style.fontSize = this.getAttribute('size') || '12rem';
      if (!this._fitRO && typeof ResizeObserver !== 'undefined' && this.parentElement) {
        let t = 0, last = 0;
        this._fitRO = new ResizeObserver(() => { const w = this.parentElement ? this.parentElement.clientWidth : 0; if (Math.abs(w - last) < 2) return; last = w; clearTimeout(t); t = setTimeout(() => { if (this.W && !this.playing && !this.pr) { this.fit(); this.reset(false); } }, 150); });
        this._fitRO.observe(this.parentElement);
      }
      this.querySelector('.anulekha-teach-bar').setAttribute('aria-label', 'Learn to write ' + text);
      this.querySelectorAll('.anulekha-lesson-bar button').forEach(b => b.addEventListener('click', () => this.act(b.dataset.t)));
      this.querySelectorAll('.anulekha-practice-bar button').forEach(b => b.addEventListener('click', () => this.practiceAct(b.dataset.p)));
      this.addEventListener('keydown', e => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        if (e.key === ' ' && e.target !== this) return;          // a button in focus takes its own Space
        if (this.pr) { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); this.practiceAct('close'); } return; }
        if (e.key === ' ' || e.key === 'ArrowRight') { e.preventDefault(); e.stopPropagation(); this.act('next'); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); e.stopPropagation(); this.act('back'); }
      });
      if (!this.hasAttribute('tabindex')) this.tabIndex = 0;
      this.say('');
      const f = this._font || fontFor(this);
      if (!f) return;
      f.ready().then(W => {
        if (!W || !this.isConnected) return;
        this.W = W; this.f = f;
        if (f.family) box.style.fontFamily = `'${f.family}'`;
        (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => requestAnimationFrame(() => {
          if (!this.isConnected) return;
          this.fit();
          this.reset(false);
          if (this.hasAttribute('autoplay')) this._auto = setTimeout(() => this.act('play', true), 700);
        }));
      });
      if (typeof ResizeObserver !== 'undefined') { this._ro = new ResizeObserver(() => this.drawLines()); this._ro.observe(box); }
    }
    disconnectedCallback() {
      clearTimeout(this._auto);
      if (this.pr) { this.pr.stop(); this.pr = null; }
      if (this.p) this.p.stop();
      if (this._plan) this._plan.remove();
      if (this._fitRO) { this._fitRO.disconnect(); this._fitRO = null; }
      if (this._ro) this._ro.disconnect();
    }
    get letterEl() { return this.querySelector('.anulekha-teach-letter'); }
    get playing() { return this.p && !this.p.stopped ? this.p : null; }
    say(t, info) {
      const c = this.querySelector('.anulekha-lcount'), c2 = this.querySelector('.anulekha-teach-count');
      if (c) c.textContent = t || '\u00a0';
      if (c2) c2.textContent = t || '\u00a0';
      const p = this.playing, L = info || null;
      const pl = this.querySelector('[data-t="play"]');
      if (pl) {
        const going = p && !p.paused;
        pl.querySelector('.ico').textContent = going ? '❚❚' : '▶';
        pl.querySelector('.lbl').textContent = going ? 'Pause' : (p ? 'Write the rest' : 'Play');
        pl.setAttribute('aria-label', pl.querySelector('.lbl').textContent);
      }
      const back = this.querySelector('[data-t="back"]'), next = this.querySelector('[data-t="next"]');
      if (back) back.disabled = !p || (L && !L.done && L.paused);
      if (next) next.disabled = !!(p && !p.paused);
    }
    // the plan, still (drawn: as written, after Play)
    // the size asked for, made smaller where it would not fit: wider than the space it has, or taller than most of the
    // window (a tablet, the Teach page's largest Size), so the letter and its buttons stay on the screen
    fit() {
      const box = this.letterEl;
      if (!box) return;
      box.style.fontSize = this.getAttribute('size') || '12rem';
      const host = this.parentElement, avail = (host ? host.clientWidth : global.innerWidth) - 16, r = box.getBoundingClientRect();
      // height: what is left of the window below where the letter starts on the page, less its buttons (at least 45 %)
      const top = r.top + (global.scrollY || 0), hAvail = Math.max(0.45 * global.innerHeight, Math.min(0.72 * global.innerHeight, global.innerHeight - top - 110));
      const k = Math.min(1, avail > 0 && r.width ? avail / r.width : 1, r.height ? hAvail / r.height : 1);
      if (k < 0.995) box.style.fontSize = (parseFloat(getComputedStyle(box).fontSize) * k).toFixed(1) + 'px';
    }
    reset(drawn) {
      if (!this.W) return;
      if (this._plan) this._plan.remove();
      this._plan = this.W.plan(this.letterEl, { drawn, onDraw: (n, k) => { if (!this.playing && !drawn && !this.pr) this.say(countWords(k, n) + this.bestStars()); } });
      this.drawLines();
      this.say(drawn ? 'Written' : '\u00a0');
    }
    drawLines() {
      const svg = this.querySelector('.anulekha-teach-lines');
      if (!svg || !this.W) return;
      if (this.getAttribute('lines') === 'off') { svg.innerHTML = ''; return; }
      const L = this.W.lines(this.text), letter = this.letterEl;
      if (!letter.firstChild) return;
      const r = document.createRange(); r.selectNodeContents(letter);
      const tr = r.getBoundingClientRect(), br = svg.getBoundingClientRect();
      if (!tr.height) return;
      const k = (parseFloat(getComputedStyle(letter).fontSize) || 16) / L.upem;
      const base = tr.top + tr.height * L.asc / (L.asc + L.desc) - br.top;
      const ys = [[base - L.asc * k, 1], [base - L.height * k, 1], [base, 0], [base + L.desc * k, 1]];
      svg.innerHTML = ys.map(([y, dash]) => `<line x1="0" x2="100%" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="currentColor" stroke-opacity="${dash ? 0.22 : 0.45}" stroke-width="1"${dash ? ' stroke-dasharray="5 5"' : ''}/>`).join('');
    }
    // write it: the pen follows the numbers (stops false) or one stroke at a time (stops true)
    start(stops) {
      if (!this.W) return;
      clearTimeout(this._auto);
      if (this._plan) { this._plan.remove(); this._plan = null; }
      const speed = parseFloat(this.getAttribute('speed')) || 0.5;
      const p = this.p = this.W.playInline(this.letterEl, {
        learn: true, stops, even: true, speed, seek: false, follow: false, family: this.f.family,
        onStep: info => {
          if (!info || this.p !== p) return;
          // a pen stroke is from where the pen touches down to where it lifts; its parts, where it turns up or down
          const where = (info.strokes > 1 ? `stroke ${info.stroke} of ${info.strokes}` + (info.parts > info.strokes ? ` · part ${info.part} of ${info.parts}` : '')
            : info.parts > 1 ? `part ${info.part} of ${info.parts}` : 'stroke 1 of 1') + (info.letters > 1 ? ` · letter ${info.letter} of ${info.letters}` : '');
          this.say(!info.paused ? where[0].toUpperCase() + where.slice(1) : info.done >= info.total ? 'Written' : 'Next: ' + where, info);
          this.dispatchEvent(new CustomEvent('anulekha-step', { bubbles: true, detail: info }));
        },
        onEnd: ok => {
          if (this.p !== p) return;
          this.p = null;
          const again = this._again; this._again = false;
          this.reset(ok && !again);
          this.dispatchEvent(new CustomEvent('anulekha-end', { bubbles: true, detail: { ok } }));
        },
      });
      if (p.stopped) { this.p = null; this.reset(false); return; }
      this.say(stops ? 'Next: the first part' : 'Writing');
    }
    // the best marks so far for this letter, for the count at rest
    bestStars() {
      const m = this.f ? PR.marksOf(this.f)[this.text] : null;
      if (!m) return '';
      return ' · ' + STARS(Math.max(0, ...Object.values(m)));
    }
    // ✎ Trace: the learner writes over it, each line checked; the marks and the two letters side by side after
    async practise(mode) {
      if (!this.W) return;
      this._mode = mode = mode || this._mode || 'trace';
      clearTimeout(this._auto);
      if (this.p) { this.p.stop(); this.p = null; }
      if (this._plan) { this._plan.remove(); this._plan = null; }
      if (this.pr) this.pr.stop();
      if (!this.hasAttribute('practising')) this.style.minWidth = this.getBoundingClientRect().width + 'px';   // as wide as the lesson: the letter stays put
      this.setAttribute('practising', '');
      const r = this.querySelector('.anulekha-teach-result'); r.hidden = true; r.textContent = '';
      this.toggleAttribute('copying', mode === 'copy');
      const pr = this.pr = mode === 'copy' ? new Copy(this) : new Practice(this);
      await pr.begin();
    }
    practiceAct(what) {
      if (what === 'close') {
        if (this.pr) { this.pr.stop(); this.pr = null; }
        this.removeAttribute('practising'); this.removeAttribute('copying'); this.style.minWidth = '';
        this.querySelector('.anulekha-teach-result').hidden = true;
        this.reset(false);
        return;
      }
      if (what === 'undo' || what === 'done') { if (this.pr && this.pr[what]) this.pr[what](); return; }
      this.practise();
    }
    showResult(r, compare) {
      const el = this.querySelector('.anulekha-teach-result'), pc = x => Math.round(100 * x) + ' %';
      const ok = (bad, text) => `<span class="${bad ? 'no' : 'yes'}">${bad ? '✗' : '✓'} ${text}</span>`;
      const parts = [
        ok(r.order, r.order ? `order: ${r.order} out of place` : 'order'),
        ok(r.direction, r.direction ? `direction: ${r.strokes - r.direction} of ${r.strokes} right` : 'direction'),
        ok(r.start, r.start ? `${r.start} started away from the number` : 'starts'),
        `<span>shape ${pc(r.shape)}</span>`,
        ok(r.lifts, r.lifts ? `${r.lifts} pen lift${r.lifts === 1 ? '' : 's'} off` : 'pen lifts'),
        ok(!r.onLine, r.onLine ? 'on the line' : 'beside the line'),
        `<span>${r.fluency >= 0.8 ? 'smooth' : r.fluency >= 0.5 ? 'a little hesitant' : 'hesitant'}</span>`];
      el.innerHTML = `<div class="stars" aria-label="${r.stars} of 3">${STARS(r.stars)}</div><div class="checks">${parts.join('')}</div>` + (compare || '');
      el.hidden = false;
      if (this.pr) this.pr.say(r.stars === 3 ? 'Well written' : r.stars === 2 ? 'Good' : 'Written: try again?');
    }
    act(what, auto) {
      if (what === 'practice' || what === 'copy') { this.practise(what === 'copy' ? 'copy' : 'trace'); return; }
      if (!auto) clearTimeout(this._auto);             // a press of the reader's own cancels a pending autoplay
      const p = this.playing;
      if (what === 'again') { if (p) { this._again = true; p.stop(); } else this.reset(false); return; }
      if (what === 'play') {
        if (!p) this.start(false);
        else if (p.paused) { p.setStops(false); p.next(); }
        else p.setStops(true);                       // pause: stop at the end of this stroke
        this.say(this.querySelector('.anulekha-lcount').textContent);
        return;
      }
      if (what === 'next') { if (!p) this.start(true); else { p.setStops(true); if (p.paused) p.next(); } return; }
      if (what === 'back' && p) p.back();
    }
  }
  // ---- <anulekha-sheet>: a copybook sheet, each letter of a list in its own <anulekha-teach>, side by side ----
  // <anulekha-sheet font="name" letters="அ ஆ இ" size="9rem" speed="0.5" lines="off"></anulekha-sheet> (or the
  // letters as its text). Letters apart by spaces (syllables too: "கா கி கீ"); without spaces, one per character
  // (each user-perceived one). Every card shows its plan and has its own buttons (compact: ▶, ◀, Next ▶, ↺, the
  // count under them); one plays at a time. Theme: --anulekha-sheet-gap, --anulekha-sheet-bg, --anulekha-sheet-line.
  const splitLetters = raw => {
    raw = (raw || '').trim();
    if (!raw) return [];
    if (/\s/.test(raw)) return raw.split(/\s+/);
    if (typeof Intl !== 'undefined' && Intl.Segmenter) return [...new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(raw)].map(x => x.segment);
    return [...raw];
  };
  class AnulekhaSheet extends HTMLElement {
    static get observedAttributes() { return ['letters', 'size', 'speed', 'lines', 'check', 'strict']; }
    connectedCallback() {
      if (this._built) return;
      this._built = true;
      if (!this.hasAttribute('letters')) this._own = this.textContent;
      this.build();
    }
    attributeChangedCallback() { if (this._built) this.build(); }
    get letters() { return splitLetters(this.getAttribute('letters') ?? this._own); }
    set letters(v) { this.setAttribute('letters', Array.isArray(v) ? v.join(' ') : String(v)); }
    build() {
      const f = this._font || fontFor(this);
      this.textContent = '';
      this.setAttribute('role', 'list');
      for (const t of this.letters) {
        const el = document.createElement('anulekha-teach');
        el._font = f;
        el.setAttribute('text', t);
        el.setAttribute('compact', '');
        el.setAttribute('role', 'listitem');
        el.setAttribute('size', this.getAttribute('size') || '9rem');
        ['speed', 'lines', 'check', 'strict'].forEach(a => { if (this.hasAttribute(a)) el.setAttribute(a, this.getAttribute(a)); });
        this.appendChild(el);
      }
    }
  }
  // the ✎ pen's card: the syllable clicked, large, in an <anulekha-teach> that plays at once
  let card = null;
  function teachCard(at, text, fontEl) {
    if (card) card.close();
    const el = document.createElement('div');
    el.className = 'anulekha-card'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Writing ' + text);
    el.innerHTML = '<button type="button" class="anulekha-card-x" aria-label="Close" title="Close (Esc)">×</button>';
    const t = document.createElement('anulekha-teach');
    t._font = fontEl;
    t.setAttribute('text', text); t.setAttribute('size', 'min(10rem, 24vw)'); t.setAttribute('autoplay', '');
    el.appendChild(t);
    document.body.appendChild(el);
    const place = () => {
      const cw = el.offsetWidth, ch = el.offsetHeight;
      const r = at ? at.getBoundingClientRect() : { left: innerWidth / 2, width: 0, top: innerHeight * 0.12 - 10, bottom: innerHeight * 0.12 - 10 };
      el.style.left = Math.max(8, Math.min(r.left + r.width / 2 - cw / 2, innerWidth - cw - 8)) + 'px';
      let top = r.bottom + 10;
      if (top + ch > innerHeight - 8) top = Math.max(8, r.top - ch - 10);
      el.style.top = top + 'px';
    };
    const outside = e => { if (!el.contains(e.target)) close(); };
    // keys while the card is open: Esc closes it; Space / → the next part, ← back (not while typing, a button takes its Space)
    const esc = e => {
      if (e.key === 'Escape') { e.stopPropagation(); close(); return; }
      if (e.ctrlKey || e.metaKey || e.altKey || t.contains(e.target)) return;      // (the element handles its own)
      const x = e.target;
      if (x && (x.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(x.tagName))) return;
      if ((e.key === ' ' && !(x.closest && x.closest('button'))) || e.key === 'ArrowRight') { e.preventDefault(); e.stopPropagation(); t.act('next'); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); e.stopPropagation(); t.act('back'); }
    };
    function close() {
      el.remove(); if (ro) ro.disconnect();
      document.removeEventListener('pointerdown', outside, true); document.removeEventListener('keydown', esc, true);
      if (card && card.el === el) card = null;
    }
    el.querySelector('.anulekha-card-x').onclick = close;
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => place()) : null;   // it grows as the font comes
    if (ro) ro.observe(el);
    setTimeout(() => { document.addEventListener('pointerdown', outside, true); document.addEventListener('keydown', esc, true); }, 0);
    place();
    card = { close, el };
    return t;
  }
  // script API: Anulekha.teach(text, { at: an element or range to show it by (else centred), font: an anulekha-font })
  A.teach = (text, o = {}) => teachCard(o.at || null, text, o.font || fontFor(document.body));

  customElements.define('anulekha-font', AnulekhaFont);
  customElements.define('anulekha-text', AnulekhaText);
  customElements.define('anulekha-controls', AnulekhaControls);
  customElements.define('anulekha-teach', AnulekhaTeach);
  customElements.define('anulekha-sheet', AnulekhaSheet);

  Object.assign(A, { stop, setPen, write: el => write(el) });
  Object.defineProperty(A, 'penOn', { get: () => state.pen, configurable: true });
  Object.defineProperty(A, 'writing', { get: () => (state.playing ? state.current : null), configurable: true });
  Object.defineProperty(A, 'player', { get: () => state.playing, configurable: true });   // its stats, seek(), speed

  // controls whose font has no data (a page built without pen paths) stay hidden
  const hideEmpty = () => allControls().forEach(c => {
    const t = c.textEl, f = t && t.fontEl, src = f && f.getAttribute('data');
    if (f && f.hasAttribute('package')) return;
    if (!f || (src && src.startsWith('#') && !(f.data && f.data.glyphs))) c.hidden = true;
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hideEmpty); else hideEmpty();
})(typeof window !== 'undefined' ? window : this);
