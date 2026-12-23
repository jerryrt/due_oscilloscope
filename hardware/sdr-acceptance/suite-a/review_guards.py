"""Capped local checks: timeout 30 python3 -B review_guards.py."""
import os
from unittest.mock import patch

import numpy as np
import pytest

import core
import pss
import signals
import test_limits
from core import CARRIERS


def storage():
    for rows in (['l1 a 0 1m','l2 b 0 2m','k1 l1 l2 1'],
                 ['c1 a b 1u','c2 b 0 1e-22']):
        with pytest.raises(pss.Unsupported, match='storage'):
            pss.Circuit(rows+['r1 a 0 1k','r2 b 0 1k'], ['a'])
    with pytest.raises(pss.Unsupported):
        pss.checked_solve(np.array([[1.,1.],[1.,1.+1e-12]]),np.ones(2))


def clipping():
    def reduce(v):
        t=np.array([0,1,1,1.001,2,3,4])*1e-6
        return signals.windows(np.array([t,v]),['v(a1)'],0,4,4,0,10,
                               False,False,False,True,[])
    v=np.full(7,1.65)
    v[2]+=2e-11
    v[3]=2.76
    assert reduce(v)[0].clipped
    v[2]=1.7
    with pytest.raises(ValueError,match='conflicting'):
        reduce(v)


def reductions(d):
    # Near margins trigger both density and window checks.
    for fault in ('step','window'):
        @core.campaign
        def probe(u,r):
            step,span=core.resolution(u.refinement)
            changed=step==2 if fault=='step' else u.window==1
            core.track(r,-.1 if changed else .1,1.,dict(unit='dB'))
        with pytest.raises(pytest.skip.Exception,match='verdict changed'):
            probe(d,dict(worst=None))


def broadcast(d):
    seen=set()
    def trace(u,drive,src,nodes,duration,step,corner,fixed_window):
        assert fixed_window and duration==200 and nodes=='v(filt) v(a1) v(a0)'
        hz=int(src.split('SIN(0 ')[1].split(')')[0].split()[1])
        seen.add((u.window,u.refinement,hz))
        span=core.resolution(u.refinement)[1]
        t=.001+(2*(span-1)+u.window)*.001+np.arange(4000)*5e-8
        v=(0 if "SIN(0 0 " in src else 1 if hz==CARRIERS[0] else .031*hz/1705000)
        return t,v*np.sin(2*np.pi*hz*t),np.ones_like(t),np.ones_like(t)
    d.quick=True
    with patch.object(signals,'transient',trace):
        test_limits.test_broadcast(d,dict(worst=None))
    for w in (0,1):
        for scale in (((1,2),(2,2)) if w else (1,2,(1,2),(2,2))):
            assert {hz for a,b,hz in seen if a==w and b==scale}=={
                CARRIERS[0],*test_limits.AM}


if __name__=='__main__':
    os.environ['SDR_DESIGN']=str(core.ROOT/'fixtures/switchmix')
    d=core.Design()
    d.quick=False
    storage()
    clipping()
    reductions(d)
    broadcast(d)
    print('Storage, duplicate knot, clipping, repeat margin and RX-8 guards passed')


def standin_filter(scales=(1,2,(1,2),(2,2))):
    """Real unity filter behind 50 ohms, checked at carrier and AM."""
    from time import monotonic
    os.environ['SDR_DESIGN']=str(core.ROOT.parent/'stand-in')
    d=core.Design()
    c=CARRIERS[0]
    drive=d.drive('rx',c,'low')
    for scale in scales:
        start=monotonic()
        results=[]
        for f in (c,1705000):
            a=test_limits.filter_pair(d,c,drive,5,25,(),f,scale)
            assert np.allclose(a,50e-6,rtol=.002,atol=0),a
            results.append(a)
        ratio=np.divide(*results[::-1])
        assert np.all(ratio>10**(-30/20))
        print('RX-8 unity fixture',scale,ratio,monotonic()-start,flush=True)
    assert d.decks['transient']['attempts']==3*len(scales)
