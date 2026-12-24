import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

test('every file the game uses is saved for offline play', () => {
  const root = new URL('../', import.meta.url);
  const listed = new Function('self', `${readFileSync(new URL('sw.js', root), 'utf8')}; return FILES;`)({ addEventListener() {} });
  const walk = (dir) => readdirSync(new URL(dir, root), { withFileTypes: true })
    .flatMap((f) => (f.isDirectory() ? walk(`${dir}${f.name}/`) : [dir + f.name]));
  const real = ['./', 'index.html', 'manifest.webmanifest', ...['css/', 'js/', 'assets/'].flatMap(walk)].filter((f) => !f.endsWith('.txt'));
  assert.deepEqual([...listed].sort(), real.sort());
});
