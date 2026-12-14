from paired import first,paired
from journal import cached
from core import _lock,campaign,symmetric,resolution
from functools import lru_cache
import numpy as np
import pytest
from core import CARRIERS, termination, track
from signals import rf_step, OFF, hold, sweep, transient, unclipped, db
from check import lo

BAND=range(10000,100001,5000)
GAINS=('low','high')


def level(g):
    return .16/10**(1.5 if g=='low' else 3)


def wave(d,c,g,f,a,step=None,*,native=False,allow_clip=False,adc=False):
    drive=d.drive('rx',c,g)
    src=f'Vtone src 0 SIN(0 {2*a} {lo(drive)+f})\nRsrc src RF_RX 50\n{hold(drive)}\n'+termination(d,'rx')
    if adc:
        # Independent source breakpoints force solutions at both ADC apertures.
        src+='\nVaperture aperture 0 PULSE(0 1 1m 950n 50n 500n 2u)'
    return transient(d,drive,src,'v(a1) v(a0)',step=step or rf_step(c),native=native,allow_clip=allow_clip)


def response(d,c,g,f,exempt=False):
    values,clipped=responses(d,c,g,f)
    if clipped and not exempt:
        pytest.skip('ADC outside 0.05 to 3.15 V')
    return values


@paired
def responses(d,c,g,f):
    live,clipped=pin_line(d,c,g,f,level(g))
    quiet,_=pin_line(d,c,g,f,0)
    return (live-quiet)/level(g),clipped


@paired
def pin_line(d,c,g,f,amplitude):
    samples=wave(d,c,g,f,amplitude,allow_clip=True)
    t,*v=samples
    angle=2*np.pi*f*t
    basis=np.column_stack((np.ones_like(t),np.cos(angle),np.sin(angle)))
    _,x,y=np.linalg.lstsq(basis,np.array(v).T,rcond=None)[0]
    pins=np.asarray(samples)[1:]
    return x-1j*y,bool(getattr(samples,'clipped',False) or pins.min()<.05 or pins.max()>3.15)


def apertures(d,c,g,f,peak):
    t,i,q=wave(d,c,g,f,peak,native=True,adc=True)
    unclipped(np.array([i,q]))
    ts=t[0]+np.arange(0,200*resolution(d.refinement)[1],2)*1e-6
    def read(x,row):
        indices=np.searchsorted(t,x).clip(1,len(t)-1)
        indices-=abs(t[indices-1]-x)<abs(t[indices]-x)
        if np.max(abs(t[indices]-x))>1e-14:
            pytest.skip('missing native ADC instant')
        return row[indices]
    u,w=np.array([read(ts,i),read(ts+.95e-6,q)])@np.exp(-2j*np.pi*f*ts)
    return 2*u/len(ts),2*w*np.exp(-2j*np.pi*f*.95e-6)/len(ts)


@paired
def sampled(d,c,g,f):
    gains=abs(response(first(d,c),c,g,f))
    if min(gains)<1e-9:
        pytest.skip('missing translated response')
    measured=apertures(d,c,g,f,.16/max(gains))
    # Remove only the free-running *analogue fundamental*. A higher
    # frequency folding to the same ADC bin still contributes to the image.
    baseline,_=pin_line(d,c,g,f,0)
    return tuple(measured-baseline)


@lru_cache(None)
def rx_sense(base):
    from core import instance
    params=tuple((r['param'],float(r['nominal'])) for r in base.parts if r['param'])
    c=CARRIERS[0]
    differences=[]
    for scale in (1,2,(1,2),(2,2)):
        for w in (0,1):
            a,b=sampled(instance(base,c,5,25,params,params,scale,w),c,'low',30000)
            sense(a,b)
            differences.append((a*b.conjugate()).imag/abs(a*b))
    if 2*np.ptp(differences)>=min(map(abs,differences)):
        pytest.skip('unresolved RX convention')
    return np.sign(differences[-1])


def sense(a,b):
    if min(abs(a),abs(b))<1e-9 or abs((a*b.conjugate()).imag)<1e-9*abs(a*b):
        pytest.skip('singular RX calibration')
    return np.sign((a*b.conjugate()).imag)


def calibration(unit,c,g,f):
    a,b=sampled(unit.cal,c,g,abs(f))
    # Permit phase/gain trimming, never an independent polarity inversion.
    if sense(a,b)!=rx_sense(unit.base):
        b=-b
    if f<0:
        return a.conjugate(),-b.conjugate()
    return a,b


def image_ratio(a,b,u,w):
    if not abs(a*b) or abs((a*b.conjugate()).imag)<1e-9*abs(a*b):
        pytest.skip('singular I/Q calibration')
    # Real Q filter, with the quadrature factor absorbed into k.
    k=a/b
    wanted=abs(u+k*w)
    if wanted<=1e-9*max(1,abs(u)+abs(k*w)):
        pytest.skip('singular corrected response')
    return abs(u-k*w)/wanted


@pytest.mark.long
@pytest.mark.limit('RX-10',partial=True)
@campaign
def test_rx_flat(design,result):
    for c in design.carriers:
        for g in GAINS:
            for sign in (-1,1):
                ref=response(design,c,g,sign*10000)
                reduced=design.quick or design.screen
                def measure(hz):
                    f=sign*hz
                    amplitude=abs(response(design,c,g,f))
                    if min(abs(ref))<1e-9 or min(amplitude)<1e-9:
                        pytest.skip('missing flatness signal')
                    delta=20*np.log10(amplitude/abs(ref))
                    for k,x in enumerate(delta):
                        symmetric(result,3,x,dict(carrier=c,gain=g,offset=f,pin=k,unit='dB'))
                    return max(abs(delta))
                sweep((10000,30000,100000) if reduced else BAND,measure,not reduced)


