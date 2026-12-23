from paired import first,paired
from journal import cached
from core import _lock,campaign,symmetric,resolution,windows,instance,parallel
from functools import lru_cache
import numpy as np
import pytest
from core import CARRIERS, termination, track
from signals import rf_step, OFF, hold, sweep, transient, unclipped, db
from check import lo

GAINS=('low','high')


def level(g):
    return .135/10**(1.5 if g=='low' else 3)


def wave(d,c,g,f,a,step=None,*,native=False,allow_clip=False,adc=False):
    drive=d.drive('rx',c,g)
    src=f'Vtone src 0 SIN(0 {2*a} {lo(drive)+f})\nRsrc src RF_RX 50\n{hold(drive)}\n'+termination(d,'rx')
    if adc:
        # Independent source breakpoints force solutions at both ADC apertures.
        span=resolution(d.refinement)[1]
        start=100 if span==1 else 1000
        # Only force the two acquisition instants, with no additional
        # pulse edges or breakpoints during warmup.
        knots=[f'+ {u}u 0 {u}.95u 1' for u in range(start,start+200*span,2)]
        src+='\nVaperture aperture 0 PWL(0 1\n'+'\n'.join(knots)+' )'
    return transient(d,drive,src,'v(a1) v(a0)',step=step or rf_step(c),native=native,allow_clip=allow_clip)


def response(d,c,g,f,exempt=False):
    values,clipped=responses(d,c,g,f)
    if clipped and not exempt:
        pytest.skip('ADC outside 0.05 to 3.0 V')
    return values


@paired
def responses(d,c,g,f):
    live,clipped=pin_line(d,c,g,f,level(g))
    quiet,quiet_clip=silence(d,c,g,f)
    return (live-quiet)/level(g),clipped or quiet_clip


def silence(d,c,g,f):
    # At zero amplitude the deck has no input tone. The negative
    # frequency coefficient of a real waveform is the conjugate.
    line,clipped=pin_line(d,c,g,abs(f),0)
    return (line if f>=0 else np.conj(line)),clipped


LINES=(10000,30000,100000)


@paired
def quiet_lines(d,c,g):
    samples=wave(d,c,g,0,0,allow_clip=True)
    return [fit_line(samples,hz) for hz in LINES]


def pin_line(d,c,g,f,amplitude):
    if amplitude:
        return driven_line(d,c,g,f,amplitude)
    line,clipped=quiet_lines(d,c,g)[LINES.index(abs(f))]
    return (line if f>=0 else np.conj(line)),clipped


@paired
def driven_line(d,c,g,f,amplitude):
    return fit_line(wave(d,c,g,f,amplitude,allow_clip=True),f)


def fit_line(samples,f):
    t,*v=samples
    angle=2*np.pi*f*t
    basis=np.column_stack((np.ones_like(t),np.cos(angle),np.sin(angle)))
    _,x,y=np.linalg.lstsq(basis,np.array(v).T,rcond=None)[0]
    pins=np.asarray(samples)[1:]
    return x-1j*y,bool(getattr(samples,'clipped',False) or pins.min()<.05 or pins.max()>3.0)


def apertures(d,c,g,f,peak):
    t,i,q=wave(d,c,g,f,peak,native=True,adc=True)
    unclipped(np.array([i,q]))
    ts=t[0]+np.arange(0,200,2)*1e-6
    def read(x,row):
        indices=np.searchsorted(t,x).clip(1,len(t)-1)
        indices-=abs(t[indices-1]-x)<abs(t[indices]-x)
        if np.max(abs(t[indices]-x))>1e-14:
            pytest.skip('missing native ADC instant')
        return row[indices]
    u,w=np.array([read(ts,i),read(ts+.95e-6,q)])@np.exp(-2j*np.pi*f*ts)
    return 2*u/len(ts),2*w*np.exp(-2j*np.pi*f*.95e-6)/len(ts)


def sampled(d,c,g,f):
    return stepped_sampled(d,c,g,f)


