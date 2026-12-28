import { W, H, XR, YR, STEP } from './model.js';
const $ = s => document.querySelector(s);
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const status = $('#status');
const broken = () => { status.hidden = false; status.textContent = 'The simulator couldn’t start. Reload the page, or try a newer browser. The paper linked at the bottom has the full result.'; };
const data = await fetch('data.json').then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).catch(e => { broken(); throw e; });
const { letters, sets, main } = data;
const LABEL = { latin: 'Normal letters', shared: 'Shared symbols', braille: 'Braille' };

// ---------- pictures, worked out off the main thread ----------
const worker = new Worker('js/worker.js', { type: 'module' });
worker.onerror = broken;
worker.postMessage({ params: data.eyes });
const waiting = new Map(); let ticket = 0;
worker.onmessage = ({ data: d }) => { waiting.get(d.id)(d.pictures); waiting.delete(d.id); };
const look = (eye, patterns) => new Promise(done => { waiting.set(++ticket, done); worker.postMessage({ id: ticket, eye, patterns }); });

// each eye's window: 34 by 30 degrees, centred where its implant points
const view = Object.fromEntries(Object.entries(data.eyes).map(([k, e]) => [k, [e.x / 275 - 1.5, -e.y / 275]]));
const ramp = (() => { // black, amber, warm white: the colours people report
  const stops = [[0, 0, 0], [96, 52, 10], [214, 142, 46], [255, 219, 140], [255, 250, 232]], out = [];
  for (let i = 0; i < 256; i++) {
    const t = i / 255 * 4, k = Math.min(3, Math.floor(t)), f = t - k;
    out.push(stops[k].map((a, c) => a + (stops[k + 1][c] - a) * f));
  }
  return out;
})();
const scratch = el('canvas', { width: W, height: H });
function paint(canvas, pic, eye, { noise = 0, crisp = false } = {}) {
  const sc = scratch.getContext('2d'), im = sc.createImageData(W, H);
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    let v = pic[(H - 1 - j) * W + i];
    if (noise) v = 0.32 + 0.5 * v + noise * 0.5 * gauss();
    const c = ramp[Math.max(0, Math.min(255, Math.round(v * 255)))], q = (j * W + i) * 4;
    im.data[q] = c[0]; im.data[q + 1] = c[1]; im.data[q + 2] = c[2]; im.data[q + 3] = 255;
  }
  sc.putImageData(im, 0, 0);
  const [cx, cy] = view[eye], w = 34 / STEP, h = w * canvas.height / canvas.width, g = canvas.getContext('2d');
  g.imageSmoothingEnabled = !crisp; g.imageSmoothingQuality = 'high'; g.fillStyle = '#000'; g.fillRect(0, 0, canvas.width, canvas.height);
  g.drawImage(scratch, (cx - XR[0]) / STEP - w / 2, (YR[1] - cy) / STEP - h / 2, w, h, 0, 0, canvas.width, canvas.height);
}
const gauss = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());

