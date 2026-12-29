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
const sheet = (p, on) => {
  const s = p.map((v, e) => on && !on[e] ? '' : `<circle cx="${e % 10 * 10 + 5}" cy="${Math.floor(e / 10) * 10 + 5}" r="${v ? 4.4 : 1}" fill="${v ? '#101418' : '#aab1b7'}"/>`).join('');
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

// ---------- an alphabet for one implant ----------
const works = Array(60).fill(true), name = e => `${'ABCDEF'[Math.floor(e / 10)]}${e % 10 + 1}`;
const count = () => { const n = works.filter(Boolean).length; $('#m-count').textContent = `${n} of 60 electrodes work.`; $('#m-go').disabled = n < 8; if (n < 8) $('#m-count').textContent += ' That is too few to draw 26 different shapes.'; };
const cells = works.map((_, e) => {
  const b = el('button', { type: 'button', ariaLabel: `Electrode ${name(e)}`, ariaPressed: 'true' });
  b.onclick = () => { works[e] = !works[e]; b.ariaPressed = String(works[e]); count(); };
  $('#m-grid').append(b); return b;
});
const setWorks = n => { const on = new Set(shuffle([...Array(60).keys()]).slice(0, n)); cells.forEach((b, e) => { works[e] = on.has(e); b.ariaPressed = String(works[e]); }); count(); };
$('#m-random').onclick = () => setWorks(34); $('#m-reset').onclick = () => setWorks(60); count();
let shapes;
$('#m-go').onclick = async () => {
  const on = [...works], out = $('#m-out'), go = $('#m-go'); go.disabled = true; out.replaceChildren(el('p', { textContent: 'Picking 26 symbols. This takes a few seconds...' }));
  try {
    shapes ??= await fetch('shapes.json').then(r => { if (!r.ok) throw Error(r.status); return r.json(); });
    const set = await new Promise(done => { waiting.set(++ticket, done); worker.postMessage({ id: ticket, make: on, shapes, latin: sets.latin }); });
    if (!set) { out.replaceChildren(el('p', { textContent: 'These electrodes can’t draw 26 different shapes. Switch a few more on.' })); return; }
    const board = el('div', { className: 'alphabet' });
    set.forEach((p, i) => {
      const b = el('button', { type: 'button', innerHTML: sheet(p, on) + letters[i], ariaLabel: `Load the new symbol for ${letters[i]} into the simulator` });
      b.onclick = () => { state.own = p; draw(); $('.inside').scrollIntoView(); }; board.append(b);
    });
    const csv = 'letter,electrodes on (Argus II row and column),how many\n' + set.map((p, i) => { const l = p.flatMap((v, e) => v ? [name(e)] : []); return `${letters[i]},${l.join(' ')},${l.length}`; }).join('\n') + '\n';
    out.replaceChildren(el('p', { textContent: `26 symbols that use only the ${on.filter(Boolean).length} working electrodes. Press one to see it through an eye.` }), board,
      el('p', {}, el('a', { href: URL.createObjectURL(new Blob([csv], { type: 'text/csv' })), download: 'my-alphabet.csv', textContent: 'Download this alphabet as a table' })));
  } catch { out.replaceChildren(el('p', { textContent: 'The list of shapes didn’t load. Check your connection and try again.' })); } finally { count(); }
};

// ---------- reading game ----------
const NOISE = 0.5, box = $('#game');
const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
$('#start').onclick = () => play(10); $('#long').onclick = () => play(40);
async function play(ROUNDS) {
  const eye = state.eye, score = { latin: 0, shared: 0 };
  const pics = { latin: await look(eye, sets.latin), shared: await look(eye, sets.shared) };
  const order = Array.from({ length: ROUNDS }, (_, r) => r < ROUNDS / 2 ? 'latin' : 'shared');
  if (ROUNDS > 10) shuffle(order); // the long test mixes the two alphabets
  for (let r = 0; r < ROUNDS; r++) {
    const set = order[r];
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
  const half = ROUNDS / 2, again = el('button', { className: 'go', textContent: ROUNDS > 10 ? 'Take it again' : 'Play again' }); again.onclick = () => play(ROUNDS);
  const S = (n, t) => el('div', {}, el('b', { textContent: `${n} of ${half}` }), t);
  const line = `Bionic Alphabet test, person ${eye}, noise ${NOISE}: normal letters ${score.latin}/${half}, new symbols ${score.shared}/${half}`;
  const copy = el('button', { className: 'go', textContent: 'Copy my result' });
  copy.onclick = async () => { try { await navigator.clipboard.writeText(line); copy.textContent = 'Copied'; } catch { copy.replaceWith(el('p', { textContent: line })); } };
  box.replaceChildren(el('div', { className: 'score' }, S(score.latin, 'normal letters'), S(score.shared, 'new symbols')),
    el('p', { textContent: ROUNDS > 10 ? 'This score stays on your device. Nothing is sent anywhere unless you share it yourself.' : 'Ten flashes is a taste, not a measurement. The result below comes from 20,000 simulated flashes per symbol.' }),
    el('p', { className: 'row' }, again, ...(ROUNDS > 10 ? [copy] : [])));
}

// ---------- charts ----------
const pct = v => `${Math.round(v * 100)}%`, G = '#00753f', K = '#101418', SOFT = '#50585f', LINE = '#d5dade';
$('#k-shared').textContent = pct(main.mean_kept.shared); $('#k-worst').textContent = pct(Math.min(...main.kept.shared)); $('#k-latin').textContent = pct(main.mean_kept.latin);
const shape = { shared: (x, y) => `<circle cx="${x}" cy="${y}" r="9" fill="${G}"/>`, borrowed: (x, y) => `<circle cx="${x}" cy="${y}" r="7.5" fill="#fff" stroke="${G}" stroke-width="3"/>`,
  latin: (x, y) => `<rect x="${x - 8}" y="${y - 8}" width="16" height="16" fill="${K}"/>`, braille: (x, y) => `<rect x="${x - 6.5}" y="${y - 6.5}" width="13" height="13" fill="#fff" stroke="${K}" stroke-width="3"/>` };
shape.electrodes_known = (x, y) => `<path d="M${x} ${y - 11}l11 11l-11 11l-11 -11z" fill="#1f57c3"/>`;
const NAME = { shared: 'Shared set, made without this eye', borrowed: "One other person's set, average", latin: 'Normal letters', braille: 'Braille' };
function tips(host) {
  const tip = el('div', { className: 'tip' }); host.append(tip);
  host.querySelectorAll('[data-t]').forEach(m => {
    const show = () => { const a = m.getBoundingClientRect(), b = host.getBoundingClientRect(); tip.textContent = m.dataset.t; tip.style.display = 'block'; tip.style.left = `${Math.min(b.width - 90, Math.max(90, a.x - b.x + a.width / 2))}px`; tip.style.top = `${a.y - b.y + a.height / 2}px`; };
    m.addEventListener('pointerenter', show); m.addEventListener('pointerleave', () => { tip.style.display = 'none'; });
  });
}
const tbl = (name, head, rows) => `<div class="scroll" tabindex="0" role="region" aria-label="${name}"><table><thead><tr>${head.map((h, i) => `<th${i ? ' class="n"' : ''}>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td${i ? ' class="n"' : ''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
function dotChart(host, names, rows, rule, label) { // rows: [name, {series: value}]
  const w = Math.max(240, host.clientWidth), keys = Object.keys(names), small = w < 560, one = small || keys.some(k => names[k].length > 34);
  const L = Math.max(84, ...rows.map(r => r[0].length * 8.4 + 14)), R = 24, row = 54, top = one ? 16 + keys.length * 24 : 64, h = top + rows.length * row + 34, X = v => L + v * (w - L - R);
  let s = '';
  keys.forEach((k, i) => { const x = one ? 12 : 12 + (i % 2) * (w / 2), y = one ? 12 + i * 24 : 12 + Math.floor(i / 2) * 25; s += shape[k](x, y) + `<text x="${x + 18}" y="${y + 5.5}" fill="${K}">${names[k]}</text>`; });
  for (const v of small ? [0, .5, 1] : [0, .25, .5, .75, 1]) s += `<line x1="${X(v)}" x2="${X(v)}" y1="${top}" y2="${top + rows.length * row}" stroke="${LINE}"/><text x="${X(v)}" y="${h - 10}" text-anchor="middle" fill="${SOFT}">${pct(v)}</text>`;
  s += `<line x1="${X(.9)}" x2="${X(.9)}" y1="${top - 4}" y2="${top + rows.length * row}" stroke="#c4161c" stroke-width="2"/><text x="${X(.9) - 7}" y="${top + 13}" text-anchor="end" fill="${K}">${rule}</text>`;
  rows.forEach(([name, vals], i) => {
    const y = top + i * row + row / 2 + 6; s += `<text x="0" y="${y + 5.5}" fill="${K}">${name}</text>`;
    [...keys].reverse().forEach(k => { const v = vals[k]; s += `<g data-t="${names[k]}: ${pct(v)}">${shape[k](X(v), y)}<circle cx="${X(v)}" cy="${y}" r="15" fill="transparent"/></g>`; });
  });
  host.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${label}">${s}</svg>`; tips(host);
}
const keptChart = () => dotChart($('#kept'), NAME, [1, 2, 3, 4].map((e, i) => [`Person ${e}`, Object.fromEntries(Object.keys(NAME).map(k => [k, main.kept[k][i]]))]), 'my 90% rule',
  'For all four people the shared set keeps over 90 percent of the personal set\'s noise tolerance. Normal letters keep about half.');
const B = data.broken.groups, BNAME = { electrodes_known: 'Knows the working electrodes, not the eye', shared: 'One shared set for everyone', latin: 'Normal letters' };
const BROWS = [['40 or more', '40 to 60 work'], ['20 to 39', '20 to 39 work'], ['under 20', '5 to 18 work']];
const brokenChart = () => dotChart($('#brokenPlot'), BNAME, BROWS.map(([k, n]) => [n, B[k]]), '90%', 'With fewer working electrodes the shared set falls behind, but a set that knows the working electrodes stays close to the personal one.');
$('#brokenTable').innerHTML = tbl('Broken electrode test', ['Kept, out of 100%', ...BROWS.map(r => r[1]), 'Average'], Object.keys(BNAME).map(k => [BNAME[k], ...BROWS.map(r => pct(B[r[0]][k])), pct(B.all[k])]));
$('#b-shared').textContent = pct(B.all.shared); $('#b-known').textContent = pct(B.all.electrodes_known);
{ const g = data.broken.page_against_letters; $('#m-gain').textContent = `${g.min.toFixed(1)} to ${g.max.toFixed(1)}`; $('#m-kept').textContent = pct((B['40 or more'].page * B['40 or more'].users + B['20 to 39'].page * B['20 to 39'].users) / g.users_20_or_more); $('#m-few').textContent = pct(B['under 20'].page); }
function bars(host, rows, max, fmt, label) { // rows: [name, value, colour]
  const w = Math.max(240, host.clientWidth), small = w < 560, L = small ? 0 : 265, row = small ? 58 : 40, X = v => v / max * (w - L - 62), h = rows.length * row;
  host.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${label}">` + rows.map(([n, v, c], i) => {
    const y = i * row, by = small ? y + 26 : y + 9;
    return `<g data-t="${n}: ${fmt(v)}"><text x="0" y="${small ? y + 18 : y + 25}" fill="${K}">${n}</text><path d="M${L} ${by}h${X(v) - 4}q4 0 4 4v14q0 4 -4 4h${-(X(v) - 4)}z" fill="${c}"/><text x="${L + X(v) + 9}" y="${by + 16.5}" fill="${K}">${fmt(v)}</text></g>`;
  }).join('') + '</svg>'; tips(host);
}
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
  keptChart(); brokenChart();
  bars($('#virtualPlot'), [['Streak width wrong', 1 - V.wrong_rho.mean], ['Streak length wrong', 1 - V.wrong_lambda.mean], ['Implant position wrong', 1 - V.wrong_position.mean], ['Nothing measured, average eye used', 1 - V.wrong_all.mean]].map(r => [...r, G]), .12, p1, 'Noise tolerance lost when one measurement is wrong');
  const g = { A: 'straight letters, L T E J', B: 'slanted and round, A O W', C: 'complex, K R G S' }, Q = data.glimpses, many = Q.glimpses[data.looks];
  bars($('#people'), ['A', 'B', 'C'].flatMap(k => [[`People: ${g[k]}`, Q.people[k], K], ['Reader who sees whole letters', Q.whole_letter.scores[k], '#a9b0b6'], [`Reader with ${data.looks} small glimpses`, many.scores[k], '#1f57c3']]), 100, v => `${Math.round(v)}%`, 'Letters read correctly by people and by two simulated readers');
}
charts(); let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(charts, 150); });
