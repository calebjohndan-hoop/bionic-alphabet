// The axon map model, running in the browser. Same equations as science/axonmap.py.
// tests/model.test.mjs checks that both give the same pictures.
export const XR = [-30, 30], YR = [-22, 22], STEP = 0.5;
export const W = 121, H = 89;

const rad = d => d * Math.PI / 180;

export function dvaToRet(x, y) { // degrees of view to micrometres on the retina (Watson 2014)
  const r = Math.hypot(x, y), t = Math.atan2(y, x);
  const um = 1e3 * (0.268 * r + 3.427e-4 * r * r - 8.3309e-6 * r ** 3);
  return [um * Math.cos(t), -um * Math.sin(t)];
}

export function fibre(phi0, od, n = 500, rmax = 50) { // one nerve fibre bundle (Jansonius 2009)
  const sup = phi0 > 0;
  const b = sup ? Math.exp(-1.9 + 3.9 * Math.tanh(-(phi0 - 121) / 14))
    : -Math.exp(0.5 + 1.5 * Math.tanh(-(-phi0 - 90) / 25));
  const c = sup ? 1.9 + 1.4 * Math.tanh((phi0 - 121) / 14) : 1 + 0.5 * Math.tanh((-phi0 - 90) / 25);
  const out = [];
  for (let i = 0; i < n; i++) {
    const r = rmax * i / (n - 1), p = rad(phi0 + b * r ** c);
    const x = r * Math.cos(p), y = r * Math.sin(p);
    if (sup ? y < 0 : y > 0) break;
    const xf = x + od[0];
    out.push([xf, x > -od[0] ? y + od[1] * (xf / od[0]) ** 2 : y]);
  }
  return out;
}

export function electrodes({ x, y, rot }) { // Argus II, 6 rows by 10 columns, 575 um apart
  const c = Math.cos(rad(rot)), s = Math.sin(rad(rot)), out = [];
  for (let r = 0; r < 6; r++) for (let k = 0; k < 10; k++) {
    const gx = (k - 4.5) * 575, gy = (r - 2.5) * 575;
    out.push([gx * c - gy * s + x, gx * s + gy * c + y]);
  }
  return out;
}

