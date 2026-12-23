from functools import lru_cache
from journal import cached
from paired import paired,first
from tones import AM
from signals import rf_step
from core import campaign,symmetric,windows,TX
import pytest
import numpy as np
from core import CARRIERS, termination, track


@pytest.mark.short
@pytest.mark.limit('TX-4', partial=True)
def test_dac_load(design, result):
    """Parallel conductance and capacitance with the other DAC stiff."""
    for index in range(3):
        for mode,gain in [('tx','low'),('rx','low'),('rx','high')]:
            grid=TX if mode=='tx' else CARRIERS
            carrier=grid[index]
            drive = design.drive(mode,carrier,gain)
            def measure(corner):
                scores=[]
                for pin in (0, 1):
                    source = f"""Vprobe DAC{pin} 0 DC 1.65 AC 1
    Vquiet DAC{1-pin} 0 DC 1.65
    {termination(design, 'tx')}"""
                    from frequency import admittance
                    readings=cached(design,'admittance',[corner,drive,source],
                        lambda: admittance(design,corner,drive,source))
                    for (margins,value,hz),unit in zip(readings,('S','F')):
                        scores.extend(margins)
                        track(result,min(margins),value,
                              dict(**corner,mode=mode,gain=gain,carrier=carrier,dac=pin,hz=hz,unit=unit))
                return scores
            design.sample(carrier,measure,random=True,grid=grid)
    result["completed"]=not design.quick
    assert result['margin'] >= 0, result


@pytest.mark.long
@pytest.mark.limit('RX-8', partial=True)
@campaign
def test_broadcast(design,result):
    from signals import sweep
    for c in design.carriers:
        for jumper in design.broadcast_filters(c):
            for gain in ('low',):
                drive=design.drive('rx',c,gain,jumper)
                def amplitude(hz):
                    return filter_pair(design.base,c,drive,design.corner['supply'],design.corner['temp'],
                                       tuple(design.corner['params'].items()),hz,design.refinement)[design.window]
                ref=amplitude(c)
                if not np.isfinite(ref) or ref<1e-10:
                    pytest.skip('missing carrier at FILT')
                def measure(hz):
                    ratio=amplitude(hz)/ref
                    track(result,10**(-30/20)-ratio,ratio,dict(carrier=c,jumper=jumper,gain=gain,hz=hz,unit='V/V'))
                    return ratio
                sweep(AM,measure,False)


@pytest.mark.long
@pytest.mark.limit('RX-5', partial=True)
@campaign
def test_receive_gain(design,result):
    from test_rx import response,pin_line
    for c in design.carriers:
        for g,target in [('low',30),('high',60)]:
            for sign in (-1,1):
                case=dict(carrier=c,gain=g,sign=sign)
                gains=abs(response(design,c,g,sign*10000,exempt=True))
                for k,v in enumerate(gains):
                    symmetric(result,3,20*np.log10(v)-target,
                              dict(case,pin=k,unit='dB error',offset=10000))
                if sign<0:
                    continue
                small=abs(response(first(design,c),c,g,sign*100000,exempt=True))
                for k,gain in enumerate(small):
                    if gain<1e-9:
                        pytest.skip('no translated 100 kHz gain')
                    quiet,_=pin_line(design,c,g,sign*100000,0)
                    peak,ratio=full_scale(design,c,g,sign,1.35/gain,tuple(quiet))[k]
                    symmetric(result,1,20*np.log10(abs(peak)/1.35),dict(case,pin=k,unit='dB compression'))
                    track(result,10**(-30/20)-ratio,ratio,dict(case,pin=k,unit='residue V/V'))


@paired
def full_scale(d,c,g,sign,drive,quiet=(0j,0j)):
    from test_rx import wave
    t,*pins=wave(d,c,g,sign*100000,drive,step=min(.51,rf_step(c)),native=True,allow_clip=True)
    # Time-weighted fit and AC energy at the solver knots, before resampling.
    basis=np.column_stack((np.ones_like(t),np.cos(2*np.pi*100000*t),
                           np.sin(2*np.pi*100000*t)))
    weights=np.diff(t)
    weights=(np.r_[weights,0]+np.r_[0,weights])/(2*(t[-1]-t[0]))
    adj=basis.T*weights
    coeff=np.linalg.solve(adj@basis,adj@np.array(pins).T)
    values=[]
    for v,x,zero in zip(pins,coeff.T,quiet):
        # Isolate only the driven fundamental. All other AC energy, even
        # autonomous oscillation, belongs in the measured pin residue.
        peak=abs(x[1]-1j*sign*x[2]-zero)
        if peak<1e-10:
            pytest.skip('missing full-scale fundamental')
        rms=np.sqrt(weights@(v-basis@x)**2)
        values.append((peak,rms*np.sqrt(2)/peak))
    return values


def filter_trace(d,drive,corner,hz,step,a):
    from signals import transient,unclipped,hold
    src=f'Vtone src 0 SIN(0 {a} {hz})\nRsrc src RF_RX 50\n{hold(drive)}\n'+termination(d,'rx')
    t,v,i,q=transient(d,drive,src,'v(filt) v(a1) v(a0)',duration=200,step=step,corner=corner,
                      fixed_window=True)
    unclipped(i)
    unclipped(q)
    return t,v


def fit_filter(t,v,hz):
    # Include DC even at half-grid frequencies with fractional cycles.
    gram=rhs=0
    for index in range(0,len(t),65536):
        section=slice(index,index+65536)
        angle=2*np.pi*hz*t[section]
        basis=np.array([np.ones_like(angle),np.cos(angle),np.sin(angle)])
        gram=gram+basis@basis.T
        rhs=rhs+basis@v[section]
    dc,x,y=np.linalg.solve(gram,rhs)
    return x-1j*y


def filter_line(d,drive,corner,hz,step,a):
    return fit_filter(*filter_trace(d,drive,corner,hz,step,a),hz)


def filter_gain(d,drive,corner,hz,step):
    return abs(filter_line(d,drive,corner,hz,step,'100u')-filter_line(d,drive,corner,hz,step,0))


@lru_cache(4096)
def silent_filter(base,c,drive,supply,temp,params,scale):
    """Fit all candidate frequencies on one no-input trace per setting."""
    from core import instance
    frequencies=(c,*AM)
    def compute():
        lines=[]
        for w in windows(scale):
            d=instance(base,c,supply,temp,params,params,scale,w)
            t,v=filter_trace(d,drive,d.corner,c,rf_step(c),0)
            lines.append([fit_filter(t,v,f) for f in frequencies])
        return lines
    lines=cached(base,'silent filter',[c,drive,supply,temp,params,scale],compute)
    return dict(zip(frequencies,zip(*lines)))


@lru_cache(8192)
def filter_pair(base,c,drive,supply,temp,params,hz,scale):
    from core import instance
    units=[instance(base,c,supply,temp,params,params,scale,w) for w in windows(scale)]
    def pair():
        live=[filter_line(d,drive,d.corner,hz,rf_step(c),'100u') for d in units]
        quiet=silent_filter(base,c,drive,supply,temp,params,scale)[hz]
        return [abs(x-y) for x,y in zip(live,quiet)]
    return cached(base,'filter',[c,drive,supply,temp,params,hz,scale],pair)
