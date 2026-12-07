/* Anulekha: shapes for the playground and the motion explainer, and how the pen writes them.
   Copyright (C) 2026 Vinodh Rajan Sampath. GPL-3.0-or-later (see LICENSE).
   Load after writer.js. Shared by app/playground.html and app/motion.html: the shapes (each drawn as a
   letter is: lines, the pen's path over them, corner nodes, dots), a drawn shape's graph, the hand's
   settings (labels, groups, ranges), and the writing: timeline, where the pen is, its ink, how far it strays. */
(function (global) {
'use strict';
const A = global.Anulekha;
const W = 70;                          // the shapes' stroke width, font units (as a text font's, at 1,000 units per em)
const pts = P => P.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');

// ---------------------------------------------------------------- the shapes
// Each is drawn as a letter is: lines (edges, points from a to b, y up), the path the pen takes over
// them (e1+ along, e1- back), the corner nodes (a turn of 75° or more, as the analysis marks them: the
// hand ends a movement there and the free hand keeps it sharp), dots (an edge with a radius).
const arc = (cx, cy, r, a0, a1) => {
  const n = Math.max(6, Math.ceil(Math.abs(a1 - a0) / 5));
  return Array.from({ length: n + 1 }, (_, i) => { const a = (a0 + (a1 - a0) * i / n) * Math.PI / 180; return [Math.round(cx + r * Math.cos(a)), Math.round(cy + r * Math.sin(a))]; });
};
const turnAt = (a, b, c) => {
  const t = Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0]);
  return Math.abs(((t * 180 / Math.PI) + 540) % 360 - 180);
};
// a polyline (open or closed) as one stroke: a node at each vertex, an edge between
function poly(vs, closed = false) {
  const E = {}, refs = [], cn = [], n = vs.length, k = closed ? n : n - 1;
  for (let i = 0; i < k; i++) { E['e' + (i + 1)] = { a: 'n' + i, b: 'n' + ((i + 1) % n), points: [vs[i], vs[(i + 1) % n]] }; refs.push('e' + (i + 1) + '+'); }
  for (let i = 1; i < (closed ? n : n - 1); i++) if (turnAt(vs[i - 1], vs[i], vs[(i + 1) % n]) >= 75) cn.push('n' + i);
  return { E, path: [refs], cn };
}
// edges given as [a, b, points], and the path
const graph = (edges, path, cn = []) => {
  const E = {};
  Object.entries(edges).forEach(([id, [a, b, points, dot]]) => { E[id] = Object.assign({ a, b, points }, dot ? { dot } : {}); });
  return { E, path, cn };
};
const dotEdge = (x, y, r) => ['d' + x + y, 'd' + x + y + 'b', [[x - 20, y], [x + 20, y]], r];
// a corner: the angle between its arms is phi degrees (a turn of 180 - phi), drawn as a chevron pointing
// right, both arms going down (down-right, then down-left), so the pen never turns from down to up and
// only the turn decides where a movement starts; arms 330 long, centred in the box
function vee(phi) {
  const L = 330, tau = (180 - phi) * Math.PI / 180, d1 = -Math.PI / 2 + tau / 2, d2 = -Math.PI / 2 - tau / 2;
  const v = [[-L * Math.cos(d1), -L * Math.sin(d1)], [0, 0], [L * Math.cos(d2), L * Math.sin(d2)]];
  const xs = v.map(q => q[0]), ys = v.map(q => q[1]), cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
  return poly(v.map(([x, y]) => [Math.round(300 + x - cx), Math.round(300 + y - cy)]));
}
const spiral = () => { const out = []; for (let a = 0; a <= 720; a += 5) { const r = 25 + 115 * a / 360, t = a * Math.PI / 180; out.push([Math.round(300 + r * Math.cos(t)), Math.round(300 + r * Math.sin(t))]); } return out; };
const trochoid = () => { const out = []; for (let i = 0; i <= 120; i++) { const t = -Math.PI + 2 * Math.PI * i / 120; out.push([Math.round(260 + 60 * t - 220 * Math.sin(t)), Math.round(300 + 280 * Math.cos(t))]); } return out; };
const sCurve = () => arc(300, 440, 150, 20, 270).concat(arc(300, 140, 150, 90, -160).slice(1));

