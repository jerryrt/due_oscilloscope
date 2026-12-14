"""RF to envelope check for a transducer with explicitly known I/Q signs.

Only the design-wide sign searches are replaced. Independently check their
answers in both windows on the two actual test densities at the test gain.
"""
from pathlib import Path
import os
import sys
import tempfile
from unittest.mock import patch

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import test_rx
import transmit
from link_proof import fixture, prepare, validate
from core import CARRIERS, instance

c=CARRIERS[0]


def units(d):
    params=tuple((r['param'],float(r['nominal'])) for r in d.parts if r['param'])
    for scale in (1,2):
        for window in (0,1):
            yield instance(d,c,5,25,params,params,scale,window)


def tx_sign(d):
    # The instrument emits only the upper fundamental and upper third.
    for unit in units(d):
        a,b,_=transmit.raw(unit,c,30000)
        assert abs(a)>.3 and abs(b)<1e-5
    return 1


def rx_sign(d):
    # x=sin, y=-cos, so imag(I * conjugate(Q)) must be positive.
    for unit in units(d):
        assert test_rx.sense(*test_rx.sampled(unit,c,'high',30000))==1
    return 1


if __name__=='__main__':
    os.environ.pop('SDR_JOURNAL',None)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        path=fixture(folder)
        prepare(path,False)
        os.environ['SDR_DESIGN']=str(path)
        # Warm the two sign checks once on the instrument as soon as
        # the first model asks. Share checks between the density workers.
        import threading
        from functools import lru_cache
        def once(fn):
            lock=threading.Lock()
            check=lru_cache(None)(fn)
            def call(d):
                with lock:
                    return check(d)
            return call
        with patch.object(transmit,'convention',once(tx_sign)),patch.object(test_rx,'rx_sense',once(rx_sign)):
            validate(path)