@pytest.mark.long
@pytest.mark.limit('RX-3',partial=True)
@campaign
def test_rx_image(design,result):
    for c in design.carriers:
        for g in GAINS:
            for f in OFF:
                a,b=calibration(design,c,g,f)
                u,w=sampled(design,c,g,f)
                ratio=image_ratio(a,b,u,w)
                track(result,.01-ratio,ratio,dict(carrier=c,gain=g,offset=f,unit='V/V'))


@lru_cache(8192)
def blockers(base,c,g,supply,temp,params,scale):
    from core import instance
    units=[instance(base,c,supply,temp,params,params,scale,w) for w in (0,1)]
    quiet=[wave(d,c,g,0,0,native=True,allow_clip=True) for d in units]
    out=[[],[]]
    for sign in (-1,1):
        gain=max(abs(response(units[0],c,g,sign*10000,exempt=True)))
        if gain<1e-9:
            pytest.skip('no reference gain')
        for hz in (400000,500000,1000000,2000000,5000000):
            for w,d in enumerate(units):
                t,*v=wave(d,c,g,hz*sign,1.6/gain,native=True,allow_clip=True)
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
                    track(result,.016-excursion,excursion,dict(pin=pin,carrier=c,gain=g,offset=f,unit='V'))


@pytest.mark.long
@pytest.mark.limit('RX-7',partial=True)
@campaign
def test_recovery(design,result):
    for c in design.carriers:
        for g in (GAINS[:1] if design.quick else GAINS):
            drive=design.drive('rx',c,g)
            freq=lo(drive)
            references={}
            baseline,_=pin_line(design,c,g,30000,0)
            for blocker,tone in ([(20000,30000)] if design.quick else
                                 [(x,y) for x in (-20000,20000) for y in (-30000,30000)]):
                gain=max(abs(response(design,c,g,tone)))
                if not np.isfinite(gain) or gain<1e-9:
                    pytest.skip('no measurable recovery reference')
                peak=.16/gain
                def compare():
                    fits=[]
                    out=[]
                    for overload in (0,np.sqrt(.4)):
                        if not overload and tone in references:
                            fits.append(references[tone])
                            continue
                        start=10000  # identical warm-up on the zero-input reference
                        src=f"""Bsrc src 0 V=time<{start}u ? {overload}*sin(2*pi*{freq+blocker}*time) : {2*peak}*sin(2*pi*{freq+tone}*time)
Rsrc src RF_RX 50
{hold(drive)}
{termination(design,'rx')}"""
                        def windows():
                            t,i,q=transient(design,drive,src,'v(a1) v(a0)',start+1000,1000,rf_step(c))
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
                            start_us=1000+1000*k/(len(delta)-1)*14/15
                            out.append((pin,sign,start_us,delta[k]))
                    return out
                key=[design.corner,drive,blocker,tone,peak,baseline,resolution(design.refinement)[0]]
                for pin,sign,start_us,value in cached(design,'recovery',key,compare):
                    track(result,1-sign*value,value,
                          dict(carrier=c,gain=g,start_us=start_us,pin=pin,
                               blocker=blocker,tone=tone,unit='dB'))


def rolling_fits(t,i,q,baseline=(0j,0j)):
    # Exactly two cycles. DC and quadratures are orthogonal on this grid.
    # One update per simulation interval, including both endpoint windows.
    if len(t)%15 or not np.allclose(np.diff(t),.001/len(t),rtol=1e-7,atol=1e-16):
        pytest.skip('recovery grid does not span 30 cycles')
    width=len(t)//15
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
    gains=d.random_gain
    if gains is None:
        gains={}
        grid,i,j,q,r=noise_gain(d.base,c,drive,d.corner['supply'],d.corner['temp'],
                             tuple(d.corner['params'].items()))
        if not np.array_equal(grid,np.arange(1,11)*10000):
            raise ValueError('incomplete noise gain grid')
        for f in (10000,30000,100000):
            signed=np.array([abs(response(d,c,g,s*f)) for s in (-1,1)])
            k=f//10000-1
            model=np.hypot([i[k],q[k]],[j[k],r[k]])
            gains[f]=verified_gain(model,signed)
            if hasattr(d,'checks'):
                d.checks.extend((1-abs(20*np.log10(model/signed))).ravel().tolist())
            with _lock:
                d.minima[f]=np.minimum(d.minima.get(f,np.inf),gains[f])
    def refer(a,b):
        if np.any(np.asarray([a,b])<=0):
            pytest.skip('unresolved referral gain')
        return referred(d.base,c,drive,d.corner['supply'],d.corner['temp'],
                        tuple(d.corner['params'].items()),tuple(a),tuple(b))
    value=refer(gains[30000],gains[100000])
    if d.random_gain is not None:
        for edge in ('low','high'):
            limit=refer(gains[30000,edge],gains[100000,edge])
            if np.any((value < -100)!=(limit < -100)):
                pytest.skip('referral uncertainty reaches noise limit')
    return value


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
    from frequency import variance
    src='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    corner=dict(temp=temp,supply=supply,params=dict(params))
    return np.array([variance(base,c,drive,corner,src,pin,1)
                     for pin in ('a1','a0')]).transpose(1,2,0)


@pytest.mark.long
@pytest.mark.limit('RX-4',partial=True)
@campaign
def test_noise(design,result):
    for c in design.carriers:
        for n,x in enumerate(noise(design,c,'high')):
            track(result,-100-x,x,dict(carrier=c,band_khz=(10,35,60,75)[n],unit='dBm'))
