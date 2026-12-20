"""Focused schedule, repeat and referral checks. Run with timeout 30 python3 -B sample_proof.py."""
import os
from unittest.mock import patch
import numpy as np
import pytest
from core import ALL, CARRIERS, TX, Design, ROOT, campaign, track, carriers_for, instance, near
from test_system import protection_cases
from test_rx import rolling_fits, noise

ports=['RF_RX','RF_TX']
routine=list(protection_cases(TX[1],ports,False))
assert len(routine)==10 and all(r['hz']==13570000 for r in routine)
for p in ports:
    cases=[r for r in routine if r['port']==p]
    assert len(cases)==5 and cases[0]['due'] is False
    assert {(r['mode'],r['gain'],r['shield_first']) for r in cases[1:]}=={
        (mode,g,p==ports[0]) for mode,g in [('reset','low'),('rx','low'),('rx','high'),('tx','low')]}
assert len(list(protection_cases(TX[1],ports[:1],False)))==9
long=[r for c in ALL for r in protection_cases(c,ports,True)]
assert len(long)==204
for r in long:
    assert r['carrier'] in (TX if r.get('mode')=='tx' else CARRIERS)
assert carriers_for('test_tx_flat',False)==TX
assert carriers_for('test_recovery',False)==(13560000,)
assert carriers_for('test_broadcast',False)==CARRIERS[::2]
assert near(.01-.009,.009,dict(unit='V/V'))
assert not near(.01-.008,.008,dict(unit='V/V'))
for us in (100,1000):
    t=np.arange(150*us)*1e-6/150
    fits=rolling_fits(t,np.sin(2*np.pi*30000*t),np.cos(2*np.pi*30000*t))
    assert fits.shape==(2,len(t)-10000+1) and np.allclose(fits,1)

os.environ['SDR_DESIGN']=str(ROOT/'fixtures'/'switchmix')
d=Design()
d.quick=False
d.long_check=False
seen=[]
@campaign
def test_silent(unit,result):
    seen.append((unit.refinement,unit.window))
    assert unit.nominal
    track(result,margin(unit),0,dict(unit='dB'))

def run():
    seen.clear()
    test_silent(d,dict(worst=None))
margin=lambda unit:1.1
run()
assert seen==[(1,0)]
margin=lambda unit:1.
run()
assert seen==[(1,0),(2,0),((1,2),0),((1,2),1),((2,2),0),((2,2),1)]
for flip in [(2,0),((1,2),1)]:
    margin=lambda unit:-.1 if (unit.refinement,unit.window)==flip else .1
    with pytest.raises(pytest.skip.Exception):
        run()

c=TX[1]
unit=instance(d,c,4.5,35,(),(),1)
unit.nominal=False
def ac(base,hz,drive,supply,temp,params):
    gain=np.ones(10)*(30 if temp==25 else 15)
    return np.arange(1,11)*10000,gain,gain*0,gain*2,gain*0
def response(nom,hz,g,f):
    assert nom.corner['temp']==25 and nom.corner['supply']==5
    return np.array([31.,61.])+(f>0)
with patch('test_rx.noise_gain',ac),patch('test_rx.response',response),patch('test_rx.referred',lambda *args:args[-2:]):
    assert noise(unit,c,'high')==((15.5,30.5),)*2
print('Schedules, recovery fits, verdict changes and scaled referral passed')
