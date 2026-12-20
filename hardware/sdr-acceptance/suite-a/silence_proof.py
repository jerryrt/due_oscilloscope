"""Compare shared and separate zero-input ngspice decks at both signs."""
import os
import numpy as np
from core import Design,ROOT,TX,CARRIERS,instance
from signals import tx
from transmit import unmodulated,QUIET_OFFSETS
from test_rx import fit_line,wave,silence

def unit(name,c):
    os.environ['SDR_DESIGN']=str(ROOT/'fixtures'/name)
    return instance(Design(),c,5,25,(),(),1)

c=CARRIERS[0]
rx=unit('gain',c)
a=[silence(rx,c,'low',f) for f in QUIET_OFFSETS]
assert rx.decks['transient']['attempts']==1
for f,(values,clipped) in zip(QUIET_OFFSETS,a):
    direct,flag=fit_line(wave(rx,c,'low',f,0,allow_clip=True),f)
    assert flag==clipped and np.allclose(direct,values,rtol=1e-10,atol=1e-12)

c=TX[0]
d=unit('levelspur',c)
for bias in ((0,0),(.01,-.02)):
    count=d.decks.get('transient',{}).get('attempts',0)
    a=[unmodulated(d,c,f,'low',bias) for f in QUIET_OFFSETS]
    assert d.decks['transient']['attempts']==count+1
    for f,values in zip(QUIET_OFFSETS,a):
        rec,lo,_=tx(d,c,f,amplitude=0,bias=bias)
        assert np.allclose(values,[rec.line(lo+f),rec.line(lo-f)],rtol=1e-10,atol=1e-12)
print('Shared RX and TX silence matches separate decks, including clipping and two TX biases')
