/* Anulekha elements: the writer (writer.js, load it first) as three custom elements.

     <anulekha-font name="f" data="#json-script-id | url" script="\u{11380}-\u{113FF}" family="MyFont"
                    src="MyFont.ttf" harfbuzz="harfbuzzjs/index.mjs"></anulekha-font>
         once per font: the compact data (anulekha.page_data, inline in a JSON <script> or a URL),
         the script's characters (or the data's "script"), the CSS font family the page shows the text in (only text in it is
         written). HarfBuzz: either set the element's `harfbuzz` property to a function returning a
         Promise of {hb, font} (a page that already loads HarfBuzz), or give src (the font file)
         and harfbuzz (harfbuzzjs's index.mjs) and the element loads them.

     <anulekha-text font="f" pen write="selector" exclude="selector" unit="selector" pen-exclude="selector">
         …any content…
     </anulekha-text>
         an area that can be written. Write writes it where it stands (the words to come faint, each
         drawn over in turn; a click on a word jumps the pen there). write: only this part of it
         (querySelector inside, evaluated each time, e.g. ":scope > .tab.active"); exclude: parts
         never written; unit: what a word may not cross. With pen, the ✎ pen works anywhere in it:
         the syllable under the pointer is highlighted, a click writes it enlarged in a small card;
         pen-exclude: parts the pen ignores. font: an anulekha-font's name (default: the first).
         Events (bubbling): anulekha-start, anulekha-progress {written, runs}, anulekha-end {ok}.

     <anulekha-controls for="text-id" label="Write"></anulekha-controls>
         the control panel [▶ Write | 1× | ✎] for an anulekha-text (by id; default: the one it is
         in). ▶ turns into ■ Stop with how far it is; the speed part cycles ½× … 8×; ✎ the pen.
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
.anulekha-group .anulekha-pen[aria-pressed="true"] { background: ${FG}; color: ${BG}; box-shadow: inset 0 0 0 2px ${BG}; }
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

  // ---- <anulekha-font> ----
  const hbCache = new WeakMap();
  async function loadHarfBuzz(el) {
    const mod = el.getAttribute('harfbuzz'), src = el.getAttribute('src');
    if (!mod || !src) throw new Error('anulekha-font: give src (the font file) and harfbuzz (harfbuzzjs index.mjs), or set its harfbuzz property');
    const hb = await import(new URL(mod, document.baseURI).href);
    const bytes = new Uint8Array(await (await fetch(new URL(src, document.baseURI).href)).arrayBuffer());
    return { hb, font: new hb.Font(new hb.Face(new hb.Blob(bytes), 0)) };
  }
  class AnulekhaFont extends HTMLElement {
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
    // the data from a URL (data="ductus.json"): fetched once
    load() {
      if (this.data) return Promise.resolve(this.data);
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
      this._w = A.create({ data, harfbuzz: hb, script: this.getAttribute('script') || data.script || undefined });
      return this._w;
    }
    async ready() { await this.load(); return this.writer; }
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
      return o;
    }
    write() { return write(this); }
    stop() { if (state.playing && state.current === this) state.playing.stop(); }
    get writing() { return !!state.playing && state.current === this; }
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
      speed: SPEEDS[state.speedIdx][1], canSeek: () => !state.pen,
      onEnd: ok => {
        clearInterval(state.progT);
        if (state.playing === p) { state.playing = null; state.current = null; }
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
        '<button type="button" class="anulekha-pen" aria-pressed="false" title="Pen: click any syllable to watch just that one written, enlarged (E; Esc to stop)">✎</button></span>';
      this.querySelector('.anulekha-play').addEventListener('click', () => write(this.textEl));
      this.querySelector('.anulekha-speed').addEventListener('click', () => {
        state.speedIdx = (state.speedIdx + 1) % SPEEDS.length;
        if (state.playing) state.playing.speed = SPEEDS[state.speedIdx][1];
        refresh();
      });
      this.querySelector('.anulekha-pen').addEventListener('click', () => setPen(!state.pen));
      this.refresh();
    }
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
    if (!f || (src && src.startsWith('#') && !(f.data && f.data.glyphs))) c.hidden = true;
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hideEmpty); else hideEmpty();
})(typeof window !== 'undefined' ? window : this);