// a B: the stem in two halves (bottom b, middle m, top t), the upper bowl from t back to m, the lower from m back to b.
// way 1: up the stem and round both bowls, one stroke; way 2: the stem down, the pen lifted, the bowls from the top;
// way 3: down the stem, back up it (a retrace), round both bowls, one stroke
const B_WAYS = { 1: [['s1+', 's2+', 'u+', 'l+']], 2: [['s2-', 's1-'], ['u+', 'l+']], 3: [['s2-', 's1-', 's1+', 's2+', 'u+', 'l+']] };
function bShape(way) {
  const upper = [[140, 600], [300, 600]].concat(arc(300, 465, 135, 90, -90).slice(1), [[140, 330]]);
  const lower = [[140, 330], [320, 330]].concat(arc(320, 185, 145, 90, -90).slice(1), [[140, 40]]);
  const E = { s1: ['b', 'm', [[140, 40], [140, 330]]], s2: ['m', 't', [[140, 330], [140, 600]]], u: ['t', 'm', upper], l: ['m', 'b', lower] };
  // exit: where the next letter would start, from the B's last point (Hooks bend the end towards it)
  return Object.assign(graph(E, B_WAYS[way], ['t', 'b']), { exit: [520, 20] });
}
const ROWS = [
  { id: 'lines', title: 'Lines', text: 'One movement each: its speed rises and falls (Tempo, σ, μ). Slant, Tilt, Shakiness and the pen show plainly on a straight line; up- and down-strokes can have their own σ and μ.', shapes: [
    { id: 'hline', name: 'Horizontal line', how: 'left to right', g: () => poly([[0, 300], [600, 300]]) },
    { id: 'vdown', name: 'Vertical line, down', how: 'top to bottom: a down-stroke', g: () => poly([[300, 600], [300, 0]]) },
    { id: 'vup', name: 'Vertical line, up', how: 'bottom to top: an up-stroke', g: () => poly([[300, 0], [300, 600]]) },
    { id: 'diag', name: 'Diagonal line', how: 'bottom left to top right (a flat nib: thick or thin by its angle)', g: () => poly([[40, 40], [560, 560]]) },
    { id: 'shortlong', name: 'Short and long line', how: 'two strokes, ¼ and full length: Bigger takes longer', g: () => graph({ e1: ['a', 'b', [[0, 450], [150, 450]]], e2: ['c', 'd', [[0, 150], [600, 150]]] }, [['e1+'], ['e2+']]) },
  ] },
  { id: 'curves', title: 'Curves', text: 'A curve is cut into movements that one circular arc fits; Curvature makes the bends tighter or wider. The S reverses its bend; the spiral\'s keeps changing; the loop crosses itself.', shapes: [
    { id: 'semi', name: 'Semicircle', how: 'left to right, over the top', g: () => graph({ e1: ['a', 'b', arc(300, 150, 280, 180, 0)] }, [['e1+']]) },
    { id: 'circle', name: 'Circle', how: 'from the top, anticlockwise, closed', g: () => graph({ e1: ['a', 'a', arc(300, 300, 270, 90, 450)] }, [['e1+']]) },
    { id: 'scurve', name: 'S-curve', how: 'top to bottom: the bend reverses', g: () => graph({ e1: ['a', 'b', sCurve()] }, [['e1+']]) },
    { id: 'spiral', name: 'Spiral', how: 'from the centre outwards, two turns', g: () => graph({ e1: ['a', 'b', spiral()] }, [['e1+']]) },
    { id: 'loop', name: 'Loop', how: 'up, round, crossing itself, down', g: () => graph({ e1: ['a', 'b', trochoid()] }, [['e1+']]) },
  ] },
  { id: 'corners', title: 'Corners', text: 'The angle between the arms, and how far the pen turns (drawn going down all the way, so only the turn counts). From a 50° turn a new movement starts (font form); from 75° it is a corner; from 100° the free hand keeps it sharp; from 120° Flow (corners) times it, from 150° Flow (cusps).', shapes: [
    { id: 'a150', name: 'Shallow bend', how: '150° between the arms (a 30° turn)', g: () => vee(150) },
    { id: 'a120', name: 'Obtuse angle', how: '120° (a 60° turn)', g: () => vee(120) },
    { id: 'a90', name: 'Right angle', how: '90° (a 90° turn)', g: () => vee(90) },
    { id: 'a60', name: 'Sharp angle', how: '60° (a 120° turn)', g: () => vee(60) },
    { id: 'a30', name: 'Acute angle', how: '30° (a 150° turn): a cusp', g: () => vee(30) },
    { id: 'a10', name: 'Hairpin', how: '10° (a 170° turn): two lines, almost back on itself', g: () => vee(10) },
    { id: 'zigzag', name: 'Zigzag', how: 'four corners, down- and up-strokes in turn', g: () => poly([[0, 450], [120, 150], [240, 450], [360, 150], [480, 450], [600, 150]]) },
  ] },
  { id: 'closed', title: 'Closed shapes', text: 'Several corners in one stroke. The rectangle\'s long and short sides show Bigger takes longer; the D joins a straight line to a curve.', shapes: [
    { id: 'triangle', name: 'Triangle', how: 'from the top, clockwise', g: () => poly([[300, 560], [560, 110], [40, 110]], true) },
    { id: 'square', name: 'Square', how: 'from the top left, clockwise', g: () => poly([[50, 550], [550, 550], [550, 50], [50, 50]], true) },
    { id: 'rect', name: 'Rectangle', how: 'from the top left, clockwise', g: () => poly([[0, 450], [600, 450], [600, 150], [0, 150]], true) },
    { id: 'dshape', name: 'D', how: 'down the stem, then round the bowl to the top', g: () => graph({ e1: ['t', 'b', [[120, 580], [120, 20]]], e2: ['b', 't', arc(120, 300, 280, -90, 90)] }, [['e1+', 'e2+']], ['b']) },
  ] },
  { id: 'retraces', title: 'Retraces and junctions', text: 'Where the pen goes straight back over a line it has drawn (Retrace loop: beside it, as a loop), and where lines meet (Flow (junctions); in font form, how the ink appears at a crossing).', shapes: [
    { id: 'tretrace', name: 'T with a retrace', how: 'bar to the middle, down the stem, back up, on to the end', g: () => graph({ e1: ['l', 'j', [[0, 560], [300, 560]]], e2: ['j', 'r', [[300, 560], [600, 560]]], e3: ['j', 'b', [[300, 560], [300, 40]]] }, [['e1+', 'e3+', 'e3-', 'e2+']]) },
    { id: 'itretrace', name: 'Inverted T with a retrace', how: 'down the stem, along the base to the left, back, on to the right', g: () => graph({ e1: ['t', 'j', [[300, 560], [300, 40]]], e2: ['j', 'l', [[300, 40], [0, 40]]], e3: ['j', 'r', [[300, 40], [600, 40]]] }, [['e1+', 'e2+', 'e2-', 'e3+']], ['j']) },
    { id: 'lretrace', name: 'Line with a retrace', how: 'out and back over the same line', g: () => graph({ e1: ['a', 'b', [[0, 300], [600, 300]]] }, [['e1+', 'e1-']]) },
    { id: 'plus', name: 'Plus', how: 'two strokes, the bar then the stem: a crossing', g: () => graph({ e1: ['l', 'c', [[0, 300], [300, 300]]], e2: ['c', 'r', [[300, 300], [600, 300]]], e3: ['t', 'c', [[300, 600], [300, 300]]], e4: ['c', 'b', [[300, 300], [300, 0]]] }, [['e1+', 'e2+'], ['e3+', 'e4+']]) },
  ] },
  { id: 'letters', title: 'A letter, three ways', text: 'The same B in three ductus: the hand is the same, the letter it writes is not (Retrace loop shows only on the third, Landing only on the second).', shapes: [
    { id: 'B1', name: 'B, one stroke', how: 'up the stem, then round both bowls to the bottom', g: () => bShape(1) },
    { id: 'B2', name: 'B, two strokes', how: 'the stem down; the pen lifted; the bowls from the top', g: () => bShape(2) },
    { id: 'B3', name: 'B, with a retrace', how: 'down the stem, back up it, then round both bowls', g: () => bShape(3) },
  ] },
  { id: 'lifts', title: 'Pen lifts and dots', text: 'The pen in the air between strokes (Pen-up time), and a dot: a tap.', shapes: [
    { id: 'equals', name: 'Equals', how: 'two strokes, the top then the bottom', g: () => graph({ e1: ['a', 'b', [[0, 400], [600, 400]]], e2: ['c', 'd', [[0, 200], [600, 200]]] }, [['e1+'], ['e2+']]) },
    { id: 'dot', name: 'Dot', how: 'a tap', g: () => { const d = dotEdge(300, 300, 55); return graph({ e1: d }, [['e1+']]); } },
    { id: 'idot', name: 'Stroke and dot', how: 'a line down, then the dot above it', g: () => { const d = dotEdge(300, 560, 50); return graph({ e1: ['a', 'b', [[300, 420], [300, 0]]], e2: d }, [['e1+'], ['e2+']]); } },
  ] },
];