// ---------- simulator ----------
const state = { eye: '1', set: 'latin', word: 'READ', at: 0, own: null };
function choices(box, name, items, now, pick) {
  for (const [v, t] of items) {
    const i = el('input', { type: 'radio', name, value: v, checked: v === now });
    i.onchange = () => pick(v); box.append(el('label', {}, i, el('span', { textContent: t })));
  }
}
choices($('#eyes'), 'eye', [1, 2, 3, 4].map(k => [`${k}`, `Person ${k}`]), '1', v => { state.eye = v; draw(); });
choices($('#sets'), 'set', Object.entries(LABEL), 'latin', v => { state.set = v; state.own = null; draw(); });
$('#word').oninput = e => {
  const w = e.target.value.toUpperCase().replace(/[^A-Z]/g, '');
  if (w !== e.target.value) e.target.value = w;
  state.word = w; state.at = Math.max(0, w.length - 1); state.own = null; draw();
};
const dots = Array.from({ length: 60 }, (_, e) => {
  const b = el('button', { type: 'button' }, el('i'));
  b.onclick = () => { const p = [...current()]; p[e] = p[e] > 0 ? 0 : 1; state.own = p; draw(); };
  $('#grid').append(b); return b;
});
const pattern = c => sets[state.set][letters.indexOf(c)];
const current = () => state.own ?? (state.word ? pattern(state.word[state.at]) : Array(60).fill(0));
let turn = 0;
async function draw() {
  const mine = ++turn, p = current(), { eye, word } = state;
  dots.forEach((b, e) => {
    b.firstChild.style.setProperty('--v', p[e]); b.ariaPressed = p[e] > 0;
    b.ariaLabel = `Electrode ${'ABCDEF'[Math.floor(e / 10)]}${e % 10 + 1}`;
  });
  const slow = setTimeout(() => { status.textContent = `Working out person ${eye}’s eye...`; status.hidden = false; }, 250);
  const pics = await look(eye, [p, ...[...word].map(pattern)]);
  clearTimeout(slow);
  if (mine !== turn) return;
  status.hidden = true;
  paint($('#seen'), pics[0], eye);
  const what = state.own ? 'your own pattern' : word ? `the letter ${word[state.at]}` : 'nothing';
  $('#seenCap').textContent = !state.own && !word ? 'Type a word or press the dots to see something here.' : `What the model says person ${eye} sees for ${what}. The implant sits at an angle in the eye, so it comes out tilted.`;
  $('#seen').ariaLabel = `Simulated view for person ${eye}: ${what}`;
  $('#strip').replaceChildren(...[...word].map((c, i) => {
    const cv = el('canvas', { width: 160, height: 140 }); paint(cv, pics[i + 1], eye);
    const b = el('button', { type: 'button', ariaPressed: String(!state.own && i === state.at) }, cv, c);
    b.onclick = () => { state.at = i; state.own = null; draw(); }; return b;
  }));
}
draw();

// ---------- the 26 symbols ----------
const sheet = p => {
  const s = p.map((v, e) => `<circle cx="${e % 10 * 10 + 5}" cy="${Math.floor(e / 10) * 10 + 5}" r="${v ? 4.4 : 1}" fill="${v ? '#101418' : '#aab1b7'}"/>`).join('');
  return `<svg viewBox="0 0 100 60" aria-hidden="true">${s}</svg>`;
};
letters.split('').forEach((c, i) => {
  const b = el('button', { type: 'button', innerHTML: sheet(sets.shared[i]) + c, ariaLabel: `Load the symbol for ${c} into the simulator` });
  b.onclick = () => {
    state.set = 'shared'; state.word = c; state.at = 0; state.own = null; $('#word').value = c;
    $('input[name=set][value=shared]').checked = true; draw(); $('.inside').scrollIntoView();
  };
  $('#alphabet').append(b);
});

// ---------- reading game ----------
const NOISE = 0.5, ROUNDS = 10, box = $('#game');
const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
$('#start').onclick = play;
async function play() {
  const eye = state.eye, score = { latin: 0, shared: 0 };
  const pics = { latin: await look(eye, sets.latin), shared: await look(eye, sets.shared) };
  for (let r = 0; r < ROUNDS; r++) {
    const set = r < ROUNDS / 2 ? 'latin' : 'shared';
    const opts = shuffle([...Array(26).keys()]).slice(0, 8), ans = opts[Math.floor(Math.random() * 8)];
    const flash = el('canvas', { width: 480, height: 420, ariaLabel: 'Noisy flash' }); paint(flash, pics[set][ans], eye, { noise: NOISE });
    const told = el('p', { className: 'told', ariaLive: 'polite' }), grid = el('div', { className: 'options' });
    const next = el('button', { className: 'next', textContent: r + 1 < ROUNDS ? 'Next flash' : 'See your score', hidden: true });
    box.replaceChildren(el('div', { className: 'round' },
      el('div', {}, el('p', { textContent: `Flash ${r + 1} of ${ROUNDS}, person ${eye}, ${LABEL[set].toLowerCase()}` }), flash),
      el('div', {}, el('p', { textContent: 'Which one was it?' }), grid, told, next)));
    await new Promise(done => {
      opts.forEach(o => {
        const cv = el('canvas', { width: 160, height: 140 }); paint(cv, pics[set][o], eye);
        const b = el('button', { type: 'button', ariaLabel: `Option ${letters[o]}` }, cv);
        b.onclick = () => {
          const ok = o === ans; if (ok) score[set]++;
          [...grid.children].forEach((g, i) => { g.disabled = true; if (opts[i] === ans) g.className = 'right'; });
          if (!ok) b.className = 'miss';
          told.textContent = ok ? `Yes, that was ${letters[ans]}.` : `No, it was ${letters[ans]}, marked in green.`;
          next.hidden = false; next.focus({ preventScroll: true });
        };
        grid.append(b);
      });
      next.onclick = done;
    });
  }
  const again = el('button', { className: 'go', textContent: 'Play again' }); again.onclick = play;
  const S = (n, t) => el('div', {}, el('b', { textContent: `${n} of 5` }), t);
  box.replaceChildren(el('div', { className: 'score' }, S(score.latin, 'normal letters'), S(score.shared, 'new symbols')),
    el('p', { textContent: 'Ten flashes is a taste, not a measurement. The result below comes from 20,000 simulated flashes per symbol.' }), again);
}

