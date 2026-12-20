from functools import lru_cache
from journal import cached
from threading import local,Condition,BoundedSemaphore
from core import WORKERS
_slots=BoundedSemaphore(WORKERS)
from contextlib import contextmanager
import os
from pathlib import Path
import shutil

_worker=local()
_space=Condition()
# Budget concurrent raw vectors against both scratch storage and RAM.
# Queue large transients without changing their step, length or stimulus.
_budget=min(shutil.disk_usage(Path(__file__).parent).free//2,
            os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')//5)
_in_use=0


@contextmanager
def reserve_trace(points,columns):
    global _in_use
    size=min(_budget,round(points*(columns+1)*8*1.5))
    with _space:
        _space.wait_for(lambda:_in_use+size<=_budget)
        _in_use+=size
    try:
        yield
    finally:
        with _space:
            _in_use-=size
            _space.notify_all()


def rf_step(c):
    return 1e9/(64.5*c)

import numpy as np
import pytest
from check import idle,lo
from core import termination,track,resolution
from instrument import sources,step_bound,band_power,UnresolvedProducts

NOM=dict(temp=25,supply=5,params={})
HOLD='Vhold0 DAC0 0 1.65\nVhold1 DAC1 0 1.65'
SILENT='Rbench_rx RF_RX 0 50\n'
OFF=(-30000,30000)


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
        # Break floating-point ties in frequency order. The campaign
        # refuses to compare unlike midpoints across windows or resolutions.
        i=int(np.flatnonzero(np.isclose(scores,max(scores),rtol=1e-11,atol=1e-11))[0])
        for j in (i-1,i+1):
            if 0<=j<len(points):
                measure((points[i]+points[j])//2)
            else:
                # Keep score vectors aligned at either boundary.
                measure(points[i])


class Samples(np.ndarray):
    """Samples carrying the clip state of the original simulation points."""

    def __iter__(self):
        # Downstream reductions need ordinary arrays and NumPy scalar results.
        return iter(np.asarray(self))


def transient(d,drive,src,nodes,start=None,duration=200,step=2,corner=None,
              native=False,allow_clip=False,fixed_window=False):
    steady=start is None
    density,span=resolution(getattr(d,'refinement',1))
    if steady:
        start=100 if span==1 else 1000
        duration*=span
    corner=corner or getattr(d,"corner",NOM)
    if not hasattr(_worker,'trace'):
        _worker.trace=lru_cache(1)(trace)
    if corner.get('external') or not steady:
        _worker.trace.cache_clear()
    windows=_worker.trace(getattr(d,'base',d),drive,src,nodes,start,duration,step,density,
               corner['temp'],corner['supply'],tuple(corner['params'].items()),
               corner.get('external',False),native,steady)
    if not steady:
        _worker.trace.cache_clear()
    data=windows[getattr(d,'window',0) if steady else 0]
    if not allow_clip and getattr(data,'clipped',False):
        pytest.skip('ADC outside 0.05 to 3.15 V')
    return data


def trace(base,drive,src,nodes,start,duration,step,density,temp,supply,params,external,native,steady):
    stop=start+duration
    verify=external and 'Bverify bench_check ' in drive
    if verify:
        nodes+=' v(bench_check)'
    vectors=nodes.lower().split()
    supply_current='i(vbench)' in vectors
    # Retain a bracketing point for interpolation at the first window boundary.
    corner=dict(temp=temp,supply=supply,params=dict(params),external=external)
    tones,edge=sources(base.simulate(corner,drive,src,'listing e',''))
    step=min(step,step_bound(tones,edge))/density
    initial=0 if supply_current else max(0,start-2*step/1000)
    analysis=f'save {nodes}\ntran {step}n {stop}u {initial}u {step}n'
    with _slots, reserve_trace((stop-initial)*1000/step,len(vectors)):
        data=base.simulate(corner,drive,src,analysis,nodes)
        return windows(data,vectors,start,stop,duration,initial,step,verify,external,native,
                       steady,tones)


def windows(data,vectors,start,stop,duration,initial,step,verify,external,native,steady,tones):
    t=data[0]
    # ngspice can emit the same instant twice at a breakpoint.
    # Reject reversals and ambiguous jumps. Preserve extrema at the rails.
    duplicate=np.flatnonzero(np.diff(t)==0)
    if duplicate.size:
        # Compare the complete range of each run, including triples.
        starts=np.flatnonzero(np.r_[True,np.diff(duplicate)>1])
        for row in data[1:]:
            a,b=row[duplicate],row[duplicate+1]
            high=np.maximum.reduceat(np.maximum(a,b),starts)
            low=np.minimum.reduceat(np.minimum(a,b),starts)
            if np.any(high-low>1e-10):
                raise ValueError('conflicting samples at identical times')
        for j,vector in enumerate(vectors,1):
            if vector in ('v(a0)','v(a1)'):
                a,b=data[j,duplicate],data[j,duplicate+1]
                if np.any(((a<.05)!=(b<.05))|((a>3.15)!=(b>3.15))):
                    raise ValueError('ambiguous clipping at duplicate time')
        data=np.delete(data,duplicate+1,axis=1)
        t=data[0]
    if (t[0]>start*1e-6 or abs(t[-1]-stop*1e-6)>1e-12 or np.any(np.diff(t)<=0)
            or (not initial and t[0]!=0)):
        raise ValueError("incomplete or unordered transient")
    if verify:
        if np.max(abs(data[-1]))>1e-6:
            pytest.skip('powered source does not follow the requested ramp')
        data=data[:-1]
    if external:
        return [data]
    count=2 if steady and start==1000 else 1
    # Keep the window exact and FFT-friendly without coarsening the grid.
    n=int(np.ceil(duration/count*1000/step/1000))*1000
    if start in (200,11000) and not steady:
        n=15*((n+14)//15)
    if 'i(vbench)' in vectors:
        n=1000*(1<<(n//1000-1).bit_length())
    step=duration/count*1000/n
    out=[]
    for w in range(count):
        begin=(start+w*duration/count)*1e-6
        end=(start+(w+1)*duration/count)*1e-6
        left,right=t.searchsorted(begin,side='right'),t.searchsorted(end)
        grid=(np.r_[begin,t[left:right],end] if native
              else begin+np.arange(n)*step*1e-9)
        window=np.empty((len(data),len(grid))).view(Samples)
        window[0]=grid
        window.clipped=False
        window.tones=tones
        for j,vector in enumerate(vectors,1):
            row=data[j]
            if vector=='i(vbench)':
                window[j]=np.sum((row[1:]+row[:-1])*.5*np.diff(t))/t[-1]
            elif vector in ('v(rf_tx)','v(rf_rx)') and not native:
                interpolate_rf(grid,t,row,window[j])
            else:
                window[j]=np.interp(grid,t,row)
            if vector in ('v(a0)','v(a1)'):
                raw=row[left:right]
                edge=np.interp([begin,end],t,row)
                if (np.any(raw<.05) or np.any(raw>3.15) or edge.min()<.05 or edge.max()>3.15):
                    window.clipped=True
        out.append(window)
    return out


def unclipped(pins):
    if pins.min()<.05 or pins.max()>3.15:
        pytest.skip('ADC outside 0.05 to 3.15 V')


def dac(a,f,stop=1400,phase=0,scale=1,bias=(0,0)):
    if a<=0 or abs(bias[0])+a>.9+1e-15 or abs(bias[1])+a*abs(scale)>.9+1e-15:
        pytest.skip('excessive DAC excursion')
    lines=[]
    for pin in range(2):
        t=np.arange(pin,stop+2,2)
        x=1.65+bias[pin]+a*(scale if pin else 1)*np.cos(2*np.pi*f*t*1e-6-pin*(np.pi/2-phase))
        lines.append(f'Vd{pin} DAC{pin} 0 PWL(0 {x[0]}')
        held=x[0]
        for u,z in zip(t[1:],x[1:]):
            # Equal samples can differ by roundoff (e.g. the symmetric 60 kHz
            # pair). Never emit a zero-duration PWL edge. Keep the actual held
            # value for the next transition so the plateau remains horizontal.
            end=u+abs(z-held)/6
            if end*1e-6-u*1e-6>4*np.spacing(u*1e-6):
                lines.append(f'+ {u}u {held} {end}u {z}')
                held=z
        lines.append('+ )')
    return '\n'.join(lines)


def tx(d,c,f,step=2,phase=0,scale=1,bias=(0,0),gain='low',amplitude=None):
    from transmit import Record
    drive=d.drive('tx',c,gain)
    duration=200
    span=resolution(d.refinement)[1]
    step=min(step,.51 if abs(f) in (10000,30000,100000) else rf_step(c))
    if amplitude==0:
        src='\n'.join(f'Vhold{i} DAC{i} 0 {1.65+x}' for i,x in enumerate(bias))
    else:
        src=dac(amplitude or d.config['tx_amplitude_v'],f,stop=(100 if span==1 else 1000)+duration*span,
                phase=phase,scale=scale,bias=bias)
    samples=transient(d,drive,src+'\n'+termination(d,'tx'),
                               'v(rf_tx) i(vbench)',duration=duration,step=step)
    t,v,current=samples
    return Record(t,v,getattr(samples,'tones',())),lo(drive),-1000*current.mean()


def inactive(d,c,mode,gain):
    powers,current=inactive_pair(d,c,mode,gain)
    if powers is None:
        raise UnresolvedProducts('unresolved generated spectral lines')
    return powers,current


from paired import paired


@paired
def inactive_pair(d,c,mode,gain):
    drive=d.drive(mode,c,gain)
    bias=hold(drive) if mode!='reset' else None
    if mode=='reset':
        from reset import check_reset
        if not check_reset(drive,d.controls):
            pytest.skip("unverified reset pull-ups")
        bias='Vreset pull 0 3.3\nR0bench DAC0 pull 100k\nR1bench DAC1 pull 100k'
    src=SILENT+termination(d,'rx')+'\n'+bias
    samples=transient(d,drive,src,'v(rf_rx) v(rf_tx) i(vbench)',step=1.13)
    t,x,y,current=samples
    try:
        powers=[band_power(t,v,getattr(samples,"tones",())) for v in (x,y)[:d.config['antenna_ports']]]
    except UnresolvedProducts:
        powers=None  # V5 still uses the independent current measurement.

    return powers,-1000*current.mean()


def interpolate_rf(grid,t,row,out):
    # Four local time knots, even on adaptive steps. Fall back to linear
    # interpolation at endpoints or when knots coincide to machine precision.
    for start in range(0,len(grid),65536):
        target=grid[start:start+65536]
        idx=t.searchsorted(target)
        knots=idx[:,None]+np.arange(-2,2)
        np.clip(knots,0,len(t)-1,out=knots)
        dt=t[knots]-target[:,None]
        span=np.diff(dt)
        safe=span.min(axis=1)>1e-4*span.max(axis=1)
        value=np.zeros(len(target))
        for j in range(4):
            weight=np.ones(len(target))
            for k in range(4):
                if j!=k:
                    weight*=np.divide(dt[:,k],dt[:,k]-dt[:,j],where=safe,
                                      out=np.zeros(len(target)))
            value+=weight*row[knots[:,j]]
        if not safe.all():
            value[~safe]=np.interp(target[~safe],t,row)
        out[start:start+len(target)]=value
