"""Does the alphabet on the page hold up in eyes it was not made for?
The 40 made-up eyes of virtual.py, read with the strict reader of shapes.py:
the page's alphabet against normal letters. Writes results/shapes_virtual.json."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import Eye
from alphabets import latin, pool
from shapes import anywhere
from study import OUT

if __name__ == '__main__':
    t = time.time(); P, L = pool(), latin()
    S = np.array(json.load(open(os.path.join(OUT, 'shapes.json')))['sets']['shared_withoutall'])
    rows = []
    for i, r in enumerate(json.load(open(os.path.join(OUT, 'virtual.json')))['rows']):
        e = Eye(**r['eye'], step=1.0)
        rows.append({'page_alphabet': anywhere(e.see(P[S])), 'latin': anywhere(e.see(L))})
        print(i, round(rows[-1]['page_alphabet'] / rows[-1]['latin'], 3), round(time.time() - t), flush=True)
    g = np.array([r['page_alphabet'] / r['latin'] for r in rows])
    out = {'gain_over_letters': {'mean': g.mean(), 'min': g.min(), 'max': g.max(), 'eyes_better': int((g > 1).sum()), 'eyes': len(g)}, 'rows': rows}
    json.dump(out, open(os.path.join(OUT, 'shapes_virtual.json'), 'w'), indent=1); print(out['gain_over_letters'])
