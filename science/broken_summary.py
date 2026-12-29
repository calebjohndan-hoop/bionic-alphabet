"""Pulls the broken-electrode tests together. Writes results/broken_summary.json."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from study import OUT
load = lambda n: json.load(open(os.path.join(OUT, n + '.json')))

if __name__ == '__main__':
    A, B, C = load('broken')['rows'], load('electrodes_known'), load('maker')
    rows = [{**a, 'electrodes_known': b['electrodes_known'], **{k: c[k] for k in ('page', 'page_anywhere', 'latin_anywhere')}} for a, b, c in zip(A, B, C)]
    ok = [r for r in rows if r['personal'] > 0]
    groups = {'all': ok, '40 or more': [r for r in ok if r['working'] >= 40], '20 to 39': [r for r in ok if 20 <= r['working'] < 40], 'under 20': [r for r in ok if r['working'] < 20]}
    out = {'users': len(rows), 'left_out': len(rows) - len(ok), 'groups': {}}
    for n, q in groups.items():
        out['groups'][n] = {'users': len(q), **{k: float(np.mean([r[k] / r['personal'] for r in q])) for k in ('latin', 'shared', 'electrodes_known', 'page')},
                            'worst_electrodes_known': float(min(r['electrodes_known'] / r['personal'] for r in q)),
                            'fails': {k: sum(r[k] == 0 for r in q) for k in ('latin', 'shared', 'electrodes_known', 'page')}}
    big = [r for r in rows if r['working'] >= 20]; g = [r['page'] / r['latin'] for r in big]; h = [r['page_anywhere'] / r['latin_anywhere'] for r in big if r['latin_anywhere'] > .002]
    out['page_against_letters'] = {'users_20_or_more': len(big), 'mean': float(np.mean(g)), 'min': min(g), 'max': max(g), 'better': sum(x > 1 for x in g),
                                   'anywhere': {'users': len(h), 'mean': float(np.mean(h)), 'min': min(h), 'max': max(h), 'better': sum(x > 1 for x in h)}}
    out['by_eye'] = {k: float(np.mean([r['electrodes_known'] / r['personal'] for r in ok if r['eye'] == k])) for k in (1, 2, 3, 4)}
    json.dump(out, open(os.path.join(OUT, 'broken_summary.json'), 'w'), indent=1); print(json.dumps(out, indent=1))
