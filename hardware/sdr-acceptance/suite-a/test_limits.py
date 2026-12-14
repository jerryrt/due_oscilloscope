from functools import lru_cache
from paired import paired,first
from tones import AM,group,validated
from signals import rf_step
from core import campaign,symmetric
import pytest
import numpy as np
from core import CARRIERS, termination, track


@pytest.mark.short
@pytest.mark.limit('TX-4', partial=True)
def test_dac_load(design, result):
    """Parallel conductance and capacitance with the other DAC stiff."""
    for carrier in CARRIERS:
        for mode,gain in [('tx','low'),('rx','low'),('rx','high')]:
            drive = design.drive(mode,carrier,gain)
            def measure(corner):
                scores=[]
                for pin in (0, 1):
                    source = f"""Vprobe DAC{pin} 0 DC 1.65 AC 1
    Vquiet DAC{1-pin} 0 DC 1.65
    {termination(design, 'tx')}"""
                    f, real, imag = design.simulate(
                        corner, drive, source, 'ac lin 250 1k 250k', 'i(Vprobe)')
                    if len(f) != 250 or f[0] != 1000 or f[-1] != 250000:
                        raise ValueError('incomplete AC sweep')
                    for values, limit, unit in [(-real, 1 / 5000, 'S'),
                                                (-imag / (2*np.pi*f), 50e-12, 'F')]:
                        if unit=='S' and np.any(values<0):
                            pytest.skip('active negative conductance')
                        values=np.where(np.isclose(values,limit,rtol=1e-12,atol=0),limit,values)
                        scores.extend(1-values/limit)
                        i = int(np.argmax(values))
                        track(result, 1 - values[i]/limit, values[i],
                              dict(**corner, mode=mode,gain=gain, carrier=carrier, dac=pin, hz=float(f[i]), unit=unit))
                return scores
            design.sample(carrier,measure,random=True)
    result["completed"]=not design.quick
    assert result['margin'] >= 0, result


@pytest.mark.long
@pytest.mark.limit('RX-8', partial=True)
@campaign
def test_broadcast(design,result):
    from signals import sweep
    for c in design.carriers:
        for gain in ('low','high'):
            drive=design.drive('rx',c,gain)
            def amplitude(hz):
                return filter_pair(design.base,c,drive,design.corner['supply'],design.corner['temp'],
                                   tuple(design.corner['params'].items()),hz,design.refinement)[design.window]
            ref=amplitude(c)
            if ref<1e-14:
                pytest.skip('missing carrier at FILT')
            batch={}
            if not design.quick:
                peak=50e-6/np.sqrt(len(AM))
                values=group(design,c,gain,AM,peak,True)
                if values is not None:
                    worst=max(AM,key=lambda f:values[f][0])
                    if validated(values,{worst:amplitude(worst)/50e-6}):
                        batch={f:v[0]*50e-6 for f,v in values.items() if f!=worst
                               and abs(v[0]*50e-6/ref-10**(-30/20))>.0002}
            def measure(hz):
                ratio=(batch[hz] if hz in batch else amplitude(hz))/ref
                track(result,10**(-30/20)-ratio,ratio,dict(carrier=c,gain=gain,hz=hz,unit='V/V'))
                return ratio
            sweep(AM,measure)


@pytest.mark.long
@pytest.mark.limit('RX-5', partial=True)
@campaign
def test_receive_gain(design,result):
    from test_rx import response
    for c in design.carriers:
        for g,target in [('low',30),('high',60)]:
            for sign in (-1,1):
                case=dict(carrier=c,gain=g,sign=sign)
                gains=abs(response(design,c,g,sign*10000,exempt=True))
                for k,v in enumerate(gains):
                    symmetric(result,3,20*np.log10(v)-target,
                              dict(case,pin=k,unit='dB error',offset=10000))
                small=abs(response(first(design,c),c,g,sign*100000,exempt=True))
                for k,gain in enumerate(small):
                    if gain<1e-9:
                        pytest.skip('no translated 100 kHz gain')
                    peak,ratio=full_scale(design,c,g,sign,1.6/gain)[k]
                    symmetric(result,1,20*np.log10(abs(peak)/1.6),dict(case,pin=k,unit='dB compression'))
                    track(result,10**(-30/20)-ratio,ratio,dict(case,pin=k,unit='residue V/V'))


@paired
def full_scale(d,c,g,sign,drive):
    from test_rx import wave
    t,*pins=wave(d,c,g,sign*100000,drive)
    basis=np.exp(2j*np.pi*100000*t)
    values=[]
    for v in pins:
        peak=2*np.mean(v*basis.conj())
        residual=v-(peak*basis).real
        values.append((abs(peak),np.std(residual)*np.sqrt(2)/abs(peak)))
    return values


def filter_gain(d,drive,corner,hz,step):
    from signals import transient,unclipped,hold
    src=f'Vtone src 0 SIN(0 100u {hz})\nRsrc src RF_RX 50\n{hold(drive)}\n'+termination(d,'rx')
    t,v,i,q=transient(d,drive,src,'v(filt) v(a1) v(a0)',duration=1000,step=step,corner=corner)
    unclipped(np.array([i,q]))
    return abs(2*np.mean(v*np.exp(-2j*np.pi*hz*t)))



@lru_cache(8192)
def filter_pair(base,c,drive,supply,temp,params,hz,scale):
    from core import instance
    units=[instance(base,c,supply,temp,params,params,scale,w) for w in (0,1)]
    return [filter_gain(d,drive,d.corner,hz,rf_step(c)) for d in units]
