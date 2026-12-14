/* LEGO City Universe — interactive isometric brick world (vanilla JS + canvas, no dependencies) */
(() => {
'use strict';
const DX = 110.9, DY = 64;                  // iso cell step (world px)
const CVMODE = document.body.dataset.world === 'cv';
const STORE = CVMODE ? 'lego-universe-cv-v1' : 'lego-universe-v1';
const $ = s => document.querySelector(s);
const canvas = $('#c'), ctx = canvas.getContext('2d');
const mini = $('#mini'), mctx = mini.getContext('2d');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

let W = 0, H = 0, DPR = 1;
const cam = { x: 0, y: 900, z: 0.2, tz: 0.2, ax: 0, ay: 0, asx: 0, asy: 0, vx: 0, vy: 0 };
let fly = null, tour = null, userMoved = false;
addEventListener('pointerdown', () => { userMoved = true; }, { once: true }); addEventListener('wheel', () => { userMoved = true; }, { once: true, passive: true });
let pieces = [], catalog = [], catById = {}, box = [-2600, 2700, -1400, 2900];
const imgs = {};
let now = 0, t0 = 0, motionOn = !reduceMotion;
let cv = { cards: {}, tour: [] }, liftMap = {}, clock = 10.5, auto = true, clockTween = null, zones = [], core = null;
const DAY_SECONDS = 150;                       // one full 24-hour day in real seconds
let hover = null, selected = null, buildMode = false, brush = null, erase = false;
let ptr = { x: -1, y: -1, in: false };
let uidN = 0;
const undoStack = [];
let state = { added: [], deleted: [] };
const particles = [];

/* ---------- helpers ---------- */
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeIO = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const easeOutBack = t => { const c = 1.9; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); };
const hash = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967295; };
const w2s = (x, y) => [(x - cam.x) * cam.z + W / 2, (y - cam.y) * cam.z + H / 2];
const s2w = (x, y) => [(x - W / 2) / cam.z + cam.x, (y - H / 2) / cam.z + cam.y];
const cellOf = (wx, wy) => { const a = wx / DX, b = wy / DY; return [Math.round((a + b) / 2), Math.round((b - a) / 2)]; };
const pretty = id => ((catById[id] && catById[id].title) || id.replace(/[-_]/g, ' ')).replace(/ \((toward|facing)[^)]*\)/i, '');

/* ---------- districts (cell coordinates on the island grid) ---------- */
const DISTRICTS = [
  { name: 'Overview', c: '#1b2a4a', all: true },
  { name: 'Downtown', c: '#2b9fe3', i: 8, j: 8, z: .5 },
  { name: 'Campus', c: '#f0397f', i: 17, j: 6, z: .5 },
  { name: 'Harbour', c: '#ffc23a', i: 18, j: 19, z: .5 },
  { name: 'Old Town', c: '#2b9fe3', i: 7, j: 18, z: .5 },
  { name: 'Suburbs', c: '#f0397f', i: 1, j: 18, z: .5 },
  { name: 'Sky Fair', c: '#ffc23a', i: -5, j: -5, z: .55 },
  { name: 'Gateway', c: '#1b2a4a', i: 11, j: 23, z: .6 },
];
const dxy = d => d.all ? fitView() : { x: (d.i - d.j) * DX, y: (d.i + d.j) * DY, z: d.z };
function fitView() {
  const b = core || box, bw = b[1] - b[0], bh = b[3] - b[2];
  const mob = W < 820;
  return { x: (b[0] + b[1]) / 2, y: (b[2] + b[3]) / 2 + (mob ? 0 : 40), z: Math.min(W / bw, (H - (mob ? 160 : 60)) / bh) * 0.96 };
}

/* ---------- motion rules ---------- */
const MOVERS = { car: [.9, 7], bus: [.65, 8], van: [.8, 7], food: [.5, 6], tram: [.6, 10], train: [1.1, 8], bike: [.45, 5] };
function kindOf(p) {
  const id = p.id;
  if (p.layer === 0) return id === 'plate-water' ? 'water' : id === 'plate-cloud' ? 'cloudplate' : null;
  const head = id.split('-')[0];
  if (p.rd !== undefined) return 'rider';
  if (p.rt) return 'ferry';
  if (MOVERS[head] && /-(L|R|UL|UR)$/.test(id)) return 'mover';
  if (head === 'fig') return 'fig';
  if (/^(sailboat|ferry-boat|palm-island)/.test(id)) return 'boat';
  if (/^(tree|bush|plant|flowerbed|palm)/.test(id)) return 'sway';
  if (/^cloud-/.test(id)) return 'cloud';
  if (/^(hot-air-balloon|sky-whale|floating-island|planet-ring|comet|rocket|idea-lightbulb|exploding-ideas|rainbow-arch|robot-buddy|design-owl|brick-cat|portal-gate|icon-|member-card|coin-stack)/.test(id)) return 'float';
  if (/^(ferris-wheel|windmill|wind-turbine|tower-crane|water-tower)/.test(id)) return 'rock';
  if (/^(lighthouse|carousel|street-lamp|traffic-light)/.test(id)) return 'pulse';
  return null;
}

