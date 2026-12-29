"""Is it the eye that matters, or which electrodes work? Follows "A third plan" in
ANALYSIS.md. Needs results/broken.json. Writes results/electrodes_known.json."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import pool
from reader import gram, hits, tolerance, d2, pick, TARGET
from study import OUT, Z

if __name__ == '__main__':
    t = time.time(); P = pool(); E = {k: Eye(**p, step=1.0) for k, p in EYES.items()}
    rows = json.load(open(os.path.join(OUT, 'broken.json')))['rows']; out = []
    for r in rows:
        on = np.zeros(60); on[r['on']] = 1; A = P * on; k = r['eye']
        rest = [j for j in EYES if j != k]; G = {j: gram(E[j].see(A)) for j in rest}
        D = {j: d2(G[j]) for j in rest}; s = {j: 1.5 for j in rest}
        for _ in range(3):  # tune the noise level on the other three eyes only
            S, _ = pick([D[j] for j in rest], [max(s[j], .2) for j in rest], restarts=6)
            s = {j: tolerance(G[j][np.ix_(S, S)], Z) for j in rest}
        g = gram(E[k].see(A[S])); tol = tolerance(g, Z) if hits(g, 1e-3, Z).mean() > TARGET else 0.0
        out.append({'eye': k, 'working': r['working'], 'electrodes_known': tol, 'set': S.tolist()})
        print(k, r['working'], round(r['shared'], 3), round(tol, 3), round(r['personal'], 3), round(time.time() - t), flush=True)
        json.dump(out, open(os.path.join(OUT, 'electrodes_known.json'), 'w'))
