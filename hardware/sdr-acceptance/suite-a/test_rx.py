from paired import first,paired
from tones import group,validated
from core import _lock,campaign,symmetric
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


def wave(d,c,g,f,a,step=None):
    drive=d.drive('rx',c,g)
    src=f'Vtone src 0 SIN(0 {2*a} {lo(drive)+f})\nRsrc src RF_RX 50\n{hold(drive)}\n'+termination(d,'rx')
    return transient(d,drive,src,'v(a1) v(a0)',step=step or rf_step(c))


def response(d,c,g,f,exempt=False):
    values,clipped=responses(d,c,g,f)
    if clipped and not exempt:
        pytest.skip('ADC outside 0.05 to 3.15 V')
    return values


@paired
def responses(d,c,g,f):
    t,*v=wave(d,c,g,f,level(g))
    # Include DC in the fit for half-grid points with fractional cycles.
    angle=2*np.pi*f*t
    basis=np.column_stack((np.ones_like(t),np.cos(angle),np.sin(angle)))
    _,x,y=np.linalg.lstsq(basis,np.array(v).T,rcond=None)[0]
    return (x-1j*y)/level(g),np.min(v)<.05 or np.max(v)>3.15


@paired
def sampled(d,c,g,f):
    gain=max(abs(response(first(d,c),c,g,f)))
    if gain<1e-9:
        pytest.skip('missing translated response')
    t,i,q=wave(d,c,g,f,.16/gain)
    unclipped(np.array([i,q]))
    ts=t[0]+np.arange(0,200,2)*1e-6
    u,w=np.array([np.interp(ts,t,i),np.interp(ts+.95e-6,t,q)])@np.exp(-2j*np.pi*f*ts)
    return u,w*np.exp(-2j*np.pi*f*.95e-6)


def image_ratio(a,b,u,w):
    if not abs(a*b) or abs((a*b.conjugate()).imag)<1e-9*abs(a*b):
        pytest.skip('singular I/Q calibration')
    # Real Q filter, with the quadrature factor absorbed into k.
    k=a/b
    wanted=abs(u+k*w)
    if wanted<=1e-9*(abs(u)+abs(k*w)):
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
                batch={}
                if not reduced:
                    fs=tuple(sign*f for f in BAND)
                    values=group(design,c,g,fs,level(g)/np.sqrt(len(fs)),False)
                    checks={sign*f:abs(response(design,c,g,sign*f)) for f in (10000,30000,100000)}
                    if validated(values,checks):
                        errors={f:max(abs(20*np.log10(v/abs(ref)))) for f,v in values.items()}
                        worst=max(errors,key=errors.get)
                        if validated(values,{worst:abs(response(design,c,g,worst))}):
                            batch={f:v for f,v in values.items() if f not in checks
                                   and f!=worst and abs(errors[f]-3)>.05}
                def measure(hz):
                    f=sign*hz
                    amplitude=batch[f] if f in batch else abs(response(design,c,g,f))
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
                a,b=sampled(design.cal,c,g,abs(f))
                if f<0:
                    a,b=a.conjugate(),-b.conjugate()
                u,w=sampled(design,c,g,f)
                ratio=image_ratio(a,b,u,w)
                track(result,.01-ratio,ratio,dict(carrier=c,gain=g,offset=f,unit='V/V'))


