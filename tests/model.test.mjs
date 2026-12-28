import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Eye, electrodes } from '../docs/js/model.js';
const read = f => JSON.parse(readFileSync(new URL(f, import.meta.url)));
const data = read('../docs/data.json'), gold = read('./golden.json');

for (const k of [1, 2, 3, 4]) test(`eye ${k}: browser model gives the same pictures as the Python model`, () => {
  const eye = new Eye(data.eyes[k]);
  gold.patterns.forEach((p, i) => {
    const pic = eye.see(p.map(v => v));
    gold.pictures[k][i].forEach((v, j) => assert.ok(Math.abs(v - pic[j * gold.every]) < 2e-3, `${i},${j}: ${v} vs ${pic[j * gold.every]}`));
  });
});
test('electrodes sit 575 um apart', () => {
  const e = electrodes(data.eyes[1]);
  assert.equal(e.length, 60);
  assert.ok(Math.abs(Math.hypot(e[0][0] - e[1][0], e[0][1] - e[1][1]) - 575) < 1e-6);
  assert.ok(Math.abs(Math.hypot(e[0][0] - e[10][0], e[0][1] - e[10][1]) - 575) < 1e-6);
});
test('every alphabet has 26 different symbols', () => {
  for (const [n, s] of Object.entries(data.sets)) {
    assert.equal(s.length, 26, n); assert.equal(new Set(s.map(String)).size, 26, n);
  }
});
test('designed symbols use 4 to 14 electrodes', () => {
  for (const [n, s] of Object.entries(data.sets)) if (n !== 'latin' && n !== 'braille')
    s.forEach(g => { const c = g.reduce((a, b) => a + b, 0); assert.ok(c >= 4 && c <= 14, n); });
});
test('the shared set keeps at least 90% in the main result and in every check', () => {
  assert.ok(data.main.mean_kept.shared >= 0.9);
  for (const [n, c] of Object.entries(data.checks)) assert.ok(c.mean_kept.shared >= 0.9, n);
});
test('the alphabet table matches the alphabet on the page', () => {
  const rows = readFileSync(new URL('../docs/alphabet.csv', import.meta.url), 'utf8').trim().split('\n').slice(1);
  assert.equal(rows.length, 26);
  rows.forEach((r, i) => {
    const [c, on, n] = r.split(','), g = data.sets.shared[i], want = g.flatMap((v, e) => v ? ['ABCDEF'[Math.floor(e / 10)] + (e % 10 + 1)] : []);
    assert.equal(c, data.letters[i]); assert.deepEqual(on.split(' '), want); assert.equal(+n, want.length);
  });
});
