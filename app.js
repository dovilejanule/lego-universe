/* LEGO City Universe — interactive isometric brick world (vanilla JS + canvas, no dependencies) */
(() => {
'use strict';
const DX = 110.9, DY = 64;                  // iso cell step (world px)
const STORE = 'lego-universe-v1';
const $ = s => document.querySelector(s);
const canvas = $('#c'), ctx = canvas.getContext('2d');
const mini = $('#mini'), mctx = mini.getContext('2d');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

let W = 0, H = 0, DPR = 1;
const cam = { x: 0, y: 900, z: 0.2, tz: 0.2, ax: 0, ay: 0, asx: 0, asy: 0, vx: 0, vy: 0 };
let fly = null, tour = null;
let pieces = [], catalog = [], catById = {}, box = [-2600, 2700, -1400, 2900];
const imgs = {};
let now = 0, t0 = 0, motionOn = !reduceMotion, tod = 0, todTarget = 0;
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
const pretty = id => (catById[id] && catById[id].title) || id.replace(/[-_]/g, ' ');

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
  const bw = box[1] - box[0], bh = box[3] - box[2];
  const mob = W < 820;
  return { x: (box[0] + box[1]) / 2, y: (box[2] + box[3]) / 2 + (mob ? 0 : 40), z: Math.min(W / bw, (H - (mob ? 160 : 60)) / bh) * 0.96 };
}

/* ---------- motion rules ---------- */
const MOVERS = { car: [.9, 7], bus: [.65, 8], van: [.8, 7], food: [.5, 6], tram: [.6, 10], train: [1.1, 8], bike: [.45, 5] };
function kindOf(p) {
  const id = p.id;
  if (p.layer === 0) return id === 'plate-water' ? 'water' : id === 'plate-cloud' ? 'cloudplate' : null;
  const head = id.split('-')[0];
  if (MOVERS[head] && /-[LR]$/.test(id)) return 'mover';
  if (head === 'fig') return 'fig';
  if (/^(sailboat|ferry-boat)/.test(id)) return 'boat';
  if (/^(tree|bush|plant|flowerbed|palm)/.test(id)) return 'sway';
  if (/^cloud-/.test(id)) return 'cloud';
  if (/^(hot-air-balloon|sky-whale|floating-island|planet-ring|comet|rocket|idea-lightbulb|exploding-ideas|rainbow-arch|robot-buddy|design-owl|brick-cat|portal-gate|icon-|member-card|coin-stack)/.test(id)) return 'float';
  if (/^(ferris-wheel|windmill|wind-turbine|tower-crane|water-tower)/.test(id)) return 'rock';
  if (/^(lighthouse|carousel|street-lamp|traffic-light)/.test(id)) return 'pulse';
  return null;
}

/* ---------- loading ---------- */
async function boot() {
  resize();
  const [wj, cj] = await Promise.all([fetch('data/world.json').then(r => r.json()), fetch('data/catalog.json').then(r => r.json())]);
  catalog = cj; catById = Object.fromEntries(cj.map(c => [c.id, c])); box = wj.box;
  const need = new Set([...wj.pieces.map(p => p.img), ...cj.map(c => c.img)]);
  const list = [...need]; let done = 0;
  await Promise.all(list.map(n => new Promise(res => {
    const im = new Image(); im.decoding = 'async';
    im.onload = im.onerror = () => { imgs[n] = im; done++; $('#loadbar').style.width = (done / list.length * 100) + '%'; if (done % 20 === 0) $('#loadmsg').textContent = `Placing brick ${done} of ${list.length}…`; res(); };
    im.src = 'img/' + n;
  })));
  $('#loadmsg').textContent = 'Ready';
  loadState();
  buildPieces(wj.pieces);
  initUI();
  renderMini();
  Object.assign(cam, { x: 0, y: 700, z: fitView().z * 1.35 }); cam.tz = cam.z;
  document.body.classList.remove('loading');
  startIntro();
  requestAnimationFrame(frame);
}

function mkPiece(o) {
  const p = Object.assign({ ox: 0, oy: 0, bounce: -1e9, born: 0, hov: 0 }, o);
  p.im = imgs[p.img]; p.kind = kindOf(p); p.ph = hash(p.uid) * 6.283; p.dyn = p.depth;
  return p;
}
function buildPieces(base) {
  pieces = [];
  const del = new Set(state.deleted);
  base.forEach((o, n) => { const uid = 'b' + n; if (!del.has(uid)) pieces.push(mkPiece({ ...o, uid })); });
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
function stopFly() { fly = null; stopTour(); }
function updateCam(dt) {
  if (fly) {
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
  cam.x = clamp(cam.x, box[0] - 600, box[1] + 600); cam.y = clamp(cam.y, box[2] - 600, box[3] + 600);
}

/* ---------- per-piece animation ---------- */
function animate(p, t) {
  let ox = 0, oy = 0, rot = 0, sc = 1, al = 1, sx = 1;
  p.dyn = p.depth;
  const age = t - p.born;
  if (age < 0) return null;
  if (age < INTRO) {
    const k = age / INTRO;
    const e = p.layer === 0 ? easeOutBack(k) : easeOutBack(k);
    oy -= (1 - e) * (p.layer === 0 ? 420 : p.layer === 1 ? 560 : 300);
    al = Math.min(1, k * 2.6);
    if (p.layer > 0) sc = .6 + .4 * Math.min(1, e);
    if (!p.landed && k > .85) { p.landed = true; if (p.layer === 1 && cam.z > .3) puff(p.x, p.y + p.h / 2 - 14, 3); }
  } else p.landed = true;
  if (motionOn) {
    const k = p.kind, ph = p.ph;
    switch (k) {
      case 'water': oy += Math.sin(t * 1.4 + (p.x * .004 + p.y * .006)) * 4; break;
      case 'cloudplate': oy += Math.sin(t * .6 + ph) * 5; break;
      case 'mover': {
        const head = p.id.split('-')[0], [sp, span] = MOVERS[head], dir = p.id.endsWith('-R') ? 1 : -1;
        const s = ((t * sp + ph / 6.283 * span) % span) - span / 2;
        ox += s * dir * DX; oy += s * DY; p.dyn = p.depth + s * 10;
        al *= clamp((span / 2 - Math.abs(s)) / .9, 0, 1);
        oy += Math.sin(t * 14 + ph) * .8; break;
      }
      case 'fig': {
        const dir = p.id.endsWith('-R') ? 1 : -1, span = 1.8, s = ((t * .22 + ph / 6.283 * span) % span) - span / 2;
        ox += s * dir * DX; oy += s * DY; p.dyn = p.depth + s * 10;
        al *= clamp((span / 2 - Math.abs(s)) / .5, 0, 1);
        const w = Math.sin(t * 7 + ph); oy -= Math.abs(w) * 4; rot += w * .035; break;
      }
      case 'boat': oy += Math.sin(t * 1.3 + ph) * 4; rot += Math.sin(t * 1 + ph) * .022; ox += Math.sin(t * .35 + ph) * 16; break;
      case 'sway': rot += Math.sin(t * 1.1 + ph + p.x * .002) * .018; break;
      case 'cloud': ox += Math.sin(t * .12 + ph) * 90; oy += Math.sin(t * .5 + ph) * 5; break;
      case 'float': oy += Math.sin(t * .9 + ph) * 12; rot += Math.sin(t * .6 + ph) * .012; break;
      case 'rock': rot += Math.sin(t * .8 + ph) * .008; break;
      case 'pulse': sc *= 1 + Math.sin(t * 2.4 + ph) * .006; break;
    }
  }
  {
    const b = t - p.bounce;
    if (b >= 0 && b < .7) { const d = Math.exp(-b * 5) * Math.sin(b * 16); oy -= Math.abs(d) * 26; sx *= 1 + d * .05; sc *= 1 - d * .05; }
  }
  oy -= p.hov * 10;
  return { ox, oy, rot, sc, al, sx };
}

/* ---------- particles (smoke, fountain, brick puffs) ---------- */
function puff(x, y, n) { if (!motionOn) return; for (let i = 0; i < n; i++) particles.push({ x: x + (Math.random() - .5) * 60, y, vx: (Math.random() - .5) * 60, vy: -20 - Math.random() * 30, life: 0, max: .7 + Math.random() * .4, r: 6 + Math.random() * 8, col: '255,252,245' }); }
function emit(dt) {
  if (!motionOn) return;
  for (const p of pieces) {
    if (p.landed !== true) continue;
    if (p.id === 'volcano' && Math.random() < dt * 5) particles.push({ x: p.x + (Math.random() - .5) * 20, y: p.y - p.h * .38, vx: (Math.random() - .3) * 20, vy: -45 - Math.random() * 25, life: 0, max: 2.4, r: 14 + Math.random() * 10, col: Math.random() < .25 ? '255,150,60' : '130,130,140', grow: 1 });
    if (p.id === 'fountain' && Math.random() < dt * 22) particles.push({ x: p.x + (Math.random() - .5) * 10, y: p.y - p.h * .22, vx: (Math.random() - .5) * 38, vy: -150 - Math.random() * 60, life: 0, max: .9, r: 3.5, col: '120,200,245', g: 330 });
    if (/^(food-truck|train-station|lighthouse)/.test(p.id) && Math.random() < dt * .8) particles.push({ x: p.x, y: p.y - p.h * .42, vx: 12, vy: -20, life: 0, max: 2, r: 8, col: '255,252,245', grow: 1 });
  }
  if (particles.length > 600) particles.splice(0, particles.length - 600);
}
function stepParticles(dt) { for (let i = particles.length - 1; i >= 0; i--) { const q = particles[i]; q.life += dt; if (q.life > q.max) { particles.splice(i, 1); continue; } q.vy += (q.g || 0) * dt; q.x += q.vx * dt; q.y += q.vy * dt; } }

/* ---------- time of day ---------- */
const SKY = [['#cdeafa', '#fbf3e0'], ['#ffc99a', '#f1a1c0'], ['#0b1430', '#243a68']];
const TINT = [[255, 255, 255, 0], [255, 168, 120, .30], [38, 62, 150, .66]];
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const hex = h => [1, 3, 5].map(i => parseInt(h.substr(i, 2), 16));
function todColors() {
  const i = Math.min(1, Math.floor(tod)), f = tod - i, j = Math.min(2, i + 1);
  const top = mix(hex(SKY[i][0]), hex(SKY[j][0]), f), bot = mix(hex(SKY[i][1]), hex(SKY[j][1]), f);
  return { top: `rgb(${top.map(Math.round)})`, bot: `rgb(${bot.map(Math.round)})`, tint: mix(TINT[i], TINT[j], f) };
}
const stars = Array.from({ length: 140 }, (_, i) => ({ x: hash('sx' + i), y: hash('sy' + i) * .75, r: .5 + hash('sr' + i) * 1.6, p: hash('sp' + i) * 6 }));
const birds = Array.from({ length: 7 }, (_, i) => ({ x: hash('bx' + i) * 6000 - 3000, y: -600 + hash('by' + i) * 1500, s: 70 + hash('bs' + i) * 60, p: hash('bp' + i) * 6 }));

/* ---------- render ---------- */
function resize() {
  DPR = Math.min(window.devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight;
  canvas.width = W * DPR; canvas.height = H * DPR;
}
function frame(ms) {
  const t = ms / 1000, dt = Math.min(.05, t - now || .016); now = t;
  if (!t0) t0 = t;
  tod += (todTarget - tod) * Math.min(1, dt * 2.2); if (Math.abs(tod - todTarget) < .003) tod = todTarget;
  updateCam(dt);
  const col = todColors();
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, col.top); g.addColorStop(1, col.bot);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  if (tod > .6) {
    const a = clamp((tod - .6) / 1.4, 0, 1);
    ctx.fillStyle = '#fff';
    for (const s of stars) { ctx.globalAlpha = a * (.4 + .6 * Math.abs(Math.sin(t * 1.3 + s.p))); ctx.beginPath(); ctx.arc(s.x * W, s.y * H, s.r, 0, 6.283); ctx.fill(); }
    ctx.globalAlpha = 1;
  }
  if (motionOn) { emit(dt); }
  stepParticles(motionOn ? dt : 0);
  // animate + sort
  const vis = [];
  for (const p of pieces) {
    p.hov += ((p === hover && !buildMode ? 1 : 0) - p.hov) * Math.min(1, dt * 14);
    p.a = animate(p, t);
  }
  sortPieces();
  const z = cam.z, margin = 120;
  for (const p of pieces) {
    const a = p.a; if (!a) continue;
    const [sx, sy] = w2s(p.x + a.ox, p.y + a.oy + p.h / 2);
    const sw = p.w * z * a.sc * a.sx, sh = p.h * z * a.sc;
    if (sx + sw / 2 < -margin || sx - sw / 2 > W + margin || sy - sh > H + margin || sy < -margin) continue;
    ctx.save(); ctx.globalAlpha = a.al; ctx.translate(sx, sy);
    if (a.rot) ctx.rotate(a.rot);
    if (p.hov > .02) { ctx.shadowColor = 'rgba(255,194,58,' + (.95 * p.hov) + ')'; ctx.shadowBlur = 26 * p.hov; }
    if (p === selected && !buildMode) { ctx.shadowColor = 'rgba(240,57,127,.95)'; ctx.shadowBlur = 22; }
    ctx.drawImage(p.im, -sw / 2, -sh, sw, sh);
    ctx.restore();
    vis.push(p);
  }
  p_vis = vis;
  // tint (night/dusk)
  if (col.tint[3] > .01) { ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = `rgba(${col.tint.slice(0, 3).map(Math.round)},${col.tint[3]})`; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
  // lamp glows
  if (tod > .5) {
    const a = clamp((tod - .5) / 1.2, 0, 1); ctx.globalCompositeOperation = 'lighter';
    for (const p of vis) {
      if (p.id === 'street-lamp' || p.id === 'lighthouse' || p.id === 'traffic-light') {
        const [sx, sy] = w2s(p.x + (p.a ? p.a.ox : 0), p.y + (p.a ? p.a.oy : 0) - p.h * (p.id === 'lighthouse' ? .38 : .36));
        const r = (p.id === 'lighthouse' ? 150 : 90) * z, gg = ctx.createRadialGradient(sx, sy, 0, sx, sy, r);
        const c = p.id === 'traffic-light' ? '240,57,127' : '255,200,90';
        gg.addColorStop(0, `rgba(${c},${.7 * a})`); gg.addColorStop(1, `rgba(${c},0)`); ctx.fillStyle = gg; ctx.fillRect(sx - r, sy - r, r * 2, r * 2);
      }
    }
    ctx.globalCompositeOperation = 'source-over';
  }
  // particles
  for (const q of particles) {
    const k = q.life / q.max, [sx, sy] = w2s(q.x, q.y), r = (q.r * (q.grow ? 1 + k * 1.6 : 1)) * z;
    ctx.fillStyle = `rgba(${q.col},${(1 - k) * (q.grow ? .55 : .9)})`; ctx.beginPath(); ctx.arc(sx, sy, Math.max(.6, r), 0, 6.283); ctx.fill();
  }
  // birds
  if (motionOn && tod < 1.6) {
    ctx.strokeStyle = tod > .8 ? 'rgba(60,40,80,.7)' : 'rgba(27,42,74,.65)'; ctx.lineWidth = Math.max(1, 2.2 * z * 3); ctx.lineCap = 'round';
    for (const b of birds) {
      const bx = ((b.x + t * b.s + 3000) % 6400) - 3200, by = b.y + Math.sin(t * .8 + b.p) * 30, [sx, sy] = w2s(bx, by), f = Math.sin(t * 7 + b.p) * 7 * z * 3, L = 16 * z * 3;
      ctx.beginPath(); ctx.moveTo(sx - L, sy - f); ctx.quadraticCurveTo(sx - L / 2, sy - L / 2, sx, sy); ctx.quadraticCurveTo(sx + L / 2, sy - L / 2, sx + L, sy - f); ctx.stroke();
    }
  }
  // build ghost
  if (buildMode && ptr.in) drawGhost(t);
  drawMini();
  requestAnimationFrame(frame);
}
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
  o.imageSmoothingQuality = 'high';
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
  cam.tz = clamp(z, .07, 1.7); const [wx, wy] = s2w(sx, sy); cam.ax = wx; cam.ay = wy; cam.asx = sx; cam.asy = sy;
}
function updateHover() {
  if (buildMode) { hover = null; setTip(null); return; }
  hover = pick(ptr.x, ptr.y, false); document.body.classList.toggle('hovering', !!hover); setTip(hover);
}
function setTip(p) {
  const t = $('#tip'); if (!p) { t.classList.remove('on'); return; }
  t.textContent = pretty(p.id); t.style.left = ptr.x + 'px'; t.style.top = ptr.y + 'px'; t.classList.add('on');
}
function onClick(e) {
  if (buildMode) { if (erase) removeAt(e.clientX, e.clientY); else if (brush) placeAt(e.clientX, e.clientY); else { const p = pick(e.clientX, e.clientY, true); if (p) bounce(p); } return; }
  const p = pick(e.clientX, e.clientY, false);
  selected = p; if (p) { bounce(p); showCard(p); } else hideCard();
}
function bounce(p) { p.bounce = now; }
function showCard(p) {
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
    case '1': setTod(0); break; case '2': setTod(1); break; case '3': setTod(2); break;
    case ' ': e.preventDefault(); toggleMotion(); break;
    case 'b': case 'B': toggleBuild(); break;
    case 'Escape': brush = null; erase = false; syncBuildUI(); hideCard(); break;
    case 'z': if (e.metaKey || e.ctrlKey) undo(); break;
  }
});
addEventListener('resize', () => { resize(); });

/* ---------- UI ---------- */
function setTod(n) { todTarget = n; document.querySelectorAll('#tod button').forEach(b => b.classList.toggle('on', +b.dataset.tod === n)); }
function toggleMotion() { motionOn = !motionOn; $('#btnMotion').classList.toggle('on', motionOn); }
function toggleBuild() { buildMode = !buildMode; document.body.classList.toggle('build', buildMode); $('#btnBuild').classList.toggle('on', buildMode); $('#btnBuild').textContent = buildMode ? 'Done' : 'Build'; hover = null; setTip(null); if (buildMode) hideCard(); }
function syncBuildUI() { $('#btnErase').classList.toggle('on', erase); document.querySelectorAll('.it').forEach(b => b.classList.toggle('on', brush && b.dataset.id === brush.id && !erase)); }
function initUI() {
  const chips = $('#chips');
  DISTRICTS.forEach((d, n) => {
    const b = document.createElement('button'); b.className = 'chip'; b.style.setProperty('--c', d.c); b.innerHTML = `<i></i>${d.name}`;
    b.onclick = () => { stopFly(); const v = dxy(d); flyTo(v.x, v.y, v.z, 2.6); document.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c === b)); };
    chips.appendChild(b);
  });
  document.querySelectorAll('#tod button').forEach(b => b.onclick = () => setTod(+b.dataset.tod));
  $('#btnMotion').onclick = toggleMotion;
  $('#btnBuild').onclick = toggleBuild;
  $('#btnRebuild').onclick = () => { stopFly(); hideCard(); pieces.forEach(p => p.landed = false); const f = fitView(); Object.assign(cam, { x: 0, y: 700, z: f.z * 1.35 }); cam.tz = cam.z; startIntro(); };
  $('#btnTour').onclick = () => tour ? stopTour() : startTour();
  $('#btnPhoto').onclick = () => { canvas.toBlob(b => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'lego-universe.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); }); };
  // palette
  const cats = ['all', ...new Set(catalog.map(c => c.cat))]; let cat = 'all', q = '';
  const cbox = $('#cats'), grid = $('#grid');
  cats.forEach(c => { const b = document.createElement('button'); b.textContent = c; b.className = c === 'all' ? 'on' : ''; b.onclick = () => { cat = c; cbox.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); fill(); }; cbox.appendChild(b); });
  const fill = () => {
    grid.innerHTML = '';
    catalog.filter(c => (cat === 'all' || c.cat === cat) && (!q || (c.title + ' ' + c.id + ' ' + c.tags.join(' ')).toLowerCase().includes(q))).forEach(c => {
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
function startTour() {
  tour = { n: 0 }; $('#btnTour').classList.add('on'); $('#btnTour').textContent = 'Stop';
  const order = DISTRICTS.filter(d => !d.all).concat(DISTRICTS[0]);
  const step = () => {
    if (!tour) return; const d = order[tour.n % order.length]; tour.n++;
    const v = dxy(d); flyTo(v.x, v.y, v.z, 3.2);
    document.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c.textContent === d.name));
    tour.timer = setTimeout(step, 5200);
  };
  step();
}
function stopTour() { if (!tour) return; clearTimeout(tour.timer); tour = null; $('#btnTour').classList.remove('on'); $('#btnTour').textContent = 'Tour'; }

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
  sortPieces(); undoStack.push(() => { removePiece(p, true); ops.forEach(f => f()); }); save(); renderMini();
}
function drop(p, quiet) {                       // remove a piece, return an undo function
  const idx = pieces.indexOf(p); if (idx >= 0) pieces.splice(idx, 1);
  let undoFn;
  if (p.user) { const k = state.added.indexOf(p.rec); if (k >= 0) state.added.splice(k, 1); undoFn = () => { const q = mkPiece({ ...p }); q.born = now; q.bounce = now; pieces.push(q); state.added.push(p.rec); q.rec = p.rec; sortPieces(); }; }
  else { state.deleted.push(p.uid); undoFn = () => { state.deleted = state.deleted.filter(u => u !== p.uid); pieces.push(p); sortPieces(); }; }
  return undoFn;
}
function removePiece(p) { drop(p); save(); renderMini(); }
function removeAt(sx, sy) {
  const p = pick(sx, sy, false) || pick(sx, sy, true); if (!p) return;
  const u = drop(p); undoStack.push(u); save(); renderMini(); puff(p.x, p.y + p.h / 2, 6);
}
function undo() { const f = undoStack.pop(); if (f) { f(); save(); renderMini(); } }

boot().catch(err => { console.error(err); $('#loadmsg').textContent = 'Could not load the world — serve this folder over http (see README).'; });
})();
