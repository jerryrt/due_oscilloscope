"""Exercise FFT bins, validation, paired filter readings and TX reuse."""
import os,tempfile
from unittest.mock import patch
import numpy as np
import pytest
import core,tones,test_rx,test_limits,transmit
from prove import fixture


def verify(path,broken):
    d=core.Design()
    d.quick=False
    c=6765000
    calls=[]
    def pins(unit,drive,src,nodes,duration,step):
        n=round(duration*1000/step)
        t=.001+(unit.window+np.arange(n)/n)*duration*1e-6
        signal=np.zeros_like(t)
        for line in src.splitlines():
            if not line.startswith('Vtone'):
                continue
            _,amplitude,hz,_,_,phase=map(float,line.split('SIN(')[1].rstrip(')').split())
            f=hz if duration==1000 else hz-c
            factor=(.1 if broken else .01) if duration==1000 else (.5 if broken and abs(f)==100000 else 1)
            signal+=factor*amplitude/2*np.sin(2*np.pi*f*t+np.deg2rad(phase))
        return np.array([t]+([signal] if duration==1000 else [])+[1.65+signal]*2)
    def single(unit,c,g,f,exempt=False):
        return np.ones(2)*(.5 if broken and abs(f)==100000 else 1)
    def filt(unit,c,drive,supply,temp,params,f,step):
        return [50e-6*(1 if f==c else .1 if broken else .01)]*2
    def tx(unit,c,f,**kw):
        calls.append(unit.window)
        t=.001+unit.window*.0002+np.arange(100000)*2e-9
        return transmit.Record(t,(0 if kw.get("amplitude")==0 else .3)*np.sin(2*np.pi*(c+f)*t)),c,50
    with patch.object(tones,'transient',pins),patch.object(test_rx,'response',single),patch.object(test_limits,'filter_pair',filt),patch.object(transmit,'tx',tx):
        for scale in ((1,2),(2,2)):
            for w in (0,1):
                unit=core.instance(d,c,5,25,(),(),scale,w)
                for offsets,broadcast in ((test_rx.LINES,False),(tones.AM,True)):
                    values=tones.group(unit,c,'low',offsets,50e-6,broadcast)
                    expected={f:(.1 if broken else .01) if broadcast else single(unit,c,'low',f)
                              for f in offsets}
                    assert tones.validated(values,expected)
                for fn,target in [(test_rx.test_rx_flat,-6.020599913 if broken else 0),
                                  (test_limits.test_broadcast,.1 if broken else .01)]:
                    r=dict(worst=None)
                    fn.__wrapped__(unit,r)
                    assert (r['margin']<0)==broken and np.isclose(r['worst'],target),r
                transmit.raw(unit,c,30000)
                transmit.corrected(unit,c,30000)
    # At each density both signs and one quiet trace share each window.
    # The convention also measures a driven and a quiet record.
    assert len(calls)==14,calls
    assert not tones.validated(None,{})
    assert not tones.validated({1:1},{1:1.01})
    print('broken' if broken else 'clean','group and TX reuse checks passed')


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=core.ROOT) as folder:
        path=fixture(folder)
        os.environ['SDR_DESIGN']=str(path)
        for broken in (False,True):
            verify(path,broken)
