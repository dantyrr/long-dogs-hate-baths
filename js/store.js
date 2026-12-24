// Names, wins, sound and the game in progress, kept on this device only.
const KEY = 'long-dogs-hate-baths:v1';
const fresh = () => ({ names: ['', ''], yard: 'big', wins: {}, sound: true, first: 0, match: null });

function load() {
  try { return { ...fresh(), ...JSON.parse(localStorage.getItem(KEY)) }; } catch { return fresh(); }
}
export const store = load();
export function save() { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch { /* storage is blocked: play on without it */ } }
