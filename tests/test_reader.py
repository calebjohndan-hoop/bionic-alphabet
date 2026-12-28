"""The simulated reader and the symbol picker, against cases with known answers."""
import os, sys
from math import erf
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'science'))
from reader import gram, hits, draws, d2, pick
from alphabets import LETTERS, latin, braille, pool


def test_two_symbols_match_theory():
    # with two symbols the chance of a correct answer is Phi(d / 2 sigma)
    P = np.array([[1., 0, 0], [0, 1., 1.]]); d = np.sqrt(3)
    for s in (.5, 1., 2.):
        want = .5 * (1 + erf(d / (2 * s) / np.sqrt(2)))
        assert abs(hits(gram(P), s, draws(2, 200000)).mean() - want) < .003


def test_limits():
    P = np.eye(26)
    assert hits(gram(P), .01, draws(26)).mean() == 1
    assert abs(hits(gram(P), 1e4, draws(26)).mean() - 1 / 26) < .005


def test_picker_finds_the_spread_out_set():
    # four tight clusters: the best four are one from each
    X = np.repeat(np.eye(4) * 5, 5, 0) + np.random.default_rng(0).normal(0, .01, (20, 4))
    S, _ = pick([d2(gram(X))], [1.], n=4)
    assert sorted(S // 5) == [0, 1, 2, 3]


def test_alphabets():
    assert latin().shape == braille().shape == (26, 60)
    L = latin().reshape(26, 6, 10)[LETTERS.index('T')]
    assert L[0].sum() > L[3].sum()  # the bar of the T is at the top
    n = pool(200).sum(1); assert n.min() >= 4 and n.max() <= 14


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'): f(); print('ok', n)
