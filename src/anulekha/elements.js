/* Anulekha elements: the writer (writer.js, load it first) as three custom elements.

     <anulekha-font name="f" data="#json-script-id | url" script="\u{11380}-\u{113FF}" family="MyFont"
                    src="MyFont.ttf" harfbuzz="harfbuzzjs/index.mjs"></anulekha-font>
         once per font: the compact data (anulekha.page_data, inline in a JSON <script> or a URL),
         the script's characters (or the data's "script"), the CSS font family the page shows the text in (only text in it is
         written). HarfBuzz: either set the element's `harfbuzz` property to a function returning a
         Promise of {hb, font} (a page that already loads HarfBuzz), or give src (the font file)
         and harfbuzz (harfbuzzjs's index.mjs) and the element loads them.
         hands="hands.json | #json-script-id": hands to offer (the editor's Export hands file, or a
         list of {name, settings}); presets: offer the library's ready-made hands too. Script:
         .hands (the list), .hand (the one in use, by name; "Default" is the writer's own),
         .setHand(name). Two kinds of hand: font form (it traces the font; only its speed, pen lifts,
         pauses and cuts apply) and hand variants (settings with free: true: the model draws the
         letters, and the texts are shown in the hand, drawn a few words at a time). The Default is
         always font form. .variant (the hand in use is one), .fontForm (a variant shown in the
         font's form anyway), .free (the letters drawn by the hand: variant and not fontForm).
     <anulekha-font name="f" package="Ikshu.anulekha | #script-id" register="Ikshu" harfbuzz="…/index.mjs">
         or all of it from one package (anulekha package / the editor's Export package: a zip of the
         font, its pen paths and hands, the default hand among them); #script-id: the zip, base64,
         inside the page (a page opened from disk cannot fetch). The library unzips it itself.
         register: the CSS family to register the package's font as (for the page's text).
         .fontBytes(): the font file's bytes (for a page running its own HarfBuzz).

     <anulekha-text font="f" pen write="selector" exclude="selector" unit="selector" pen-exclude="selector" guide="font|hand|off">
         …any content…
     </anulekha-text>
         an area that can be written. Write writes it where it stands (the words to come faint, each
         drawn over in turn; a click on a word jumps the pen there). write: only this part of it
         (querySelector inside, evaluated each time, e.g. ":scope > .tab.active"); exclude: parts
         never written; unit: what a word may not cross. With pen, the ✎ pen works anywhere in it:
         the syllable under the pointer is highlighted, a click writes it enlarged in a small card;
         pen-exclude: parts the pen ignores. font: an anulekha-font's name (default: the first).
         guide: what shows faint under the pen and of the words to come: font (the font's outline,
         the default), hand (a hand variant's own line) or off. With a hand variant the text is
         shown in the hand, still (.shown, .showHand(on), .progress while it is being drawn).
         Events (bubbling): anulekha-start, anulekha-progress {written, runs}, anulekha-end {ok},
         anulekha-show-progress {done, total} (the text being drawn in the hand).

     <anulekha-controls for="text-id" label="Write"></anulekha-controls>
         the control panel [▶ Write | 1× | hand ▾ | Font form | ✎] for an anulekha-text (by id;
         default: the one it is in). ▶ turns into ■ Stop with how far it is; the speed part cycles
         ½× … 8×; the hand menu shows when the font offers more than its default hand (Default, then
         Font form and Hand variants); Font form, when there are variants: the variant in use shown
         and written in the font's form instead; ✎ the pen. A thin bar along the bottom: how far the
         text has been drawn in the hand. (The old free attribute is no longer needed.)
         Keys: W writes / stops, E toggles the pen, on the controls that are visible (not while
         typing); Esc turns the pen off. Theme: --anulekha-controls-bg, --anulekha-controls-fg,
         --anulekha-controls-font, --anulekha-radius. Placement and margins are the page's.

   One writing at a time and one pen per page; the speed is shared. Script API:
     Anulekha.stop()          stop writing
     Anulekha.setPen(on)      the pen on / off;  Anulekha.penOn
     Anulekha.writing         the anulekha-text being written, or null; Anulekha.player its player (stats)
     element.write() / element.stop() on an anulekha-text; anulekha-font.writer (the writer). */
