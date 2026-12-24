import test from 'node:test';
import assert from 'node:assert/strict';
import * as R from '../js/rules.js';

// Same numbers every run.
const seeded = (s) => () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
const at = (id, x, y, v = false) => ({ id, x, y, v });
const SPOTS = [at('noodle', 0, 0), at('waffles', 5, 1, true), at('bean', 2, 5)];      // small yard, 6 x 6

function ready(first = 0) {
  const m = R.newMatch({ yard: 'small', names: ['A', 'B'], first }, seeded(5));
  R.hideDogs(m, first, SPOTS.map((d) => ({ ...d })), seeded(1));
  R.hideDogs(m, 1 - first, SPOTS.map((d) => ({ ...d })), seeded(2));
  return m;
}
const EMPTY = [6, 7, 8, 9, 12, 13, 14, 15, 18, 19, 20, 21, 24, 25];
const ALL = SPOTS.flatMap((d) => R.cellsOf(d, 6));
// Tosses at each square in turn, topping up the balloons so one player can keep going.
const tossAll = (m, cells) => cells.map((c) => { m.balloons = R.BALLOONS; return R.toss(m, c); });
const missOut = (m) => { while (m.balloons) R.toss(m, EMPTY.find((c) => !m.sides[1 - m.turn].open.includes(c))); };

test('shuffled dogs always fit without overlapping', () => {
  const r = seeded(9);
  for (const yard of ['small', 'big']) for (let i = 0; i < 400; i++) {
    const { size, dogs } = R.YARDS[yard], got = R.shuffleDogs(yard, r);
    assert.deepEqual(got.map((d) => d.id), dogs);
    const cells = got.flatMap((d) => R.cellsOf(d, size));
    assert.equal(new Set(cells).size, cells.length);
    assert.ok(cells.every((c) => c >= 0 && c < size * size));
    assert.ok(got.every((d) => R.fits(d, got, size)));
  }
});

test('nose, tummy and butt are where the picture shows them', () => {
  assert.deepEqual(R.cellsOf(at('waffles', 1, 2), 6).map((c) => R.partAt(at('waffles', 1, 2), c, 6)), ['nose', 'tummy', 'butt']);
  assert.deepEqual(R.cellsOf(at('waffles', 1, 2, true), 6).map((c) => R.partAt(at('waffles', 1, 2, true), c, 6)), ['butt', 'tummy', 'nose']);
  assert.equal(R.partAt(at('bean', 0, 0), 30, 6), null);
});

test('a dropped dog slides to the nearest free spot', () => {
  const size = 6, d = R.nearestSpot(at('bean', 1, 0), SPOTS, size);
  assert.ok(R.fits(d, SPOTS, size)); assert.equal(d.y, 1);
  assert.deepEqual(R.nearestSpot(at('noodle', 9, 9), [], size), at('noodle', 2, 5));
});

test('both players hide, then the first player throws', () => {
  const m = R.newMatch({ yard: 'small', first: 1 }, seeded(3));
  assert.equal(m.turn, 1); assert.equal(R.toss(m, 0), null);
  R.hideDogs(m, 1, SPOTS); assert.equal(m.phase, 'hide'); assert.equal(m.turn, 0);
  R.hideDogs(m, 0, SPOTS); assert.equal(m.phase, 'play'); assert.equal(m.turn, 1);
  for (const s of m.sides) assert.ok(Object.keys(s.finds).every((c) => !ALL.includes(+c)));
});

test('every throw uses a balloon, hit or miss, and three end the turn', () => {
  const m = ready();
  assert.equal(R.toss(m, 0).hits[0].part, 'nose'); assert.equal(m.balloons, 2, 'a hit uses one');
  assert.equal(R.toss(m, 0), null, 'same square twice'); assert.equal(m.balloons, 2, 'a repeat does not');
  assert.equal(R.nextTurn(m), false, 'cannot pass early');
  assert.equal(R.toss(m, 6).turnDone, false); assert.equal(m.balloons, 1, 'so does a miss');
  assert.equal(R.toss(m, 1).turnDone, true, 'a hit with the last balloon still ends the turn');
  assert.equal(R.toss(m, 9), null, 'no balloons left');
  assert.equal(R.sprinkle(m, 9), null); assert.equal(R.squeak(m, 9), null);
  assert.ok(R.nextTurn(m)); assert.equal(m.turn, 1); assert.equal(m.balloons, 3);
  assert.deepEqual(m.sides[0].open, [], "the other yard hasn't been touched");
});

test('a dog is found on its last square', () => {
  const m = ready();
  const got = tossAll(m, R.cellsOf(SPOTS[0], 6)).map((r) => r.hits[0]);
  assert.deepEqual(got.map((h) => h.found), [false, false, false, true]);
  assert.equal(R.dogsLeft(m, 1).length, 2);
});

test('the sprinkler soaks a plus, once, for free', () => {
  const m = ready(), r = R.sprinkle(m, 0);
  assert.deepEqual(r.hits.map((h) => h.cell).sort((a, b) => a - b), [0, 1, 6]);
  assert.equal(m.balloons, 3); assert.equal(R.sprinkle(m, 20), null);
  assert.equal(R.sprinklerCells(14, 6).length, 5);
});

test('the squeaky carrot counts dogs still hiding nearby', () => {
  const m = ready();
  assert.deepEqual(R.squeak(m, 0), { cell: 7, n: 1 }); assert.equal(R.squeak(m, 0), null);
  const k = ready(); tossAll(k, [0, 1, 2]); k.balloons = 1;
  assert.equal(R.squeak(k, 0).n, 0, 'only soaked bits of Noodle are in that patch');
});

test('if the first player finishes, the second gets a last chance', () => {
  const lose = ready(), r = tossAll(lose, ALL).at(-1);
  assert.equal(r.over, false); assert.equal(r.turnDone, true); assert.equal(lose.lastChance, true);
  R.nextTurn(lose); missOut(lose); assert.equal(lose.winner, 0);

  const tie = ready(); tossAll(tie, ALL); R.nextTurn(tie); tossAll(tie, ALL);
  assert.equal(tie.phase, 'over'); assert.equal(tie.winner, 'tie');
});

test('if the second player finishes first they win straight away', () => {
  const m = ready(1); missOut(m); R.nextTurn(m); tossAll(m, ALL);
  assert.equal(m.winner, 0); assert.equal(R.toss(m, 6), null);
});

test('random games always finish, survive saving, and stay short', () => {
  const r = seeded(77), turns = [];
  for (let g = 0; g < 300; g++) {
    let m = R.newMatch({ yard: g % 2 ? 'big' : 'small', first: g % 3 === 0 ? 1 : 0 }, r), n = 0;
    while (m.phase === 'hide') R.hideDogs(m, m.turn, m.sides[m.turn].dogs, r);
    while (m.phase === 'play') {
      const left = [...Array(R.sizeOf(m) ** 2).keys()].filter((c) => !m.sides[1 - m.turn].open.includes(c));
      const pick = () => left[Math.floor(r() * left.length)];
      if (r() < 0.05) R.squeak(m, pick());
      const out = (r() < 0.05 && R.sprinkle(m, pick())) || R.toss(m, pick());
      m = JSON.parse(JSON.stringify(m));
      if (out && out.turnDone) { R.nextTurn(m); n++; }
      assert.ok(n < 80);
    }
    const lost = (p) => R.dogsLeft(m, p).length === 0;
    if (m.winner === 'tie') assert.ok(lost(0) && lost(1)); else assert.ok(lost(1 - m.winner) && !lost(m.winner));
    turns.push(n);
  }
  assert.ok(turns.length === 300);
});