// ---------- charts ----------
const pct = v => `${Math.round(v * 100)}%`, G = '#00753f', K = '#101418', SOFT = '#50585f', LINE = '#d5dade';
$('#k-shared').textContent = pct(main.mean_kept.shared); $('#k-worst').textContent = pct(Math.min(...main.kept.shared)); $('#k-latin').textContent = pct(main.mean_kept.latin);
const shape = { shared: (x, y) => `<circle cx="${x}" cy="${y}" r="9" fill="${G}"/>`, borrowed: (x, y) => `<circle cx="${x}" cy="${y}" r="7.5" fill="#fff" stroke="${G}" stroke-width="3"/>`,
  latin: (x, y) => `<rect x="${x - 8}" y="${y - 8}" width="16" height="16" fill="${K}"/>`, braille: (x, y) => `<rect x="${x - 6.5}" y="${y - 6.5}" width="13" height="13" fill="#fff" stroke="${K}" stroke-width="3"/>` };
const NAME = { shared: 'Shared set, made without this eye', borrowed: "One other person's set, average", latin: 'Normal letters', braille: 'Braille' };
function tips(host) {
  const tip = el('div', { className: 'tip' }); host.append(tip);
  host.querySelectorAll('[data-t]').forEach(m => {
    const show = () => { const a = m.getBoundingClientRect(), b = host.getBoundingClientRect(); tip.textContent = m.dataset.t; tip.style.display = 'block'; tip.style.left = `${Math.min(b.width - 90, Math.max(90, a.x - b.x + a.width / 2))}px`; tip.style.top = `${a.y - b.y + a.height / 2}px`; };
    m.addEventListener('pointerenter', show); m.addEventListener('pointerleave', () => { tip.style.display = 'none'; });
  });
}
function keptChart() {
  const host = $('#kept'), w = Math.max(240, host.clientWidth), small = w < 560, L = 84, R = 24, row = 54, keys = Object.keys(NAME);
  const top = small ? 112 : 64, h = top + 4 * row + 34, X = v => L + v * (w - L - R);
  let s = '';
  keys.forEach((k, i) => { const x = small ? 10 : 10 + (i % 2) * (w / 2), y = small ? 12 + i * 24 : 12 + Math.floor(i / 2) * 25; s += shape[k](x, y) + `<text x="${x + 18}" y="${y + 5.5}" fill="${K}">${NAME[k]}</text>`; });
  for (const v of [0, .25, .5, .75, 1]) s += `<line x1="${X(v)}" x2="${X(v)}" y1="${top}" y2="${top + 4 * row}" stroke="${LINE}"/><text x="${X(v)}" y="${h - 10}" text-anchor="middle" fill="${SOFT}">${pct(v)}</text>`;
  s += `<line x1="${X(.9)}" x2="${X(.9)}" y1="${top - 4}" y2="${top + 4 * row}" stroke="#c4161c" stroke-width="2"/><text x="${X(.9) - 7}" y="${top + 13}" text-anchor="end" fill="${K}">my 90% rule</text>`;
  [1, 2, 3, 4].forEach((e, i) => {
    const y = top + i * row + row / 2 + 6; s += `<text x="0" y="${y + 5.5}" fill="${K}">Person ${e}</text>`;
    ['braille', 'latin', 'borrowed', 'shared'].forEach(k => { const v = main.kept[k][i]; s += `<g data-t="${NAME[k]}: ${pct(v)}">${shape[k](X(v), y)}<circle cx="${X(v)}" cy="${y}" r="15" fill="transparent"/></g>`; });
  });
  host.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="For all four people the shared set keeps over 90 percent of the personal set's noise tolerance. Normal letters keep about half.">${s}</svg>`; tips(host);
}
function bars(host, rows, max, fmt, label) { // rows: [name, value, colour]
  const w = Math.max(240, host.clientWidth), small = w < 560, L = small ? 0 : 265, row = small ? 58 : 40, X = v => v / max * (w - L - 62), h = rows.length * row;
  host.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${label}">` + rows.map(([n, v, c], i) => {
    const y = i * row, by = small ? y + 26 : y + 9;
    return `<g data-t="${n}: ${fmt(v)}"><text x="0" y="${small ? y + 18 : y + 25}" fill="${K}">${n}</text><path d="M${L} ${by}h${X(v) - 4}q4 0 4 4v14q0 4 -4 4h${-(X(v) - 4)}z" fill="${c}"/><text x="${L + X(v) + 9}" y="${by + 16.5}" fill="${K}">${fmt(v)}</text></g>`;
  }).join('') + '</svg>'; tips(host);
}
const tbl = (name, head, rows) => `<div class="scroll" tabindex="0" role="region" aria-label="${name}"><table><thead><tr>${head.map((h, i) => `<th${i ? ' class="n"' : ''}>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td${i ? ' class="n"' : ''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
$('#keptTable').innerHTML = tbl('Main result for each person', ['Kept, out of 100%', 'Person 1', '2', '3', '4', 'Average'], Object.keys(NAME).map(k => [NAME[k], ...main.kept[k].map(pct), pct(main.mean_kept[k])]));
$('#gain').textContent = `${Math.min(...data.shape_gain).toFixed(1)} to ${Math.max(...data.shape_gain).toFixed(1)}`;
const N = data.new_eyes;
$('#new-eyes').textContent = `all ${N.eyes_better} of them, by ${N.min.toFixed(1)} to ${N.max.toFixed(1)} times`;
if (N.eyes_better !== N.eyes) $('#new-eyes').textContent = `${N.eyes_better} of ${N.eyes}`;
const C = data.checks, low = c => Math.min(...c.kept.shared);
$('#checks').innerHTML = tbl('Main result and six checks', ['What I changed', 'Shared set, average', 'Shared set, worst eye', 'Normal letters'], [
  ['Nothing, the main result', main.mean_kept, Math.min(...main.kept.shared)],
  ['The symbol can land up to one degree off', C.unsure_where.mean_kept, low(C.unsure_where)],
  ['The symbol can land up to four degrees off, and symbols must differ in shape', C.anywhere.mean_kept, low(C.anywhere)],
  ['One in ten electrodes is dead', C.dead_electrodes.mean_kept, low(C.dead_electrodes)],
  ['The picture is only on or off, with no shades', C.on_or_off.mean_kept, low(C.on_or_off)],
  ['A different published estimate of where the implants sit', C.other_positions.mean_kept, low(C.other_positions)],
  ['The hard edge along the middle of the view is smoothed', C.smooth_midline.mean_kept, low(C.smooth_midline)]].map(([n, m, w]) => [n, pct(m.shared), pct(w), pct(m.latin)]));
const V = data.virtual, p1 = v => `${(100 * v).toFixed(1)}%`;
$('#virtual').textContent = `I made up 40 more eyes within the range of the four real ones, and designed each a set with one measurement wrong. Bars show how much noise tolerance was lost.`;
$('#v-mean').textContent = pct(V.shared_all.mean); $('#v-min').textContent = pct(V.shared_all.min);
function charts() {
  keptChart();
  bars($('#virtualPlot'), [['Streak width wrong', 1 - V.wrong_rho.mean], ['Streak length wrong', 1 - V.wrong_lambda.mean], ['Implant position wrong', 1 - V.wrong_position.mean], ['Nothing measured, average eye used', 1 - V.wrong_all.mean]].map(r => [...r, G]), .12, p1, 'Noise tolerance lost when one measurement is wrong');
  const g = { A: 'straight letters, L T E J', B: 'slanted and round, A O W', C: 'complex, K R G S' };
  bars($('#people'), ['A', 'B', 'C'].flatMap(k => [[`People: ${g[k]}`, main.groups_people[k], K], [k === 'A' ? 'Model, set to match' : 'Model, same letters', main.groups_model[k], k === 'A' ? '#a9b0b6' : '#c4161c']]), 100, v => `${Math.round(v)}%`, 'Letters read correctly by people and by the model');
}
charts(); let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(charts, 150); });