export class Eye {
  constructor(p, step = STEP) { // step: how fine the picture is, in degrees
    const W = this.w = (XR[1] - XR[0]) / step + 1, H = this.h = (YR[1] - YR[0]) / step + 1;
    this.p = p;
    this.E = electrodes(p);
    const { rho, lam, od } = p;
    // fibres that cross the part of the view we draw
    const fx = [], fy = [], arc = [], first = [];
    for (let i = 0; i < 1000; i++) {
      const f = fibre(-180 + 360 * i / 999, od);
      if (f.length <= 10) continue;
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (const [a, b] of f) { x0 = Math.min(x0, a); x1 = Math.max(x1, a); y0 = Math.min(y0, b); y1 = Math.max(y1, b); }
      if (x1 < XR[0] || x0 > XR[1] || y1 < YR[0] || y0 > YR[1]) continue;
      const start = fx.length; let s = 0;
      f.forEach(([a, b], j) => {
        const [u, v] = dvaToRet(a, b);
        if (j) s += Math.hypot(u - fx[fx.length - 1], v - fy[fy.length - 1]);
        fx.push(u); fy.push(v); arc.push(s); first.push(start);
      });
    }
    // look-up squares, so the nearest fibre point is quick to find
    const C = 400, cells = new Map(), key = (a, b) => (a + 500) * 1000 + b + 500;
    for (let i = 0; i < fx.length; i++) {
      const k = key(Math.floor(fx[i] / C), Math.floor(fy[i] / C));
      if (!cells.has(k)) cells.set(k, []);
      cells.get(k).push(i);
    }
    const nearest = (x, y) => {
      const a = Math.floor(x / C), b = Math.floor(y / C);
      let best = Infinity, at = -1;
      for (let ring = 0; ring < 60; ring++) {
        for (let i = a - ring; i <= a + ring; i++) for (let j = b - ring; j <= b + ring; j++) {
          if (Math.max(Math.abs(i - a), Math.abs(j - b)) !== ring) continue;
          const l = cells.get(key(i, j)); if (!l) continue;
          for (const q of l) { const d = (fx[q] - x) ** 2 + (fy[q] - y) ** 2; if (d < best) { best = d; at = q; } }
        }
        if (Math.sqrt(best) <= ring * C) break;
      }
      return [at, Math.sqrt(best)];
    };
    const smax = Math.sqrt(-2 * lam * lam * Math.log(1e-3)), reach = 4.3 * rho;
    const c = Math.cos(rad(p.rot)), s = Math.sin(rad(p.rot));
    const near = (u, v) => { // close enough to the implant to be lit at all
      const dx = u - p.x, dy = v - p.y, a = Math.abs(dx * c + dy * s) - 2587.5, b = Math.abs(-dx * s + dy * c) - 1437.5;
      return Math.hypot(Math.max(a, 0), Math.max(b, 0)) < reach;
    };
    const sx = [], sy = [], sw = [];
    this.start = new Int32Array(W * H + 1);
    for (let j = 0, q = 0; j < H; j++) for (let i = 0; i < W; i++, q++) {
      const [u, v] = dvaToRet(XR[0] + i * step, YR[0] + j * step);
      const [seg, d0] = nearest(u, v);
      for (let k = seg; k >= first[seg]; k--) {
        const d = d0 + arc[seg] - arc[k];
        if (d >= smax) break;
        if (near(fx[k], fy[k])) { sx.push(fx[k]); sy.push(fy[k]); sw.push(Math.exp(-d * d / (2 * lam * lam))); }
      }
      this.start[q + 1] = sx.length;
    }
    this.sx = Float32Array.from(sx); this.sy = Float32Array.from(sy); this.sw = Float32Array.from(sw);
    this.cache = new Map();
  }
  column(e) { // how strongly electrode e drives every fibre piece
    if (!this.cache.has(e)) {
      const [x, y] = this.E[e], k = -1 / (2 * this.p.rho ** 2), out = new Float32Array(this.sx.length);
      for (let i = 0; i < out.length; i++) out[i] = Math.exp(((this.sx[i] - x) ** 2 + (this.sy[i] - y) ** 2) * k) * this.sw[i];
      this.cache.set(e, out);
    }
    return this.cache.get(e);
  }
  // pattern: 60 electrode levels from 0 to 1. Returns W x H brightness, bottom row first, brightest = 1.
  see(pattern, scale = true) {
    const v = new Float32Array(this.sx.length), out = new Float32Array(this.w * this.h);
    pattern.forEach((a, e) => { if (a > 0) { const c = this.column(e); for (let i = 0; i < v.length; i++) v[i] += a * c[i]; } });
    let top = 0;
    for (let q = 0; q < out.length; q++) {
      let m = 0;
      for (let i = this.start[q]; i < this.start[q + 1]; i++) if (v[i] > m) m = v[i];
      out[q] = m; if (m > top) top = m;
    }
    if (scale && top > 0) for (let q = 0; q < out.length; q++) out[q] /= top;
    return out;
  }
}

// Smooths the hard edge where upper and lower fibres meet, as newer pulse2percept versions do.
// For pictures on the page only. The study was run without it, and again with it as a check.
export function smoothMidline(p) {
  const out = Float32Array.from(p), K = [];
  for (let d = -8; d <= 8; d++) K.push(Math.exp(-d * d / 8));
  const sum = K.reduce((a, b) => a + b, 0);
  for (let j = 0; j < H; j++) {
    const y = YR[0] + j * STEP, w = Math.exp(-y * y / 2);
    if (w < 1e-3) continue;
    for (let i = 0; i < W; i++) {
      let b = 0;
      for (let d = -8; d <= 8; d++) b += K[d + 8] * p[Math.min(H - 1, Math.max(0, j + d)) * W + i];
      out[j * W + i] += w * (b / sum - p[j * W + i]);
    }
  }
  return out;
}