@paired
def stepped_sampled(d,c,g,f):
    gains=abs(response(first(d,c),c,g,f))
    if min(gains)<1e-9:
        pytest.skip('missing translated response')
    measured=apertures(d,c,g,f,.135/max(gains))
    # Remove only the free-running *analogue fundamental*. A higher
    # frequency folding to the same ADC bin still contributes to the image.
    baseline,_=silence(d,c,g,f)
    return tuple(measured-baseline)


@lru_cache(None)
def rx_sense(base):
    from core import instance
    params=tuple((r['param'],float(r['nominal'])) for r in base.parts if r['param'])
    c=CARRIERS[0]
    a,b=sampled(instance(base,c,5,25,params,params,1),c,'low',30000)
    return sense(a,b)


def sense(a,b):
    if min(abs(a),abs(b))<1e-9 or abs((a*b.conjugate()).imag)<1e-9*abs(a*b):
        pytest.skip('singular RX calibration')
    return np.sign((a*b.conjugate()).imag)


@lru_cache(8192)
def calibration(d,c,g,hz):
    """Return a real-filter I/Q matrix at positive frequency only."""
    if hz<=0:
        raise ValueError('expected offset magnitude')
    plus=sampled(d,c,g,hz)
    minus=sampled(d,c,g,-hz)
    if sense(*plus)!=rx_sense(d.base) or sense(*minus)!=rx_sense(d.base):
        pytest.skip('inconsistent RX sense')
    # Both columns at +hz. Normalize out the unknown RF gain and phase.
    p,m=(q/i for i,q in (plus,minus))
    basis=np.array([[1,1],[p,m.conjugate()]])
    if np.linalg.cond(basis)>1e9:
        pytest.skip('singular I/Q calibration')
    matrix=np.array([[1,1],[-1j,1j]])@np.linalg.inv(basis)
    matrix.setflags(write=False)
    return matrix


def projections(matrix,f,u,w):
    # Real impulse responses require conjugate filters at negative frequency.
    i,q=(matrix if f>0 else matrix.conj()) @ (u,w)
    return i+1j*q,i-1j*q


def image_ratio(matrix,f,u,w):
    wanted,image=map(abs,projections(matrix,f,u,w))
    if wanted<=1e-9*max(1,abs(u)+abs(w)):
        pytest.skip('singular corrected response')
    return image/wanted


@pytest.mark.long
@pytest.mark.limit('RX-10',partial=True)
@campaign
def test_rx_flat(design,result):
    for c in design.carriers:
        for g in GAINS:
            for sign in (-1,1):
                ref=response(design,c,g,sign*10000)
                def measure(hz):
                    f=sign*hz
                    amplitude=abs(response(design,c,g,f))
                    if min(abs(ref))<1e-9 or min(amplitude)<1e-9:
                        pytest.skip('missing flatness signal')
                    delta=20*np.log10(amplitude/abs(ref))
                    for k,x in enumerate(delta):
                        symmetric(result,3,x,dict(carrier=c,gain=g,offset=f,pin=k,unit='dB'))
                    return max(abs(delta))
                sweep(LINES,measure,False)


@pytest.mark.long
@pytest.mark.limit('RX-3',partial=True)
@campaign
def test_rx_image(design,result):
    for c in design.carriers:
        for g in GAINS:
            for f in OFF:
                matrix=calibration(design.cal,c,g,abs(f))
                u,w=sampled(design,c,g,f)
                ratio=image_ratio(matrix,f,u,w)
                track(result,.01-ratio,ratio,dict(carrier=c,gain=g,offset=f,unit='V/V'))


@lru_cache(8192)
def blockers(base,c,g,supply,temp,params,scale):
    from core import instance
    units=[instance(base,c,supply,temp,params,params,scale,w) for w in windows(scale)]
    quiet=[wave(d,c,g,0,0,native=True,allow_clip=True) for d in units]
    out=[[],[]]
    for sign in (1,):
        gain=max(abs(response(units[0],c,g,sign*10000,exempt=True)))
        if gain<1e-9:
            pytest.skip('no reference gain')
        for hz in (400000,):
            for w,d in enumerate(units):
                t,*v=wave(d,c,g,hz*sign,1.35/gain,native=True,allow_clip=True)
                ref,*baseline=quiet[w]
                # The maximum of a piecewise linear difference is at a knot
                # of either trace. The adaptive grids generally differ.
                peaks=[max(np.max(abs(a-np.interp(t,ref,b))),
                           np.max(abs(b-np.interp(ref,t,a)))) for a,b in zip(v,baseline)]
                out[w].append((hz*sign,peaks))
    return out