@lru_cache(8192)
def blockers(base,c,g,supply,temp,params,scale):
    from core import instance
    units=[instance(base,c,supply,temp,params,params,scale,w) for w in (0,1)]
    quiet=[wave(d,c,g,0,0)[1:] for d in units]
    out=[[],[]]
    for sign in (-1,1):
        gain=max(abs(response(units[0],c,g,sign*10000,exempt=True)))
        if gain==0:
            pytest.skip('no reference gain')
        for hz in (400000,500000,1000000,2000000,5000000):
            for w,d in enumerate(units):
                v=wave(d,c,g,hz*sign,1.6/gain)[1:]
                out[w].append((hz*sign,np.max(abs(v-quiet[w]),axis=1)))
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
            for blocker,tone in ([(20000,30000)] if design.quick else
                                 [(x,y) for x in (-20000,20000) for y in (-30000,30000)]):
                peak=.16/max(abs(response(design,c,g,tone)))
                fits=[]
                for overload in (0,np.sqrt(.4)):
                    if not overload and tone in references:
                        fits.append(references[tone])
                        continue
                    start=10000 if overload else 0
                    src=f"""Bsrc src 0 V=time<{start}u ? {overload}*sin(2*pi*{freq+blocker}*time) : {2*peak}*sin(2*pi*{freq+tone}*time)
Rsrc src RF_RX 50
{hold(drive)}
{termination(design,'rx')}"""
                    t,i,q=transient(design,drive,src,'v(a1) v(a0)',start+1000,1000,rf_step(c))
                    unclipped(np.array([i,q]))
                    fits.append([fitted(t[idx],i[idx],q[idx]) for idx in np.array_split(np.arange(len(t)),15)])
                references[tone]=fits[0]
                for k,(a,b) in enumerate(zip(*fits)):
                    for pin,(x,y) in enumerate(zip(a,b)):
                        delta=db(y/x)
                        symmetric(result,1,delta,dict(carrier=c,gain=g,window=k,pin=pin,
                                                      blocker=blocker,tone=tone,unit='dB'))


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
    return base.simulate(corner,drive,src,'ac lin 10 10k 100k','v(a1) v(a0)',noise=c)


def noise(d,c,g):
    drive=d.drive('rx',c,g)
    gains=d.random_gain
    if gains is None:
        gains={}
        _,i,j,q,r=noise_gain(d.base,c,drive,d.corner['supply'],d.corner['temp'],
                             tuple(d.corner['params'].items()))
        for f in (10000,30000,100000):
            signed=np.array([abs(response(d,c,g,s*f)) for s in (-1,1)])
            k=f//10000-1
            model=np.hypot([i[k],q[k]],[j[k],r[k]])
            gains[f]=verified_gain(model,signed)
            with _lock:
                d.minima[f]=np.minimum(d.minima.get(f,np.inf),gains[f])
    return referred(d.base,c,drive,d.corner['supply'],d.corner['temp'],
                    tuple(d.corner['params'].items()),tuple(gains[30000]),tuple(gains[100000]))


@lru_cache(4096)
def referred(base,c,drive,supply,temp,params,low,high):
    gains=np.array([low,low,high,high])
    variance=noise_power(base,c,drive,supply,temp,params)
    total=np.sum(variance/gains**2,axis=1)
    return 10*np.log10(total/200)+30


@lru_cache(4096)
def noise_power(base,c,drive,supply,temp,params):
    variance=np.empty((4,2))
    src='Vsig src 0 DC 0 AC 2\nRsrc src RF_RX 50'
    corner=dict(temp=temp,supply=supply,params=dict(params))
    for pin in ('a1','a0'):
        f,y=base.simulate(corner,drive,src,f'noise v({pin}) Vsig lin 10000 1k 10meg\nsetplot noise1',
                       'onoise_spectrum',noise=c)
        if len(f)!=10000 or not np.allclose(f,np.arange(1,10001)*1000):
            raise ValueError('incomplete noise grid')
        for n,a in enumerate((10,35,60,75)):
            power=.00038**2
            for k in range(21):
                for start in (500*k+a,500*k-a-25):
                    if 0<start<=9975:
                        z=y[start-1:start+25]**2
                        power+=500*(z[:-1]+z[1:]).sum()
            variance[n,int(pin=='a0')]=power
    return variance


@pytest.mark.long
@pytest.mark.limit('RX-4',partial=True)
@campaign
def test_noise(design,result):
    for c in design.carriers:
        for n,x in enumerate(noise(design,c,'high')):
            track(result,-100-x,x,dict(carrier=c,band_khz=(10,35,60,75)[n],unit='dBm'))
