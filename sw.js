// The first visit saves the whole game, so it plays offline from then on.
// After that: fresh from the network when there is one, from the saved copy when there isn't.
const CACHE = 'long-dogs-hate-baths';
const each = (dir, names) => names.split(' ').map((n) => `assets/${dir}${n}.webp`);
const FILES = [
  './', 'index.html', 'manifest.webmanifest', 'css/style.css',
  'js/audio.js', 'js/board.js', 'js/main.js', 'js/rules.js', 'js/store.js',
  'assets/fredoka.woff2', 'assets/icon-192.png', 'assets/icon-512.png',
  ...each('', 'bath lawn logo nopeek_limo nopeek_pickle title tool_carrot tool_sprinkler'),
  ...each('yard/', 'balloon_orange balloon_plum leaf_orange leaf_plum pile_orange_0 pile_orange_1 pile_orange_2 pile_orange_3 pile_plum_0 pile_plum_1 pile_plum_2 pile_plum_3'),
  ...each('yard/', 'find_ball find_bone find_duck find_gnome find_snail find_sock'),
  ...['bean', 'limo', 'noodle', 'pickle', 'waffles'].flatMap((d) => each(`dogs/${d}_`, 'h_bath h_caught h_hide shape v_bath v_caught v_hide')),
];
// If any file fails to download, the install fails too and the browser tries again on the next visit.
self.addEventListener('install', (e) => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES))); });
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(fetch(e.request).then((r) => {
    if (r.ok) { const copy = r.clone(); e.waitUntil(caches.open(CACHE).then((c) => c.put(e.request, copy))); }
    return r;
  }).catch(async () => (await caches.match(e.request, { ignoreSearch: true })) || Response.error()));
});