(function (global) {
  'use strict';
  const A = global.Anulekha;
  if (!A || !global.customElements || customElements.get('anulekha-text')) return;

  const PEN_CURSOR = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24'%3E%3Cpath d='M3 21l1.2-4.6L16.8 3.8a1.6 1.6 0 0 1 2.3 0l1.1 1.1a1.6 1.6 0 0 1 0 2.3L7.6 19.8z' fill='%23fff' stroke='%23222' stroke-width='1.5' stroke-linejoin='round'/%3E%3C/svg%3E") 3 21, crosshair`;
  const BG = 'var(--anulekha-controls-bg, #222)', FG = 'var(--anulekha-controls-fg, #fff)';
  const CSS = `
:where(anulekha-text, anulekha-controls) { display: block; }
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
.anulekha-group .anulekha-speed, .anulekha-group .anulekha-pen { border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); }
.anulekha-group .anulekha-pen[aria-pressed="true"], .anulekha-group .anulekha-form[aria-pressed="true"] { background: ${FG}; color: ${BG}; box-shadow: inset 0 0 0 2px ${BG}; }
.anulekha-group .anulekha-form, .anulekha-group .anulekha-handwrap { border-left: 1px solid color-mix(in srgb, ${FG} 28%, transparent); }
.anulekha-group .anulekha-form[disabled] { opacity: 0.45; cursor: default; }
.anulekha-group { position: relative; }
.anulekha-group .anulekha-busy { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: color-mix(in srgb, ${FG} 22%, transparent); pointer-events: none; }
.anulekha-group .anulekha-busy > span { display: block; height: 100%; width: 0; background: ${FG}; transition: width 0.15s linear; }
.anulekha-group .anulekha-handwrap { display: inline-flex; align-items: center; padding: 0 6px 0 10px; }
.anulekha-group [hidden] { display: none !important; }
.anulekha-group select.anulekha-hand { all: unset; box-sizing: border-box; cursor: pointer; padding: 8px 18px 8px 0; color: inherit; font: inherit; font-weight: 500;
  background: linear-gradient(45deg, transparent 50%, currentColor 50%) right 6px center / 5px 5px no-repeat, linear-gradient(-45deg, transparent 50%, currentColor 50%) right 1px center / 5px 5px no-repeat; }
.anulekha-group select.anulekha-hand :is(option, optgroup) { color: #111; background: #fff; }
.anulekha-group select.anulekha-hand:focus-visible { outline: 2px solid ${FG}; outline-offset: 2px; }
body.anulekha-pen-mode anulekha-text[pen] { cursor: ${PEN_CURSOR}; }
body.anulekha-pen-mode anulekha-text[pen] :is(button, input, select, textarea, label, summary, a) { cursor: pointer; }
body.anulekha-pen-mode anulekha-text[pen] :is(input[type="text"], textarea) { cursor: text; }
@media print { anulekha-controls { display: none !important; } }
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
          this._default = manifest.default || {};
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
    // every hand on offer: the writer's own (Default), the library's presets (presets), the page's
    // (the Default always traces the font: it is never a hand variant)
    get handList() {
      const def = Object.assign({}, this._default || {}); delete def.free;
      const own = [{ name: 'Default', settings: def }];
      const pre = this.hasAttribute('presets') ? Object.entries(A.PRESETS || {}).map(([name, settings]) => ({ name, settings })) : [];
      return own.concat(pre, this.hands);
    }
    get hand() { return this._hand || 'Default'; }
    set hand(name) { this.setHand(name); }
    setHand(name) {
      const h = this.handList.find(x => x.name === name);
      this._hand = h ? h.name : 'Default';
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
        return { name: h.name.trim(), settings };
      });
  }
  const fontFor = el => {
    const n = el.getAttribute('font');
    return n ? document.querySelector(`anulekha-font[name="${CSS.escape(n)}"]`) : document.querySelector('anulekha-font');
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
      o.guide = this.guide;
      return o;
    }
    // what shows faint under the pen and of the words to come: font (the font's outline), hand (the
    // hand's own line; a hand variant) or off. The guide attribute; default font
    get guide() { const g = this.getAttribute('guide'); return g === 'hand' || g === 'off' ? g : 'font'; }
    set guide(v) { this.setAttribute('guide', v); }
    static get observedAttributes() { return ['guide']; }
    attributeChangedCallback() { if (this._shown) this.showHand(true); }
    // the hand changed: a hand variant shows the text in the hand, a font-form hand the font itself
    syncHand() {
      if (this.writing) return;
      const f = this.fontEl, want = !!(f && f.free);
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
      speed: SPEEDS[state.speedIdx][1], canSeek: () => !state.pen, keepHand: f.free,
      onEnd: ok => {
        clearInterval(state.progT);
        if (state.playing === p) { state.playing = null; state.current = null; }
        // a hand variant: the text stays in the hand (stopped early: shown in it again); the hand may
        // have changed meanwhile
        if (f.free) textEl.showHand(true); else if (textEl.shown) textEl.showHand(false);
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
  const penHl = (global.CSS && CSS.highlights && typeof Highlight !== 'undefined') ? new Highlight() : null;
  const writers = () => [...document.querySelectorAll('anulekha-font')].map(f => f._w).filter(Boolean);
  function setPen(on) {
    state.pen = !!on;
    document.body.classList.toggle('anulekha-pen-mode', state.pen);
    refresh();
    if (state.pen) {
      document.querySelectorAll('anulekha-font').forEach(f => { const W = f.writer; if (W) W.ready().catch(() => {}); });
      if (penHl) CSS.highlights.set('ikd-pen', penHl);
    } else {
      if (penHl) { penHl.clear(); CSS.highlights.delete('ikd-pen'); }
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
    return s ? Object.assign(s, { W }) : null;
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
    s.W.popover(s.range, s.text);
  }, true);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && state.pen && !document.querySelector('.ikd-pop')) { setPen(false); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    const key = e.key.toLowerCase();
    if (key !== 'w' && key !== 'e') return;
    const c = [...allControls()].find(x => x.getClientRects().length && !x.hidden);
    if (!c) return;
    e.preventDefault();
    if (key === 'w') write(c.textEl); else setPen(!state.pen);
  });

  // ---- <anulekha-controls> ----
  class AnulekhaControls extends HTMLElement {
    connectedCallback() {
      if (this._built) return;
      this._built = true;
      this.innerHTML = '<span class="anulekha-group" role="group" aria-label="Writing">' +
        '<button type="button" class="anulekha-play" title="Watch this being written, stroke by stroke (W). Click a word while it writes to jump there."><span class="ico">▶</span><span class="lbl"></span><span class="prog"></span></button>' +
        '<button type="button" class="anulekha-speed" title="Writing speed (click to change)"></button>' +
        '<span class="anulekha-handwrap" hidden><select class="anulekha-hand" title="The hand that writes" aria-label="Hand"></select></span>' +
        '<button type="button" class="anulekha-form" aria-pressed="false" hidden title="A hand variant draws the letters its own way; Font form shows and writes them in the font\'s own form instead, at the hand\'s speed, to compare">Font form</button>' +
        '<button type="button" class="anulekha-pen" aria-pressed="false" title="Pen: click any syllable to watch just that one written, enlarged (E; Esc to stop)">✎</button>' +
        '<span class="anulekha-busy" hidden role="progressbar" aria-label="Drawing the text in the hand"><span></span></span></span>';
      this.querySelector('.anulekha-play').addEventListener('click', () => write(this.textEl));
      this.querySelector('.anulekha-speed').addEventListener('click', () => {
        state.speedIdx = (state.speedIdx + 1) % SPEEDS.length;
        if (state.playing) state.playing.speed = SPEEDS[state.speedIdx][1];
        refresh();
      });
      this.querySelector('.anulekha-pen').addEventListener('click', () => setPen(!state.pen));
      const sel = this.querySelector('.anulekha-hand');
      sel.addEventListener('change', () => { const f = this.fontEl; if (f) { f.setHand(sel.value); try { localStorage.setItem('anulekha.hand.' + (f.getAttribute('name') || ''), sel.value); } catch (e) { } } });
      this.querySelector('.anulekha-form').addEventListener('click', () => { const f = this.fontEl; if (f && f.variant) f.fontForm = !f.fontForm; });
      // the font's hands: the menu, once known (a change of hand redraws the texts: anulekha-font)
      const f = this.fontEl;
      if (f) {
        f.addEventListener('anulekha-hand', () => this.refresh());
        f.loadHands().then(() => {
          let want = null; try { want = localStorage.getItem('anulekha.hand.' + (f.getAttribute('name') || '')); } catch (e) { }
          if (want && f.handList.some(h => h.name === want)) f.setHand(want);
          this.refresh();
        });
      }
      this.refresh();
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
      const wrap = this.querySelector('.anulekha-handwrap'), sel = this.querySelector('.anulekha-hand');
      wrap.hidden = list.length < 2;
      const isVar = h => h.settings.free === true, anyVar = list.some(isVar);
      if (!wrap.hidden) {
        // Default, then the font-form hands and the hand variants, each under its heading (when there
        // are variants)
        const names = list.map(h => h.name + (isVar(h) ? '*' : '')).join('|');
        if (sel.dataset.names !== names) {
          const esc = x => x.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
          const opt = h => `<option value="${esc(h.name)}">${esc(h.name)}</option>`;
          const [d, ...rest] = list;
          sel.innerHTML = !anyVar ? list.map(opt).join('') : opt(d) +
            (rest.some(h => !isVar(h)) ? `<optgroup label="Font form">${rest.filter(h => !isVar(h)).map(opt).join('')}</optgroup>` : '') +
            `<optgroup label="Hand variants">${rest.filter(isVar).map(opt).join('')}</optgroup>`;
          sel.dataset.names = names;
        }
        sel.value = f.hand;
      }
      const fb = this.querySelector('.anulekha-form');
      fb.hidden = !anyVar;
      fb.disabled = !(f && f.variant);
      fb.setAttribute('aria-pressed', String(!!(f && f.variant && f.fontForm)));
      const busy = this.querySelector('.anulekha-busy'), pr = t ? t.progress : null;
      busy.hidden = pr === null;
      if (pr !== null) { busy.firstChild.style.width = (100 * pr).toFixed(1) + '%'; busy.setAttribute('aria-valuenow', String(Math.round(100 * pr))); }
    }
    showError(err) {
      const play = this.querySelector('.anulekha-play');
      if (play) play.title = "Couldn't load the shaping engine: " + err.message;
    }
  }

  customElements.define('anulekha-font', AnulekhaFont);
  customElements.define('anulekha-text', AnulekhaText);
  customElements.define('anulekha-controls', AnulekhaControls);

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
