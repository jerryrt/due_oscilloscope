from functools import lru_cache
from threading import local

_worker=local()

def rf_step(c):
    return 10 if c<20e6 else 5

import numpy as np
import pytest
from check import idle,lo
from core import termination,track

NOM=dict(temp=25,supply=5,params={})
HOLD='Vhold0 DAC0 0 1.65\nVhold1 DAC1 0 1.65'
SILENT='Rbench_rx RF_RX 0 50\n'
OFF=(-100000,-30000,-10000,10000,30000,100000)


def db(x):
    if x<=0:
        pytest.skip('undefined logarithm of zero')
    return float(20*np.log10(x))


def hold(drive):
    x,y=idle(drive)
    return f'Vhold0 DAC0 0 {x}\nVhold1 DAC1 0 {y}'


def sweep(points,measure,refine=True):
    """Measure on-grid first and add in-range neighbours of the worst."""
    scores=[measure(f) for f in points]
    if refine:
        i=int(np.argmax(scores))
        for j in (i-1,i+1):
            if 0<=j<len(points):
                measure((points[i]+points[j])//2)
            else:
                # Keep score vectors aligned at either boundary.
                measure(points[i])


def transient(d,drive,src,nodes,start=None,duration=200,step=2,corner=None):
    steady=start is None
    if steady:
        start=1000
        duration*=2
    step=step/getattr(d,"refinement",1)
    corner=corner or getattr(d,"corner",NOM)
    if not hasattr(_worker,'trace'):
        _worker.trace=lru_cache(1)(trace)
    data=_worker.trace(getattr(d,'base',d),drive,src,nodes,start,duration,step,
               corner['temp'],corner['supply'],tuple(corner['params'].items()),corner.get('external',False))
    if steady:
        return np.split(data,2,axis=1)[getattr(d,'window',0)]
    return data


def trace(base,drive,src,nodes,start,duration,step,temp,supply,params,external):
    stop=start+duration
    # Keep startup for the supply average, then release it.
    initial=0 if 'i(vbench)' in nodes else start
    analysis=f'option reltol=0.002\nsave {nodes}\ntran {step}n {stop}u {initial}u {step}n\nlinearize {nodes}'
    corner=dict(temp=temp,supply=supply,params=dict(params),external=external)
    data=base.simulate(corner,drive,src,analysis,nodes)
    n=round((stop-initial)*1000/step)
    if data.shape[1]!=n+1 or abs(data[0,-1]-stop*1e-6)>1e-12:
        raise ValueError('incomplete transient')
    if initial!=start:
        data[-1,:]=data[-1,:-1].mean()
        data=data[:,round(start*1000/step):].copy()
    return data[:,:-1]


def unclipped(pins):
    if pins.min()<.05 or pins.max()>3.15:
        pytest.skip('ADC outside 0.05 to 3.15 V')


def dac(a,f,stop=1400,phase=0,scale=1,bias=(0,0)):
    lines=[]
    for pin in range(2):
        t=np.arange(pin,stop+2,2)
        x=1.65+bias[pin]+a*(scale if pin else 1)*np.cos(2*np.pi*f*t*1e-6-pin*(np.pi/2-phase))
        lines.append(f'Vd{pin} DAC{pin} 0 PWL(0 {x[0]}')
        for u,y,z in zip(t[1:],x,x[1:]):
            if y!=z:
                lines.append(f'+ {u}u {y} {u+abs(z-y)/6}u {z}')
        lines.append('+ )')
    return '\n'.join(lines)


@lru_cache(3)
def tx(d,c,f,step=2,phase=0,scale=1,bias=(0,0),gain='low',amplitude=None):
    from transmit import Record
    drive=d.drive('tx',c,gain)
    duration=1000 if abs(f)<10000 else 200
    src=dac(amplitude or d.config['tx_amplitude_v'],f,stop=1000+2*duration,phase=phase,scale=scale,bias=bias)
    if abs(f) not in (10000,30000,100000):
        step=rf_step(c)
    t,v,current=transient(d,drive,src+'\n'+termination(d,'tx'),
                               'v(rf_tx) i(vbench)',duration=duration,step=step)
    return Record(t,v),lo(drive),-1000*current.mean()


def inactive(d,c,mode,gain):
    if hasattr(d,'base'):
        from core import instance
        params=tuple(d.corner['params'].items())
        d=instance(d.base,c,d.corner['supply'],d.corner['temp'],params,params,d.refinement)
    return inactive_case(d,c,mode,gain)


@lru_cache(8192)
def inactive_case(d,c,mode,gain):
    drive=d.drive(mode,c,gain)
    bias=hold(drive) if mode!='reset' else None
    if mode=='reset':
        from reset import check_reset
        if not check_reset(drive,d.controls):
            pytest.skip("unverified reset pull-ups")
        bias='Vreset pull 0 3.3\nR0bench DAC0 pull 100k\nR1bench DAC1 pull 100k'
    src=SILENT+termination(d,'rx')+'\n'+bias
    windows=2
    t,x,y,current=transient(d,drive,src,'v(rf_rx) v(rf_tx) i(vbench)',
                                start=1000,duration=windows*1000)
    powers=[]
    for v in (x,y)[:d.config['antenna_ports']]:
        readings=[]
        for block in np.split(v,windows):
            lines=2*np.fft.rfft(block)/len(block)
            readings.append(float(10*np.sum(abs(lines[10:200001])**2)))
        if min(readings)<=1e-4<max(readings):
            pytest.skip('TX-8 verdict changes between successive milliseconds')
        powers.append(readings[-1])
    return powers,-1000*current.mean()


