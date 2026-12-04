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

     <anulekha-text font="f" pen write="selector" exclude="selector" unit="selector" pen-exclude="selector" outline="font|hand|off">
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
         Events (bubbling): anulekha-start, anulekha-progress {written, runs}, anulekha-end {ok},
         anulekha-show-progress {done, total} (the text being drawn in the hand).

     <anulekha-controls for="text-id" label="Write" hand="Fluent" outline="auto" speed="2"></anulekha-controls>
         the control panel [▶ Write | 1× | hand ▾ | outline ▾ | ✎] for an anulekha-text (by id;
         default: the one it is in). ▶ turns into ■ Stop with how far it is; the speed part cycles
         ½× … 8×; the hand menu shows when the font offers more than its default hand (Default, then
         Font form and Hand variants); the outline menu: Font form or None, with a hand variant also
         Hand (its own line); ✎ the pen. Menus are the controls' own (themed). A thin bar along the
         bottom: how far the text has been drawn in the hand. Defaults from the page: hand (unless
         the reader picked one before, remembered), outline (auto: Font form in font form, Hand in a
         variant; or font | hand | off), speed (½ … 8). Script: .hand, .outline (for the kind of hand
         in use), .speed. (The old free attribute is no longer needed.)
         Keys: W writes / stops, E toggles the pen, on the controls that are visible (not while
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
anulekha-teach { display: inline-flex; flex-direction: column; align-items: center; gap: 10px; outline: none; }
anulekha-teach:focus-visible { outline: 2px solid currentColor; outline-offset: 6px; border-radius: 4px; }
.anulekha-teach-box { position: relative; align-self: stretch; display: flex; justify-content: center; padding: 0 0.5em; }
.anulekha-teach-lines { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: visible; pointer-events: none; }
.anulekha-teach-letter { position: relative; line-height: 1.6; white-space: nowrap; }
.anulekha-teach-bar { white-space: nowrap; }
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
.anulekha-group [hidden] { display: none !important; }
body.anulekha-pen-mode anulekha-text[pen] { cursor: ${PEN_CURSOR}; }
body.anulekha-pen-mode anulekha-text[pen] :is(button, input, select, textarea, label, summary, a) { cursor: pointer; }
body.anulekha-pen-mode anulekha-text[pen] :is(input[type="text"], textarea) { cursor: text; }
@media print { anulekha-controls, .anulekha-menu { display: none !important; } }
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
    connectedCallback() { if (this.hasAttribute('package')) this.ready().catch(err => console.error('anulekha-font: package', err)); }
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
    // every hand on offer: the library's two defaults (Default traces the font, Default freehand is the plain hand
    // variant), its presets (presets attribute), the package's and the page's. Which one a page writes in is the page's
    // choice: the hand attribute (here or on the controls), else Default. (A package's own "default" is not used.)
    get handList() {
      const own = [{ name: 'Default', settings: {} }, { name: FREE_DEFAULT, settings: { free: true } }];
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
      return o;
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
    static get observedAttributes() { return ['outline', 'guide']; }
    attributeChangedCallback() { if (this._shown) this.showHand(true); }
    // still="drawn": the letters stay drawn when the writing ends, in font form too
    get keepDrawn() { return this.getAttribute('still') === 'drawn'; }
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
      speed: SPEEDS[state.speedIdx][1], canSeek: () => !state.pen, keepHand: f.free || textEl.keepDrawn,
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
    if (key === 'w') write(c.textEl); else setPen(!state.pen);
  });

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

  // ---- <anulekha-controls> ----
  class AnulekhaControls extends HTMLElement {
    connectedCallback() {
      if (this._built) return;
      this._built = true;
      this.innerHTML = '<span class="anulekha-group" role="group" aria-label="Writing">' +
        '<button type="button" class="anulekha-play" title="Watch this being written, stroke by stroke (W). Click a word while it writes to jump there."><span class="ico">▶</span><span class="lbl"></span><span class="prog"></span></button>' +
        '<button type="button" class="anulekha-speed" title="Writing speed (click to change)"></button>' +
        '<button type="button" class="anulekha-hand anulekha-menubtn" hidden aria-haspopup="listbox" aria-expanded="false" title="The hand that writes"><span class="cap">hand</span><span class="v"></span></button>' +
        '<button type="button" class="anulekha-guide anulekha-menubtn" aria-haspopup="listbox" aria-expanded="false" title="The outline: what shows faint under the pen and of the words still to come"><span class="cap">outline</span><span class="v"></span></button>' +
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
      // defaults from the page: outline (for the text, unless it says its own), speed, hand
      const t0 = this.textEl, gd = this.getAttribute('outline') || this.getAttribute('guide');
      if (t0 && gd && !t0.hasAttribute('outline') && !t0.hasAttribute('guide') && gd !== 'auto') t0.setAttribute('outline', gd);
      if (this.hasAttribute('speed')) this.speed = this.getAttribute('speed');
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
      const busy = this.querySelector('.anulekha-busy'), pr = t ? t.progress : null;
      busy.hidden = pr === null;
      if (pr !== null) { busy.firstChild.style.width = (100 * pr).toFixed(1) + '%'; busy.setAttribute('aria-valuenow', String(Math.round(100 * pr))); }
    }
    showError(err) {
      const play = this.querySelector('.anulekha-play');
      if (play) play.title = "Couldn't load the shaping engine: " + err.message;
    }
  }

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
        '<div class="anulekha-group anulekha-teach-bar" role="group">' +
        '<button type="button" data-t="play" title="Write it, following the numbers"><span class="ico">▶</span> <span class="lbl">Play</span></button>' +
        '<button type="button" data-t="back" title="Back one stroke (←)" aria-label="Back one stroke">◀</button>' +
        '<button type="button" data-t="next" title="One stroke at a time (Space or →)">Next ▶</button>' +
        '<button type="button" data-t="again" title="From the start: the plan" aria-label="From the start">↺</button>' +
        '<span class="anulekha-lcount" aria-live="polite"></span></div>' +
        (this.hasAttribute('compact') ? '<div class="anulekha-teach-count" aria-hidden="true"></div>' : '');
      const box = this.letterEl;
      box.textContent = text;
      box.style.fontSize = this.getAttribute('size') || '12rem';
      this.querySelector('.anulekha-teach-bar').setAttribute('aria-label', 'Learn to write ' + text);
      this.querySelectorAll('.anulekha-teach-bar button').forEach(b => b.addEventListener('click', () => this.act(b.dataset.t)));
      this.addEventListener('keydown', e => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        if (e.key === ' ' && e.target !== this) return;          // a button in focus takes its own Space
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
          this.reset(false);
          if (this.hasAttribute('autoplay')) this._auto = setTimeout(() => this.act('play', true), 700);
        }));
      });
      if (typeof ResizeObserver !== 'undefined') { this._ro = new ResizeObserver(() => this.drawLines()); this._ro.observe(box); }
    }
    disconnectedCallback() {
      clearTimeout(this._auto);
      if (this.p) this.p.stop();
      if (this._plan) this._plan.remove();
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
    reset(drawn) {
      if (!this.W) return;
      if (this._plan) this._plan.remove();
      this._plan = this.W.plan(this.letterEl, { drawn, onDraw: n => { if (!this.playing && !drawn) this.say(n === 1 ? '1 stroke' : n + ' strokes'); } });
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
          const where = `stroke ${info.stroke} of ${info.strokes}` + (info.letters > 1 ? ` · letter ${info.letter} of ${info.letters}` : '');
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
      this.say(stops ? 'Next: stroke 1' : 'Stroke 1');
    }
    act(what, auto) {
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
    static get observedAttributes() { return ['letters', 'size', 'speed', 'lines']; }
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
        ['speed', 'lines'].forEach(a => { if (this.hasAttribute(a)) el.setAttribute(a, this.getAttribute(a)); });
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