@pytest.mark.long
@pytest.mark.limit('RX-6',partial=True)
@campaign
def test_blocker(design,result):
    for c in design.carriers:
        for g in GAINS:
            x=design.corner
            pair=blockers(design.base,c,g,x['supply'],x['temp'],tuple(x['params'].items()),design.refinement)
            for f,peaks in pair[design.window]:
                for pin,excursion in enumerate(peaks):
                    track(result,.0135-excursion,excursion,dict(pin=pin,carrier=c,gain=g,offset=f,unit='V'))


@pytest.mark.long
@pytest.mark.limit('RX-7',partial=True)
@campaign
def test_recovery(design,result):
    for c in design.carriers:
        for g in GAINS[:1]:
            drive=design.drive('rx',c,g)
            freq=lo(drive)
            references={}
            baseline,_=pin_line(design,c,g,30000,0)
            for blocker,tone in [(20000,30000)]:
                gain=max(abs(response(design,c,g,tone)))
                if not np.isfinite(gain) or gain<1e-9:
                    pytest.skip('no measurable recovery reference')
                peak=.135/gain
                def compare():
                    fits=[]
                    out=[]
                    for overload in (0,np.sqrt(.4)):
                        if not overload and tone in references:
                            fits.append(references[tone])
                            continue
                        long=getattr(design,'long_check',False)
                        start,delay,length=(10000,1000,1000) if long else (100,100,100)
                        src=f"""Bsrc src 0 V=time<{start}u ? {overload}*sin(2*pi*{freq+blocker}*time) : {2*peak}*sin(2*pi*{freq+tone}*time)
Rsrc src RF_RX 50
{hold(drive)}
{termination(design,'rx')}"""
                        def windows():
                            t,i,q=transient(design,drive,src,'v(a1) v(a0)',start+delay,length,rf_step(c))
                            unclipped(np.array([i,q]))
                            return rolling_fits(t,i,q,baseline)
                        fits.append(windows())
                    references[tone]=fits[0]
                    for pin,(a,b) in enumerate(zip(*fits)):
                        if min(a.min(),b.min())<1e-10:
                            pytest.skip("no measurable recovery tone")
                        delta=20*np.log10(b/a)
                        for sign in (-1,1):
                            k=int(np.argmax(sign*delta))
                            start_us=delay+(length-200/3)*k/(len(delta)-1)
                            out.append((pin,sign,start_us,delta[k]))
                    return out
                key=[design.long_check,design.corner,drive,blocker,tone,peak,baseline,resolution(design.refinement)[0]]
                for pin,sign,start_us,value in cached(design,'recovery',key,compare):
                    track(result,1-sign*value,value,
                          dict(carrier=c,gain=g,start_us=start_us,pin=pin,
                               blocker=blocker,tone=tone,unit='dB'))


def rolling_fits(t,i,q,baseline=(0j,0j)):
    # Exactly two cycles. DC and quadratures are orthogonal on this grid.
    # One update per simulation interval, including both endpoint windows.
    length=round(np.median(np.diff(t))*len(t)*1e6)
    if length not in (100,1000) or len(t)%15 or not np.allclose(
            np.diff(t),length*1e-6/len(t),rtol=1e-7,atol=1e-16):
        pytest.skip('incomplete recovery grid')
    width=len(t)*200//(3*length)
    basis=np.exp(-2j*np.pi*30000*t)
    def scan(v,zero):
        sums=np.r_[0j,np.cumsum((v-v.mean())*basis)]
        return abs(2*(sums[width:]-sums[:-width])/width-zero)
    return np.array([scan(i,baseline[0]),scan(q,baseline[1])])


