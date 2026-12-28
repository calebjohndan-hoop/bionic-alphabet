"""Figures for the paper, README and project page."""
import json, os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye, XR, YR
ROOT = os.path.join(os.path.dirname(__file__), '..')
fm.fontManager.addfont(os.path.join(os.path.dirname(__file__), 'Jost-400.ttf')); plt.rcParams['font.family'] = 'Jost'
plt.rcParams['svg.fonttype'] = 'path'
D = json.load(open(os.path.join(ROOT, 'docs', 'data.json')))
GLOW = LinearSegmentedColormap.from_list('g', ['#000', '#60340a', '#d68e2e', '#ffdb8c', '#fffae8'])
K, G, R, S = '#101418', '#00753f', '#c4161c', '#50585f'
E = {k: Eye(**p) for k, p in EYES.items()}


def dots(ax, p, on='#ffe3a3', off='#6b685f', bg='#050506'):
    ax.set_facecolor(bg)
    for e, v in enumerate(p):
        ax.add_patch(plt.Circle((e % 10, e // 10), .4, fc=(*matplotlib.colors.to_rgb(on), float(v)), ec=off, lw=.6))
    ax.set(xlim=(-.8, 9.8), ylim=(5.8, -.8), aspect='equal', xticks=[], yticks=[])


def seen(ax, k, p):
    e = E[k]; ax.imshow(e.see(np.array(p, float))[0].reshape(e.shape), cmap=GLOW, origin='lower', extent=(*XR, *YR), interpolation='bicubic', vmin=0, vmax=1)
    cx, cy = EYES[k]['x'] / 275 - 1.5, -EYES[k]['y'] / 275
    ax.set(xlim=(cx - 14, cx + 14), ylim=(cy - 12, cy + 12), xticks=[], yticks=[])


def eyes(path, letter='R', size=(11, 4.1), dpi=170, dark=True):
    i = D['letters'].index(letter); bg, fg = ('#050506', '#f2f0ea') if dark else ('#fff', K)
    f, A = plt.subplots(2, 5, figsize=size, facecolor=bg, gridspec_kw=dict(wspace=.04, hspace=.06, left=.105, right=.995, top=.9, bottom=.01))
    for r, (s, name) in enumerate([('latin', f'The letter\n{letter}'), ('shared', f'New symbol\nfor {letter}')]):
        dots(A[r, 0], D['sets'][s][i])
        A[r, 0].text(-1.4, 2.5, name, color=fg, fontsize=13, ha='right', va='center')
        for k in EYES: seen(A[r, k], k, D['sets'][s][i])
    for c, t in enumerate(['What is sent', 'Person 1 sees', 'Person 2', 'Person 3', 'Person 4']): f.text(A[0, c].get_position().x0 + A[0, c].get_position().width / 2, .945, t, color=fg, fontsize=13, ha='center')
    for a in A.ravel(): [s.set_visible(False) for s in a.spines.values()]
    f.savefig(path, dpi=dpi, facecolor=bg); plt.close(f)


def cover(path):
    f = plt.figure(figsize=(9, 6), facecolor='#fff')
    f.text(.5, .8, 'ONE ALPHABET', ha='center', fontsize=52, color=K); f.text(.5, .675, 'FOR EVERY BIONIC EYE?', ha='center', fontsize=29, color=K)
    for y, c in ((.775, R), (.65, G)): f.add_artist(plt.Line2D([.12, .88], [y, y], color=c, lw=4))
    i = D['letters'].index('R')
    f.add_artist(plt.Rectangle((0, 0), 1, .58, color='#050506', zorder=-1))
    for r, s in enumerate(('latin', 'shared')):
        ax = f.add_axes([.015, .3 - r * .275, .18, .25]); dots(ax, D['sets'][s][i]); [z.set_visible(False) for z in ax.spines.values()]
        for k in EYES:
            ax = f.add_axes([.205 + (k - 1) * .197, .295 - r * .285, .193, .275]); seen(ax, k, D['sets'][s][i]); [z.set_visible(False) for z in ax.spines.values()]
    f.savefig(path, dpi=165); plt.close(f)


def kept(path):
    m = D['main']['kept']; f, ax = plt.subplots(figsize=(6.6, 2.7))
    mk = {'braille': dict(marker='s', mfc='w', mec=K, mew=1.8, ms=7, label='Braille'), 'latin': dict(marker='s', color=K, ms=8, label='Normal letters'),
          'borrowed': dict(marker='o', mfc='w', mec=G, mew=2, ms=8, label="One other person's set, average"), 'shared': dict(marker='o', color=G, ms=9, label='Shared set, made without this eye')}
    for n, s in mk.items(): ax.plot(np.array(m[n]) * 100, range(4), ls='', **s, zorder=3)
    ax.axvline(90, color=R, lw=1.5); ax.text(89, -.52, '90% rule', ha='right', fontsize=10, color=K)
    ax.set(yticks=range(4), yticklabels=[f'Person {i}' for i in range(1, 5)], xlim=(0, 104), ylim=(3.5, -.8), xticks=range(0, 101, 25), xlabel="Noise tolerance, % of a set made for that eye")
    ax.grid(axis='x', color='#d5dade', lw=.8); ax.tick_params(length=0, colors=K); [ax.spines[s].set_visible(False) for s in ('top', 'right', 'left', 'bottom')]
    ax.legend(loc='upper center', bbox_to_anchor=(.45, 1.32), ncol=2, frameon=False, fontsize=10); f.savefig(path, bbox_inches='tight'); plt.close(f)


def symbols(path):
    f, A = plt.subplots(2, 13, figsize=(11, 1.75), gridspec_kw=dict(wspace=.12, hspace=.45, left=.005, right=.995, top=.98, bottom=.12))
    for i, ax in enumerate(A.ravel()):
        for e, v in enumerate(D['sets']['shared'][i]): ax.add_patch(plt.Circle((e % 10, e // 10), .45 if v else .1, fc=K if v else '#aab1b7', lw=0))
        ax.set(xlim=(-.6, 9.6), ylim=(5.6, -.6), aspect='equal'); ax.axis('off'); ax.text(4.5, 7.6, D['letters'][i], ha='center', va='center', fontsize=11, color=K)
    f.savefig(path); plt.close(f)


if __name__ == '__main__':
    eyes(f'{ROOT}/docs/eyes.png'); cover(f'{ROOT}/docs/cover.png'); eyes(f'{ROOT}/paper/eyes.png', dark=False); kept(f'{ROOT}/paper/kept.svg'); symbols(f'{ROOT}/paper/symbols.svg')
