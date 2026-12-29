// Runs the page's own alphabet maker for the 96 made-up users in results/broken.json,
// always without the eye it will be tested on. science/maker.py scores the sets.
import { readFileSync, writeFileSync } from 'node:fs';
import { makeAlphabet, unpack } from '../docs/js/make.js';
import { Eye } from '../docs/js/model.js';
const at = f => new URL(f, import.meta.url), read = f => JSON.parse(readFileSync(at(f)));
const eyes = read('../docs/data.json').eyes, shapes = read('../docs/shapes.json').map(unpack);
const ready = Object.fromEntries(Object.entries(eyes).map(([k, p]) => [k, new Eye(p, 2)]));
const out = read('../results/broken.json').rows.map(r => {
  const on = Array(60).fill(false); r.on.forEach(e => { on[e] = true; });
  const rest = Object.keys(eyes).filter(k => +k !== r.eye).map(k => ready[k]);
  return { eye: r.eye, working: r.working, set: makeAlphabet(rest, shapes, on)?.map(p => p.join('')) ?? null };
});
writeFileSync(at('../results/maker_sets.json'), JSON.stringify(out));
console.log(out.length, 'users,', out.filter(o => !o.set).length, 'without 26 different shapes');
