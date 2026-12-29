// Makes 26 symbols for an implant with broken electrodes, without knowing the eye.
// It looks for shapes that stay easy to tell apart in all the eyes it is given,
// even if the picture lands up to two degrees off. science/maker.py scores the result.
import { Eye } from './model.js';
const STEP = 2;

export function random(seed) { // small repeatable random numbers
  return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
export const unpack = hex => { // 15 hex digits hold the 60 electrodes of one shape
  const out = [];
  for (const h of hex) { const v = parseInt(h, 16); out.push(v >> 3 & 1, v >> 2 & 1, v >> 1 & 1, v & 1); }
  return out;
};

function apart(pics, w, h) { // squared distance of every pair at their best overlap
  const n = pics.length, D = new Float32Array(n * n), len = pics.map(p => p.reduce((a, v) => a + v * v, 0));
  const lit = pics.map(p => { // only the lit part of a picture can overlap
    const at = [], v = [];
    for (let j = 1; j < h - 1; j++) for (let i = 1; i < w - 1; i++) if (p[j * w + i] > .02) { at.push(j * w + i); v.push(p[j * w + i]); }
    return [Int32Array.from(at), Float32Array.from(v)];
  });
  const shifts = [0, 1, -1, w, -w, w + 1, w - 1, 1 - w, -w - 1];
  for (let a = 0; a < n; a++) {
    const [at, v] = lit[a];
    for (let b = a + 1; b < n; b++) {
      const q = pics[b]; let best = 0;
      for (const s of shifts) { let c = 0; for (let i = 0; i < v.length; i++) c += v[i] * q[at[i] + s]; if (c > best) best = c; }
      D[a * n + b] = D[b * n + a] = Math.max(0, len[a] + len[b] - 2 * best);
    }
  }
  return D;
}

const tail = x => { const t = 1 / (1 + .3275911 * x / Math.SQRT2), e = Math.exp(-x * x / 2); return .5 * e * t * (.254829592 + t * (-.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))); };
function limit(D, n, S) { // rough noise level where a set starts to fail
  let lo = .02, hi = 20;
  for (let k = 0; k < 20; k++) {
    const m = Math.sqrt(lo * hi); let mix = 0;
    for (const a of S) for (const b of S) if (a !== b) mix += tail(Math.sqrt(D[a * n + b]) / (2 * m));
    if (mix / S.length < .45) lo = m; else hi = m;
  }
  return Math.sqrt(lo * hi);
}

function pick(Ds, n, noise, rnd, starts) { // the same search as science/reader.py
  const K = new Float32Array(n * n);
  Ds.forEach((D, k) => { const f = -1 / (8 * noise[k] ** 2); for (let i = 0; i < K.length; i++) K[i] += Math.exp(D[i] * f); });
  for (let i = 0; i < n; i++) K[i * n + i] = 0;
  let best = Infinity, set;
  for (let t = 0; t < starts; t++) {
    const S = []; while (S.length < 26) { const c = Math.floor(rnd() * n); if (!S.includes(c)) S.push(c); }
    const R = new Float64Array(n); for (let c = 0; c < n; c++) for (const s of S) R[c] += K[c * n + s];
    for (let turn = 0; turn < 500; turn++) {
      let gain = -1e-6, c0 = -1, i0 = -1;
      for (let c = 0; c < n; c++) { if (S.includes(c)) continue; for (let i = 0; i < 26; i++) { const d = R[c] - K[c * n + S[i]] - R[S[i]]; if (d < gain) { gain = d; c0 = c; i0 = i; } } }
      if (c0 < 0) break;
      for (let c = 0; c < n; c++) R[c] += K[c * n + c0] - K[c * n + S[i0]];
      S[i0] = c0;
    }
    const cost = S.reduce((a, s) => a + R[s], 0); if (cost < best) { best = cost; set = S; }
  }
  return set;
}

// eyes: list of eye measurements to design for. shapes: 60-long patterns. on: 60 true or false.
export function makeAlphabet(eyes, shapes, on, { seed = 1, starts = 4, tell = () => {} } = {}) {
  const seen = new Set(), pool = [];
  for (const s of shapes) { // cut each shape down to the working electrodes, drop repeats
    const p = s.map((v, e) => on[e] ? v : 0), k = p.join('');
    if (p.includes(1) && !seen.has(k)) { seen.add(k); pool.push(p); }
  }
  if (pool.length < 26) return null;
  const Ds = eyes.map((p, k) => {
    tell(k + 1); const e = p instanceof Eye ? p : new Eye(p, STEP);
    return apart(pool.map(x => e.see(x)), e.w, e.h);
  });
  const rnd = random(seed), n = pool.length; let noise = eyes.map(() => .8), S;
  for (let t = 0; t < 3; t++) { S = pick(Ds, n, noise, rnd, starts); noise = Ds.map(D => Math.max(.1, limit(D, n, S))); }
  return S.map(i => pool[i]);
}

// Give each letter the symbol that looks most like it.
export function byLetter(set, latin) {
  const unit = p => { const l = Math.hypot(...p) || 1; return p.map(v => v / l); };
  const A = latin.map(unit), B = set.map(unit), like = A.map(a => B.map(b => a.reduce((t, v, e) => t + v * b[e], 0)));
  const at = set.map((_, i) => i);
  for (let better = true; better;) {
    better = false;
    for (let i = 0; i < 26; i++) for (let j = i + 1; j < 26; j++)
      if (like[i][at[j]] + like[j][at[i]] > like[i][at[i]] + like[j][at[j]] + 1e-9) { [at[i], at[j]] = [at[j], at[i]]; better = true; }
  }
  return at.map(i => set[i]);
}
