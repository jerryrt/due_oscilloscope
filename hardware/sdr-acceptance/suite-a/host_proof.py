"""Independent mixer equations. Run with timeout 30 python3 -B host_proof.py."""
from unittest.mock import patch
import numpy as np
import pytest
import core
import test_rx as rx
import test_tx
import transmit as tx
import link_model as lk


class Board:
    config={'tx_amplitude_v':.6}
    parts=[]
    def drive(self,*args):
        raise AssertionError('unexpected simulation')


C,F=13560000,30000


def phase(board):
    return np.deg2rad(12 if board.corner['temp']==25 else 18)


def sample(board,c,g,f):
    # Q has unit gain. The LO phase error is the same for both RF tones.
    return 1,-1j*np.exp(1j*phase(board))


def spectrum(board,c,f,g,x):
    # I cos(LO) - Q sin(LO + phase), in units of half the DAC amplitude.
    tx.settings(board.config['tx_amplitude_v'],x)
    m=np.exp(1j*phase(board))
    q=complex(*x[2:])
    lines={c:complex(*x[:2]),c+f:1+m*q,c-f:1-m*q.conjugate(),
           c+3*f:0j,c-3*f:0j}
    return tx.Spectrum.restore(lines.items(),[]),c,0.


def wave(board,c,g,f,drive):
    t=np.arange(1000)/5e6
    angle=2*np.pi*f*t
    return t,1.6+drive*np.sin(angle),1.6-drive*np.cos(angle+phase(board))


def check_pair():
    base=Board()
    cold,hot=[core.instance(base,C,5,temp,(),(),1) for temp in (25,35)]
    with (patch.object(rx,'sampled',sample),patch.object(rx,'rx_sense',return_value=1),
          patch.object(tx,'spectra',spectrum),patch.object(tx,'convention',return_value=1),
          patch.object(tx,'unmodulated',return_value=(0j,0j)),
          patch.object(lk,'noise',return_value=[-105]*4),
          patch.object(lk,'response',return_value=np.ones(2)),
          patch.object(lk,'wave',wave),patch.object(lk,'pin_line',return_value=((0j,0j),False))):
        assert hot.cal is cold
        for fn in (rx.calibration,tx.calibrate):
            fn.cache_clear()
        for board in (cold,hot):
            expected=board is hot
            for f in (F,-F):
                with patch.object(rx,'OFF',(f,)),patch.object(rx,'GAINS',('low',)):
                    result=dict(worst=None)
                    rx.test_rx_image.__wrapped__(board,result)
                    ratio=result['worst']
                result=dict(worst=None,_scores=[])
                test_tx.spectrum(board,result,'sideband')
                assert all((score<0)==expected for score in result['_scores'])
                model=lk.model(board,C,'low',f)
                print(board.corner['temp'],f,ratio,model['rx_image'],model['tx_image'])
                assert abs(model['rx_image']-ratio)<1e-10
                for value in (ratio,model['tx_image']):
                    assert .04<value<.07 if expected else value<1e-8
                _,x=tx.correction(board,C,f)
                assert abs(complex(*x[2:])-np.exp(1j*phase(cold)))<1e-8
            # Changing the operating unit must never trigger a new fit.
            for fn in (rx.calibration,tx.calibrate):
                assert fn.cache_info().misses==1
        for fn,args in [(rx.calibration,(cold,C,'low',-F)),(tx.calibrate,(cold,C,-F,'low',1))]:
            with pytest.raises(ValueError):
                fn(*args)


def one_sided_change():
    """A change to just the second tone must survive the first tone's fit."""
    base=Board()
    board=core.instance(base,C,5,25,(),(),1)
    stages=[]
    changed=False
    def pins(d,c,g,f):
        stages.append(f)
        i,q=sample(d,c,g,f)
        return i,q*(1.08 if changed and f<0 else 1)
    def rf(d,c,f,g,x):
        rec,lo,ma=spectrum(d,c,f,g,x)
        if changed and f<0:
            rec.lines[c-f]+=.08
        return rec,lo,ma
    with (patch.object(rx,'sampled',pins),patch.object(rx,'rx_sense',return_value=1),
          patch.object(tx,'spectra',rf),patch.object(tx,'convention',return_value=1),
          patch.object(tx,'unmodulated',return_value=(0j,0j))):
        matrix=rx.calibration(board,C,'low',F)
        assert stages==[F,-F]
        tx.correction(board,C,F)
        changed=True
        with patch.object(rx,'GAINS',('low',)):
            for measure in (rx.test_rx_image.__wrapped__,
                            lambda d,r:test_tx.spectrum(d,r,'sideband')):
                result=dict(worst=None,_scores=[])
                measure(board,result)
                assert result['case']['offset']==-F
                assert min(result['_scores'])<0<max(result['_scores'])
        assert rx.calibration(board,C,'low',F) is matrix


def agreement():
    # An invalid late noise gain must still withhold a model, independently
    # of whether any bits would be wrong.
    board=core.instance(Board(),C,5,25,(),(),1)
    seen=[]
    def noise(d,c,g):
        seen.append((d.refinement,d.window))
        if d.window:
            pytest.skip('changed noise agreement')
        if hasattr(d,'checks'):
            d.checks.append(.5)
        return [-105]*4
    with patch.object(lk,'noise',noise),pytest.raises(pytest.skip.Exception,match='agreement'):
        lk.model(board,C,'low')
    assert seen==[(1,0),(2,0),((1,2),0),((1,2),1)]


def counts():
    for n in (0,1,100000):
        assert not core.near(-n,n,dict(unit='bits'))
        row={k:0. for k in lk.FIELDS}
        row.update(tx_peak=.3,rx_gain=31.,noise_dbm=-105.)
        result=dict(worst=None)
        with (patch.object(lk,'model',return_value=row) as model,
              patch.object(lk,'link',return_value=(n,0.)) as link):
            lk.campaign(Board(),result,C,'low')
            assert model.call_count==2 and link.call_count==4
            assert result['worst']==n and len(result['models'])==1


if __name__=='__main__':
    for amplitude in (.6,.9):
        Board.config['tx_amplitude_v']=amplitude
        check_pair()
    one_sided_change()
    agreement()
    counts()
    print('Paired phase, frozen drift, link model and error schedule passed')
