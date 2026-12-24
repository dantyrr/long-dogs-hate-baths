// Draws one yard on a canvas: grass, leaf piles, dogs, balloons in flight and splashes.
import { DOGS, cellsOf, dogAt, isFound, sizeOf, sprinklerCells, squeakCells } from './rules.js';

// Room around each dog picture for ears, tail and shadow, in squares. Must match art/sprites.py.
const PAD = 0.30, TOP = 0.50, BOT = 0.22;
const HEAP = 0.90;                          // piles are a touch smaller than their square, so the squares show
const PALETTE = ['orange', 'plum'], PILES = 4, LEAVES = 6;
export const calm = matchMedia('(prefers-reduced-motion: reduce)');

/* ---- pictures ---- */
const art = {};
export function artList() {
  const L = [];
  for (const id in DOGS) for (const d of 'hv') for (const s of ['hide', 'caught', 'bath']) L.push(`dogs/${id}_${d}_${s}`);
  for (const p of PALETTE) { for (let i = 0; i < PILES; i++) L.push(`yard/pile_${p}_${i}`); L.push(`yard/leaf_${p}`, `yard/balloon_${p}`); }
  for (const f of ['duck', 'sock', 'bone', 'ball', 'snail', 'gnome']) L.push(`yard/find_${f}`);
  return L;
}
export async function loadArt(progress) {
  const L = artList(); let n = 0;
  await Promise.all(L.map(async (k) => {
    const im = new Image(); im.src = `assets/${k}.webp`;
    await im.decode(); art[k] = im; progress(++n / L.length);
  }));
}

/* ---- easing ---- */
const clamp = (x) => Math.max(0, Math.min(1, x));
const back = (t) => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const rnd = (a, b) => a + Math.random() * (b - a);

export class Board {
  constructor(canvas, slot) {
    this.cv = canvas; this.slot = slot; this.g = canvas.getContext('2d');
    this.view = null; this.fx = []; this.born = {}; this.fall = null; this.aim = null; this.drag = null; this.running = false;
    new ResizeObserver(() => this.layout()).observe(slot);
    addEventListener('resize', () => this.layout());
    this.input();
  }

  /** view: { m, p, mode: 'hide' | 'throw' | 'show', dogs } where p owns the yard on screen. */
  show(view) {
    this.view = { ...view, size: sizeOf(view.m), side: view.m.sides[view.p], pal: PALETTE[view.p] };
    this.fx = []; this.born = {}; this.fall = null; this.aim = null; this.drag = null; this.tool = null;
    this.layout();
  }
  layout() {
    const box = this.cv.getBoundingClientRect(), r = this.slot.getBoundingClientRect();
    if (!box.width || !this.view) return;
    this.dpr = Math.min(3, devicePixelRatio || 1);
    this.cv.width = Math.round(box.width * this.dpr); this.cv.height = Math.round(box.height * this.dpr);
    const n = this.view.size;
    this.c = Math.min((r.width - 26) / n, (r.height - 18) / n);
    this.ox = r.left - box.left + (r.width - this.c * n) / 2;
    this.oy = r.top - box.top + (r.height - this.c * n) / 2;
    this.wake();
  }
  at(cell) { const n = this.view.size; return [this.ox + (cell % n + 0.5) * this.c, this.oy + (Math.floor(cell / n) + 0.5) * this.c]; }

