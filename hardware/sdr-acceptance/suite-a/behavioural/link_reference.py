"""RF to envelope check for a transducer with explicitly known I/Q signs.

Independently check the production sign searches against known
answers in the initial window on the two actual test densities at the test gain.
"""
from pathlib import Path
import os
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import test_rx
import transmit
from link_proof import fixture, prepare, validate
from core import CARRIERS, instance, windows

c=CARRIERS[0]


def units(d):
    params=tuple((r['param'],float(r['nominal'])) for r in d.parts if r['param'])
    for scale in (1,2):
        for window in windows(scale):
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


def check_signs(d):
    assert tx_sign(d)==transmit.convention(d)
    assert rx_sign(d)==test_rx.rx_sense(d)


if __name__=='__main__':
    os.environ.pop('SDR_JOURNAL',None)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        path=fixture(folder)
        prepare(path,False)
        os.environ['SDR_DESIGN']=str(path)
        validate(path)