/* ---------- loader: a skyline of chapters grows along a hairline timeline as the world loads ---------- */
const LD = (() => {
  const cv = $('#lc'), c = cv.getContext('2d'), ld = $('#loader');
  const CH = CVMODE ? [['Lithuania', ''], ['The move', ''], ['Denmark', '2013'], ['AW Media', '2013'], ['Zendesk', '2015'], ['Workforce', '2023'], ['Remote', '2025'], ['Leadership', ''], ['Skills', 'now']]
                    : [['Plan', ''], ['Roads', ''], ['Homes', ''], ['Shops', ''], ['Parks', ''], ['Lights', ''], ['Sky', ''], ['Life', '']];
  const COL = ['#f0397f', '#ffc23a', '#2b9fe3', '#2fb27a'], HEIGHTS = [4, 3, 6, 7, 11, 10, 13, 9];
  const shade = (hx, k) => { const n = parseInt(hx.slice(1), 16), f = v => Math.max(0, Math.min(255, Math.round(k > 0 ? v + (255 - v) * k : v * (1 + k)))); return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`; };
  let W = 0, H = 0, dpr = 1, target = 0, shown = 0, raf = 0, done = null, finishing = false, doneAt = 0;
  function size() { dpr = Math.min(2, window.devicePixelRatio || 1); W = cv.clientWidth; H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; }
  size(); window.addEventListener('resize', size);
  const poly = (pts, fill) => { c.beginPath(); pts.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); c.closePath(); c.fillStyle = fill; c.fill(); };
  function brick(x, y, w, h, col, a = 1) {          // one isometric slab: x,y = bottom centre of its front corner
    const dx = w / 2, dy = w / 4; c.globalAlpha = a;
    poly([[x - dx, y - dy], [x, y], [x, y - h], [x - dx, y - dy - h]], shade(col, -.12));
    poly([[x + dx, y - dy], [x, y], [x, y - h], [x + dx, y - dy - h]], shade(col, -.34));
    poly([[x - dx, y - dy - h], [x, y - h], [x + dx, y - dy - h], [x, y - dy * 2 - h]], shade(col, .12));
    c.globalAlpha = 1;
  }
  function draw(now) {
    c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
    const pad = Math.max(28, W * .06), x0 = pad, x1 = W - pad, base = H * .70, step = (x1 - x0) / (CH.length - 1 || 1), bw = Math.min(110, step * .66), LAY = Math.max(9, Math.min(22, (base - 20) / 14.5));
    c.strokeStyle = 'rgba(247,241,227,.22)'; c.lineWidth = 1; c.beginPath(); c.moveTo(x0, base + .5); c.lineTo(x1, base + .5); c.stroke();
    c.strokeStyle = '#f7f1e3'; c.beginPath(); c.moveTo(x0, base + .5); c.lineTo(x0 + (x1 - x0) * shown, base + .5); c.stroke();
    CH.forEach(([nm, yr], k) => {
      const q = Math.max(0, Math.min(1, shown * CH.length - k)), e = 1 - Math.pow(1 - q, 3), cx = x0 + step * k, col = COL[k % 4], n = HEIGHTS[k];
      c.fillStyle = q > 0 ? '#f7f1e3' : 'rgba(247,241,227,.3)'; c.beginPath(); c.arc(cx, base + .5, 3, 0, 6.283); c.fill();
      const full = Math.floor(n * e), part = n * e - full;
      for (let i = 0; i < full; i++) brick(cx, base - 6 - i * LAY, bw, LAY - 1.2, col, 1);
      if (part > .02 && q < 1) { const drop = (1 - part) * 120; brick(cx, base - 6 - full * LAY - drop, bw, LAY - 1.2, col, Math.min(1, part * 3)); }
      if (q >= 1) { const ty = base - 6 - n * LAY + 1 - 1.2; for (const [sx, sy] of [[-bw * .17, -bw * .08], [bw * .17, -bw * .08]]) { c.fillStyle = shade(col, .22); c.beginPath(); c.ellipse(cx + sx, ty + sy - bw * .06, bw * .1, bw * .05, 0, 0, 6.283); c.fill(); } }
      c.textAlign = 'center'; c.globalAlpha = .28 + .72 * e;
      c.fillStyle = '#f7f1e3'; c.font = '600 12px Helvetica Neue,Helvetica,Arial,sans-serif'; c.fillText(nm, cx, base + 26);
      c.fillStyle = q > 0 ? col : 'rgba(247,241,227,.4)'; c.font = '500 10px Helvetica Neue,Helvetica,Arial,sans-serif'; c.fillText(String(k + 1).padStart(2, '0') + (yr ? '  ·  ' + yr : ''), cx, base + 42);
      c.globalAlpha = 1;
    });
  }
  function loop(now) {
    shown += (target - shown) * .06; if (target - shown < .0008) shown = target;
    draw(now); const pct = Math.round(shown * 100); const el = $('#loadpct'); if (el.dataset.v !== String(pct)) { el.dataset.v = pct; el.textContent = pct; }
    ld.style.setProperty('--p', shown);
    if (finishing && shown >= 1) { if (!doneAt) doneAt = now; if (now - doneAt > 700) { cancelAnimationFrame(raf); done && done(); return; } }
    raf = requestAnimationFrame(loop);
  }
  raf = requestAnimationFrame(loop);
  return {
    progress(p, msg) { target = Math.max(target, Math.min(1, p)); if (msg) $('#loadmsg').textContent = msg; },
    finish() { finishing = true; target = 1; return new Promise(r => { done = r; setTimeout(() => { cancelAnimationFrame(raf); r(); }, 4500); }); }
  };
})();

/* ---------- loading ---------- */
async function boot() {
  resize();
  const [wj, cj, cvj] = await Promise.all([fetch(CVMODE ? 'data/world-cv.json?v=68' : 'data/world.json?v=68').then(r => r.json()), fetch('data/catalog.json?v=68').then(r => r.json()), CVMODE ? fetch('data/cv.json?v=68').then(r => r.json()) : Promise.resolve(cv)]);
  cv = cvj;
  catalog = cj; catById = Object.fromEntries(cj.map(c => [c.id, c])); box = wj.box; core = wj.core || wj.box; zones = wj.zones || []; liftMap = wj.lift || {};
  const need = new Set([...wj.pieces.map(p => p.img), ...cj.map(c => c.img)]);
  const list = [...need]; let done = 0;
  await Promise.all(list.map(n => new Promise(res => {
    const im = new Image(); im.decoding = 'async';
    im.onload = im.onerror = () => { imgs[n] = im; done++; LD.progress(done / list.length * .96, done % 8 === 0 ? `Clicking brick ${done} of ${list.length} into place…` : null); res(); };
    im.src = 'img/' + n + '?v=49';
  })));
  LD.progress(.99, 'Laying the baseplate…');
  loadState();
  buildPieces(wj.pieces); planMotion(); makeSea();
  initUI(); if (CVMODE) buildTimeline();
  renderMini();
  pieces.forEach(p => { p.born = -100; p.landed = true; });                 // the world is already fully built behind the loader
  const f0 = fitView(); Object.assign(cam, { x: f0.x, y: f0.y + 120, z: f0.z * 1.3 }); cam.tz = cam.z;
  frame(performance.now());                                                  // draw one full frame now (warms image decoding), hidden under the loader
  await new Promise(r => setTimeout(r, 350));
  LD.progress(1, 'Welcome to the universe');
  await LD.finish();
  document.body.classList.remove('loading');
  running = true; requestAnimationFrame(frame);
  if (!reduceMotion && !new URLSearchParams(location.search).get('cam')) flyTo(f0.x, f0.y, f0.z, 3.2, true); else { Object.assign(cam, f0); cam.tz = f0.z; }
  const qc = new URLSearchParams(location.search).get('cam');
  if (qc) { const [ci, cj, cz] = qc.split(',').map(Number); fly = null; userMoved = true; Object.assign(cam, { x: (ci - cj) * DX, y: (ci + cj) * DY, z: cz }); cam.tz = cz; }
  else if (CVMODE) setTimeout(() => { if (tour || userMoved) return; const sg = pieces.find(p => p.id === 'sign-cv-experience'); if (sg) flyTo(sg.x, sg.y + sg.h * .15, .62, 4.2); else stopAt(0, 3.6); }, 2600);
}

function mkPiece(o) {
  const p = Object.assign({ ox: 0, oy: 0, bounce: -1e9, born: 0, hov: 0 }, o);
  p.im = imgs[p.img]; p.kind = kindOf(p); p.ph = hash(p.uid) * 6.283; p.dyn = p.depth;
  if (p.kind === 'mover') p.home = { x: p.x, y: p.y };
  return p;
}
function buildPieces(base) {
  pieces = [];
  const del = new Set(state.deleted);
  base.forEach((o, n) => { const uid = 'b' + n; if (o.id === 'plate-water') return; if (!del.has(uid)) pieces.push(mkPiece({ ...o, uid })); });   // the infinite sea replaces the island's own water plates
  state.added.forEach(o => { const uid = 'u' + (++uidN); const p = mkPiece({ ...o, uid, user: true }); p.rec = o; pieces.push(p); });
  sortPieces();
}
function sortPieces() { pieces.sort((a, b) => a.layer - b.layer || a.dyn - b.dyn); }

/* ---------- intro: the world builds itself, plates first, then objects, then sky ---------- */
function startIntro() {
  const plates = pieces.filter(p => p.layer === 0), objs = pieces.filter(p => p.layer === 1), sky = pieces.filter(p => p.layer > 1);
  const plain = reduceMotion;
  const T = performance.now() / 1000;
  plates.forEach((p, n) => p.born = T + (plain ? 0 : .3 + n / plates.length * 2.4));
  objs.forEach((p, n) => p.born = T + (plain ? 0 : 2.2 + n / objs.length * 3.4));
  sky.forEach((p, n) => p.born = T + (plain ? 0 : 4.8 + n * .14));
  const f = fitView();
  if (plain) { Object.assign(cam, f); cam.tz = f.z; }
  else flyTo(f.x, f.y, f.z, 6.5, true);
}
const INTRO = .9;

/* ---------- camera ---------- */
function flyTo(x, y, z, dur = 2.4, slow) {
  fly = { t: performance.now() / 1000, dur, x0: cam.x, y0: cam.y, z0: cam.z, x1: x, y1: y, z1: z, arc: slow ? .15 : Math.min(.5, Math.hypot(x - cam.x, y - cam.y) / 4000) };
}
function stopFly() { fly = null; follow = null; stopTour(); }
function updateCam(dt) {
  const hg = follow && agents.find(a => a.hero);
  if (hg) {
    const hx = (hg.pos[0] - hg.pos[1]) * DX, hy = (hg.pos[0] + hg.pos[1]) * DY, k = 1 - Math.exp(-dt * 4);
    cam.x += (hx - cam.x) * k; cam.y += (hy - cam.y) * k; cam.z = Math.exp(lerp(Math.log(cam.z), Math.log(follow.z), k)); cam.tz = cam.z; cam.vx = cam.vy = 0;
  } else if (fly) {
    const k = clamp((now - fly.t) / fly.dur, 0, 1), e = easeIO(k);
    cam.x = lerp(fly.x0, fly.x1, e); cam.y = lerp(fly.y0, fly.y1, e);
    cam.z = Math.exp(lerp(Math.log(fly.z0), Math.log(fly.z1), e)) * (1 - fly.arc * Math.sin(Math.PI * e)); cam.tz = cam.z;
    if (k >= 1) fly = null;
  } else {
    if (Math.abs(cam.tz - cam.z) > 1e-4) {
      const [wx, wy] = [cam.ax, cam.ay];
      cam.z += (cam.tz - cam.z) * Math.min(1, dt * 12);
      cam.x = wx - (cam.asx - W / 2) / cam.z; cam.y = wy - (cam.asy - H / 2) / cam.z;
    }
    if (Math.abs(cam.vx) > .02 || Math.abs(cam.vy) > .02) {
      cam.x -= cam.vx * dt / cam.z; cam.y -= cam.vy * dt / cam.z;
      const d = Math.pow(.003, dt); cam.vx *= d; cam.vy *= d;
    }
  }
}

/* ---------- traffic: vehicles live on a road graph, keep to a lane, turn at junctions, U-turn at dead ends ---------- */
const ROAD_AX = { 'plate-road-straight-x': 'x', 'plate-road-straight-y': 'y', 'plate-road-bike-x': 'x', 'plate-road-bike-y': 'y', 'plate-cph-x': 'x', 'plate-cph-y': 'y', 'bridge-deck-x': 'x', 'bridge-deck-y': 'y' };
const ROADISH = new Set(['plate-road-straight-x', 'plate-road-straight-y', 'plate-road-bike-x', 'plate-road-bike-y', 'plate-cph-x', 'plate-cph-y', 'plate-cph-cross', 'bridge-deck-x', 'bridge-deck-y', 'plate-crosswalk', 'plate-roundabout', 'plate-road-corner', 'plate-road-cross']);
const keyOf = (i, j) => i + ',' + j;
const anchorCell = p => { const q = p.home || p, a = q.x / DX, b = (q.y + p.h / 2 - 14) / DY; return [Math.round((a + b) / 2), Math.round((b - a) / 2)]; };
const plateCell = p => { const a = p.x / DX, b = p.y / DY; return [Math.round((a + b) / 2), Math.round((b - a) / 2)]; };
const DIRS4 = [[1, 0], [0, 1], [-1, 0], [0, -1]];
const SUFFIX = { '1,0': 'R', '0,1': 'L', '-1,0': 'UL', '0,-1': 'UR' }, DIR_OF = { R: [1, 0], L: [0, 1], UL: [-1, 0], UR: [0, -1] };
const LANE = .2, LEN = { straight: 1, turn: .95, uturn: 1.5, bounce: 1 };
const rot90 = d => [-d[1], d[0]], same = (a, b) => a[0] === b[0] && a[1] === b[1];
const FOOT = { car: 38.4, van: 40.8, food: 45.6, bus: 61.6, bike: 19.2 };      // sprite bottom corner -> footprint centre, so wheels meet the road
const WHEEL = { car: [.27, .2, 5.6], van: [.3, .2, 5.6], food: [.34, .21, 5.6], bus: [.5, .21, 5.6], bike: [.21, 0, 4.4] };
const SPEEDS = { car: [.9, 1.3], bus: [.65, .85], van: [.8, 1.05], food: [.55, .75], bike: [.4, .6], tram: [.7, .85], train: [.9, 1.1] };
let roadMap = new Map(), railMap = new Map(), agents = [];
const allows = (cell, d) => !!cell && (cell === 'xy' || cell === (d[0] ? 'x' : 'y'));
const canStep = (map, i, j, d) => allows(map.get(keyOf(i, j)), d) && allows(map.get(keyOf(i + d[0], j + d[1])), d);
function heroStep(a) {                              // Dovile's car: breadth-first route over the road graph to a.goal
  const g = a.goal, rev = [-a.din[0], -a.din[1]];
  for (const allowRev of [false, true]) {
    const q = [], seen = new Map(); let hit = null;
    for (const d of DIRS4) { if (!allowRev && same(d, rev)) continue; if (canStep(a.map, a.i, a.j, d)) { const k = keyOf(a.i + d[0], a.j + d[1]); if (!seen.has(k)) { seen.set(k, d); q.push([a.i + d[0], a.j + d[1]]); } } }
    for (let h = 0; h < q.length; h++) {
      const [i, j] = q[h]; if (i === g[0] && j === g[1]) { hit = seen.get(keyOf(i, j)); break; }
      for (const d of DIRS4) if (canStep(a.map, i, j, d)) { const k = keyOf(i + d[0], j + d[1]); if (!seen.has(k)) { seen.set(k, seen.get(keyOf(i, j))); q.push([i + d[0], j + d[1]]); } }
    }
    if (hit) return [hit, allowRev];
  }
  return null;
}
function choose(a) {
  if (a.hero && a.goal) {
    if (a.i === a.goal[0] && a.j === a.goal[1]) { a.park = true; a.u = .5; a.dout = a.din; a.type = 'straight'; if (a.onArrive) { const f = a.onArrive; a.onArrive = null; f(); } return; }
    const r = heroStep(a); if (r) { a.dout = r[0]; a.type = r[1] ? 'uturn' : same(r[0], a.din) ? 'straight' : 'turn'; return; }
  }
  const opts = DIRS4.filter(d => !(d[0] === -a.din[0] && d[1] === -a.din[1]) && canStep(a.map, a.i, a.j, d));
  if (!opts.length) { a.dout = [-a.din[0], -a.din[1]]; a.type = a.rail ? 'bounce' : 'uturn'; return; }
  const straight = opts.find(d => same(d, a.din));
  a.dout = straight && (opts.length === 1 || Math.random() < .62) ? straight : opts[Math.floor(Math.random() * opts.length)];
  a.type = same(a.dout, a.din) ? 'straight' : 'turn';
}
function heightAt(x, y, hd) {                      // bridges arch up: interpolate the deck height between cell centres
  const ci = Math.round(x), cj = Math.round(y), h0 = liftMap[ci + ',' + cj] || 0;
  const f = hd[0] ? x - ci : y - cj, sgn = f > 0 ? 1 : -1, nb = liftMap[(ci + (hd[0] ? sgn : 0)) + ',' + (cj + (hd[1] ? sgn : 0))] || 0;
  if (CVMODE) return h0;                         // hill roads are stepped blocks here: stay on the surface under the wheels
  return lerp(h0, nb, Math.min(1, Math.abs(f)));
}
function ferryState(rt, t) {
  const [i0, j0, i1, j1, f0] = rt, D = Math.hypot(i1 - i0, j1 - j0), sp = .42, dw = 6, run = D / sp, T = 2 * (run + dw), q = (t + f0 * T) % T;
  let u, fwd = true;
  if (q < dw) u = 0; else if (q < dw + run) u = (q - dw) / run; else if (q < 2 * dw + run) u = 1; else { u = 1 - (q - 2 * dw - run) / run; fwd = false; }
  const e = u * u * (3 - 2 * u), dx = Math.sign(i1 - i0), dy = Math.sign(j1 - j0);
  return { ci: lerp(i0, i1, e), cj: lerp(j0, j1, e), dir: fwd ? [dx, dy] : [-dx, -dy], moving: u > .02 && u < .98 };
}
function planMotion() {
  roadMap = new Map(); railMap = new Map(); agents = [];
  const rails = new Set(), blocked = new Set();
  for (const p of pieces) {
    if (p.id === 'bridge-deck-x' || p.id === 'bridge-deck-y') roadMap.set(keyOf(p.cell[0], p.cell[1]), ROAD_AX[p.id]);
    else if (p.layer === 0) { const [i, j] = plateCell(p); if (ROADISH.has(p.id)) roadMap.set(keyOf(i, j), ROAD_AX[p.id] || 'xy'); else if (p.id === 'plate-rail') rails.add(keyOf(i, j)); }
    else if (p.layer === 1 && p.kind !== 'mover' && p.kind !== 'fig' && p.kind !== 'ferry' && p.id !== 'street-lamp' && !p.id.startsWith('bridge-')) blocked.add(keyOf(...anchorCell(p)));
  }
  for (const k of rails) { const [i, j] = k.split(',').map(Number); railMap.set(k, rails.has(keyOf(i + 1, j)) || rails.has(keyOf(i - 1, j)) ? 'x' : rails.has(keyOf(i, j + 1)) || rails.has(keyOf(i, j - 1)) ? 'y' : 'x'); }
  for (const k of blocked) { roadMap.delete(k); railMap.delete(k); }       // anything built on a road closes it
  const taken = new Set();
  for (const p of pieces) {
    if (p.kind !== 'mover') continue; p.ag = null; if (p.park) continue;
    const head = p.id.split('-')[0], suf = p.id.match(/-(UL|UR|L|R)$/)[1], base = p.id.replace(/-(UL|UR|L|R)$/, '');
    const rail = head === 'train' || head === 'tram', map = rail ? railMap : roadMap, [i, j] = anchorCell(p), d = DIR_OF[suf];
    let ci = i, cj = j;
    if (!allows(map.get(keyOf(i, j)), d) || taken.has(keyOf(i, j))) {        // not on a road: move it to the nearest road cell that suits its heading
      let best = null, bd = 1e9;
      for (let r = 1; r <= 14 && !best; r++) for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) {
        if (Math.max(Math.abs(a), Math.abs(b)) !== r) continue; const k = keyOf(i + a, j + b);
        if (taken.has(k) || !allows(map.get(k), d)) continue; const dd = a * a + b * b; if (dd < bd) { bd = dd; best = [i + a, j + b]; } }
      if (!best) continue; [ci, cj] = best;
    }
    taken.add(keyOf(ci, cj));
    const [lo, hi] = SPEEDS[head] || [.8, 1];
    const a = { p, map, rail, base, lane: head === 'bike' ? .43 : LANE, i: ci, j: cj, din: d, dout: d, type: 'straight', u: .5, speed: lo + hash(p.uid) * (hi - lo), wait: 0, pos: [i, j], hd: d };
    if (p.id.startsWith('car-dovile')) { a.hero = true; a.speed = 6.5; a.free = 1e9; a.park = true; }
    choose(a); p.ag = a; agents.push(a);
  }
}
const bez2 = (P0, P1, P2, u) => { const v = 1 - u; return [v * v * P0[0] + 2 * v * u * P1[0] + u * u * P2[0], v * v * P0[1] + 2 * v * u * P1[1] + u * u * P2[1]]; };
const bez3 = (P0, c1, c2, P3, u) => { const v = 1 - u, a = v * v * v, b = 3 * v * v * u, c = 3 * v * u * u, d = u * u * u; return [a * P0[0] + b * c1[0] + c * c2[0] + d * P3[0], a * P0[1] + b * c1[1] + c * c2[1] + d * P3[1]]; };
function pathPos(a) {
  const C = [a.i, a.j], u = a.u, di = a.din, dout = a.dout, od = rot90(di), oo = rot90(dout);
  const P0 = [C[0] - di[0] * .5 + od[0] * a.lane, C[1] - di[1] * .5 + od[1] * a.lane];
  if (a.type === 'straight') return [P0[0] + di[0] * u, P0[1] + di[1] * u, di];
  if (a.type === 'turn') { const P2 = [C[0] + dout[0] * .5 + oo[0] * a.lane, C[1] + dout[1] * .5 + oo[1] * a.lane], P1 = di[0] ? [P2[0], P0[1]] : [P0[0], P2[1]]; const q = bez2(P0, P1, P2, u); return [q[0], q[1], u < .5 ? di : dout]; }
  if (a.type === 'uturn') { const P3 = [C[0] - di[0] * .5 + oo[0] * a.lane, C[1] - di[1] * .5 + oo[1] * a.lane], c1 = [P0[0] + di[0] * .95, P0[1] + di[1] * .95], c2 = [P3[0] + di[0] * .95, P3[1] + di[1] * .95]; const q = bez3(P0, c1, c2, P3, u); return [q[0], q[1], u < .3 ? di : u < .7 ? oo : dout]; }
  const Pm = [C[0] + di[0] * .15 + od[0] * a.lane, C[1] + di[1] * .15 + od[1] * a.lane], P2 = [C[0] - di[0] * .5 + oo[0] * a.lane, C[1] - di[1] * .5 + oo[1] * a.lane];   // bounce (rail terminus)
  return u < .5 ? [lerp(P0[0], Pm[0], u * 2), lerp(P0[1], Pm[1], u * 2), di] : [lerp(Pm[0], P2[0], (u - .5) * 2), lerp(Pm[1], P2[1], (u - .5) * 2), dout];
}
function stepAgents(dt) {
  for (const a of agents) { const q = pathPos(a); a.pos = [q[0], q[1]]; a.hd = q[2]; }
  for (const a of agents) {
    if (a.park) continue;
    if (a.wait > 0) { a.wait -= dt; continue; }
    let sp = a.speed * (a.type === 'straight' ? 1 : a.type === 'turn' ? .72 : .55);
    if (a.free > 0) a.free -= dt;
    else for (const b of agents) {                                           // never drive through anyone: keep a gap to whatever is ahead
      if (b === a) continue; const dx = b.pos[0] - a.pos[0], dy = b.pos[1] - a.pos[1], fwd = dx * a.hd[0] + dy * a.hd[1], side = Math.abs(dx * a.hd[1] - dy * a.hd[0]), dot = b.hd[0] * a.hd[0] + b.hd[1] * a.hd[1];
      if (dot > .5 ? (fwd > .08 && fwd < .62 && side < .16) : dot > -.5 ? (fwd > .02 && Math.hypot(dx, dy) < .46) : false) { sp = 0; break; }
    }
    if (sp === 0) { a.blockT = (a.blockT || 0) + dt; if (a.blockT > 2.2) { a.free = 1.6; a.blockT = 0; } } else a.blockT = 0;
    const prev = a.u; a.u += sp * dt / LEN[a.type]; a.roll = (a.roll || 0) + sp * dt / LEN[a.type];
    if (a.type === 'bounce' && prev < .5 && a.u >= .5) { a.u = .5; a.wait = 1.6 + hash(a.p.uid) * 1.4; }
    if (a.u >= 1) { a.u -= 1; a.i += a.dout[0]; a.j += a.dout[1]; a.din = a.dout; if (!a.map.has(keyOf(a.i, a.j))) { a.dead = true; continue; } choose(a); }
  }
  if (agents.some(a => a.dead)) { agents.filter(a => a.dead).forEach(a => { a.p.ag = null; }); agents = agents.filter(a => !a.dead); }
}

/* ---------- vehicles: a tight contact patch + spinning wheels so they sit on the road ---------- */
function vehicleGround(g, head, z) {
  const [hl] = WHEEL[head], ww = head === 'bike' ? .09 : head === 'bus' ? .24 : .22, L = head === 'bus' ? .6 : head === 'bike' ? .3 : hl + .16, hd = g.hd;
  const px = g.pos[0], py = g.pos[1], lift = heightAt(px, py, hd), a = [hd[0], hd[1]], n = [-hd[1], hd[0]];
  const P = (u, v) => w2s(((px + a[0] * u + n[0] * v) - (py + a[1] * u + n[1] * v)) * DX, ((px + a[0] * u + n[0] * v) + (py + a[1] * u + n[1] * v)) * DY - lift);
  ctx.save(); ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.fillStyle = 'rgba(10,16,38,.30)'; ctx.beginPath();
  [[-L, -ww], [L, -ww], [L, ww], [-L, ww]].forEach(([u, v], i) => { const q = P(u, v); i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); ctx.fill(); ctx.restore();
}
function vehicleWheels(g, head, z) {
  const [hl, side, r] = WHEEL[head], hd = g.hd, px = g.pos[0], py = g.pos[1], lift = heightAt(px, py, hd);
  const alongI = hd[0] !== 0, ex = alongI ? DX : -DX, ey = DY, el = Math.hypot(ex, ey), vis = alongI ? [0, 1] : [1, 0];
  const ang = (g.roll || 0) * 128 / r * (hd[0] + hd[1]);
  for (const u of [-hl, hl]) {
    const ci = px + hd[0] * u + vis[0] * side, cj = py + hd[1] * u + vis[1] * side, [sx, sy] = w2s((ci - cj) * DX, (ci + cj) * DY - lift - r * .9);
    ctx.save(); ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.transform(ex / el * z, ey / el * z, 0, -z, sx, sy);
    ctx.fillStyle = '#121b36'; ctx.beginPath(); ctx.arc(0, 0, r, 0, 6.283); ctx.fill();
    ctx.fillStyle = '#dfe5f0'; ctx.beginPath(); ctx.arc(0, 0, r * .56, 0, 6.283); ctx.fill();
    ctx.strokeStyle = '#121b36'; ctx.lineWidth = r * .2; ctx.lineCap = 'round'; ctx.beginPath();
    for (let k = 0; k < 3; k++) { const aa = ang + k * 2.0944; ctx.moveTo(Math.cos(aa) * r * .5, Math.sin(aa) * r * .5); ctx.lineTo(-Math.cos(aa) * r * .5, -Math.sin(aa) * r * .5); } ctx.stroke();
    ctx.fillStyle = '#121b36'; ctx.beginPath(); ctx.arc(0, 0, r * .16, 0, 6.283); ctx.fill(); ctx.restore();
  }
}
/* ---------- per-piece animation ---------- */
function animate(p, t) {
  let ox = 0, oy = 0, rot = 0, sc = 1, al = 1, sx = 1;
  p.dyn = p.depth;
  const age = t - p.born;
  if (age < 0) return null;
  if (age < INTRO) {
    const k = age / INTRO, e = easeOutBack(k);
    oy -= (1 - e) * (p.layer === 0 ? 420 : p.layer === 1 ? 560 : 300);
    al = Math.min(1, k * 2.6);
    if (p.layer > 0) sc = .6 + .4 * Math.min(1, e);
    if (!p.landed && k > .85) { p.landed = true; if (p.layer === 1 && cam.z > .3) puff(p.x, p.y + p.h / 2 - 14, 3); }
  } else {
    p.landed = true;
    const k2 = (age - INTRO) / .35;                     // brick "click": a tiny squash as it seats
    if (k2 < 1 && p.born > 0) { const s = Math.sin(k2 * Math.PI) * Math.exp(-k2 * 2); sc *= 1 - .05 * s; sx *= 1 + .04 * s; }
  }
  if (motionOn) {
    const k = p.kind, ph = p.ph;
    switch (k) {
      case 'water': oy += Math.sin(t * 1.4 + (p.x * .004 + p.y * .006)) * 4; break;
      case 'cloudplate': oy += Math.sin(t * .6 + ph) * 5; break;
      case 'mover': {
        const g = p.ag;
        if (!g) { oy += p.h * .1; break; }
        const sid = g.base + '-' + SUFFIX[g.hd[0] + ',' + g.hd[1]], m = catById[sid];
        if (m && p.spr !== sid) { p.spr = sid; p.im = imgs[m.img]; p.w = m.w; p.h = m.h; }
        p.x = (g.pos[0] - g.pos[1]) * DX; p.y = (g.pos[0] + g.pos[1]) * DY - p.h / 2 + 14; p.dyn = (g.pos[0] + g.pos[1]) * 10 + 5;
        oy += (FOOT[p.id.split('-')[0]] != null ? FOOT[p.id.split('-')[0]] - 14 : p.h * .1) - heightAt(g.pos[0], g.pos[1], g.hd);                  // wheels on the road, riding up and over the bridges
        if (g.type === 'turn' || g.type === 'uturn') rot += (g.din[0] * g.dout[1] - g.din[1] * g.dout[0]) * .06 * Math.sin(g.u * Math.PI);   // lean into the bend
        break;
      }
      case 'fig': { const w = Math.sin(t * 1.7 + ph); rot += w * .014; oy -= Math.abs(w) * 1.6; ox += Math.sin(t * .6 + ph) * 3; break; }
      case 'ferry': {
        const f = ferryState(p.rt, t), fp = p.rt[0] * .37 + p.rt[1] * .21 + p.rt[4] * 5;
        p.x = (f.ci - f.cj) * DX; p.y = (f.ci + f.cj) * DY - p.h / 2 + 14; p.dyn = (f.ci + f.cj) * 10 + 5;
        oy += Math.sin(t * 1.3 + fp) * 3.5; rot += Math.sin(t + fp) * .012;
        if (f.moving && Math.random() < .05) puff(p.x, p.y + p.h / 2 - 14, 1);
        break;
      }
      case 'rider': {                                                         // cars riding the ferry deck
        const f = ferryState(p.rt, t), fp = p.rt[0] * .37 + p.rt[1] * .21 + p.rt[4] * 5, base = p.id.replace(/-(UL|UR|L|R)$/, ''), sid = base + '-' + SUFFIX[f.dir[0] + ',' + f.dir[1]], m = catById[sid];
        if (m && p.spr !== sid) { p.spr = sid; p.im = imgs[m.img]; p.w = m.w; p.h = m.h; }
        const ci = f.ci + f.dir[0] * p.rd * 1.4, cj = f.cj + f.dir[1] * p.rd * 1.4;
        p.x = (ci - cj) * DX; p.y = (ci + cj) * DY - p.h / 2 + 14; p.dyn = (f.ci + f.cj) * 10 + 6;
        oy += Math.sin(t * 1.3 + fp) * 3.5 - 22; rot += Math.sin(t + fp) * .012; break;
      }
      case 'boat': oy += Math.sin(t * 1.3 + ph) * 4; rot += Math.sin(t * 1 + ph) * .022; ox += Math.sin(t * .35 + ph) * 16; break;
      case 'sway': rot += Math.sin(t * 1.1 + ph + p.x * .002) * .018; break;
      case 'cloud': ox += Math.sin(t * .07 + ph) * 240; oy += Math.sin(t * .5 + ph) * 5; break;
      case 'float': oy += Math.sin(t * .9 + ph) * 12; rot += Math.sin(t * .6 + ph) * .012; break;
      case 'rock': rot += Math.sin(t * .8 + ph) * .008; break;
      case 'pulse': sc *= 1 + Math.sin(t * 2.4 + ph) * .006; break;
    }
  }
  { const b = t - p.bounce; if (b >= 0 && b < .7) { const d = Math.exp(-b * 5) * Math.sin(b * 16); oy -= Math.abs(d) * 26; sx *= 1 + d * .05; sc *= 1 - d * .05; } }
  return { ox, oy, rot, sc, al, sx };
}

/* ---------- particles are little studs: smoke, spray, brick puffs ---------- */
function puff(x, y, n) { if (!motionOn) return; for (let i = 0; i < n; i++) particles.push({ x: x + (Math.random() - .5) * 60, y, vx: (Math.random() - .5) * 60, vy: -20 - Math.random() * 30, life: 0, max: .7 + Math.random() * .4, r: 6 + Math.random() * 8, col: '255,252,245' }); }
function emit(dt) {
  for (const p of pieces) {
    if (p.landed !== true) continue;
    if (p.id === 'volcano' && Math.random() < dt * 5) particles.push({ x: p.x + (Math.random() - .5) * 20, y: p.y - p.h * .38, vx: (Math.random() - .3) * 20, vy: -45 - Math.random() * 25, life: 0, max: 2.4, r: 14 + Math.random() * 10, col: Math.random() < .25 ? '255,150,60' : '130,130,140', grow: 1 });
    if (p.id === 'fountain' && Math.random() < dt * 22) particles.push({ x: p.x + (Math.random() - .5) * 10, y: p.y - p.h * .22, vx: (Math.random() - .5) * 38, vy: -150 - Math.random() * 60, life: 0, max: .9, r: 3.5, col: '120,200,245', g: 330 });
    if (/^(food-truck|train-station|lighthouse)/.test(p.id) && Math.random() < dt * .8) particles.push({ x: p.x, y: p.y - p.h * .42, vx: 12, vy: -20, life: 0, max: 2, r: 8, col: '255,252,245', grow: 1 });
    if (p.id.startsWith('train-')) { if (p.a && Math.random() < dt * 3) particles.push({ x: p.x + p.a.ox, y: p.y + p.a.oy - p.h * .3, vx: 8, vy: -22, life: 0, max: 1.6, r: 7, col: '255,252,245', grow: 1 }); }
  }
  if (particles.length > 600) particles.splice(0, particles.length - 600);
}
function stepParticles(dt) { for (let i = particles.length - 1; i >= 0; i--) { const q = particles[i]; q.life += dt; if (q.life > q.max) { particles.splice(i, 1); continue; } q.vy += (q.g || 0) * dt; q.x += q.vx * dt; q.y += q.vy * dt; } }
const ripples = [];

/* ---------- the infinite LEGO sea: a repeating baseplate of water bricks, with mip levels ---------- */
let seaPats = null;
function makeSea() {
  const m = catById['plate-water'], im = imgs[m.img], S = 2, PW = Math.round(2 * DX * S), PH = Math.round(2 * DY * S);
  const base = document.createElement('canvas'); base.width = PW; base.height = PH; const x = base.getContext('2d');
  const pts = []; for (const [px, py] of [[0, 0], [DX, DY]]) for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) pts.push([px + a * 2 * DX, py + b * 2 * DY]);
  pts.sort((a, b) => a[1] - b[1]);
  for (const [px, py] of pts) x.drawImage(im, (px - m.w / 2) * S, (py - m.h / 2) * S, m.w * S, m.h * S);
  seaPats = []; let cv = base;
  for (let l = 0; l < 4; l++) {
    if (l > 0) { const n = document.createElement('canvas'); n.width = cv.width >> 1; n.height = cv.height >> 1; const nx = n.getContext('2d'); nx.imageSmoothingQuality = 'high'; nx.drawImage(cv, 0, 0, n.width, n.height); cv = n; }
    seaPats.push({ pat: ctx.createPattern(cv, 'repeat'), w: cv.width, h: cv.height });
  }
}
function drawSea() {
  if (!seaPats) return;
  const v = cam.z * DPR * (2 * DX / 444), L = clamp(Math.floor(-Math.log2(v)), 0, 3), { pat, w, h } = seaPats[L];
  const [tx, ty] = w2s(0, 0);
  pat.setTransform(new DOMMatrix([cam.z * 2 * DX / w, 0, 0, cam.z * 2 * DY / h, tx, ty]));
  ctx.fillStyle = pat; ctx.fillRect(0, 0, W, H);
}

/* ---------- endless world: deterministic brick decorations in every chunk of ocean/sky ---------- */
const CH = 9, far = new Map();
const FAR_TYPES = [['sailboat-hot', 0], ['sailboat-amber', 0], ['sailboat-amber', 0], ['rock-cluster', 0], ['cloud-a', 1], ['cloud-b', 1], ['cloud-c', 1], ['hot-air-balloon', 1], ['sky-whale', 1], ['floating-island', 1], ['ferry-boat', 0]];
function chunk(ci, cj) {
  const k = ci + ',' + cj; let c = far.get(k); if (c) return c;
  c = []; const r = hash('c' + k), n = r < .5 ? 0 : r < .85 ? 1 : 2;
  for (let q = 0; q < n; q++) {
    const h1 = hash('a' + k + q), h2 = hash('b' + k + q), h3 = hash('d' + k + q), [id, air] = FAR_TYPES[Math.floor(h3 * FAR_TYPES.length)], m = catById[id]; if (!m) continue;
    const i = ci * CH + Math.floor(h1 * CH), j = cj * CH + Math.floor(h2 * CH), cx = (i - j) * DX, cy = (i + j) * DY;
    const rec = air ? { x: cx, y: cy - 420 - h1 * 300, layer: 2, depth: cy / 6.4 } : { x: cx, y: cy - m.h / 2 + 14, layer: 1, depth: (i + j) * 10 + 5 };
    const p = mkPiece({ id, img: m.img, w: m.w, h: m.h, uid: 'f' + k + '_' + q, ...rec }); p.born = -100; p.landed = true; p.far = true; c.push(p);
  }
  far.set(k, c); if (far.size > 4000) far.clear(); return c;
}
function farVisible() {
  const out = [], m = 700 / cam.z, [x0, y0] = s2w(0, 0), [x1, y1] = s2w(W, H);
  const cs = [[x0 - m, y0 - m], [x1 + m, y0 - m], [x0 - m, y1 + m], [x1 + m, y1 + m]].map(([a, b]) => cellOf(a, b));
  const i0 = Math.floor(Math.min(...cs.map(c => c[0])) / CH), i1 = Math.floor(Math.max(...cs.map(c => c[0])) / CH), j0 = Math.floor(Math.min(...cs.map(c => c[1])) / CH), j1 = Math.floor(Math.max(...cs.map(c => c[1])) / CH);
  const stride = Math.max(1, Math.ceil(Math.sqrt((i1 - i0 + 1) * (j1 - j0 + 1) / 2200)));   // zoomed far out: thin the scan so it stays fast
  for (let ci = Math.floor(i0 / stride) * stride; ci <= i1; ci += stride) for (let cj = Math.floor(j0 / stride) * stride; cj <= j1; cj += stride) {
    if (ci * CH < 30 && ci * CH + CH > -12 && cj * CH < 30 && cj * CH + CH > -12) continue;
    if (zones.some(z => Math.abs(ci * CH + CH / 2 - z.i) < z.r + CH && Math.abs(cj * CH + CH / 2 - z.j) < z.r + CH)) continue;   // designed islands stay clean   // keep the main island's footprint clear
    for (const p of chunk(ci, cj)) out.push(p);
  }
  return out;
}

/* ---------- bricks that fly: LEGO seagulls with two wing frames ---------- */
const BIRDS = Array.from({ length: 300 }, (_, n) => ({ x: hash('bx' + n) * 12000, y: hash('by' + n) * 8000, v: n % 2 ? 'a' : 'b', R: hash('bd' + n) > .45, sp: .55 + hash('bs' + n) * .7, ph: hash('bp' + n) * 6.28 }));
function drawBirds(t) {
  const band = clamp(Math.ceil(Math.log2(.14 / cam.z)), 0, 3), VW = Math.max(W, H * 1.6) / cam.z * 1.3, WX = 12000 * 2 ** Math.max(band, Math.ceil(Math.log2(Math.max(1, VW / 12000)))), WY = WX * .667, n = Math.min(BIRDS.length, 18 * 4 ** band);
  for (let q = 0; q < n; q++) {
    const b = BIRDS[q];
    const px = b.x * 2 ** band + (b.R ? 1 : -1) * DX * b.sp * t, py = b.y * 2 ** band + DY * b.sp * t;
    const wx = (((px - (cam.x - WX / 2)) % WX) + WX) % WX + cam.x - WX / 2, wy = (((py - (cam.y - WY / 2)) % WY) + WY) % WY + cam.y - WY / 2 + Math.sin(t * 2 + b.ph) * 14;
    const m = catById[`bird-${b.v}-${b.R ? 'R' : 'L'}-${Math.floor(t * 7 + b.ph) % 2 ? 'up' : 'down'}`], im = m && imgs[m.img]; if (!im) continue;
    const [sx, sy] = w2s(wx, wy), w = m.w * .55 * cam.z, h = m.h * .55 * cam.z;
    if (sx < -w || sx > W + w || sy < -h || sy > H + h) continue;
    ctx.drawImage(im, sx - w / 2, sy - h / 2, w, h);
  }
}

/* ---------- time of day: dawn -> morning -> day -> dusk -> night, on a continuous 24-hour clock ---------- */
const hex = h => [1, 3, 5].map(i => parseInt(h.substr(i, 2), 16));
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const KEYS = [   // hour, sea colour, tint rgba (multiplied over the scene), how dark (0..1) for lights
  [0, '#10244d', [38, 62, 150, .62], 1], [4.6, '#10244d', [38, 62, 150, .62], 1], [6.2, '#f2a2b8', [255, 190, 170, .28], .4], [8, '#8fcbf0', [255, 238, 222, .07], 0],
  [10.5, '#4fb0ea', [255, 255, 255, 0], 0], [16.5, '#4fb0ea', [255, 255, 255, 0], 0], [18.4, '#e98aa5', [255, 168, 120, .30], .3], [20.2, '#4a4a8c', [120, 100, 170, .5], .8],
  [21.8, '#10244d', [38, 62, 150, .62], 1], [24, '#10244d', [38, 62, 150, .62], 1]].map(k => [k[0], hex(k[1]), k[2], k[3]]);
function todColors() {
  let i = 0; while (i < KEYS.length - 2 && clock >= KEYS[i + 1][0]) i++;
  const A = KEYS[i], B = KEYS[i + 1], f = clamp((clock - A[0]) / (B[0] - A[0]), 0, 1), e = f * f * (3 - 2 * f);
  const sky = mix(A[1], B[1], e);
  return { top: `rgb(${sky.map(Math.round)})`, tint: mix(A[2], B[2], e), night: lerp(A[3], B[3], e) };
}
const phaseOf = h => h >= 5 && h < 8.6 ? 0 : h >= 8.6 && h < 17 ? 1 : h >= 17 && h < 20.6 ? 2 : 3;
function setClock(h) {            // jump to a time of day with a smooth sweep of the clock
  auto = false; $('#btnAuto').classList.remove('on');
  let to = h; while (to < clock) to += 24; clockTween = { from: clock, to, t: now, dur: Math.min(2.2, .6 + (to - clock) * .12) };
}
function stepClock(dt) {
  if (clockTween) { const k = clamp((now - clockTween.t) / clockTween.dur, 0, 1); clock = (lerp(clockTween.from, clockTween.to, easeIO(k))) % 24; if (k >= 1) clockTween = null; }
  else if (auto && motionOn) clock = (clock + dt * 24 / DAY_SECONDS) % 24;
}

/* ---------- lit windows: every window is its own little light that switches on and off through the evening ---------- */
const LIGHT_OK = /^(bld-|house-|room-|ferry-terminal|store-front|kiosk|market-stall|membership-hub|lifeguard-hut|ferry-boat|bus-stop)/;
const GROUPS = 6, GCOL = [[255, 206, 112], [255, 196, 96], [255, 232, 176], [255, 210, 128], [255, 182, 120], [160, 204, 255]];
const winInfo = new Map(); let maskBudget = 0;
const isLit = (r, g, b) => (r > 236 && g > 214 && b > 130 && b < 205 && r - b > 55) || (b >= 232 && g >= 203 && g <= 236 && r >= 95 && r <= 185 && g - r >= 35);   // warm lit bricks, or glass panes
function windowsFor(p) {
  if (p.layer === 0 || !LIGHT_OK.test(p.id)) return null;
  const im = p.im; let m = winInfo.get(im); if (m !== undefined) return m;
  if (maskBudget <= 0) return null; maskBudget--;
  const w = Math.max(8, im.naturalWidth >> 1), h = Math.max(8, im.naturalHeight >> 1), c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0, w, h);
  const d = x.getImageData(0, 0, w, h).data, lit = new Uint8Array(w * h), lab = new Int32Array(w * h); let n = 0;
  for (let q = 0, k = 0; q < d.length; q += 4, k++) if (d[q + 3] > 200 && isLit(d[q], d[q + 1], d[q + 2])) { lit[k] = 1; n++; }
  if (n < 12) { winInfo.set(im, null); return null; }
  const grp = new Uint8Array(w * h), stack = []; let comp = 0;
  for (let k0 = 0; k0 < w * h; k0++) {                                  // connected components = single windows
    if (!lit[k0] || lab[k0]) continue; comp++; stack.length = 0; stack.push(k0); lab[k0] = comp; const cells = []; let sx = 0, sy = 0;
    while (stack.length) { const k = stack.pop(); cells.push(k); const px = k % w, py = (k / w) | 0; sx += px; sy += py;
      for (const nk of [k - 1, k + 1, k - w, k + w]) if (nk >= 0 && nk < w * h && lit[nk] && !lab[nk] && Math.abs((nk % w) - px) <= 1) { lab[nk] = comp; stack.push(nk); } }
    if (cells.length > 220) for (const k of cells) grp[k] = Math.floor(hash('b' + ((k % w) >> 3) + '_' + (((k / w) | 0) >> 3)) * GROUPS);   // big lit facades: split into blocks
    else { const g = Math.floor(hash('w' + Math.round(sx / cells.length) + '_' + Math.round(sy / cells.length)) * GROUPS); for (const k of cells) grp[k] = g; }
  }
  const out = [];
  for (let g = 0; g < GROUPS; g++) {
    const gc = document.createElement('canvas'); gc.width = w; gc.height = h; const gx = gc.getContext('2d'), id = gx.createImageData(w, h); let cnt = 0;
    for (let k = 0; k < w * h; k++) if (lit[k] && grp[k] === g) { const q = k * 4; id.data[q] = GCOL[g][0]; id.data[q + 1] = GCOL[g][1]; id.data[q + 2] = GCOL[g][2]; id.data[q + 3] = 255; cnt++; }
    if (cnt) { gx.putImageData(id, 0, 0); out.push({ g, c: gc }); }
  }
  winInfo.set(im, out); return out;
}
// how many windows are lit at a given hour: busy evenings, quieter late night, a few early risers
const OCC = [[0, .24], [2, .12], [4, .07], [5.5, .16], [6.6, .5], [8, .3], [10, 0], [16.5, 0], [17.5, .35], [19, .8], [22, .85], [23.2, .5], [24, .24]];
function occupancy(h) { let i = 0; while (i < OCC.length - 2 && h >= OCC[i + 1][0]) i++; const A = OCC[i], B = OCC[i + 1]; return lerp(A[1], B[1], clamp((h - A[0]) / (B[0] - A[0]), 0, 1)); }
const lightBuf = document.createElement('canvas'), lbx = lightBuf.getContext('2d'), bloomA = document.createElement('canvas'), bax = bloomA.getContext('2d'), bloomB = document.createElement('canvas'), bbx = bloomB.getContext('2d');

/* ---------- render ---------- */
function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight;
  canvas.width = W * DPR; canvas.height = H * DPR;
}
function frame(ms) {
  const t = ms / 1000, dt = Math.min(.05, t - now || .016); now = t;
  if (!t0) t0 = t;
  stepClock(dt); if (motionOn) stepAgents(dt);
  if (now - (frame.lastClk || 0) > .5) { frame.lastClk = now; const hh = Math.floor(clock), mm = Math.floor((clock - hh) * 60); $('#clk').textContent = String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0'); const ph = phaseOf(clock); document.querySelectorAll('#tod button').forEach((b, n) => b.classList.toggle('on', n === ph)); }
  updateCam(dt);
  const col = todColors();
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  ctx.fillStyle = col.top; ctx.fillRect(0, 0, W, H);
  drawSea();
  if (motionOn) emit(dt);
  stepParticles(motionOn ? dt : 0);
  const all = pieces.concat(farVisible()), vis = [];
  for (const p of all) {
    p.hov += ((p === hover && !buildMode ? 1 : 0) - p.hov) * Math.min(1, dt * 14);
    p.a = animate(p, t);
  }
  all.sort((a, b) => a.layer - b.layer || a.dyn - b.dyn);
  const z = cam.z, margin = 120, lbls = [];
  for (const p of all) {
    const a = p.a; if (!a) continue;
    const [sx, sy] = w2s(p.x + a.ox, p.y + a.oy + p.h / 2);
    const sw = p.w * z * a.sc * a.sx, sh = p.h * z * a.sc;
    if (sx + sw / 2 < -margin || sx - sw / 2 > W + margin || sy - sh > H + margin || sy < -margin) continue;
    ctx.save(); ctx.globalAlpha = a.al; ctx.translate(sx, sy);
    if (a.rot) ctx.rotate(a.rot);
    if (p.hov > .02) { ctx.shadowColor = 'rgba(255,194,58,' + (.95 * p.hov) + ')'; ctx.shadowBlur = 26 * p.hov; }
    if (p === selected && !buildMode) { ctx.shadowColor = 'rgba(240,57,127,.95)'; ctx.shadowBlur = 22; }
    if (p.kind === 'mover') {
      const hd = p.ag ? p.ag.hd : DIR_OF[p.id.match(/-(UL|UR|L|R)$/)[1]];
      /* no drop shadow under vehicles: it made them look like they hover */
    }
    if (p.sl) ctx.transform(1, p.sl * z / z, 0, 1, 0, 0);
    const vg = p.kind === 'mover' && p.ag && WHEEL[p.id.split('-')[0]] ? p.ag : null;
    if (vg) vehicleGround(vg, p.id.split('-')[0], z);
    ctx.drawImage(p.im, -sw / 2, -sh, sw, sh);
    /* overlay wheels removed: they did not line up with the sprite wheels */
    ctx.restore();
    if (p.lbl && z > .28 && a.al > .5) lbls.push([sx, sy - sh, p]);
    vis.push(p);
  }
  p_vis = vis;
  for (const [lx, ly, p] of lbls) {                       // skill name tags float above their pavilions
    const on = p === selected || p.hov > .5, fs = 12.5, txt = p.lbl;
    ctx.save(); ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.font = '700 ' + fs + 'px Helvetica Neue,Helvetica,Arial,sans-serif';
    const tw = ctx.measureText(txt).width, w = tw + 26, h = 24, x = lx - w / 2, y = ly - h - 8 - (on ? 3 : 0);
    ctx.shadowColor = 'rgba(27,42,74,.25)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 3;
    ctx.fillStyle = on ? '#f0397f' : '#fbf7ee'; ctx.beginPath(); ctx.roundRect(x, y, w, h, 12); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.fillStyle = on ? '#fff' : '#1b2a4a'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(txt, lx, y + h / 2 + .5);
    ctx.fillStyle = on ? '#fff' : '#f0397f'; ctx.beginPath(); ctx.moveTo(lx - 5, y + h); ctx.lineTo(lx + 5, y + h); ctx.lineTo(lx, y + h + 6); ctx.fill(); ctx.restore();
  }
  if (motionOn) drawBirds(t);
  // click ripples: expanding stud rings on the ground
  for (let i = ripples.length - 1; i >= 0; i--) {
    const r = ripples[i], k = (t - r.t) / .9; if (k > 1) { ripples.splice(i, 1); continue; }
    const [sx, sy] = w2s(r.x, r.y), rr = (30 + k * 200) * z; ctx.strokeStyle = `rgba(240,57,127,${(1 - k) * .85})`; ctx.lineWidth = Math.max(1.5, 7 * (1 - k) * z * 2);
    ctx.beginPath(); ctx.ellipse(sx, sy, rr, rr * .5, 0, 0, 6.283); ctx.stroke();
  }
  // tint (night/dusk)
  if (col.tint[3] > .01) { ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = `rgba(${col.tint.slice(0, 3).map(Math.round)},${col.tint[3]})`; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
  // lamp glows + vehicle headlights
  if (col.night > .12) {
    const a = col.night; ctx.globalCompositeOperation = 'lighter';
    const glow = (sx, sy, r, c, k) => { const gg = ctx.createRadialGradient(sx, sy, 0, sx, sy, r); gg.addColorStop(0, `rgba(${c},${k * a})`); gg.addColorStop(1, `rgba(${c},0)`); ctx.fillStyle = gg; ctx.fillRect(sx - r, sy - r, r * 2, r * 2); };
    for (const p of vis) {
      const o = p.a;
      if (p.id === 'street-lamp' || p.id === 'lighthouse' || p.id === 'traffic-light') {
        const [sx, sy] = w2s(p.x + o.ox, p.y + o.oy - p.h * (p.id === 'lighthouse' ? .38 : .36));
        glow(sx, sy, (p.id === 'lighthouse' ? 150 : 90) * z, p.id === 'traffic-light' ? '240,57,127' : '255,200,90', .7);
      } else if (p.kind === 'mover') {
        const hd = p.ag ? p.ag.hd : DIR_OF[p.id.match(/-(UL|UR|L|R)$/)[1]], [sx, sy] = w2s(p.x + o.ox + (hd[0] - hd[1]) * DX * .38, p.y + o.oy + p.h * .1 + (hd[0] + hd[1]) * DY * .3 );
        glow(sx, sy, 70 * z, '255,226,150', .75);
      }
    }
    ctx.globalCompositeOperation = 'source-over';
  }
  // window lights: drawn into a buffer, then bloomed
  const dark = clamp(col.night * 1.25, 0, 1), occ = occupancy(clock);
  if (dark > .03 && z > .09) {
    maskBudget = 3;
    const bw = Math.ceil(W * DPR), bh = Math.ceil(H * DPR);
    if (lightBuf.width !== bw || lightBuf.height !== bh) { lightBuf.width = bw; lightBuf.height = bh; bloomA.width = Math.ceil(bw / 5); bloomA.height = Math.ceil(bh / 5); bloomB.width = Math.ceil(bw / 14); bloomB.height = Math.ceil(bh / 14); }
    lbx.setTransform(1, 0, 0, 1, 0, 0); lbx.clearRect(0, 0, bw, bh); lbx.setTransform(DPR, 0, 0, DPR, 0, 0); let any = false;
    for (const p of vis) {
      const wi = windowsFor(p); if (!wi) continue; const o = p.a;
      const [bx, by] = w2s(p.x + o.ox, p.y + o.oy + p.h / 2), lw = p.w * z * o.sc * o.sx, lh = p.h * z * o.sc;
      lbx.save(); lbx.translate(bx, by); if (o.rot) lbx.rotate(o.rot);
      for (const { g, c } of wi) {
        const th = ((p.th || (p.th = [])))[g] ?? (p.th[g] = hash(p.uid + 'g' + g)); const thx = th + .11 * Math.sin(clock * 1.7 + g * 2.1 + p.ph);               // each window has its own habits
        let a = clamp((occ - thx) / .07 + .5, 0, 1) * dark; if (a <= .01) continue;
        if (g === 5) a *= .72 + .28 * Math.sin(t * 11 + p.ph * 3) * Math.sin(t * 3.7 + p.ph);           // a television flickering
        lbx.globalAlpha = a; lbx.drawImage(c, -lw / 2, -lh, lw, lh); any = true;
      }
      lbx.restore();
    }
    if (any) {
      ctx.globalAlpha = .92; ctx.drawImage(lightBuf, 0, 0, W, H); ctx.globalAlpha = 1;
      bax.clearRect(0, 0, bloomA.width, bloomA.height); bax.drawImage(lightBuf, 0, 0, bloomA.width, bloomA.height);
      bbx.clearRect(0, 0, bloomB.width, bloomB.height); bbx.drawImage(bloomA, 0, 0, bloomB.width, bloomB.height);
      ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = .45; ctx.drawImage(bloomA, 0, 0, W, H); ctx.globalAlpha = .55; ctx.drawImage(bloomB, 0, 0, W, H); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    }
  }
  // stud particles
  for (const q of particles) {
    const k = q.life / q.max, [sx, sy] = w2s(q.x, q.y), r = Math.max(1, (q.r * (q.grow ? 1 + k * 1.6 : 1)) * z), al = (1 - k) * (q.grow ? .6 : .95);
    ctx.fillStyle = `rgba(${q.col},${al})`; ctx.beginPath(); ctx.ellipse(sx, sy, r, r * .62, 0, 0, 6.283); ctx.fill();
    ctx.fillStyle = `rgba(255,255,255,${al * .45})`; ctx.beginPath(); ctx.ellipse(sx - r * .2, sy - r * .22, r * .5, r * .3, 0, 0, 6.283); ctx.fill();
  }
  if (buildMode && ptr.in) drawGhost(t);
  drawMini();
  if (running) requestAnimationFrame(frame);
}
let running = false;
let p_vis = [];

function drawGhost(t) {
  const [wx, wy] = s2w(ptr.x, ptr.y), [i, j] = cellOf(wx, wy);
  const cx = (i - j) * DX, cy = (i + j) * DY, [sx, sy] = w2s(cx, cy), z = cam.z;
  ctx.save();
  ctx.beginPath(); ctx.moveTo(sx, sy - DY * z); ctx.lineTo(sx + DX * z, sy); ctx.lineTo(sx, sy + DY * z); ctx.lineTo(sx - DX * z, sy); ctx.closePath();
  ctx.fillStyle = erase ? 'rgba(240,57,127,.22)' : 'rgba(43,159,227,.2)'; ctx.fill(); ctx.strokeStyle = erase ? '#f0397f' : '#2b9fe3'; ctx.lineWidth = 2; ctx.stroke();
  if (brush && !erase) {
    const it = brush, im = imgs[it.img], cyy = it.plate ? cy : cy - it.h / 2 + 14, bob = it.plate ? 0 : Math.sin(t * 4) * 4;
    const [gx, gy] = w2s(cx, cyy + it.h / 2 + bob);
    ctx.globalAlpha = .72; ctx.drawImage(im, gx - it.w * z / 2, gy - it.h * z, it.w * z, it.h * z);
  }
  ctx.restore();
}

/* ---------- minimap ---------- */
let miniBase = null;
function renderMini() {
  const mw = mini.width, mh = mini.height, bw = box[1] - box[0], bh = box[3] - box[2], k = Math.min((mw - 16) / bw, (mh - 16) / bh);
  const off = document.createElement('canvas'); off.width = mw; off.height = mh; const o = off.getContext('2d');
  o.imageSmoothingQuality = 'high'; o.fillStyle = '#4fb0ea'; o.fillRect(0, 0, mw, mh);
  const ox = (mw - bw * k) / 2 - box[0] * k, oy = (mh - bh * k) / 2 - box[2] * k;
  for (const p of pieces) o.drawImage(p.im, p.x * k + ox - p.w * k / 2, p.y * k + oy - p.h * k / 2, p.w * k, p.h * k);
  miniBase = { off, k, ox, oy };
}
function drawMini() {
  if (!miniBase) return;
  const { off, k, ox, oy } = miniBase;
  mctx.clearRect(0, 0, mini.width, mini.height); mctx.drawImage(off, 0, 0);
  const [x0, y0] = s2w(0, 0), [x1, y1] = s2w(W, H);
  mctx.strokeStyle = '#f0397f'; mctx.lineWidth = 2; mctx.fillStyle = 'rgba(240,57,127,.1)';
  const rx = x0 * k + ox, ry = y0 * k + oy, rw = (x1 - x0) * k, rh = (y1 - y0) * k;
  mctx.fillRect(rx, ry, rw, rh); mctx.strokeRect(rx, ry, rw, rh);
}
mini.addEventListener('pointerdown', e => {
  const r = mini.getBoundingClientRect(), { k, ox, oy } = miniBase;
  const mx = (e.clientX - r.left) * mini.width / r.width, my = (e.clientY - r.top) * mini.height / r.height;
  stopFly(); flyTo((mx - ox) / k, (my - oy) / k, cam.z, 1.2);
});

/* ---------- hit testing (pixel-accurate via alpha masks) ---------- */
const masks = new Map();
function maskOf(im) {
  let m = masks.get(im); if (m) return m;
  const mw = 64, mh = Math.max(1, Math.round(64 * im.naturalHeight / im.naturalWidth)), c = document.createElement('canvas'); c.width = mw; c.height = mh;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0, mw, mh);
  const d = x.getImageData(0, 0, mw, mh).data, a = new Uint8Array(mw * mh); for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3];
  m = { a, mw, mh }; masks.set(im, m); return m;
}
function pick(sx, sy, plates) {
  const z = cam.z;
  for (let n = p_vis.length - 1; n >= 0; n--) {
    const p = p_vis[n]; if (p.layer === 0 && !plates) continue;
    if (!plates && !buildMode && CVMODE && !p.k) continue; /* CV world: only chapter objects are selectable */
    const a = p.a, [bx, by] = w2s(p.x + a.ox, p.y + a.oy + p.h / 2), sw = p.w * z * a.sc, sh = p.h * z * a.sc;
    const u = (sx - (bx - sw / 2)) / sw, v = (sy - (by - sh)) / sh;
    if (u < 0 || u > 1 || v < 0 || v > 1) continue;
    const m = maskOf(p.im); if (m.a[Math.min(m.mh - 1, v * m.mh | 0) * m.mw + Math.min(m.mw - 1, u * m.mw | 0)] > 40) return p;
  }
  return null;
}

/* ---------- input ---------- */
const pts = new Map(); let drag = null, pinch = null, moved = 0;
canvas.addEventListener('pointerdown', e => {
  canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  stopFly(); hideHint();
  if (pts.size === 1) { drag = { x: e.clientX, y: e.clientY, t: performance.now() }; moved = 0; cam.vx = cam.vy = 0; document.body.classList.add('dragging'); }
  if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), z: cam.tz }; }
});
canvas.addEventListener('pointermove', e => {
  ptr = { x: e.clientX, y: e.clientY, in: true };
  if (!pts.has(e.pointerId)) { if (!drag) updateHover(); return; }
  const prev = pts.get(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 2 && pinch) {
    const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y); setZoom(pinch.z * d / pinch.d, (a.x + b.x) / 2, (a.y + b.y) / 2); return;
  }
  const dx = e.clientX - prev.x, dy = e.clientY - prev.y; moved += Math.abs(dx) + Math.abs(dy);
  if (moved > 5) { cam.x -= dx / cam.z; cam.y -= dy / cam.z; cam.vx = dx * 60 * .5 + cam.vx * .5; cam.vy = dy * 60 * .5 + cam.vy * .5; }
});
canvas.addEventListener('pointerup', e => {
  pts.delete(e.pointerId); if (pts.size < 2) pinch = null; document.body.classList.remove('dragging');
  if (drag && moved <= 5 && pts.size === 0) onClick(e);
  if (pts.size === 0) drag = null;
});
canvas.addEventListener('pointercancel', e => { pts.delete(e.pointerId); pinch = null; drag = null; document.body.classList.remove('dragging'); });
canvas.addEventListener('pointerleave', () => { ptr.in = false; hover = null; setTip(null); });
canvas.addEventListener('contextmenu', e => { e.preventDefault(); if (buildMode) { ptr = { x: e.clientX, y: e.clientY, in: true }; removeAt(e.clientX, e.clientY); } });
canvas.addEventListener('wheel', e => { e.preventDefault(); stopFly(); hideHint(); const k = e.ctrlKey ? .01 : .0016; setZoom(cam.tz * Math.exp(-e.deltaY * k), e.clientX, e.clientY); }, { passive: false });
canvas.addEventListener('dblclick', e => { if (!buildMode) setZoom(cam.tz * 1.8, e.clientX, e.clientY); });
function setZoom(z, sx, sy) {
  cam.tz = clamp(z, .04, 1.7); const [wx, wy] = s2w(sx, sy); cam.ax = wx; cam.ay = wy; cam.asx = sx; cam.asy = sy;
}
function updateHover() {
  if (buildMode) { hover = null; setTip(null); return; }
  hover = pick(ptr.x, ptr.y, false); document.body.classList.toggle('hovering', !!hover); setTip(hover);
}
function setTip(p) {
  const t = $('#tip'); if (!p) { t.classList.remove('on'); return; }
  t.textContent = p.t || pretty(p.id); t.style.left = ptr.x + 'px'; t.style.top = ptr.y + 'px'; t.classList.add('on');
}
function onClick(e) {
  if (buildMode) { if (erase) removeAt(e.clientX, e.clientY); else if (brush) placeAt(e.clientX, e.clientY); else { const p = pick(e.clientX, e.clientY, true); if (p) bounce(p); } return; }
  const p = pick(e.clientX, e.clientY, false);
  selected = p; if (p) { bounce(p); showCard(p); } else hideCard();
}
function bounce(p) { p.bounce = now; if (motionOn) ripples.push({ x: p.x + (p.a ? p.a.ox : 0), y: p.y + (p.a ? p.a.oy : 0) + p.h / 2 - 10, t: now }); }
function showCard(p) {
  const k = p.k && cv.cards[p.k];
  if (k) {
    $('#cardCat').textContent = k.kick; $('#cardTitle').textContent = k.title;
    $('#cardTags').innerHTML = (k.years ? `<b class="yr">${k.years}</b>` : '') + k.lines.map(l => `<p>${l}</p>`).join('') + (k.team ? `<div class="team">Team · ${k.team}</div>` : '');
    if (window.railOpenFor && window.railOpenFor(p.k)) return;
    $('#card').hidden = false;
    return;
  }
  const c = catById[p.id] || {}; $('#cardCat').textContent = c.cat || 'piece'; $('#cardTitle').textContent = pretty(p.id);
  $('#cardTags').textContent = (c.tags || []).filter(t => t !== c.cat).slice(0, 6).join(' · '); $('#card').hidden = false;
}
function hideCard() { $('#card').hidden = true; selected = null; }
$('#card .x').onclick = hideCard;
function hideHint() { $('#hint').classList.add('gone'); }

addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT') { if (e.key === 'Escape') e.target.blur(); return; }
  const step = 160 / cam.z;
  switch (e.key) {
    case 'ArrowLeft': cam.x -= step; break; case 'ArrowRight': cam.x += step; break;
    case 'ArrowUp': cam.y -= step; break; case 'ArrowDown': cam.y += step; break;
    case '+': case '=': setZoom(cam.tz * 1.25, W / 2, H / 2); break; case '-': setZoom(cam.tz / 1.25, W / 2, H / 2); break;
    case '1': setClock(6.6); break; case '2': setClock(12); break; case '3': setClock(18.6); break; case '4': setClock(22.5); break; case 't': case 'T': toggleAuto(); break;
    case ' ': e.preventDefault(); toggleMotion(); break;
    case 'b': case 'B': toggleBuild(); break;
    case 'Escape': brush = null; erase = false; syncBuildUI(); hideCard(); break;
    case 'z': if (e.metaKey || e.ctrlKey) undo(); break;
  }
});
addEventListener('resize', () => { resize(); });

/* ---------- UI ---------- */
function toggleAuto() { auto = !auto; clockTween = null; $('#btnAuto').classList.toggle('on', auto); }
function toggleMotion() { motionOn = !motionOn; $('#btnMotion').classList.toggle('on', motionOn); }
function toggleBuild() { buildMode = !buildMode; document.body.classList.toggle('build', buildMode); $('#btnBuild').classList.toggle('on', buildMode); $('#btnBuild').textContent = buildMode ? 'Done' : 'Build'; hover = null; setTip(null); if (buildMode) hideCard(); }
function syncBuildUI() { $('#btnErase').classList.toggle('on', erase); document.querySelectorAll('.it').forEach(b => b.classList.toggle('on', brush && b.dataset.id === brush.id && !erase)); }
function initUI() {
  document.querySelectorAll('#tod button').forEach(b => b.onclick = () => setClock(+b.dataset.h));
  $('#btnAuto').onclick = toggleAuto;
  $('#btnMotion').onclick = toggleMotion;
  document.querySelectorAll('#controls [title]').forEach(e => { e.dataset.tip = e.title; e.removeAttribute('title'); });
  $('#btnBuild').onclick = toggleBuild; { const cp = $('#btnClosePal'); if (cp) cp.onclick = () => { if (buildMode) toggleBuild(); }; }
  if ($('#btnRebuild')) $('#btnRebuild').onclick = () => { stopFly(); hideCard(); pieces.forEach(p => p.landed = false); const f = fitView(); Object.assign(cam, { x: 0, y: 700, z: f.z * 1.35 }); cam.tz = cam.z; startIntro(); };
  if (!$('#btnTour')) { const d = document.createElement('button'); d.id = 'btnTour'; d.hidden = true; document.body.appendChild(d); }
  $('#btnTour').onclick = () => tour ? stopTour() : startTour();
  $('#btnPhoto').onclick = () => { canvas.toBlob(b => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'lego-universe.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); }); };
  // palette
  const pal = catalog.filter(c => !c.tags.includes('animation-frame')), cats = ['all', ...new Set(pal.map(c => c.cat))]; let cat = 'all', q = '';
  const cbox = $('#cats'), grid = $('#grid');
  cats.forEach(c => { const b = document.createElement('button'); b.textContent = c; b.className = c === 'all' ? 'on' : ''; b.onclick = () => { cat = c; cbox.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); fill(); }; cbox.appendChild(b); });
  const fill = () => {
    grid.innerHTML = '';
    pal.filter(c => (cat === 'all' || c.cat === cat) && (!q || (c.title + ' ' + c.id + ' ' + c.tags.join(' ')).toLowerCase().includes(q))).forEach(c => {
      const b = document.createElement('button'); b.className = 'it'; b.dataset.id = c.id; b.innerHTML = `<img loading="lazy" src="img/${c.img}" alt=""><span>${c.title}</span>`;
      b.onclick = () => { brush = c; erase = false; syncBuildUI(); }; grid.appendChild(b);
    }); syncBuildUI();
  };
  $('#search').oninput = e => { q = e.target.value.toLowerCase().trim(); fill(); };
  fill();
  $('#btnErase').onclick = () => { erase = !erase; syncBuildUI(); };
  $('#btnUndo').onclick = undo;
  $('#btnExport').onclick = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(state, null, 1)], { type: 'application/json' })); a.download = 'my-lego-universe.json'; a.click(); };
  $('#btnReset').onclick = () => { if (confirm('Remove all your changes and restore the original world?')) { state = { added: [], deleted: [] }; save(); location.reload(); } };
}

/* ---------- guided tour ---------- */
function stopAt(n, dur) {
  const s = cv.tour[n]; if (!s) return;
  const used = railOpen(s[0], String(s[4]).split(' · ')[0]);
  flyTo((s[1] - s[2]) * DX, (s[1] + s[2]) * DY, s[3], dur || 3.2);
  document.querySelectorAll('#tl button').forEach((b, q) => { b.classList.toggle('on', q === n); b.classList.toggle('past', q < n); });
  
  const c = cv.cards[s[0]]; if (c) { $('#cardCat').textContent = c.kick; $('#cardTitle').textContent = c.title; $('#cardTags').innerHTML = (c.years ? `<b class="yr">${c.years}</b>` : '') + c.lines.map(l => `<p>${l}</p>`).join('') + (c.team ? `<div class="team">Team · ${c.team}</div>` : ''); $('#card').hidden = false; }
  if (used) $('#card').hidden = true;
}
let follow = null;
function heroGo(n, done, inst) {
  const h = agents.find(a => a.hero), s = cv.tour[n]; if (!h || !s) return false;
  let best = null, bd = 1e9; const q = [[h.i, h.j]], seen = new Set([keyOf(h.i, h.j)]);
  for (let k = 0; k < q.length; k++) { const [i, j] = q[k], d = Math.hypot(i - s[1], j - s[2]); if (d < bd) { bd = d; best = [i, j]; } for (const dd of DIRS4) if (canStep(h.map, i, j, dd)) { const kk = keyOf(i + dd[0], j + dd[1]); if (!seen.has(kk)) { seen.add(kk); q.push([i + dd[0], j + dd[1]]); } } }
  if (!best) return false;
  h.goal = best; h.onArrive = () => { if (!follow || follow.n !== n) return; follow = null; done(); };
  if (inst) {                                              // teleport: no drive, camera snaps to the stop
    h.i = best[0]; h.j = best[1]; h.u = .5; h.park = false; h.onArrive = null; choose(h); h.park = true; follow = null; fly = null;
    cam.x = (s[1] - s[2]) * DX; cam.y = (s[1] + s[2]) * DY; cam.z = cam.tz = s[3]; done(); return true;
  }
  if (h.i === best[0] && h.j === best[1] && h.park) { h.onArrive = null; follow = null; done(); return true; }
  if (h.park) { h.park = false; h.u = Math.min(h.u, .5); choose(h); }
  follow = { n, z: Math.min(s[3], .5) }; fly = null;
  return true;
}
/* ---------- achievement rail: every milestone's cards in one panel, like the skills ---------- */
const ZD1 = ['zd_pd', 'zd_spd', 'zd_lead', 'zd_mgr', 'zd_ia', 'zd_blocks', 'zd_research', 'zd_self', 'zd_team_km'];
const ZD2 = ['zd_wfm_mgr', 'zd_wfm_sr', 'zd_tyme', 'zd_klaus', 'zd_org', 'zd_jtbd', 'zd_change', 'zd_lang', 'zd_team_a', 'zd_team_b'];
function groupKeys(k) {
  if (!k) return [];
  const all = Object.keys(cv.cards);
  const base = ZD1.includes(k) ? ZD1 : ZD2.includes(k) ? ZD2 : all.filter(x => x.split('_')[0] === k.split('_')[0] && !k.startsWith('ferry'));
  const ok = base.filter(x => cv.cards[x] && pieces.some(q => q.k === x));
  return ok.map((x, i) => [x, i]).sort((a, b) => (SECRANK.indexOf(secOf(a[0])) - SECRANK.indexOf(secOf(b[0]))) || a[1] - b[1]).map(a => a[0]);
}
const secOf = k => { const t = String((cv.cards[k] || {}).kick || ''); return /^Role/.test(t) ? 'Roles' : /^Achievement/.test(t) ? 'Achievements' : /^(Leadership|Team)/.test(t) ? 'Leadership & teams' : /^Business area/.test(t) ? 'Business areas' : /^Example/.test(t) ? 'Examples' : /^Strategic/.test(t) ? 'Overview' : ''; };
const SECRANK = ['Overview', 'Roles', '', 'Business areas', 'Leadership & teams', 'Achievements', 'Examples'];
let railKeys = [], railCur = -1, railEl = null;
function hideRail() { if (railEl) railEl.classList.remove('on'); }
function railSelect(k) {
  const r = railEl; if (!r) return; railCur = railKeys.indexOf(k); if (railCur < 0) return;
  const c = cv.cards[k], det = r.querySelector('.det');
  det.innerHTML = `<h3>${c.title}</h3><b class="yr">${c.kick}</b>` + (c.years ? `<b class="yr2">${c.years}</b>` : '') + c.lines.map(l => `<p>${l}</p>`).join('') + (c.team ? `<div class="team">Team · ${c.team}</div>` : '');
  r.querySelectorAll('.list button').forEach((x, q) => x.classList.toggle('on', q === railCur));
  const on = r.querySelector('.list button.on'); if (on) on.scrollIntoView({ block: 'nearest' });
  r.querySelector('.ct').textContent = `${railCur + 1} / ${railKeys.length}`;
  r.classList.add('on'); $('#card').hidden = true;
}
function railGo(i) {
  if (!railKeys.length) return; i = (i + railKeys.length) % railKeys.length; const k = railKeys[i];
  const p = pieces.find(q => q.k === k); if (!p) return;
  selected = p; bounce(p); railSelect(k); flyTo(p.x, p.y + p.h / 2, Math.min(.95, Math.max(.55, cam.z)), instant ? .01 : 1.2);
}
function railOpen(k, label) {                                   // build the panel for the milestone this card belongs to
  const keys = groupKeys(k); if (keys.length < 2) { hideRail(); return false; }
  if (!railEl) {
    railEl = document.createElement('aside'); railEl.id = 'skills';
    railEl.innerHTML = '<button class="x" aria-label="Close">×</button><span class="cat"></span><div class="list"></div><section class="det"></section><nav><button data-d="-1" aria-label="Previous">←</button><span class="ct"></span><button data-d="1" aria-label="Next">→</button></nav>';
    railEl.querySelector('.x').onclick = () => hideRail();
    railEl.querySelectorAll('nav button').forEach(b => b.onclick = () => railGo(railCur < 0 ? (b.dataset.d > 0 ? 0 : railKeys.length - 1) : railCur + +b.dataset.d));
    addEventListener('keydown', e => { if (!railEl.classList.contains('on') || /INPUT|TEXTAREA/.test((e.target || {}).tagName || '')) return; if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { railGo(railCur + 1); e.preventDefault(); } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { railGo(railCur - 1); e.preventDefault(); } });
    document.body.appendChild(railEl);
  }
  if (railKeys.join() !== keys.join()) {
    railKeys = keys; const list = railEl.querySelector('.list'); list.innerHTML = '';
    const many = new Set(keys.map(secOf)).size > 1; let lastSec = null;
    keys.forEach((kk, i) => { if (many && secOf(kk) !== lastSec) { lastSec = secOf(kk); if (lastSec) { const h = document.createElement('h5'); h.className = 'sec'; h.textContent = lastSec; list.appendChild(h); } } const b = document.createElement('button'); b.innerHTML = `<i>${i + 1}</i><span>${cv.cards[kk].title}${cv.cards[kk].kick && !/^Skill$/.test(cv.cards[kk].kick) ? `<small>${cv.cards[kk].kick.replace(/^Role · /, '')}</small>` : ''}</span>`; b.onclick = () => railGo(i); list.appendChild(b); });
  }
  railEl.querySelector('.cat').textContent = label || (String(k).startsWith('sk_') ? 'Skills' : 'Milestone');
  railEl.classList.remove('pulse'); void railEl.offsetWidth; railEl.classList.add('pulse');
  railSelect(k); return true;
}
window.railOpenFor = (k) => { const n = cv.tour.findIndex(t => groupKeys(t[0]).includes(k)); return railOpen(k, n >= 0 ? String(cv.tour[n][4]).split(' · ')[0] : ''); };
let instant = true;
function goStop(n, inst) {
  if (inst === undefined) inst = instant;
  document.querySelectorAll('#tl button').forEach((b, q) => { b.classList.toggle('on', q === n); b.classList.toggle('past', q < n); });
  const cap = $('#cap'); if (cap) cap.classList.remove('on'); $('#card').hidden = true; if (CVMODE) hideRail();
  if (!heroGo(n, () => stopAt(n, inst ? .01 : 1.6), inst)) stopAt(n, inst ? .01 : 3);
}
function startTour() {
  if (!CVMODE) {
    tour = { n: 0 }; $('#btnTour').classList.add('on'); $('#btnTour').textContent = 'Stop';
    const order = DISTRICTS.filter(d => !d.all).concat(DISTRICTS[0]);
    const step = () => { if (!tour) return; const d = order[tour.n % order.length]; tour.n++; const v = dxy(d); flyTo(v.x, v.y, v.z, 3.2); tour.timer = setTimeout(step, 5200); };
    step(); return;
  }
  tour = { n: 0 }; $('#btnTour').classList.add('on'); $('#btnTour').textContent = 'Stop';
  const step = () => { if (!tour) return; goStop(tour.n % cv.tour.length, false); tour.n++; tour.timer = setTimeout(step, 16000); };
  step();
}
function buildTimeline() {
  const tl = $('#tl'); tl.innerHTML = '';
  const SEG = k => String(k).startsWith('sl_') ? 'Strategic leadership' : String(k).startsWith('sk_') ? 'Skills' : 'Career timeline';
  let grp = null, row = null, cur = '';
  cv.tour.forEach((s, n) => {
    const seg = SEG(s[0]);
    if (seg !== cur) { cur = seg; grp = document.createElement('div'); grp.className = 'grp g' + tl.querySelectorAll('.grp').length; grp.innerHTML = `<span class="lab">${seg}</span><div class="row"></div>`; row = grp.lastChild; tl.appendChild(grp); }
    const b = document.createElement('button'); const [nm, yr] = String(s[4]).split(' · '); b.dataset.tip = s[4]; b.setAttribute('aria-label', s[4]); b.innerHTML = `<i>${seg === 'Career timeline' ? row.children.length + 1 : ''}</i><span>${nm}${yr ? `<small>${yr}</small>` : ''}</span>`;
    b.onclick = e => { if (tour) stopTour(); goStop(n, (e.shiftKey || e.altKey) ? !instant : undefined); }; row.appendChild(b);
  });
  tl.querySelectorAll('.grp').forEach(g => g.classList.toggle('solo', g.querySelectorAll('button').length === 1));
  if (CVMODE) { const z = document.createElement('button'); z.className = 'inst on2'; z.dataset.tip = 'Instant travel'; z.setAttribute('aria-label', 'Instant travel'); z.onclick = () => { instant = !instant; z.classList.toggle('on2', instant); }; tl.appendChild(z); }
}
function stopTour() { if ($('#cap')) $('#cap').classList.remove('on'); if (!tour) return; clearTimeout(tour.timer); tour = null; $('#btnTour').classList.remove('on'); $('#btnTour').textContent = 'Tour'; }

/* ---------- build mode ---------- */
function loadState() { try { const s = JSON.parse(localStorage.getItem(STORE)); if (s && s.added && s.deleted) state = s; } catch (e) { } }
function save() { try { localStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { } }
function placeAt(sx, sy) {
  const it = brush; if (!it) return;
  const [wx, wy] = s2w(sx, sy), [i, j] = cellOf(wx, wy);
  const cx = (i - j) * DX, cy = (i + j) * DY;
  const rec = { id: it.id, img: it.img, x: cx, y: it.plate ? cy : cy - it.h / 2 + 14, w: it.w, h: it.h, layer: it.plate ? 0 : 1, depth: (i + j) * 10 + (it.plate ? 0 : 5) };
  const ops = [];
  if (it.plate) pieces.filter(p => p.layer === 0 && Math.abs(p.x - cx) < 2 && Math.abs(p.y - cy) < 2).forEach(p => ops.push(drop(p, true)));
  const p = mkPiece({ ...rec, uid: 'u' + (++uidN), user: true }); p.born = now; p.bounce = now; pieces.push(p); state.added.push({ ...rec, uid: undefined }); p.rec = state.added[state.added.length - 1];
  sortPieces(); planMotion(); undoStack.push(() => { removePiece(p, true); ops.forEach(f => f()); planMotion(); }); save(); renderMini();
}
function drop(p, quiet) {                       // remove a piece, return an undo function
  const idx = pieces.indexOf(p); if (idx >= 0) pieces.splice(idx, 1);
  let undoFn;
  if (p.user) { const k = state.added.indexOf(p.rec); if (k >= 0) state.added.splice(k, 1); undoFn = () => { const q = mkPiece({ ...p }); q.born = now; q.bounce = now; pieces.push(q); state.added.push(p.rec); q.rec = p.rec; sortPieces(); }; }
  else { state.deleted.push(p.uid); undoFn = () => { state.deleted = state.deleted.filter(u => u !== p.uid); pieces.push(p); sortPieces(); }; }
  return undoFn;
}
function removePiece(p) { drop(p); planMotion(); save(); renderMini(); }
function removeAt(sx, sy) {
  const p = pick(sx, sy, false) || pick(sx, sy, true); if (!p) return;
  const u = drop(p); planMotion(); undoStack.push(() => { u(); planMotion(); }); save(); renderMini(); puff(p.x, p.y + p.h / 2, 6);
}
function undo() { const f = undoStack.pop(); if (f) { f(); planMotion(); save(); renderMini(); } }

boot().catch(err => { console.error(err); $('#loadmsg').textContent = 'Could not load the world — serve this folder over http (see README).'; });
})();
