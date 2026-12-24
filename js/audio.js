// Every sound is made here with Web Audio, so there is nothing to download.
let ctx = null, out = null, tunes = null, on = true, timer = 0, nextBeat = 0, beat = 0, fuzz = null;

export function setSound(v) { on = v; if (out) out.gain.setTargetAtTime(v ? 0.8 : 0, ctx.currentTime, 0.05); }

/** Call from a tap: phones only allow sound after one. */
export function wake() {
  try {
    if (!ctx) {
      ctx = new (window.AudioContext || window.webkitAudioContext)();
      const squash = ctx.createDynamicsCompressor(); squash.connect(ctx.destination);
      out = ctx.createGain(); out.gain.value = on ? 0.8 : 0; out.connect(squash);
      tunes = ctx.createGain(); tunes.gain.value = 0.30; tunes.connect(out);
      fuzz = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
      const d = fuzz.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (ctx.state === 'suspended') ctx.resume();
    if (!timer) { nextBeat = ctx.currentTime + 0.1; timer = setInterval(music, 90); }
  } catch { ctx = null; }
}
document.addEventListener('visibilitychange', () => { if (ctx) document.hidden ? ctx.suspend() : ctx.resume(); });

function tone(f, { at = 0, len = 0.2, type = 'sine', vol = 0.3, to = 0, bus = out, attack = 0.005 } = {}) {
  if (!ctx) return;
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + len);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(g).connect(bus); o.start(t); o.stop(t + len + 0.05);
}
function hiss({ at = 0, len = 0.3, vol = 0.3, from = 1200, to = 400, q = 1, type = 'bandpass', attack = 0.01 } = {}) {
  if (!ctx) return;
  const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = fuzz; s.loop = true; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + len);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  s.connect(f).connect(g).connect(out); s.start(t, Math.random()); s.stop(t + len + 0.05);
}
/** One woof. Long dogs have deep voices, short dogs yap: size 2 to 5. */
function woof(size = 3, at = 0) {
  if (!ctx) return;
  const t = ctx.currentTime + at, base = 720 / size, o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain(), len = 0.12 + size * 0.014;
  o.type = 'sawtooth'; o.frequency.setValueAtTime(base * 0.8, t); o.frequency.linearRampToValueAtTime(base * 1.35, t + len * 0.3); o.frequency.exponentialRampToValueAtTime(base * 0.55, t + len);
  f.type = 'bandpass'; f.Q.value = 1.6; f.frequency.setValueAtTime(500, t); f.frequency.linearRampToValueAtTime(1500, t + len * 0.35); f.frequency.exponentialRampToValueAtTime(420, t + len);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.95, t + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(f).connect(g).connect(out); o.start(t); o.stop(t + len + 0.03);
  hiss({ at, len: 0.07, from: 1300, to: 600, vol: 0.2 });
}

export const sfx = {
  tap: () => tone(520, { len: 0.09, to: 760, vol: 0.16 }),
  lift: () => tone(330, { len: 0.12, to: 520, type: 'triangle', vol: 0.2 }),
  drop: () => { tone(300, { len: 0.12, to: 150, vol: 0.35 }); hiss({ len: 0.09, from: 900, to: 400, vol: 0.12 }); },
  leaves: () => { for (let i = 0; i < 9; i++) hiss({ at: i * 0.075, len: 0.16, from: 3800 - i * 140, to: 2200, vol: 0.13, q: 0.7 }); },
  throw: () => { hiss({ len: 0.42, from: 500, to: 1900, vol: 0.2, q: 1.4 }); tone(300, { len: 0.4, to: 760, vol: 0.09 }); },
  splash: () => { hiss({ len: 0.5, from: 2400, to: 300, vol: 0.5, q: 0.5, type: 'lowpass' }); for (let i = 0; i < 5; i++) tone(480 + Math.random() * 600, { at: 0.08 + i * 0.055, len: 0.07, to: 1300, vol: 0.08 }); },
  woof, hit: (size) => { woof(size, 0.08); woof(size, 0.29); },
  found: () => { [523, 659, 784, 1047, 1319].forEach((f, i) => tone(f, { at: 0.15 + i * 0.075, len: 0.3, type: 'triangle', vol: 0.24 })); for (let i = 0; i < 10; i++) tone(700 + Math.random() * 1100, { at: 0.4 + i * 0.07, len: 0.06, to: 2100, vol: 0.05 }); },
  sprinkler: () => { for (let i = 0; i < 7; i++) hiss({ at: i * 0.09, len: 0.07, from: 5200, to: 3000, vol: 0.22 }); },
  squeak: () => { tone(820, { len: 0.16, to: 1750, type: 'triangle', vol: 0.3 }); tone(1650, { at: 0.17, len: 0.15, to: 880, type: 'triangle', vol: 0.26 }); },
  nope: () => { tone(220, { len: 0.14, type: 'triangle' }); tone(175, { at: 0.11, len: 0.2, type: 'triangle' }); },
  pass: () => { tone(392, { len: 0.14, type: 'triangle' }); tone(587, { at: 0.08, len: 0.2, type: 'triangle' }); },
  win: () => [523, 659, 784, 1047, 784, 1047, 1319].forEach((f, i) => tone(f, { at: i * 0.12, len: 0.4, type: 'triangle', vol: 0.26 })),
};

// A waddling tune: plucky bass on the beat, a whistle that wanders over the top.
const BASS = [43, 50, 48, 43], CHORD = [[59, 62, 67], [57, 62, 66], [60, 64, 67], [59, 62, 67]];
const WHISTLE = [79, 0, 83, 81, 79, 0, 74, 0, 78, 0, 81, 79, 78, 0, 74, 0, 76, 0, 79, 84, 83, 81, 79, 0, 79, 83, 81, 78, 79, 0, 0, 0];
const hz = (m) => 440 * 2 ** ((m - 69) / 12);
function music() {
  if (!ctx || ctx.state !== 'running' || !on) { if (ctx) nextBeat = Math.max(nextBeat, ctx.currentTime + 0.1); return; }
  while (nextBeat < ctx.currentTime + 0.3) {
    const at = nextBeat - ctx.currentTime, i = beat % 8, bar = Math.floor(beat / 8), k = bar % 4;
    if (i % 4 === 0) tone(hz(BASS[k] + (i ? 7 : 0)), { at, len: 0.34, type: 'triangle', vol: 0.42, bus: tunes });
    if (i % 4 === 2) CHORD[k].forEach((m) => tone(hz(m), { at, len: 0.13, type: 'triangle', vol: 0.12, bus: tunes }));
    const n = WHISTLE[beat % 32];
    if (n && Math.floor(bar / 4) % 3 !== 2) tone(hz(n), { at, len: 0.24, vol: 0.15, bus: tunes, attack: 0.02 });
    beat++; nextBeat += i % 2 ? 0.17 : 0.23;                 // a little swing
  }
}
