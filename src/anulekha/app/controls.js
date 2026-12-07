/* Anulekha: the hand's settings as controls (rows with a slider and a typed value, link buttons, choices, tabs).
   Copyright (C) 2026 Vinodh Rajan Sampath. GPL-3.0-or-later (see LICENSE).
   Shared by the editor (app/index.html) and the playground (app/playground.html), so the two look and work alike:
   markup and styles here; what a setting means and how it is stored stay with each page. No dependencies.
   A setting's D (its limits and how it is shown, from settings.json): {hard, span, step, log, scale, unit, prefix,
   words, why}. */
(function (global) {
'use strict';
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const stepRound = (v, st) => +(Math.round(v / st) * st).toFixed(Math.max(0, Math.ceil(-Math.log10(st)) + 1));
// the slider's position for a value (log: 0..1000 over the span), the value at a position, the value as typed
function pos(D, v) {
  const [a, b] = D.span, c = Math.min(b, Math.max(a, v));
  return D.log ? Math.round(1000 * Math.log(c / a) / Math.log(b / a)) : c;
}
const val = (D, p) => D.log ? stepRound(D.span[0] * Math.pow(D.span[1] / D.span[0], p / 1000), D.step) : +p;
const typed = (D, v) => String(+(v * D.scale).toFixed(4));
const beyond = (D, v) => v < D.span[0] - 1e-9 || v > D.span[1] + 1e-9;

// a row: label (+ link), slider, typed value (+ unit, + a word for a special value). attr: the data attribute
// naming it (its typed field: attr-v); cls: classes; extra: after the value (a ↺); link: after the label
function row({ k, label, tip = '', D, v, attr, cls = '', extra = '', link = '' }) {
  const [a, b] = D.span, word = (D.words || {})[String(v)] || '';
  return `<div class="hrow ${cls}" title="${esc(tip)}${D.why ? '\n\nRange: ' + esc(D.why) : ''}"><span>${label}${link}</span>
    <input type="range" ${D.log ? 'min="0" max="1000" step="1"' : `min="${a}" max="${b}" step="${D.step}"`} value="${pos(D, v)}" ${attr}="${k}" class="${beyond(D, v) ? 'beyond' : ''}" aria-label="${esc(label)}">
    <span class="vf">${D.prefix ? `<span class="u">${D.prefix}</span>` : ''}<input type="text" inputmode="decimal" class="hval" ${attr}-v="${k}" value="${typed(D, v)}" aria-label="${esc(label)}, typed"><span class="u"${word ? ' hidden' : ''}>${D.unit}</span><span class="w">${word}</span></span>${extra}</div>`;
}
// the rows in box made live: info(k) -> {D, label}; apply(k, v, final): the value set (final: released, typed, Enter)
function wire(box, attr, info, apply) {
  box.querySelectorAll(`input[type=range][${attr}]`).forEach(r => {
    const k = r.getAttribute(attr), { D, label } = info(k);
    const f = box.querySelector(`input[${attr}-v="${k}"]`), w = f.parentElement.querySelector('.w'), u = f.parentElement.querySelectorAll('.u');
    const show = v => { f.value = typed(D, v); const wd = (D.words || {})[String(v)] || ''; w.textContent = wd; if (D.unit && u.length) u[u.length - 1].hidden = !!wd;
                        r.classList.toggle('beyond', beyond(D, v)); f.classList.remove('bad'); };
    r.oninput = () => { const v = val(D, +r.value); show(v); apply(k, v, false); };
    r.onchange = () => apply(k, val(D, +r.value), true);
    let was = f.value;
    f.onfocus = () => { was = f.value; f.select(); };
    const commit = () => {
      const x = parseFloat(f.value.replace(',', '.'));
      if (!isFinite(x)) { f.value = was; return; }
      const v = stepRound(x / D.scale, D.step / 10);   // typed: kept (to a tenth of the slider's step)
      if (v < D.hard[0] - 1e-9 || v > D.hard[1] + 1e-9) {
        f.classList.add('bad'); f.title = `${label}: ${typed(D, D.hard[0])} to ${typed(D, D.hard[1])}${D.unit ? ' ' + D.unit : ''}`;
        f.value = was; setTimeout(() => f.classList.remove('bad'), 1600); return;
      }
      r.value = pos(D, v); show(v); was = f.value; apply(k, v, true);
    };
    f.onchange = commit;
    f.onkeydown = e => {
      e.stopPropagation();                         // typing here is not a shortcut
      if (e.key === 'Enter') { e.preventDefault(); commit(); f.blur(); }
      else if (e.key === 'Escape') { e.preventDefault(); f.value = was; f.blur(); }
      else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
        e.preventDefault();
        const cur = parseFloat(f.value) / D.scale, d = (e.key === 'ArrowUp' ? 1 : -1) * D.step * (e.shiftKey ? 10 : 1);
        const v = Math.min(D.hard[1], Math.max(D.hard[0], stepRound(cur + d, D.step)));
        r.value = pos(D, v); show(v); was = f.value; apply(k, v, true);
      }
    };
  });
}
// a row's slider and typed value set from outside (a linked setting following another)
function set(box, attr, k, D, v) {
  const r = box.querySelector(`input[type=range][${attr}="${k}"]`), f = box.querySelector(`input[${attr}-v="${k}"]`);
  if (r && f) { r.value = pos(D, v); f.value = typed(D, v); }
}
// a choice of two to four, as buttons: id, [[value, label, tip]], the value now (wired by the page: #id [data-c])
const choice = (label, id, opts, cur) => `<div class="hrow hchoice${opts.length > 3 ? ' wide' : ''}"><span>${label}</span><span class="seg" id="${id}" role="radiogroup" aria-label="${esc(label)}">${opts.map(([v, l, t]) =>
  `<button type="button" data-c="${v}" role="radio" aria-checked="${v === cur}" class="${v === cur ? 'on' : ''}" title="${esc(t)}">${l}</button>`).join('')}</span></div>`;
// the link button (a chain, whole when linked): data (its attribute: data-link, data-flow), key, on, label, title
const ICON = { true: '<path d="M6.5 9.5l3-3M7.5 4.8l1.3-1.3a2.6 2.6 0 0 1 3.7 3.7l-1.3 1.3M8.5 11.2l-1.3 1.3a2.6 2.6 0 0 1-3.7-3.7l1.3-1.3"/>',
  false: '<path d="M8.6 3.7l.2-.2a2.6 2.6 0 0 1 3.7 3.7l-.2.2M7.4 12.3l-.2.2a2.6 2.6 0 0 1-3.7-3.7l.2-.2M5 2.5v2M2.5 5h2M11 13.5v-2M13.5 11h-2"/>' };
const linkBtn = ({ data, key, on, label, title }) =>
  `<button type="button" class="lk" ${data}="${key}" aria-pressed="${on}" aria-label="${esc(label)}" title="${esc(title)}"><svg viewBox="0 0 16 16" aria-hidden="true">${ICON[on]}</svg></button>`;
// a turn drawn (beside the angle settings): the line coming in, turning by deg
const turnIcon = deg => { const t = Math.min(180, deg) * Math.PI / 180, x2 = 9 + 7 * Math.cos(t), y2 = 9 - 7 * Math.sin(t);
  return `<svg class="turn" viewBox="0 0 18 14" aria-hidden="true"><path d="M1 9H9L${x2.toFixed(1)} ${y2.toFixed(1)}"/></svg>`; };
// the settings in groups, as tabs: groups [{id, title, cap, main, more}] ('#Title|words' in main / more: a heading,
// shown where rows follow it); item(k) -> html or ''; tab: the one open; withMore: more folded under Advanced
// (else after main); moreOpen(id)
function groups(list, { item, tab, withMore = true, moreOpen = () => false }) {
  const part = keys => {
    const out = keys.map(k => k[0] === '#' ? k : item(k) || '');
    const rowsAfter = i => { for (let j = i + 1; j < out.length && out[j][0] !== '#'; j++) if (out[j]) return true; return false; };
    return out.map((h, i) => h[0] !== '#' ? h : !rowsAfter(i) ? ''
      : `<h5 class="hsub">${esc(h.slice(1).split('|')[0])} <span>${esc(h.split('|')[1] || '')}</span></h5>`).join('');
  };
  const gs = list.map(gr => ({ gr, main: part(gr.main), more: part(gr.more || []) })).filter(x => x.main || x.more);
  const open = gs.some(x => x.gr.id === tab) ? tab : gs[0] && gs[0].gr.id;
  const bar = gs.length > 1 ? `<div class="seg htabset" role="tablist" aria-label="Settings">${gs.map(({ gr }) =>
    `<button type="button" role="tab" data-ht="${gr.id}" aria-selected="${gr.id === open}" class="${gr.id === open ? 'on' : ''}">${gr.title}</button>`).join('')}</div>` : '';
  return `<div class="hgroups">${bar}${gs.map(({ gr, main, more }) =>
    `<section class="hgroup" data-g="${gr.id}" role="tabpanel"${gs.length > 1 && gr.id !== open ? ' hidden' : ''}><h4>${gr.title} <span>${gr.cap}</span></h4>
      <div class="hsl">${main}${withMore ? '' : more}</div>
      ${withMore && more ? `<details class="hmore" data-g="${gr.id}"${moreOpen(gr.id) ? ' open' : ''}><summary>Advanced</summary><div class="hsl">${more}</div></details>` : ''}</section>`).join('')}</div>`;
}
// the tab bar in box: a click shows that tab; onTab(id) (to keep it)
function wireTabs(box, onTab) {
  box.querySelectorAll('.htabset [data-ht]').forEach(b => b.onclick = () => {
    const id = b.dataset.ht, g = b.closest('.hgroups');
    g.querySelectorAll('.htabset [data-ht]').forEach(x => { const on = x.dataset.ht === id; x.classList.toggle('on', on); x.setAttribute('aria-selected', on); });
    g.querySelectorAll('.hgroup').forEach(x => { x.hidden = x.dataset.g !== id; });
    if (onTab) onTab(id);
  });
}

// the styles (put first in the page's head: the page's own rules, for its layout, come after and win)
const CSS = `
.hgroups { display: flex; flex-direction: column; gap: 8px; }
.htabset { display: flex; flex-wrap: wrap; gap: 0; }
.htabset button { font-size: 0.8rem; padding: 4px 9px; }
.hgroup { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.hgroup[hidden] { display: none; }
.hgroup h4 { margin: 0 0 2px; font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--ink); }
.hgroup h4 span { text-transform: none; letter-spacing: 0; font-weight: 400; color: var(--dim); margin-left: 4px; }
.hgroup h5.hsub { margin: 8px 0 2px; font-size: 0.78rem; font-weight: 650; color: var(--ink); }
.hgroup h5.hsub span { font-weight: 400; color: var(--dim); margin-left: 2px; }
.hgroup .hsl { display: flex; flex-direction: column; gap: 6px; }
.hgroup .hmore > summary { cursor: pointer; color: var(--dim); font-size: 0.8rem; }
.hgroup .hmore[open] > summary { margin-bottom: 6px; }
.hrow { display: grid; grid-template-columns: 104px 1fr 78px; gap: 8px; align-items: center; }
.hrow input { width: 100%; accent-color: var(--accent, var(--ink)); }
.hrow input[type=range].beyond { opacity: 0.55; }
.hrow .vf { display: inline-flex; align-items: baseline; justify-content: flex-end; gap: 2px; font-size: 0.8rem; font-variant-numeric: tabular-nums; }
.hrow .hval { width: 3.6em; border: 1px solid transparent; border-radius: 4px; background: transparent; color: var(--ink); font: inherit; text-align: right; padding: 1px 3px; }
.hrow .hval:hover { border-color: var(--line); }
.hrow .hval:focus { border-color: var(--ink); outline: none; background: var(--card); }
.hrow .hval.bad { border-color: var(--ink); border-style: dashed; }
.hrow .vf .u, .hrow .vf .w { color: var(--dim); font-size: 0.74rem; }
.hrow.own > span:first-child { font-weight: 700; }
.hrow .rs { border: none; background: none; color: var(--dim); cursor: pointer; padding: 0 0 0 4px; font-size: 0.85rem; }
.hrow .rs:hover { color: var(--ink); }
.hrow .mx { color: var(--warn, var(--ink)); margin-left: 4px; font-weight: 700; cursor: help; }
.hrow .lk { border: none; background: none; color: var(--dim); cursor: pointer; padding: 1px 2px; margin-left: 3px; border-radius: 4px; line-height: 0; vertical-align: middle; }
.hrow .lk svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
.hrow .lk:hover, .hrow .lk[aria-pressed="false"] { color: var(--ink); }
.hrow:has(.lk[data-flow][aria-pressed="true"]) :is(input[type=range], .vf) { opacity: 0.5; }
.hrow svg.turn { width: 18px; height: 14px; margin-left: 5px; vertical-align: -2px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; opacity: 0.7; }
.hchoice .seg button { font-size: 0.78rem; padding: 3px 8px; }
.hrow.hchoice.wide { grid-template-columns: 1fr; gap: 4px; }
.hrow.hchoice.wide .seg { display: grid; grid-template-columns: repeat(4, 1fr); }
.hrow.hchoice.wide .seg button { padding: 3px 2px; white-space: nowrap; }
`;
function style(doc) {
  doc = doc || global.document;
  if (!doc || doc.getElementById('anulekha-controls-css')) return;
  const s = doc.createElement('style'); s.id = 'anulekha-controls-css'; s.textContent = CSS;
  doc.head.insertBefore(s, doc.head.firstChild);
}
if (global.document) style();

global.AnulekhaControls = { esc, stepRound, pos, val, typed, beyond, row, wire, set, choice, ICON, linkBtn, turnIcon, groups, wireTabs, CSS, style };
})(typeof window !== 'undefined' ? window : globalThis);