// your own shape: drawn here (several strokes, lifting the pen between them); each stroke smoothed and
// cut into edges at its sharp turns (corners), as the analysis would find them on a letter
function ownGraph(strokes) {
  const E = {}, path = [], cn = [];
  let ne = 0;
  strokes.forEach(raw => {
    if (raw.length < 2) return;
    // smoothed, then evenly spaced; a corner where the line turns 75° or more between the points 0.75 of a
    // stroke width before and after (the sharpest in each such run), at least that far from the ends
    const D = smooth(resample(raw, 4)), c = A.cumLen(D), r = 0.75 * W, L = c[c.length - 1];     // (smoothed over ±12 units, whatever the device's spacing)
    if (D.length < 2 || L < 10) return;
    const at = s => { let i = 1; while (i < D.length - 1 && c[i] < s) i++; return D[i]; };
    const turns = D.map((p, i) => (c[i] < r || c[i] > L - r) ? 0 : turnAt(at(c[i] - r), p, at(c[i] + r)));
    const cutsAt = [];
    for (let i = 0; i < D.length; i++) {
      if (turns[i] < 75) continue;
      let j = i; while (j + 1 < D.length && turns[j + 1] >= 75) j++;
      let best = i; for (let k = i; k <= j; k++) if (turns[k] > turns[best]) best = k;
      cutsAt.push(best); i = j;
    }
    const P = [], cuts = [0];
    [0].concat(cutsAt, [D.length - 1]).forEach((idx, k, all) => {
      if (k === 0) return;
      const piece = simplify(D.slice(all[k - 1], idx + 1));
      P.push(...(P.length ? piece.slice(1) : piece)); cuts.push(P.length - 1);
    });
    if (P.length < 2) return;
    const refs = [];
    for (let k = 0; k + 1 < cuts.length; k++) {
      const id = 'e' + (++ne), a = 'n' + ne + 'a', b = k + 2 < cuts.length ? 'n' + (ne + 1) + 'a' : 'n' + ne + 'b';
      E[id] = { a, b, points: P.slice(cuts[k], cuts[k + 1] + 1) };
      if (k + 2 < cuts.length) cn.push(b);
      refs.push(id + '+');
    }
    path.push(refs);
  });
  return path.length ? { E, path, cn } : null;
}
function smooth(P) {                          // a moving average over 7 points (resampled: ±12 units), the hand's tremor and the mouse's steps out
  if (P.length < 5) return P;
  return P.map((p, i) => { if (i === 0 || i === P.length - 1) return p; let x = 0, y = 0, n = 0; for (let j = Math.max(0, i - 3); j <= Math.min(P.length - 1, i + 3); j++) { x += P[j][0]; y += P[j][1]; n++; } return [x / n, y / n]; });
}
function resample(P, step) {                 // points every step along the line
  const out = [P[0]]; let carry = 0;
  for (let i = 1; i < P.length; i++) {
    const [ax, ay] = P[i - 1], [bx, by] = P[i], d = Math.hypot(bx - ax, by - ay);
    let s = step - carry;
    while (s <= d) { out.push([ax + (bx - ax) * s / d, ay + (by - ay) * s / d]); s += step; }
    carry = d - (s - step);
  }
  const last = P[P.length - 1], q = out[out.length - 1];
  if (Math.hypot(last[0] - q[0], last[1] - q[1]) > 0.5) out.push(last);
  return out;
}
function simplify(P, eps = 4) {               // Ramer-Douglas-Peucker
  if (P.length < 3) return P.map(p => [Math.round(p[0]), Math.round(p[1])]);
  const keep = new Uint8Array(P.length); keep[0] = keep[P.length - 1] = 1;
  const stack = [[0, P.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop(); let best = -1, d = eps;
    const [ax, ay] = P[a], [bx, by] = P[b], L = Math.hypot(bx - ax, by - ay);
    // (a closed line: its ends meet, so the distance from the end point itself)
    for (let i = a + 1; i < b; i++) { const e = L < 1 ? Math.hypot(P[i][0] - ax, P[i][1] - ay) : Math.abs((bx - ax) * (ay - P[i][1]) - (ax - P[i][0]) * (by - ay)) / L; if (e > d) { d = e; best = i; } }
    if (best > 0) { keep[best] = 1; stack.push([a, best], [best, b]); }
  }
  return P.filter((_, i) => keep[i]).map(p => [Math.round(p[0]), Math.round(p[1])]);
}

// ---------------------------------------------------------------- the settings
// [key, label, tip] in the editor's groups (by what they change); ranges, steps and units from the
// package's settings.json (the editor's and the server's one table)
const PARAMS = {
  tempo: ['Time per stroke', 'How long a stroke of 300 font units takes (Tempo): higher is slower.'],
  lift: ['Air time', 'The pen lifted and moved through the air to the next stroke: times as long as usual.'],
  pauses: ['Pauses', 'Between glyphs, syllables, words and lines, when text is written (none here: one shape at a time).'],
  cutDeg: ['Slow down at turns over', 'Traced: at a turn sharper than this the pen slows and starts a new movement. 180: only where it turns from up to down.'],
  split: ['Hesitation', 'Traced: each movement broken into this many: halting writing.'],
  ovSmooth: ['Flow at curves', 'How early the next movement starts where the line carries on smoothly. Low: the pen slows at every join; high: it carries through.'],
  ovSharp: ['Flow at corners', 'The same at a corner (a turn of 120° or more). Low: the pen nearly stops at every corner.'],
  ovCusp: ['Flow at reversals', 'The same where the pen turns right back (150° or more, a hairpin).'],
  ovJunction: ['Flow at junctions', 'The same where the pen passes a place three or more lines meet.'],
  ovBend: ['Flow at inflections', 'The same where a curve reverses its bend (the middle of an S). High: the pen sweeps through; low: it eases there.'],
  sigma: ['Easing', 'How each movement ends (the model\'s σ). Small: snappy; large: a long, gentle ending. The rise takes as long either way.'],
  sigmaDown: ['Easing, downward', 'Easing for the downward movements alone (a movement that ends lower than it starts).'],
  peak: ['Lag', 'How long each movement lasts against the time planned for it (μ = ln of this). Higher: longer and later, so movements overlap more.'],
  peakDown: ['Lag, downward', 'Lag for the downward movements alone.'],
  variation: ['Variation', 'Each movement\'s timing, shape and flow vary at random: play again for another attempt.'],
  sizeLaw: ['Extra time for long strokes', 'Time grows as length to this power. 0: every movement the same time (the model as published); 0.5: the square root; 1: the same speed.'],
  curve: ['Roundness', 'Above 1, the bends get tighter and the straighter parts make up the length; below 1, rounder and wider.'],
  tilt: ['Rotate', 'Every movement\'s direction turned by this: the whole shape turns, baseline and all.'],
  slant: ['Slant', 'The shape leans like italics, uprights leaning, the baseline staying.'],
  shake: ['Shakiness', 'A fresh small turn at every join: the line wobbles from movement to movement.'],
  landing: ['Landing error', 'After a pen lift the next stroke lands off its place by this share of the distance in the air: the parts of a letter come apart.'],
  hooks: ['Hooks', 'The pen leaves and meets the paper still moving: a stroke\'s end bends towards where it goes next, and the next starts coming in.'],
  loopSide: ['Loop style', 'With Retrace loops: crossed, as in a cursive l; open, a hairpin opening into what follows.'],
  loop: ['Retrace loops', 'Where the pen goes straight back over a line, it comes back beside it: a loop this many stroke widths wide.'],
  joinSmooth: ['Smooth joins (fit)', 'How the model is fitted to the shape: 0, as true to the line as it can be; higher, smoother joins, a little further from it.'],
  cornerDeg: ['Sharp corners at turns over', 'Where the line turns more sharply than this, a join stays a sharp corner (Smooth joins leaves it alone).'],
  penWidth: ['Nib width', 'How wide the pen is, times the stroke width (1.15: as much ink as the font).'],
  nibAngle: ['Nib angle', 'A broad nib: the angle it is held at, from the horizontal.'],
  nibThin: ['Hairline', 'A broad nib: its thinnest line, a share of its width.'],
};
const GROUPS = [
  { id: 'speed', title: 'Speed', cap: 'how fast; the shapes stay as they are', main: ['tempo', 'lift', 'sizeLaw', 'cutDeg', 'split'], more: [] },
  { id: 'flow', title: 'Flow', cap: 'how each movement goes, and runs into the next', main: [
    '#Easing and lag|Easing: how gently a movement comes to a stop. Lag: how long it takes',
    'sigma', 'sigmaDown', 'peak', 'peakDown', 'response',
    '#Flow|how much one movement runs into the next',
    'ovSmooth', 'ovSharp', 'ovCusp', 'ovJunction', 'ovBend'], more: [] },
  { id: 'form', title: 'Form', cap: 'the shape', main: ['slant', 'tilt', 'curve', 'cornerDeg', 'loop', 'loopSide', 'hooks'], more: ['joinSmooth'] },
  { id: 'irregular', title: 'Irregularity', cap: 'no two alike', main: ['variation', 'shake', 'landing'], more: [] },
  { id: 'pen', title: 'Pen', cap: 'what the line is drawn with', main: ['flat', 'penWidth', 'nibAngle', 'nibThin'], more: [] },
];
// ('#Title|words': a heading within a group; nibAngle / nibThin only with a broad nib)
const NIB_ONLY = ['nibAngle', 'nibThin'];
const PINNED_ONLY = ['cutDeg', 'split'];
// the ranges as settings.json had them when this page was made: used when it can't be read (a page opened from disk)
const SET_COPY = {"tempo":{"hard":[30,3000],"span":[100,1000],"step":10,"log":true,"unit":"ms"},"sizeLaw":{"hard":[0,1.5],"span":[0,1],"step":0.05},"ovSmooth":{"hard":[0,0.95],"span":[0,0.9],"step":0.05,"scale":100,"unit":"%"},"ovSharp":{"hard":[0,0.95],"span":[0,0.9],"step":0.05,"scale":100,"unit":"%"},"ovCusp":{"linked":"ovSharp","unset":-1,"hard":[0,0.95],"span":[0,0.9],"step":0.05,"scale":100,"unit":"%"},"ovJunction":{"linked":"ovSmooth","unset":-1,"hard":[0,0.95],"span":[0,0.9],"step":0.05,"scale":100,"unit":"%"},"ovBend":{"linked":"ovSmooth","unset":-1,"hard":[0,0.95],"span":[0,0.8],"step":0.05,"scale":100,"unit":"%"},"sigma":{"hard":[0.05,1.0],"span":[0.1,0.8],"step":0.01},"peak":{"hard":[0.1,1.5],"span":[0.2,1.0],"step":0.01,"log":true,"prefix":"ln"},"cutDeg":{"hard":[10,180],"span":[20,180],"step":5,"unit":"°","words":{"180":"off"}},"split":{"hard":[1,6],"span":[1,4],"step":1,"prefix":"×"},"lift":{"hard":[0.1,6],"span":[0.25,4],"step":0.05,"log":true,"unit":"×"},"pauses":{"hard":[0,6],"span":[0,3],"step":0.1,"unit":"×"},"variation":{"hard":[0,1.5],"span":[0,1],"step":0.05,"scale":100,"unit":"%"},"shake":{"hard":[0,1.5],"span":[0,1],"step":0.05,"scale":100,"unit":"%"},"joinSmooth":{"hard":[0,1],"span":[0,1],"step":0.05,"scale":100,"unit":"%"},"cornerDeg":{"hard":[10,180],"span":[30,180],"step":5,"unit":"°","words":{"180":"none"}},"tilt":{"hard":[-45,45],"span":[-30,30],"step":1,"unit":"°"},"slant":{"hard":[-45,45],"span":[-30,30],"step":1,"unit":"°"},"sigmaDown":{"linked":"sigma","hard":[0.01,1.6],"span":[0.1,0.8],"step":0.01},"peakDown":{"linked":"peak","hard":[0.02,6],"span":[0.2,1.0],"step":0.01,"log":true,"prefix":"ln"},"downSigma":{"hard":[0.2,2.5],"span":[0.5,2],"step":0.05,"log":true,"unit":"×"},"downMu":{"hard":[0.2,4],"span":[0.5,2],"step":0.05,"log":true,"unit":"×"},"landing":{"hard":[0,0.5],"span":[0,0.3],"step":0.01,"scale":100,"unit":"%","words":{"0":"off"}},"hooks":{"hard":[0,1.5],"span":[0,1],"step":0.05,"words":{"0":"off"}},"loop":{"hard":[0,5],"span":[0,3],"step":0.1,"unit":"widths","words":{"0":"off"}},"loopSide":{"hard":[-1,1],"span":[-1,1],"step":2,"words":{"1":"crossed","-1":"open"}},"curve":{"hard":[0,3],"span":[0.5,2],"step":0.05,"log":true,"unit":"×"},"penWidth":{"hard":[0.2,4],"span":[0.4,2.5],"step":0.05,"log":true,"unit":"×"},"nibAngle":{"hard":[-90,90],"span":[-90,90],"step":1,"unit":"°"},"nibThin":{"hard":[0,1],"span":[0,0.6],"step":0.01,"scale":100,"unit":"%"}};
const def = (k, SET) => {
  const s = (SET || SET_COPY)[k] || {}, d = A.STYLE[k];
  return { span: s.span || [0, 1], hard: s.hard || s.span || [0, 1], step: s.step || 0.01, log: !!s.log, scale: s.scale || 1, unit: s.unit || '', prefix: s.prefix || '', words: s.words || {}, linked: s.linked, unset: s.unset !== undefined ? s.unset : 0, d };
};
const toPos = (D, v) => D.log ? Math.round(1000 * Math.log(v / D.span[0]) / Math.log(D.span[1] / D.span[0])) : v;
const fromPos = (D, p) => { if (!D.log) return +p; const v = D.span[0] * Math.pow(D.span[1] / D.span[0], p / 1000); return Math.round(v / D.step) * D.step; };
const show = (D, v) => D.words[String(v)] || ((D.prefix ? D.prefix + ' ' : '') + (+(v * D.scale).toFixed(D.step * D.scale < 1 ? 2 : 0)) + (D.unit ? ' ' + D.unit : ''));
// a down-stroke's σ / μ, and Flow at cusps / junctions: linked (0 / -1: as the other) or their own
const LINK = { sigmaDown: ['sigma', 'as Easing'], peakDown: ['peak', 'as Lag'], ovCusp: ['ovSharp', 'as Flow at corners'], ovJunction: ['ovSmooth', 'as Flow at curves'], ovBend: ['ovSmooth', 'as Flow at curves'] };

// ---------------------------------------------------------------- writing a shape
// its timeline: each stroke's motion (the library's), the pen's way through the air between strokes,
// a dot as a tap (as the editor's timeline, for a letter)
function timeline(sh, style, seed) {
  const items = [];
  const tilt = (style.free && style.tilt || 0) * Math.PI / 180, slant = (style.free && style.slant) || 0;
  const turn = ([x, y]) => [x * Math.cos(tilt) - y * Math.sin(tilt), x * Math.sin(tilt) + y * Math.cos(tilt)];
  // first each stroke's own line, placed: a hand variant's starts where its pen landed (A.airPlan: the font's move
  // from the last stroke's end, turned by tilt, plus Landing); sh.exit: where a next letter would start, from the
  // last stroke's end (its Hooks only)
  const S = sh.path.map((stroke, i) => {
    const e0 = sh.E[stroke[0].slice(0, -1)], dot = stroke.length === 1 && e0.dot ? { c: [(e0.points[0][0] + e0.points[e0.points.length - 1][0]) / 2, (e0.points[0][1] + e0.points[e0.points.length - 1][1]) / 2], r: e0.dot } : null;
    const P = A.cornerPoints(sh.E, stroke, sh.cn);
    return { dot, P, c: A.cumLen(P), m: A.motion(A.segmentStroke(P, W), W, style, (seed + 7919 * (i + 1)) | 0) };
  });
  let prev = null, prevIdeal = null;
  S.forEach((x, i) => {
    const start0 = x.dot ? x.dot.c : x.P[0];
    if (x.m.free) {
      if (prev) { const v = turn([start0[0] - prevIdeal[0], start0[1] - prevIdeal[1]]); x.plan = A.airPlan(prev, [prev[0] + v[0], prev[1] + v[1]], style, (seed + 104729 * (i + 1)) | 0); x.O = x.plan.to; }
      else x.O = start0;
      x.raw = x.dot ? [x.O] : x.m.free.points().map(([px, py]) => [px + x.O[0], py + x.O[1]]);
    }
    prev = x.raw ? x.raw[x.raw.length - 1] : (x.dot ? x.dot.c : x.P[x.P.length - 1]);
    if (x.plan) prev = [prev[0] - x.plan.err[0], prev[1] - x.plan.err[1]];   // the next is aimed from where this would have been
    prevIdeal = x.dot ? x.dot.c : x.P[x.P.length - 1];
  });
  // Hooks: the move through the air overlaps both strokes (not taps)
  S.forEach((x, i) => {
    if (!x.raw || x.dot) return;
    const next = S[i + 1], dt = x.m.free.dt;
    if (x.plan && !S[i - 1].dot) { x.raw = A.hookStart(x.raw, x.plan, dt); x.hs = x.plan.h > 0; }
    if (next && next.plan && !next.dot) x.raw = A.hookEnd(x.raw, next.plan, dt);
    else if (!next && sh.exit) { const e = x.raw[x.raw.length - 1], v = turn(sh.exit); x.raw = A.hookEnd(x.raw, A.airPlan(e, [e[0] + v[0], e[1] + v[1]], style, seed, false), dt); }
  });
  let t = 0, last = null;
  S.forEach(x => {
    const F = x.raw ? (slant ? x.raw.map(p => A.lean(p, slant)) : x.raw) : null;
    const start = F ? F[0] : (x.dot ? x.dot.c : x.P[0]);
    let air = null;
    if (last) { const a = F ? last : A.lean(last, slant), d = Math.hypot(start[0] - a[0], start[1] - a[1]), T = x.hs ? x.plan.T : A.airTime(d, style); air = { a, b: start, d, t0: t, T }; t += T; }
    if (x.dot) {
      const T = A.DOT_TIME * x.m.T;
      items.push({ P: [start, start], c: [0, 0], m: x.m, air, t0: t, T, F: null, dot: { c: start, r: x.dot.r } }); t += T;
      last = start;
      return;
    }
    items.push({ P: x.P, c: x.c, m: x.m, air, t0: t, T: x.m.T, F, Fdt: x.m.free ? x.m.free.dt : 5 }); t += x.m.T;
    last = F ? F[F.length - 1] : x.P[x.P.length - 1];
  });
  return { items, total: t, free: !!style.free, style };
}
// where the pen is at time t: [x, y, in the air?]
function penAt(tl, t) {
  for (const it of tl.items) {
    if (it.air && t >= it.air.t0 && t < it.t0) { const u = A.pulse((t - it.air.t0) / it.air.T), a = it.air.a, b = it.air.b; return [a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]), true]; }
    if (t >= it.t0 && t <= it.t0 + it.T) {
      if (it.dot) return [it.dot.c[0], it.dot.c[1], false];
      if (it.F) { const x = Math.min(it.F.length - 1, (t - it.t0) / it.Fdt), k = Math.min(it.F.length - 2, Math.floor(x)), u = x - k, a = it.F[k], b = it.F[k + 1] || a; return [a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]), false]; }
      return alongIdeal(it, it.m.at(t - it.t0)).concat([false]);
    }
  }
  return null;
}
function alongIdeal(it, s) {
  let i = 1; while (i < it.P.length - 1 && it.c[i] < s) i++;
  const a = it.P[i - 1], b = it.P[i], u = Math.max(0, Math.min(1, (s - it.c[i - 1]) / ((it.c[i] - it.c[i - 1]) || 1)));
  return [a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])];
}
const idealUpTo = (it, s) => { const out = [it.P[0]]; for (let i = 1; i < it.P.length; i++) { if (it.c[i] <= s) { out.push(it.P[i]); continue; } out.push(alongIdeal(it, s)); break; } return out; };
// the ink: a hand variant's own line in its pen; font form: the ideal line itself, a stroke wide (as the font's)
function inkOf(tl, it, upTo) {
  if (it.dot) { const r = it.dot.r * (upTo === undefined ? 1 : A.pulse(Math.min(1, upTo / it.T))); return `<circle cx="${it.dot.c[0]}" cy="${it.dot.c[1]}" r="${r}" fill="var(--ink)"/>`; }
  if (it.F) {
    const F = upTo === undefined ? it.F : it.F.slice(0, Math.min(it.F.length, Math.floor(upTo / it.Fdt) + 1));
    if (F.length < 2) return '';
    const pen = A.penOf(tl.style, W);
    if (!pen.flat) return `<polyline points="${pts(F)}" fill="none" stroke="var(--ink)" stroke-width="${pen.width}" stroke-linecap="round" stroke-linejoin="round"/>`;
    const N = A.nibPts(F, pen).map(x => x.p);
    return N.length > 1 ? `<path d="${A.nibQuads(N, 1, N.length - 1, pen)}" fill="var(--ink)"/><polyline points="${pts(F)}" fill="none" stroke="var(--ink)" stroke-width="${pen.thin}" stroke-linecap="round" stroke-linejoin="round"/>` : '';
  }
  const P = upTo === undefined ? it.P : idealUpTo(it, it.m.at(upTo));
  return P.length > 1 ? `<polyline points="${pts(P)}" fill="none" stroke="var(--ink)" stroke-width="${W}" stroke-linecap="round" stroke-linejoin="round"/>` : '';
}
// how far a hand variant's line strays from the ideal one: the worst, in stroke widths
function strayOf(tl) {
  let worst = 0;
  tl.items.forEach(it => {
    if (!it.F) return;
    for (let k = 0; k < it.F.length; k += 4) {
      const [x, y] = it.F[k]; let d = Infinity;
      for (let i = 1; i < it.P.length; i++) {
        const [ax, ay] = it.P[i - 1], [bx, by] = it.P[i], vx = bx - ax, vy = by - ay, L2 = vx * vx + vy * vy;
        const u = L2 ? Math.max(0, Math.min(1, ((x - ax) * vx + (y - ay) * vy) / L2)) : 0;
        d = Math.min(d, Math.hypot(x - ax - u * vx, y - ay - u * vy));
      }
      worst = Math.max(worst, d);
    }
  });
  return worst / W;
}

const shape = id => { for (const r of ROWS) for (const s of r.shapes) if (s.id === id) return s.g(); return null; };
global.PenDemo = { W, pts, arc, turnAt, poly, graph, dotEdge, vee, spiral, trochoid, sCurve, ROWS, shape, ownGraph, smooth, resample, simplify,
                   PARAMS, GROUPS, PINNED_ONLY, NIB_ONLY, SET_COPY, LINK, def, toPos, fromPos, show,
                   timeline, penAt, alongIdeal, idealUpTo, inkOf, strayOf };
})(typeof window !== 'undefined' ? window : globalThis);
