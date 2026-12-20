"""Prove the steady state against ngspice, and that the comparison can fail.

Clean: each sampled response of the switch-mixer fixture agrees with a
transient of the same deck. Seeded: the steady state is computed with the
mixer capacitors 5 % high and must be rejected. Refusal: a behavioural mixer
is declined, not computed. Campaign: a verdict that changes on the half step
repeat is withheld. Run from anywhere with the project's Python.
"""
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
os.environ['SDR_DESIGN'] = str(ROOT/'fixtures/switchmix')
sys.path.insert(0, str(ROOT))

import numpy as np

import core
import pss
import steady
from check import checked

base = checked()
NOMINAL = tuple((r['param'], float(r['nominal'])) for r in base.parts if r['param'])


def unit():
    return core.instance(base, 6765000, 5, 25, NOMINAL, NOMINAL, 1)


def clean(samples):
    for c, g, f in samples:
        start = time.time()
        d = core.instance(base, c, 5, 25, NOMINAL, NOMINAL, 1)
        steady.check(d, c, g, f, steady.Receiver(d, c, g))
        x = steady.compared[-1]
        print(f"clean {c} {g} {f:+d} Hz: {x['db']:.4f} dB, {x['relative']:.3%}, "
              f"{time.time() - start:.1f} s", flush=True)


def seeded():
    d = unit()
    lines = d.simulate
    wrong = dict(d.corner, params=dict(d.corner['params'], csamp=4.7e-9 * 1.05))

    class Faulty:
        drive = staticmethod(d.drive)
        config = d.config
        corner = wrong
        simulate = staticmethod(lambda corner, *a, **k: lines(corner, *a, **k))
    faulty = steady.Receiver(Faulty, 6765000, 'low')
    try:
        steady.check(d, 6765000, 'low', 100000, faulty)
    except steady.OracleMismatch as e:
        print('seeded: rejected,', e)
    else:
        raise SystemExit('seeded fault passed the oracle')


def refusal():
    for line in ('b1 a1 0 v=v(a0)*cos(time)', 'd1 a1 0 dm', 'q1 a b c qm', 'v2 a1 0 pwl(0 0 1 1)'):
        try:
            pss.Circuit([line, 'c1 a1 0 1n', 'r1 a1 a0 1k', 'r2 a0 0 1k'], ['a1', 'a0'])
        except pss.Unsupported as e:
            print('refused:', e)
        else:
            raise SystemExit('accepted ' + line)


def halving():
    """Drive the real campaign with a figure which only fails when finer."""
    import pytest

    def run(fine):
        def fn(u, result):
            margin = fine if u.refinement == 2 else 1.
            core.track(result, margin, margin, dict(carrier=6765000,unit="dB"))
        fn.__name__ = 'test_carriers'
        fn.__globals__['CARRIERS'] = (6765000,)

        class Design:
            quick = True
            drive = base.drive
            parts = []

            def sample(self, c, measure, **kwargs):
                measure(dict(temp=25, supply=5, params={}, at25={}, nominal=True))
        Design.__getattr__ = lambda self, name: getattr(base, name)
        result = dict(worst=None, margin=None, case=None)
        real = core.instance
        core.instance = lambda b, c, s, t, p, a, scale, w=0: type('U', (), dict(refinement=scale))()
        try:
            core.campaign(fn)(Design(), result)
        finally:
            core.instance = real
        return result
    assert run(1.)['margin'] == 1.
    try:
        run(-1.)
    except pytest.skip.Exception as e:
        print('halving: withheld,', str(e)[:40])
    else:
        raise SystemExit('a verdict changing with the step was accepted')


if __name__ == '__main__':
    refusal()
    halving()
    seeded()
    clean([(c, g, f) for c, g, f in ((6765000, 'low', 10000), (6765000, 'high', -100000),
                                      (13560000, 'low', -30000), (29700000, 'high', 100000))])