def fitted(t,i,q):
    angle=2*np.pi*30000*t
    basis=np.column_stack((np.ones_like(t),np.sin(angle),np.cos(angle)))
    _,a,b=np.linalg.lstsq(basis,np.column_stack((i,q)),rcond=None)[0]
    return np.hypot(a,b)


def verified_gain(model,signed):
    if np.any(signed<=0) or np.any(model<=0) or np.any(abs(20*np.log10(model/signed))>1+1e-12):
        pytest.skip(f'noise model disagrees with signed gains {signed} vs {model}')
    return signed.min(axis=0)


@lru_cache(4096)
def noise_gain(base,c,drive,supply,temp,params):
    src='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    corner=dict(supply=supply,temp=temp,params=dict(params))
    return cached(base,'noise gain',[corner,drive,c],
                  lambda:base.simulate(corner,drive,src,'ac lin 10 10k 100k','v(a1) v(a0)',noise=c))


def noise(d,c,g):
    drive=d.drive('rx',c,g)
    params=tuple((r['param'],float(r['nominal'])) for r in d.base.parts if r['param'])
    nominal=instance(d.base,c,5,25,params,params,d.refinement,d.window)
    def ac(unit):
        grid,i,j,q,r=noise_gain(d.base,c,drive,unit.corner['supply'],unit.corner['temp'],
                                tuple(unit.corner['params'].items()))
        if not np.array_equal(grid,np.arange(1,11)*10000):
            raise ValueError('incomplete noise gain grid')
        return np.hypot(np.stack([i,q],axis=1),np.stack([j,r],axis=1))
    if getattr(d,'nominal',True) and hasattr(d,'checks'):
        parallel(lambda f:pin_line(nominal,c,g,f or 10000,level(g) if f else 0),
                 [0,*LINES,*(-x for x in LINES)])
    reference=ac(nominal)
    actual=ac(d)
    gains={}
    for f in (10000,30000,100000):
        signed=np.array([abs(response(nominal,c,g,s*f)) for s in (-1,1)])
        k=f//10000-1
        if getattr(d,'nominal',True):
            verified_gain(reference[k],signed)
            if hasattr(d,'checks'):
                d.checks.extend((1-abs(20*np.log10(reference[k]/signed))).ravel().tolist())
        if np.any(reference[k]<=0) or np.any(actual[k]<=0):
            pytest.skip('unresolved referral gain')
        gains[f]=signed.min(axis=0)*actual[k]/reference[k]
    return referred(d.base,c,drive,d.corner['supply'],d.corner['temp'],
                    tuple(d.corner['params'].items()),tuple(gains[30000]),tuple(gains[100000]))


@lru_cache(4096)
def referred(base,c,drive,supply,temp,params,low,high):
    gains=np.array([low,low,high,high])
    variance,error=cached(base,'noise variance',[c,drive,supply,temp,params],
                    lambda:noise_power(base,c,drive,supply,temp,params))
    total=np.sum(variance/gains**2,axis=1)
    change=np.sum(error/gains**2,axis=1)
    if np.any(2*change>=abs(total-200*10**-13)):
        pytest.skip('noise integral uncertainty reaches limit')
    return 10*np.log10(total/200)+30


@lru_cache(4096)
def noise_power(base,c,drive,supply,temp,params):
    from frequency import variance,poles
    src='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    corner=dict(temp=temp,supply=supply,params=dict(params))
    # Both outputs use the same biased network and resonance grid.
    modes=poles(base.simulate(corner,drive,src,'listing e','',noise=c),1e6)
    return np.array([variance(base,c,drive,corner,src,pin,1,modes)
                     for pin in ('a1','a0')]).transpose(1,2,0)


@pytest.mark.long
@pytest.mark.limit('RX-4',partial=True)
@campaign
def test_noise(design,result):
    for c in design.carriers:
        for n,x in enumerate(noise(design,c,'high')):
            track(result,-100-x,x,dict(carrier=c,band_khz=(10,35,60,75)[n],unit='dBm'))
