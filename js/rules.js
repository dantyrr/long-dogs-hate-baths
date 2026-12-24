// The whole game with no pictures: who is hiding where, what a throw does, whose turn it is.
// Everything in a match is plain data, so it can be saved and picked up again later.

export const DOGS = {
  limo: { name: 'Limo', n: 5 },
  noodle: { name: 'Noodle', n: 4 },
  waffles: { name: 'Waffles', n: 3 },
  pickle: { name: 'Pickle', n: 3 },
  bean: { name: 'Bean', n: 2 },
};
export const YARDS = {
  small: { name: 'Small yard', size: 6, dogs: ['noodle', 'waffles', 'bean'] },
  big: { name: 'Big yard', size: 8, dogs: ['limo', 'noodle', 'waffles', 'pickle', 'bean'] },
};
export const BALLOONS = 3;                 // per turn; finding a dog gives the balloon back
export const FINDS = ['duck', 'sock', 'bone', 'ball', 'snail', 'gnome'];
const FIND_SHARE = 0.3;                    // how many of the empty squares hide something silly

/* ---- hiding ---- */

// A dog is { id, x, y, v }: its left or top square, and whether it lies up-and-down.
// Lying sideways the nose is on the left; up-and-down the nose is at the bottom.
export function cellsOf(d, size) {
  return Array.from({ length: DOGS[d.id].n }, (_, k) => (d.v ? (d.y + k) * size + d.x : d.y * size + d.x + k));
}
export function partAt(d, cell, size) {
  const k = cellsOf(d, size).indexOf(cell), last = DOGS[d.id].n - 1;
  if (k < 0) return null;
  const fromNose = d.v ? last - k : k;
  return fromNose === 0 ? 'nose' : fromNose === last ? 'butt' : 'tummy';
}
export const dogAt = (dogs, cell, size) => dogs.find((d) => cellsOf(d, size).includes(cell));

export function fits(d, dogs, size) {
  const n = DOGS[d.id].n;
  if (d.x < 0 || d.y < 0 || d.x + (d.v ? 1 : n) > size || d.y + (d.v ? n : 1) > size) return false;
  const mine = new Set(cellsOf(d, size));
  return !dogs.some((o) => o.id !== d.id && cellsOf(o, size).some((c) => mine.has(c)));
}
/** The free spot closest to where the dog was dropped, or null if there is none this way round. */
export function nearestSpot(d, dogs, size) {
  let best = null, dist = Infinity;
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const q = (x - d.x) ** 2 + (y - d.y) ** 2, t = { ...d, x, y };
    if (q < dist && fits(t, dogs, size)) { best = t; dist = q; }
  }
  return best;
}
export function shuffleDogs(yard, rnd = Math.random) {
  const { size, dogs } = YARDS[yard], int = (n) => Math.floor(rnd() * n);
  for (;;) {
    const out = [];
    for (const id of dogs) {
      for (let tries = 0; tries < 80; tries++) {
        const d = { id, v: rnd() < 0.5, x: int(size), y: int(size) };
        if (fits(d, out, size)) { out.push(d); break; }
      }
    }
    if (out.length === dogs.length) return out;
  }
}

/* ---- a match ---- */

export function newMatch({ yard = 'big', names = ['Orange', 'Purple'], first = 0 } = {}, rnd = Math.random) {
  const side = () => ({ dogs: shuffleDogs(yard, rnd), hidden: false, open: [], finds: {}, sniffs: [] });
  return { yard, names, first, turn: first, balloons: BALLOONS, phase: 'hide', lastChance: false, winner: null,
    sides: [side(), side()], tools: [{ sprinkler: 1, carrot: 1 }, { sprinkler: 1, carrot: 1 }] };
}
export const sizeOf = (m) => YARDS[m.yard].size;

