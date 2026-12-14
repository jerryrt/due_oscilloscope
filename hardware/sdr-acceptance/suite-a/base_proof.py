"""Third-filter regression through the production sampler and verdicts."""
import json
import os
import shutil
import tempfile

import numpy as np
import pytest

from check import checked
from core import ROOT, CARRIERS
from test_limits import test_broadcast, test_dac_load
import test_limits
from test_tx import test_tx_harmonics
import transmit

C=CARRIERS[0]


def verdict(test,d,bad,expected):
    r=dict(worst=None)
    if bad:
        with pytest.raises(AssertionError):
            test(d,r)
    else:
        test(d,r)
    assert r['completed'] and (r['margin']<0)==bad
    assert np.isclose(r['worst'],expected,rtol=1e-6),r
    print(test.__name__,r['worst'],r['case'],flush=True)
    return r['case']


def exercise(folder):
    path=folder/'delivery'
    shutil.copytree(ROOT/'behavioural'/'seeded',path)
    os.environ['SDR_DESIGN']=str(path)
    config=path/'design.json'
    cfg=json.loads(config.read_text())
    for value in ('HIGH','base',None,False,'',0):
        config.write_text(json.dumps(dict(cfg,filter_6p765=value)))
        with pytest.raises(ValueError,match='filter_6p765'):
            checked()
    for value in (None,'LOW','BASE'):
        fields=cfg.copy()
        if value is None:
            del fields['filter_6p765']
        else:
            fields['filter_6p765']=value
        config.write_text(json.dumps(fields))
        d=checked()
        d.quick=False
        base=value=='BASE'
        for c,code in zip(CARRIERS,[2 if base else 0,1,1]):
            for mode,g in [('rx','low'),('rx','high'),('tx','low'),('idle','low'),('reset','low')]:
                assert f'.param jumper={code}\n' in d.drive(mode,c,g)
        assert '.param jumper=0\n' in d.drive('rx',C,'low','LOW')
        corner=dict(supply=5,temp=25,params={'probe':4900})
        _,gain,_=d.simulate(corner,d.drive('rx',C,'low'),'V1 RF_RX 0 AC 1',
                            'ac lin 1 1k 1k','v(a1)',noise=C)
        assert np.isclose(gain[0],15.8113883 if base else 31.6227766)
        if value=='LOW':
            continue
        verdict(test_dac_load,d,base,1/(4900*.999) if base else .0001)

    # Supply analytic RF amplitudes only. Retain both gains, each window,
    # midpoint selection, part screening, joint vectors and convergence.
    for fault in (None,'BASE','LOW'):
        seen=set()
        def amplitudes(board,c,drive,supply,temp,params,hz,scale):
            j=('LOW','HIGH','BASE')[int(drive.split('.param jumper=')[1][0])]
            seen.add((c,j))
            ratio=.1 if j==fault and temp==15 else .01
            a=50e-6*(1 if hz==c else ratio*hz/1705000)
            return a,a
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(test_limits,'filter_pair',amplitudes)
            case=verdict(test_broadcast,d,bool(fault),.1 if fault else .01)
            assert seen=={(C,'LOW'),(C,'BASE'),(CARRIERS[1],'HIGH'),(CARRIERS[2],'HIGH')}
            if fault:
                assert case['jumper']==fault and case['temp']==15 and case['carrier']==C

    # A 2nd harmonic only on BASE. Use the actual TX power denominator,
    # sign convention and harmonic verdict with known spectral coefficients.
    for fault in (False,True):
        def spectrum(unit,c,f,gain,x):
            base='.param jumper=2\n' in unit.drive('tx',c,gain)
            ratio=.02 if base and fault and unit.corner['temp']==15 else .005
            record=transmit.Spectrum.restore([(c+f,.3),(c-f,0),(c,0)],[(2*c,.3*ratio)])
            return record,c,0
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(transmit,'spectra',spectrum)
            patch.setattr(transmit,'unmodulated',lambda *args:(0j,0j))
            case=verdict(test_tx_harmonics,d,fault,.02 if fault else .005)
            if fault:
                assert case['carrier']==C and case['spur_hz']==2*C


if __name__=='__main__':
    os.environ.pop('SDR_JOURNAL',None)
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        from pathlib import Path
        exercise(Path(folder))
    print('BASE checks passed')
