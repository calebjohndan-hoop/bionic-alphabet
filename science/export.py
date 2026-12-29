"""Writes docs/data.json for the web page and tests/golden.json for the browser tests."""
import json, os, sys
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import LETTERS, latin, braille, pool
from study import OUT
ROOT = os.path.join(os.path.dirname(__file__), '..')

P, L, B = pool(), latin(), braille()
load = lambda n: json.load(open(os.path.join(OUT, n)))
main, checks, virtual, shapes = [load(n + '.json') for n in ('main', 'checks', 'virtual', 'shapes')]
new_eyes = load('shapes_virtual.json')['gain_over_letters']


def by_letter(S):
    """Give each letter the symbol that looks most like it. Does not change any score."""
    G = P[np.array(S)]; U = lambda A: A / np.linalg.norm(A, axis=1, keepdims=True)
    return G[linear_sum_assignment(-(U(L) @ U(G).T))[1]].astype(int).tolist()


main_ = {k: v for k, v in main.items() if k != 'sets'}
data = {'eyes': {k: {**v, 'od': list(v['od'])} for k, v in EYES.items()}, 'letters': LETTERS,
        'sets': {'latin': np.round(L, 3).tolist(), 'braille': B.astype(int).tolist(),
                 # the set shown on the page: science/shapes.py, made for all four eyes
                 'shared': by_letter(shapes['sets']['shared_withoutall']),
                 'main_test': by_letter(main['sets']['shared_all']),
                 **{f'personal{k}': by_letter(main['sets'][f'personal{k}']) for k in EYES}},
        'main': main_, 'checks': {k: {'mean_kept': v['mean_kept'], 'kept': v['kept']} for k, v in {**checks, 'anywhere': shapes}.items()},
        'virtual': virtual['summary'],
        'shape_gain': shapes['gain_over_letters'], 'new_eyes': new_eyes,
        'broken': load('broken_summary.json'), 'glimpses': load('glimpses.json'), 'looks': 100}
json.dump(data, open(os.path.join(ROOT, 'docs', 'data.json'), 'w'), separators=(',', ':'))
with open(os.path.join(ROOT, 'docs', 'alphabet.csv'), 'w') as f:
    f.write('letter,electrodes on (Argus II row and column),how many\n')
    for c, g in zip(LETTERS, data['sets']['shared']):
        on = [f"{'ABCDEF'[i // 10]}{i % 10 + 1}" for i, v in enumerate(g) if v]
        f.write(f"{c},{' '.join(on)},{len(on)}\n")
# the first 1,000 shapes, 60 electrodes packed in 15 hex digits, for the alphabet maker
json.dump([format(int(''.join(map(str, p)), 2), '015x') for p in P[:1000].astype(int)], open(os.path.join(ROOT, 'docs', 'shapes.json'), 'w'), separators=(',', ':'))
pat = [L[0], L[22], B[25], np.array(data['sets']['shared'][6], float)]
gold = {k: np.round(Eye(**p).see(np.array(pat))[:, ::7], 5).tolist() for k, p in EYES.items()}
json.dump({'patterns': [np.asarray(a, float).tolist() for a in pat], 'every': 7, 'pictures': gold},
          open(os.path.join(ROOT, 'tests', 'golden.json'), 'w'))