/** Player p is happy with their hiding spots. */
export function hideDogs(m, p, dogs, rnd = Math.random) {
  const s = m.sides[p], size = sizeOf(m);
  s.dogs = dogs; s.hidden = true; s.finds = {};
  for (let c = 0; c < size * size; c++) if (!dogAt(dogs, c, size) && rnd() < FIND_SHARE) s.finds[c] = FINDS[Math.floor(rnd() * FINDS.length)];
  if (m.sides.every((q) => q.hidden)) { m.phase = 'play'; m.turn = m.first; } else m.turn = 1 - p;
}

export const isFound = (m, p, d) => cellsOf(d, sizeOf(m)).every((c) => m.sides[p].open.includes(c));
export const dogsLeft = (m, p) => m.sides[p].dogs.filter((d) => !isFound(m, p, d));

function soak(m, cell) {
  const p = 1 - m.turn, side = m.sides[p], size = sizeOf(m);
  side.open.push(cell);
  const d = dogAt(side.dogs, cell, size);
  return { cell, dog: d ? d.id : null, part: d ? partAt(d, cell, size) : null, found: !!d && isFound(m, p, d), find: d ? null : side.finds[cell] || null };
}
const playable = (m, cell) => m.phase === 'play' && m.balloons > 0 && Number.isInteger(cell) && cell >= 0 && cell < sizeOf(m) ** 2;

/** Throw one balloon at the other yard. Returns what it uncovered, or null if that square is already soaked. */
export function toss(m, cell) {
  if (!playable(m, cell) || m.sides[1 - m.turn].open.includes(cell)) return null;
  const hit = soak(m, cell);
  if (!hit.dog) m.balloons--;
  return settle(m, [hit]);
}

export function sprinklerCells(cell, size) {
  const x = cell % size, y = Math.floor(cell / size);
  return [[0, 0], [0, -1], [-1, 0], [1, 0], [0, 1]].map(([a, b]) => [x + a, y + b]).filter(([a, b]) => a >= 0 && b >= 0 && a < size && b < size).map(([a, b]) => b * size + a);
}
/** Once a game: soaks a plus shape, and costs no balloon. */
export function sprinkle(m, cell) {
  if (!playable(m, cell) || !m.tools[m.turn].sprinkler) return null;
  const cells = sprinklerCells(cell, sizeOf(m)).filter((c) => !m.sides[1 - m.turn].open.includes(c));
  if (!cells.length) return null;
  m.tools[m.turn].sprinkler = 0;
  return settle(m, cells.map((c) => soak(m, c)));
}

export function squeakMiddle(cell, size) {
  const x = Math.min(size - 2, Math.max(1, cell % size)), y = Math.min(size - 2, Math.max(1, Math.floor(cell / size)));
  return y * size + x;
}
export function squeakCells(cell, size) {
  const mid = squeakMiddle(cell, size);
  return [-1, 0, 1].flatMap((b) => [-1, 0, 1].map((a) => mid + b * size + a));
}
/** Once a game: every dog still hiding in a 3 by 3 patch barks. */
export function squeak(m, cell) {
  if (!playable(m, cell) || !m.tools[m.turn].carrot) return null;
  const size = sizeOf(m), p = 1 - m.turn, side = m.sides[p], area = squeakCells(cell, size);
  const n = side.dogs.filter((d) => cellsOf(d, size).some((c) => area.includes(c) && !side.open.includes(c))).length;
  m.tools[m.turn].carrot = 0;
  const sniff = { cell: squeakMiddle(cell, size), n };
  side.sniffs.push(sniff);
  return sniff;
}

function settle(m, hits) {
  const all = dogsLeft(m, 1 - m.turn).length === 0;
  if (all && m.turn === m.first) { m.lastChance = true; m.balloons = 0; }       // the other player still gets their turn
  else if (all) { m.phase = 'over'; m.winner = m.lastChance ? 'tie' : m.turn; }
  else if (m.balloons < 1 && m.lastChance) { m.phase = 'over'; m.winner = m.first; }
  return { hits, over: m.phase === 'over', turnDone: m.phase !== 'over' && m.balloons < 1 };
}

/** Hand the phone over. */
export function nextTurn(m) {
  if (m.phase !== 'play' || m.balloons > 0) return false;
  m.turn = 1 - m.turn; m.balloons = BALLOONS;
  return true;
}