  /* ---- fingers ---- */
  input() {
    const pos = (e) => { const b = this.cv.getBoundingClientRect(); return [(e.clientX - b.left - this.ox) / this.c, (e.clientY - b.top - this.oy) / this.c]; };
    const cellOf = ([x, y], slack = 0.35) => {
      const n = this.view.size;
      if (x < -slack || y < -slack || x > n + slack || y > n + slack) return null;
      return Math.max(0, Math.min(n - 1, Math.floor(y))) * n + Math.max(0, Math.min(n - 1, Math.floor(x)));
    };
    let id = null, from = null;
    this.cv.addEventListener('pointerdown', (e) => {
      if (id !== null || !this.view || this.locked) return;
      const q = pos(e), cell = cellOf(q);
      if (cell === null) return;
      if (this.view.mode === 'hide') {
        const d = dogAt(this.view.dogs, cell, this.view.size);
        if (!d) return;
        this.drag = { d, dx: q[0] - d.x, dy: q[1] - d.y, x: d.x, y: d.y, moved: false, spot: d };
      } else if (this.view.mode === 'throw') this.aim = cell;
      else return;
      id = e.pointerId; from = q; this.cv.setPointerCapture(id); this.wake();
    });
    this.cv.addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return;
      const q = pos(e), k = this.drag;
      if (k) {
        if (!k.moved && Math.hypot(q[0] - from[0], q[1] - from[1]) * this.c < 9) return;
        k.moved = true; k.x = q[0] - k.dx; k.y = q[1] - k.dy;
        k.spot = this.onplace(k.d, Math.round(k.x), Math.round(k.y), k.d.v) || k.spot;
      } else this.aim = cellOf(q, 0.6);
      this.wake();
    });
    const end = (ok) => (e) => {
      if (e.pointerId !== id) return;
      id = null;
      const k = this.drag, a = this.aim;
      this.drag = null; this.aim = null; this.wake();
      if (k) this.ondrop?.(k.d, ok && k.moved ? k.spot : null, ok && !k.moved);
      else if (ok && a !== null) this.onthrow?.(a);
    };
    this.cv.addEventListener('pointerup', end(true));
    this.cv.addEventListener('pointercancel', end(false));
  }

  /* ---- frames: only while something is moving ---- */
  wake() {
    if (this.running) return;
    this.running = true;
    requestAnimationFrame((t) => this.frame(t));
  }
  frame(t) {
    this.running = false;
    if (!this.view || !this.c) return;
    this.fx = this.fx.filter((f) => t < f.t0 + f.len);
    this.draw(t);
    const busy = this.fx.length || (this.fall && t < this.fall.end) || Object.values(this.born).some((b) => t < b + 700);
    if (busy) this.wake();
  }
  add(len, draw, delay = 0) { this.fx.push({ t0: performance.now() + delay, len, draw }); this.wake(); }

  /* ---- drawing ---- */
  dogBox(d) {
    const n = DOGS[d.id].n, w = d.v ? 1 : n, h = d.v ? n : 1, c = this.c;
    return [this.ox + (d.x - PAD) * c, this.oy + (d.y - TOP) * c, (w + 2 * PAD) * c, (h + TOP + BOT) * c];
  }
  dog(d, state, sx = 1, sy = 1, lift = 0) {
    const g = this.g, [x, y, w, h] = this.dogBox(d), im = art[`dogs/${d.id}_${d.v ? 'v' : 'h'}_${state}`];
    const fx = x + w / 2, fy = y + h - BOT * this.c;             // squash from the feet
    g.save(); g.translate(fx, fy - lift); g.scale(sx, sy); g.drawImage(im, -w / 2, y - fy, w, h); g.restore();
  }
  bed() {
    const g = this.g, { size: n } = this.view, c = this.c, s = n * c, e = Math.min(9, c * 0.2);
    g.fillStyle = 'rgba(38,70,20,.30)'; round(g, this.ox - e, this.oy - e + 5, s + 2 * e, s + 2 * e, 18); g.fill();
    g.fillStyle = '#a9693f'; round(g, this.ox - e, this.oy - e, s + 2 * e, s + 2 * e, 16); g.fill();
    g.fillStyle = '#cf8f5a'; round(g, this.ox - e, this.oy - e, s + 2 * e, s + 2 * e - 4, 15); g.fill();
    g.save(); round(g, this.ox, this.oy, s, s, 10); g.clip();
    g.fillStyle = '#76bd3f'; g.fillRect(this.ox, this.oy, s, s);
    g.fillStyle = '#89cd4e';
    for (let i = 0; i < n * n; i++) if ((i % n + Math.floor(i / n)) % 2) g.fillRect(this.ox + (i % n) * c, this.oy + Math.floor(i / n) * c, c + 0.5, c + 0.5);
    g.restore();
  }
  pile(cell, t) {
    const [x, y] = this.at(cell), im = art[`yard/pile_${this.view.pal}_${(cell * 7 + (cell >> 3) * 3) % PILES}`], c = this.c;
    let k = 1, dy = 0;
    if (this.fall) {
      const q = clamp((t - this.fall.at[cell]) / 330);
      if (!q) return;
      k = 0.6 + 0.4 * back(q); dy = -((1 - q) ** 2) * c * 1.6; this.g.globalAlpha = Math.min(1, q * 3);
    }
    const w = 1.6 * c * HEAP * k, h = 1.72 * c * HEAP * k;
    this.g.drawImage(im, x - w / 2, y - h * (TOP + 0.5) / 1.72 + dy, w, h);
    this.g.globalAlpha = 1;
  }

  draw(t) {
    const g = this.g, V = this.view, { size: n, side, mode } = V, c = this.c;
    g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    g.clearRect(0, 0, this.cv.width, this.cv.height);
    this.bed();
    const byFeet = (a, b) => (a.y + (a.v ? DOGS[a.id].n : 1)) - (b.y + (b.v ? DOGS[b.id].n : 1));

    if (mode === 'hide') {
      const k = this.drag;
      if (k) {
        g.fillStyle = 'rgba(255,255,255,.55)';
        for (const q of cellsOf(k.spot, n)) { round(g, this.ox + (q % n) * c + 3, this.oy + Math.floor(q / n) * c + 3, c - 6, c - 6, c * 0.24); g.fill(); }
      }
      for (const d of [...V.dogs].sort(byFeet)) if (!k || k.d.id !== d.id) { const [sx, sy] = this.bounce(d.id, t); this.dog(d, 'hide', sx, sy); }
      if (k) this.dog({ ...k.d, x: k.x, y: k.y }, k.moved ? 'caught' : 'hide', 1.04, 1.04, k.moved ? c * 0.16 : 0);
      if (this.fall) for (let i = 0; i < n * n; i++) this.pile(i, t);
      return this.effects(t);
    }

    const open = new Set(side.open), out = V.bare || new Set();
    // 1. what is lying on the wet grass
    for (const cell of open) {
      if (dogAt(side.dogs, cell, n)) continue;
      const [x, y] = this.at(cell);
      g.fillStyle = 'rgba(44,104,40,.45)'; blob(g, x, y + c * 0.07, c * 0.43, c * 0.35, cell); g.fill();
      g.fillStyle = '#6fc9f2'; blob(g, x, y + c * 0.09, c * 0.31, c * 0.22, cell + 3); g.fill();
      g.fillStyle = '#d3f2ff'; blob(g, x - c * 0.09, y + c * 0.04, c * 0.11, c * 0.05, cell); g.fill();
      const f = side.finds[cell];
      if (f) { const k = back(clamp((t - (this.born[cell] || 0)) / 300)); g.drawImage(art[`yard/find_${f}`], x - 0.8 * c * k, y + (0.5 + BOT) * c - 1.72 * c * k, 1.6 * c * k, 1.72 * c * k); }
    }
    // 2. dogs that are only partly found: just the soaked squares show
    for (const d of side.dogs) {
      if (isFound(V.m, V.p, d) || out.has(d.id)) continue;
      const cells = cellsOf(d, n);
      cells.forEach((cell, i) => {
        if (!open.has(cell)) return;
        const x = this.ox + (cell % n) * c, y = this.oy + Math.floor(cell / n) * c, end = i === cells.length - 1;
        const l = d.v || i === 0 ? 0.2 : 0, r = d.v || end ? 0.2 : 0, u = !d.v || i === 0 ? 0.3 : 0, b = !d.v || end ? 0.16 : 0;
        const k = 0.75 + 0.25 * back(clamp((t - (this.born[cell] || 0)) / 280));
        g.save(); g.beginPath(); g.rect(x - l * c - 0.3, y - u * c - 0.3, (1 + l + r) * c + 0.6, (1 + u + b) * c + 0.6); g.clip();
        const [mx, my] = this.at(cell); g.translate(mx, my); g.scale(k, k); g.translate(-mx, -my);
        this.dog(d, 'caught'); g.restore();
      });
    }
    // 3. leaves over everything still hidden
    const bare = new Set(side.dogs.filter((d) => out.has(d.id)).flatMap((d) => cellsOf(d, n)));
    for (let i = 0; i < n * n; i++) if (!open.has(i) && !bare.has(i)) this.pile(i, t);
    // 4. whole dogs on top: clean ones, and at the end the ones that got away
    for (const d of [...side.dogs].sort(byFeet)) {
      const found = isFound(V.m, V.p, d);
      if (found || out.has(d.id)) { const [sx, sy] = this.bounce(d.id, t); this.dog(d, found ? 'bath' : 'hide', sx, sy); }
    }
    if (mode === 'throw') for (const s of side.sniffs) this.badge(s);
    if (this.aim !== null) this.target(t);
    this.effects(t);
  }
  bounce(id, t) {
    const q = (t - (this.born[id] ?? -1e4)) / 620;
    if (q >= 1 || q < 0) return [1, 1];
    const w = Math.sin(q * Math.PI * 4) * (1 - q) * 0.09;
    return [1 + w, 1 - w];
  }
  badge({ cell, n }) {
    const g = this.g, [x, y] = this.at(cell), c = this.c;
    g.lineWidth = 3; g.setLineDash([8, 7]); g.strokeStyle = '#fff'; round(g, x - 1.5 * c + 2, y - 1.5 * c + 2, 3 * c - 4, 3 * c - 4, 14); g.stroke(); g.setLineDash([]);
    const r = Math.max(13, c * 0.29), bx = x + 1.5 * c - r * 0.8, by = y - 1.5 * c + r * 0.8;
    g.beginPath(); g.arc(bx, by, r, 0, 7); g.fillStyle = '#ff8426'; g.fill(); g.strokeStyle = '#fff'; g.stroke();
    g.fillStyle = '#fff'; g.font = `700 ${r * 1.35}px Fredoka, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n, bx, by + 1);
  }
  target() {
    const g = this.g, n = this.view.size, c = this.c, a = this.aim, s = n * c;
    const cells = this.tool === 'sprinkler' ? sprinklerCells(a, n) : this.tool === 'carrot' ? squeakCells(a, n) : [a];
    if (cells.length === 1) {                                      // stripes reach out past the finger
      g.fillStyle = 'rgba(255,255,255,.24)';
      g.fillRect(this.ox, this.oy + Math.floor(a / n) * c, s, c); g.fillRect(this.ox + (a % n) * c, this.oy, c, s);
    }
    for (const q of cells) {
      const x = this.ox + (q % n) * c, y = this.oy + Math.floor(q / n) * c;
      round(g, x + 2, y + 2, c - 4, c - 4, c * 0.26); g.fillStyle = 'rgba(255,255,255,.38)'; g.fill();
      g.lineWidth = 6; g.strokeStyle = '#4a263e'; g.stroke(); g.lineWidth = 3; g.strokeStyle = '#fff'; g.stroke();
    }
  }
  effects(t) { for (const f of this.fx) if (t >= f.t0) f.draw(clamp((t - f.t0) / f.len), this.g); }

  /* ---- things that happen ---- */
  async coverUp() {
    const n = this.view.size, now = performance.now(), fast = calm.matches ? 0.2 : 1;
    const at = Array.from({ length: n * n }, (_, i) => now + (Math.floor(i / n) * 55 + rnd(0, 260)) * fast);
    this.fall = { at, end: Math.max(...at) + 340 }; this.wake();
    await wait(Math.max(...at) - now + 380);
  }
  /** A balloon flies from (sx, sy) on screen to a square. */
  async fly(cell, from, colour) {
    const b = this.cv.getBoundingClientRect(), [x, y] = this.at(cell), sx = from[0] - b.left, sy = from[1] - b.top;
    const im = art[`yard/balloon_${colour}`], len = calm.matches ? 160 : 460, c = this.c, spin = rnd(-1, 1);
    this.add(len, (q, g) => {
      const px = sx + (x - sx) * q, high = Math.sin(q * Math.PI) * c * 2.2, py = sy + (y - sy) * q, s = c * (1.25 - 0.35 * q);
      g.fillStyle = `rgba(30,50,20,${0.28 * q})`; g.beginPath(); g.ellipse(px, py + c * 0.2, s * 0.34, s * 0.16, 0, 0, 7); g.fill();
      g.save(); g.translate(px, py - high); g.rotate(spin * q * 1.6 + Math.sin(q * 18) * 0.12); g.drawImage(im, -s * 0.4, -s * 0.5, s * 0.8, s); g.restore();
    });
    await wait(len);
  }
  splash(cell, big = false) {
    const [x, y] = this.at(cell), c = this.c, few = calm.matches, pal = this.view.pal;
    this.born[cell] = performance.now();
    this.add(420, (q, g) => { g.lineWidth = (1 - q) * c * 0.22; g.strokeStyle = `rgba(235,250,255,${0.9 * (1 - q)})`; g.beginPath(); g.ellipse(x, y, c * (0.25 + q * 0.85), c * (0.2 + q * 0.7), 0, 0, 7); g.stroke(); });
    if (few) return;
    for (let i = 0; i < (big ? 9 : 15); i++) {
      const a = rnd(0, 6.3), v = rnd(0.5, 1.6) * c, up = rnd(1.0, 2.3) * c, r = rnd(0.05, 0.13) * c;
      this.add(rnd(420, 640), (q, g) => {
        g.fillStyle = i % 3 ? '#8fdcff' : '#e9f9ff'; g.beginPath(); g.arc(x + Math.cos(a) * v * q, y + Math.sin(a) * v * 0.6 * q - up * 4 * q * (1 - q) * 0.5 + q * q * c * 0.3, r * (1 - q * 0.6), 0, 7); g.fill();
      });
    }
    const im = art[`yard/leaf_${pal}`], w = im.width / LEAVES;
    for (let i = 0; i < (big ? 5 : 9); i++) {
      const a = rnd(0, 6.3), v = rnd(0.7, 2.0) * c, up = rnd(0.8, 2.2) * c, s = rnd(0.32, 0.5) * c, k = Math.floor(rnd(0, LEAVES)), sp = rnd(-6, 6);
      this.add(rnd(620, 950), (q, g) => {
        g.save(); g.globalAlpha = Math.min(1, (1 - q) * 2.4); g.translate(x + Math.cos(a) * v * q, y + Math.sin(a) * v * 0.6 * q - up * 2.6 * q * (1 - q) + q * q * c * 0.5);
        g.rotate(sp * q); g.scale(1, Math.cos(q * 9 + i)); g.drawImage(im, k * w, 0, w, im.height, -s / 2, -s / 2, s, s); g.restore();
      });
    }
  }
  shout(cell, text, len = 1050) {
    const [cx, cy] = this.at(cell), c = this.c, size = Math.max(22, Math.min(34, c * 0.62)), W = this.cv.width / this.dpr;
    this.g.font = `700 ${size}px Fredoka, sans-serif`;
    const half = this.g.measureText(text).width / 2 + 10, x = Math.max(half, Math.min(W - half, cx)), y = Math.max(size, cy - c * 1.0);
    this.add(len, (q, g) => {
      const k = back(clamp(q * 5));
      g.save(); g.globalAlpha = Math.min(1, (1 - q) * 4); g.translate(x, y - q * c * 0.35); g.scale(k, k);
      g.font = `700 ${size}px Fredoka, sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
      g.lineWidth = 8; g.strokeStyle = '#4a263e'; g.strokeText(text, 0, 0); g.fillStyle = '#fff'; g.fillText(text, 0, 0); g.restore();
    });
  }
  scrub(id) {
    this.born[id] = performance.now(); this.wake();
    const d = this.view.side.dogs.find((q) => q.id === id), c = this.c;
    if (calm.matches) return;
    for (const cell of cellsOf(d, this.view.size)) for (let i = 0; i < 5; i++) {
      const [x, y] = this.at(cell), r = rnd(0.08, 0.22) * c, sway = rnd(-0.4, 0.4) * c, ox = rnd(-0.5, 0.5) * c, rise = rnd(1.2, 3) * c;
      this.add(rnd(900, 1700), (q, g) => {
        const px = x + ox + Math.sin(q * 6 + i) * sway, py = y - rise * q; g.globalAlpha = Math.min(1, (1 - q) * 3);
        g.fillStyle = 'rgba(214,243,255,.45)'; g.strokeStyle = 'rgba(255,255,255,.95)'; g.lineWidth = 2; g.beginPath(); g.arc(px, py, r, 0, 7); g.fill(); g.stroke();
        g.fillStyle = '#fff'; g.beginPath(); g.arc(px - r * 0.35, py - r * 0.35, r * 0.2, 0, 7); g.fill(); g.globalAlpha = 1;
      }, rnd(0, 300));
    }
  }
  /** At the end: the dogs nobody found jump out of the leaves. */
  async popOut(ids) {
    this.view.bare = new Set();
    for (const id of ids) {
      this.view.bare.add(id); this.born[id] = performance.now();
      const d = this.view.side.dogs.find((q) => q.id === id);
      cellsOf(d, this.view.size).forEach((c) => this.splash(c, true));
      this.wake(); await wait(420);
    }
  }
}

function round(g, x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
function blob(g, x, y, rx, ry, seed) {
  g.beginPath();
  for (let i = 0; i <= 24; i++) {
    const a = (i / 24) * Math.PI * 2, k = 1 + 0.10 * Math.sin(a * 3 + seed) + 0.06 * Math.sin(a * 5 + seed * 2);
    g.lineTo(x + Math.cos(a) * rx * k, y + Math.sin(a) * ry * k);
  }
  g.closePath();
}
