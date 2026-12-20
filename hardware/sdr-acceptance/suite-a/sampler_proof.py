"""Independent enumeration of the revised screens and draws."""
import os as _os
# This driver proves the transient instrument, not the steady state.
_os.environ.setdefault('SDR_ENGINE', 'transient')
import os,tempfile
import numpy as np
from core import Design,ROOT,CARRIERS
from prove import fixture
from test_system import peak_current
from signals import sweep

with tempfile.TemporaryDirectory(dir=ROOT) as folder:
    path=fixture(folder)
    os.environ['SDR_DESIGN']=str(path)
    d=Design()
    d.quick=False
    seen=[]
    def score(corner):
        seen.append(corner)
        return [corner['params']['r_in'],1]
    d.sample(CARRIERS[0],score)
    assert len(seen)==1+8+18
    assert all(r['supply']==5 and r['screen'] for r in seen[1:9])
    for row in seen[9:]:
        v=row['at25']['r_in']
        assert v in (49.5,50.5) and row['at25']['r_out']==1010
        signed=-1 if v==49.5 else 1
        assert np.isclose(row['params']['r_in'],v*(1+signed*abs(row['temp']-25)*.0001))
    # A fixed row still consumes both draws.
    with (path/'parts.csv').open('a') as f:
        f.write('R3,X,,,,,,0,0,0\n')
    rng=np.random.default_rng(1)
    draws={}
    for c in CARRIERS:
        seen.clear()
        d.sample(c,score,random=True)
        for row in seen:
            if 'draw' in row:
                draws[row['draw']]=(c,row)
    assert draws
    for n in range(200):
        bits=rng.integers(2,size=6)
        temp,carrier,rail=rng.integers(3,size=3)
        if n in draws:
            c,row=draws[n]
            assert c==CARRIERS[carrier] and row['temp']==(15,25,35)[temp]
            assert row['supply']==(4.5,5,5.25)[rail]
            assert row['at25']['r_in']==49.5+bits[0]
    offsets=[]
    sweep([10000,15000,20000],lambda f:offsets.append(f) or int(f==15000))
    assert offsets[-2:]==[12500,17500]
    for peak in (90,110):
        current=np.zeros((2,200))
        current[:,50:151]=peak*1e-6/2
        assert np.isclose(peak_current(current,1000),peak)
    print('Sampler, midpoint and sliding-current proofs passed')
