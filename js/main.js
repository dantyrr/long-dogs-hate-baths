// Screens and turn flow. The rules live in rules.js and the pictures in board.js.
import { DOGS, YARDS, BALLOONS, newMatch, hideDogs, shuffleDogs, nearestSpot, toss, sprinkle, squeak, nextTurn, dogsLeft, isFound, sizeOf } from './rules.js';
import { Board, loadArt } from './board.js';
import { sfx, wake, setSound } from './audio.js';
import { store, save } from './store.js';

const $ = (id) => document.getElementById(id);
const TEAM = ['orange', 'plum'], FALLBACK = ['Orange', 'Purple'];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const board = new Board($('yard'), $('slot'));
const name = (p) => store.match.names[p];
const s = (who) => `${who}’s`;
const list = (a) => (a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`);
const pick = (a) => a[Math.floor(Math.random() * a.length)];

const PARTS = { nose: ['A nose!', 'Boop! A nose!', 'Found a nose!'], tummy: ['A tummy!', 'A long tummy!', 'Tummy tickle!'], butt: ['A butt!', 'Ha! A butt!', 'It’s a butt!'] };
const CLUE = { nose: 'You found a nose! Where’s the rest?', tummy: 'That’s a tummy. Which way does it go?', butt: 'That’s a butt! Follow it to the nose.' };
const LOST = { duck: 'Just a rubber duck.', sock: 'Ew, a stinky sock.', bone: 'A bone! But no dog.', ball: 'Somebody’s lost ball.', snail: 'A snail. Sorry, snail!', gnome: 'A gnome. He looks cross.' };
const MISS = ['Only wet leaves.', 'No dogs there.', 'Splash! Nobody home.', 'Just a puddle.'];

/* ---- screens ---- */
function screen(id) {
  for (const l of document.querySelectorAll('.layer')) l.hidden = l.id !== id;
  if (id === 'game') board.layout();
}
function home() {
  const m = store.match, on = !!m && m.phase !== 'over';
  $('resume').hidden = !on; $('new').textContent = on ? 'New game' : 'Play';
  $('new').className = on ? 'btn white' : 'btn big';
  on ? $('how').before($('new')) : $('resume').after($('new'));       // beside the small buttons when there is a game to go back to
  screen('title');
}
function setup() {
  store.names.forEach((n, p) => { $(`name${p}`).value = n; showWins(p); });
  $(`yard-${store.yard}`).checked = true;
  screen('setup');
}
const typed = (p) => $(`name${p}`).value.trim();
const winsOf = (n) => store.wins[n.toLowerCase()] || 0;
function showWins(p) { const w = typed(p) ? winsOf(typed(p)) : 0; $(`wins${p}`).textContent = w ? `${w} ${w === 1 ? 'win' : 'wins'}` : ''; }

function start() {
  store.match = newMatch({ yard: store.yard, first: store.first, names: store.names.map((n, p) => n || FALLBACK[p]) });
  save(); passTo();
}

/* ---- pass the phone ---- */
function passTo() {
  const m = store.match, p = m.turn, hiding = m.phase === 'hide', other = name(1 - p);
  $('pass').className = `layer ${TEAM[p]}`;
  $('passpic').src = hiding ? `assets/nopeek_${p ? 'limo' : 'pickle'}.webp` : `assets/yard/balloon_${TEAM[p]}.webp`;
  $('passto').textContent = `Pass the phone to ${name(p)}`;
  $('passwhy').textContent = hiding ? `Time to hide your dogs. No peeking, ${other}!`
    : m.lastChance ? `${other} found all your dogs! This is your last chance to find the rest.`
      : `Your turn to throw. ${count(dogsLeft(m, 1 - p).length)} still hiding in ${s(other)} yard.`;
  $('ready').textContent = `I’m ${name(p)}`;
  screen('pass'); sfx.pass();
}
const count = (n) => `${n} ${n === 1 ? 'dog' : 'dogs'}`;
$('ready').onclick = () => { sfx.tap(); store.match.phase === 'hide' ? hideScreen() : throwScreen(); };

/* ---- the yard ---- */
let draft = null, tool = null;
function yardScreen(mode, owner) {
  const m = store.match;
  $('game').dataset.mode = mode;
  $('whose').textContent = `${s(name(owner))} yard`; $('whose').className = TEAM[owner];
  $('hidebar').hidden = mode !== 'hide'; $('throwbar').hidden = mode !== 'throw'; $('onward').hidden = true;
  setTool(null); board.locked = false;
  screen('game');
  board.show({ m, p: owner, mode, dogs: draft });
}
const say = (t) => { $('msg').textContent = t; };

function hideScreen() {
  const m = store.match, p = m.turn;
  draft = m.sides[p].dogs.map((d) => ({ ...d }));
  yardScreen('hide', p);
  say('Drag a dog to move it. Tap a dog to turn it.');
}
function place(d) { draft = draft.map((o) => (o.id === d.id ? d : o)); board.view.dogs = draft; board.born[d.id] = performance.now(); board.wake(); }
board.onplace = (d, x, y, v) => nearestSpot({ ...d, x, y, v }, draft, board.view.size);
board.ondrop = (d, spot, tapped) => {
  wake();
  if (spot) { place(spot); sfx.drop(); return; }
  if (!tapped) return;
  const n = DOGS[d.id].n, mid = Math.floor(n / 2), turned = board.onplace(d, d.x + (d.v ? -mid : mid), d.y + (d.v ? mid : -mid), !d.v);
  if (turned) { place(turned); sfx.lift(); } else sfx.nope();
};
$('shuffle').onclick = () => { draft = shuffleDogs(store.match.yard); board.view.dogs = draft; draft.forEach((d) => { board.born[d.id] = performance.now(); }); board.wake(); sfx.lift(); };
$('cover').onclick = async () => {
  if (board.locked) return;
  board.locked = true; $('hidebar').hidden = true;
  say('Shhh…'); sfx.leaves();
  await board.coverUp(); await wait(350);
  const m = store.match;
  if (!live(m)) return;
  hideDogs(m, m.turn, draft); draft = null;
  save(); passTo();
};
/** False once the player has gone home or started another game while something was still moving. */
const live = (m) => m === store.match && !$('game').hidden;

function throwScreen() {
  const m = store.match;
  yardScreen('throw', 1 - m.turn);
  tray(); kit();
  say(m.lastChance ? 'Last chance! Find every dog that’s left.' : `${name(m.turn)}, find the dogs!`);
}
function tray() {
  const m = store.match, p = 1 - m.turn;
  $('tray').innerHTML = m.sides[p].dogs.map((d) => { const f = isFound(m, p, d); return `<i style="--n:${DOGS[d.id].n}"${f ? ' class="found"' : ''}><img src="assets/dogs/${d.id}_${f ? 'h_bath' : 'shape'}.webp" alt="${DOGS[d.id].name}: ${f ? 'found' : 'hiding'}"></i>`; }).join('');
}
function kit() {
  const m = store.match, box = $('balloons');
  if (box.dataset.team !== TEAM[m.turn]) { box.dataset.team = TEAM[m.turn]; box.innerHTML = `<img src="assets/yard/balloon_${TEAM[m.turn]}.webp" alt="">`.repeat(BALLOONS); }
  [...box.children].forEach((b, i) => b.classList.toggle('gone', i >= m.balloons));
  box.setAttribute('aria-label', `${m.balloons} balloons left`);
  for (const t of ['sprinkler', 'carrot']) $(t).disabled = !m.tools[m.turn][t];
}
function setTool(t) {
  tool = t; board.tool = t;
  for (const k of ['sprinkler', 'carrot']) $(k).setAttribute('aria-pressed', String(k === t));
}
for (const t of ['sprinkler', 'carrot']) $(t).onclick = () => {
  if (board.locked) return;
  sfx.tap(); setTool(tool === t ? null : t);
  say(tool === 'sprinkler' ? 'Pick a square. It soaks that one and the 4 around it.' : tool === 'carrot' ? 'Pick a spot. Every dog hiding close by will bark.' : 'Back to balloons.');
};

board.onthrow = async (cell) => {
  const m = store.match, side = m.sides[1 - m.turn], used = tool;
  wake();
  if (!used && side.open.includes(cell)) { sfx.nope(); say('That spot’s already soaked. Pick another!'); return; }
  const trial = structuredClone(m);                      // the screen keeps showing m until the balloon lands
  const r = used === 'carrot' ? squeak(trial, cell) : used === 'sprinkler' ? sprinkle(trial, cell) : toss(trial, cell);
  if (!r) { sfx.nope(); say('Everything there is already soaked. Pick another!'); return; }
  board.locked = true; setTool(null);
  store.match = trial;
  if (r.over) {                                          // whoever went second starts the next game
    store.first = 1 - trial.first;
    if (trial.winner !== 'tie') { const k = name(trial.winner).toLowerCase(); store.wins[k] = winsOf(k) + 1; }
  }
  save();                                                // closing the game mid-throw can't undo a throw
  const land = () => { board.view.m = trial; board.view.side = trial.sides[board.view.p]; };
  const busy = () => live(trial);

  if (used === 'carrot') {
    sfx.squeak(); board.shout(r.cell, 'Squeak!', 700); await wait(650);
    if (!busy()) return;
    land(); kit(); board.wake();
    for (let i = 0; i < r.n; i++) sfx.woof(3 + (i % 3), i * 0.34);
    board.shout(r.cell, r.n ? pick(['Woof!', 'Arf!']) : '…');
    say(r.n ? `${count(r.n)} barked in there!` : 'Not a sound. No dogs hiding in there.');
    board.locked = false; return;
  }

  if (used === 'sprinkler') { sfx.sprinkler(); say('Tss tss tss tss…'); await wait(500); } else {
    const icons = [...$('balloons').children], b = icons[m.balloons - 1].getBoundingClientRect();
    icons[m.balloons - 1].classList.add('gone'); sfx.throw();
    await board.fly(cell, [b.left + b.width / 2, b.top], TEAM[m.turn]);
  }
  if (!busy()) return;
  land(); kit(); sfx.splash();
  r.hits.forEach((h) => board.splash(h.cell, r.hits.length > 1));
  navigator.vibrate?.(r.hits.some((h) => h.dog) ? [30, 40, 30] : 15);

  const dogs = r.hits.filter((h) => h.dog), found = r.hits.filter((h) => h.found).map((h) => h.dog);
  if (dogs.length) {
    const h = dogs.at(-1); sfx.hit(DOGS[h.dog].n);
    if (!found.length) board.shout(h.cell, pick(PARTS[h.part]));
    say(dogs.length > 1 ? `The sprinkler got ${dogs.length} bits of dog!` : CLUE[h.part]);
  } else { const f = r.hits.find((h) => h.find); say(f ? LOST[f.find] : pick(MISS)); }

  for (const id of found) {
    await wait(260); if (!busy()) return;
    board.scrub(id); tray(); sfx.found();
    const d = board.view.side.dogs.find((q) => q.id === id);
    board.shout((d.y + (d.v ? 1 : 0)) * sizeOf(trial) + d.x + (d.v ? 0 : Math.floor(DOGS[id].n / 2)), `${DOGS[id].name}!`, 1500);
    say(`You found ${DOGS[id].name}! Into the bath!`);
  }
  await wait(found.length ? 1500 : r.turnDone || r.over ? 1150 : 260);
  if (!busy()) return;
  if (r.over) return ending();
  if (r.turnDone) { nextTurn(trial); save(); return passTo(); }
  board.locked = false;
};

/* ---- the end ---- */
async function ending() {
  const m = store.match, w = m.winner;
  if (w === 'tie') return results();
  yardScreen('show', w); board.locked = true;
  const free = dogsLeft(m, w).map((d) => d.id);
  say(`${count(free.length)} got away in ${s(name(w))} yard!`);
  await wait(500); if (!live(m)) return;
  sfx.leaves(); free.forEach((id, i) => sfx.woof(DOGS[id].n, 0.2 + i * 0.42));
  await board.popOut(free); if (!live(m)) return;
  $('onward').textContent = 'Bath time!'; $('onward').hidden = false;
}
function results() {
  const m = store.match, w = m.winner, tie = w === 'tie';
  $('won').textContent = tie ? 'It’s a tie!' : `${name(w)} wins!`;
  $('wonwhy').textContent = tie ? 'Everybody found everybody, so everybody gets a bath.'
    : `${s(name(1 - w))} dogs are all in the bath. ${list(dogsLeft(m, w).map((d) => DOGS[d.id].name))} stayed stinky.`;
  $('tally').replaceChildren(...[0, 1].map((p) => { const d = document.createElement('div'), b = document.createElement('b'); d.className = TEAM[p]; b.textContent = winsOf(name(p)); d.append(name(p), b); return d; }));
  screen('result'); sfx.win();
}
$('onward').onclick = () => { sfx.tap(); results(); };
$('again').onclick = () => { sfx.tap(); start(); };

/* ---- menus ---- */
function resume() { const m = store.match; if (m.phase === 'play' && m.balloons < 1) { nextTurn(m); save(); } passTo(); }
$('resume').onclick = () => { sfx.tap(); resume(); };
$('new').onclick = () => { sfx.tap(); setup(); };
$('how').onclick = () => { sfx.tap(); screen('howto'); $('howto').scrollTop = 0; };
$('home').onclick = () => { sfx.tap(); home(); };
for (const b of document.querySelectorAll('[data-home]')) b.onclick = () => { sfx.tap(); home(); };
for (const p of [0, 1]) $(`name${p}`).oninput = () => showWins(p);
$('setupform').onsubmit = (e) => {
  e.preventDefault(); document.activeElement?.blur(); sfx.tap();
  store.names = [typed(0), typed(1)];
  const same = (store.names[0] || FALLBACK[0]).toLowerCase() === (store.names[1] || FALLBACK[1]).toLowerCase();
  if (same) store.names[1] += ' 2';
  store.yard = new FormData(e.target).get('yard') in YARDS ? new FormData(e.target).get('yard') : 'big';
  start();
};
function soundIcon() {
  const w = store.sound ? '<path d="M16 9a4 4 0 010 6M18.5 6.5a8 8 0 010 11"/>' : '<path d="M16.5 9.5l5 5M21.5 9.5l-5 5"/>';
  for (const b of document.querySelectorAll('.snd')) { b.innerHTML = `<svg viewBox="0 0 24 24"><path d="M4 9.5v5h3.5L12 19V5L7.5 9.5z"/>${w}</svg>`; b.setAttribute('aria-pressed', String(store.sound)); }
}
for (const b of document.querySelectorAll('.snd')) b.onclick = () => { store.sound = !store.sound; save(); setSound(store.sound); soundIcon(); sfx.tap(); };
addEventListener('pointerdown', wake, true);
document.addEventListener('contextmenu', (e) => { if (e.target.tagName !== 'INPUT') e.preventDefault(); });

/* ---- go ---- */
setSound(store.sound); soundIcon();
loadArt((k) => { document.querySelector('#loading i').style.width = `${5 + 95 * k}%`; })
  .then(() => document.fonts.load('700 20px Fredoka')).catch(() => { $('loading').lastChild.textContent = 'Some pictures didn’t load. Check the internet and open the game again.'; throw new Error('art'); })
  .then(() => { $('loading').hidden = true; $('buttons').hidden = false; home(); });
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
