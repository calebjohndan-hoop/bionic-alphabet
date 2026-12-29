"""Scores the alphabets made by the web page (science/maker.mjs) with the full model.
Writes results/maker.json."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import latin
from reader import gram, hits, tolerance, TARGET
from shapes import anywhere
from study import OUT, Z

load = lambda n: json.load(open(os.path.join(OUT, n)))
if __name__ == '__main__':
    E = {k: Eye(**p, step=1.0) for k, p in EYES.items()}; L = latin(); rows = []
    for r, m in zip(load('broken.json')['rows'], load('maker_sets.json')):
        assert (r['eye'], r['working']) == (m['eye'], m['working'])
        on = np.zeros(60); on[r['on']] = 1; e = E[r['eye']]; row = {k: r[k] for k in ('eye', 'working', 'latin', 'shared', 'personal')}
        X = e.see(np.array([[int(c) for c in s] for s in m['set']], float)) if m['set'] else None
        g = gram(X) if m['set'] else None
        row['page'] = tolerance(g, Z) if m['set'] and hits(g, 1e-3, Z).mean() > TARGET else 0.0
        a = lambda Y: anywhere(Y, trials=1000) if r['working'] >= 20 else None
        row['page_anywhere'] = a(X) if m['set'] else None; row['latin_anywhere'] = a(e.see(L * on))
        rows.append(row); print(*(round(v, 3) if v is not None else '-' for v in row.values()), flush=True)
    json.dump(rows, open(os.path.join(OUT, 'maker.json'), 'w'))
