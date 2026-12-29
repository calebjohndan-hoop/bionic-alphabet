"""Figures 1 and 3 of the paper, at journal column size. Writes PDFs into paper/."""
import json, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
from figures import ROOT, eyes, symbols

K, G, B, R = '#101418', '#00753f', '#1f57c3', '#c4161c'
load = lambda n: json.load(open(os.path.join(ROOT, 'results', n + '.json')))


def results(path):
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Liberation Sans', 'Arial', 'DejaVu Sans'], 'pdf.fonttype': 42,
                         'font.size': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 8})
    f, (a, b) = plt.subplots(2, 1, figsize=(3.4, 4.75), gridspec_kw=dict(hspace=.62, left=.215, right=.975, top=.9, bottom=.085, height_ratios=[4, 4.3]))
    kept = load('main')['kept']
    marks = {'braille': dict(marker='s', mfc='w', mec=K, mew=1.1, ms=5, label='Braille'), 'latin': dict(marker='s', color=K, ms=5, label='Normal letters'),
             'borrowed': dict(marker='o', mfc='w', mec=G, mew=1.3, ms=5.5, label="One other person's set"), 'shared': dict(marker='o', color=G, ms=6, label='Shared set')}
    for n, s in marks.items(): a.plot(100 * np.array(kept[n]), range(4), ls='', zorder=3, clip_on=False, **s)
    a.set(yticks=range(4), yticklabels=[f'Person {i}' for i in range(1, 5)], ylim=(3.6, -.6))
    a.legend(loc='lower left', bbox_to_anchor=(-.2, 1.0), ncol=2, frameon=False, fontsize=7.5, handletextpad=.3, columnspacing=1.2, borderaxespad=.2)

    rows = [{**x, 'electrodes_known': y['electrodes_known']} for x, y in zip(load('broken')['rows'], load('electrodes_known')) if x['personal'] > 0]
    groups = [('40 to 60', [r for r in rows if r['working'] >= 40]), ('20 to 39', [r for r in rows if 20 <= r['working'] < 40]), ('5 to 18', [r for r in rows if r['working'] < 20])]
    kinds = {'electrodes_known': (B, 'D', 'Working electrodes known, eye not'), 'shared': (G, 'o', 'Shared set'), 'latin': (K, 's', 'Normal letters')}
    for i, (name, q) in enumerate(groups):
        for j, (n, (c, m, lab)) in enumerate(kinds.items()):
            v = 100 * np.array([r[n] / r['personal'] for r in q]); y = i + (j - 1) * .27
            order = np.argsort(v); off = np.empty(len(v)); off[order] = np.resize([0, .07, -.07], len(v))
            b.plot(v, y + off, ls='', marker=m, ms=2.2, color=c, alpha=.35, mew=0, clip_on=False)
            b.plot(v.mean(), y, ls='', marker=m, ms=6 if m != 'D' else 5.6, color=c, mec='w', mew=.8, zorder=4, clip_on=False, label=lab if i == 0 else None)
    b.set(yticks=range(3), yticklabels=[f'{n}\n(n = {len(q)})' for n, q in groups], ylim=(2.5, -.5), xlabel="Noise tolerance (% of the personal set)", ylabel='Working electrodes')
    b.legend(loc='lower left', bbox_to_anchor=(-.2, 1.0), ncol=2, frameon=False, fontsize=7.5, handletextpad=.3, columnspacing=1.2, borderaxespad=.2)
    for ax, l in ((a, 'a'), (b, 'b')):
        ax.axvline(90, color=R, lw=1, zorder=1); ax.set(xlim=(0, 104), xticks=range(0, 101, 20)); ax.grid(axis='x', color='#dde1e4', lw=.6); ax.set_axisbelow(True)
        ax.tick_params(length=0); [ax.spines[s].set_visible(False) for s in ('top', 'right', 'left')]
        ax.text(-.235, 1.19 if l == 'a' else 1.17, l, transform=ax.transAxes, fontweight='bold', fontsize=10)
    f.savefig(path); return f


if __name__ == '__main__':
    results(f'{ROOT}/paper/results.pdf'); symbols(f'{ROOT}/paper/symbols.pdf')
