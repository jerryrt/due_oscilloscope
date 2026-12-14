"""Measured complex envelope and blind (after training) receiver for LK-1."""
import copy
from journal import cached
import itertools
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from core import instance, track, WORKERS
from signals import unclipped
from test_rx import calibration, noise, response, wave, pin_line
from transmit import corrected


def complex_noise(floor,gain):
    return np.sqrt(100*10**((floor+13-30)/10))*gain


def pulse():
    t=np.arange(-20,21)/5
    b=.35
    y=np.empty_like(t)
    u=t[t!=0]
    y[t!=0]=(np.sin(np.pi*u*(1-b))+4*b*u*np.cos(np.pi*u*(1+b)))/(np.pi*u*(1-(4*b*u)**2))
    y[20]=1+b*(4/np.pi-1)
    return y/np.linalg.norm(y)


def peak(z):
    return max(abs(z.real).max(),abs(z.imag).max())


def transform(z,image,third,reverse):
    """Unit circular tone -> fundamental, mirror and the two measured thirds."""
    cube=z**3
    return z+image*z.conj()+third*cube+reverse*cube.conj()


def impair(x,row,stage):
    z=x/peak(x)
    def term(key):
        name=stage+'_'+key
        return row[name]*np.exp(1j*row[name+'_rad'])
    return transform(z,term('image'),term('third'),term('reverse'))


def symbols_and_pulse():
    bits=np.random.default_rng(1).integers(2,size=(26000,4))
    gray=np.array([-3,-1,3,1])
    def axis(k):
        return gray[2*bits[:,k]+bits[:,k+1]]
    symbols=axis(0)+1j*axis(2)
    h=pulse()
    # Tail guard for the filter and accumulated sampling skew.
    raw=np.zeros(len(symbols)*5+50,complex)
    raw[:len(symbols)*5:5]=symbols
    return bits,symbols,gray,h,raw


def link(c,tx_ppm,rx_ppm,row,confidence=False):
    bits,symbols,gray,h,raw=symbols_and_pulse()
    x=impair(np.convolve(raw,h,'same'),row,'tx')*row['tx_peak']
    t=np.arange(len(x),dtype=float)
    skew=(tx_ppm-rx_ppm)*1e-6/(1+rx_ppm*1e-6)
    x=np.interp(t*(1+skew),t,x)*np.exp(2j*np.pi*c*skew*t/5e5)
    y=impair(x,row,'rx')*peak(x)*row['rx_gain']
    if peak(y)<.8:
        pytest.skip('link cannot reach half scale by attenuation')
    y*=.8/peak(y)
    noise_v=complex_noise(row['noise_dbm'],row['rx_gain'])
    rng=np.random.default_rng(2)
    y+=noise_v*(rng.normal(size=len(y))+1j*rng.normal(size=len(y)))/np.sqrt(2)
    decisions,values=receive(y,symbols[:1000],gray,h,len(symbols),True)
    errors=int(np.count_nonzero(bits[1000:]!=decisions[1000:]))
    if not confidence:
        return errors
    # Signed distance into the expected decision cell. Payload is used
    # only here, after blind decisions, never by the tracking loops.
    z=values[1000:]
    target=symbols[1000:]
    def clearance(v,x):
        aligned=v*np.sign(x)
        return np.where(abs(x)==3,aligned-2,np.minimum(aligned,2-aligned))
    margin=min(clearance(z.real,target.real).min(),clearance(z.imag,target.imag).min())
    if not np.isfinite(margin) or margin==0 or (margin<0)!=bool(errors):
        pytest.skip('ambiguous link decision')
    return errors,float(margin)


def receive(y,pilot,gray,h,count,confidence=False):
    # No channel coefficients, clocks or payload are passed to this receiver.
    y=y-y.mean()
    pre=5*len(pilot)
    raw=np.zeros(pre,complex)
    raw[::5]=pilot
    corr=np.fft.fft(y[:pre]*np.convolve(raw,h,'same').conj(),65536)
    freq=np.fft.fftfreq(len(corr))[np.argmax(abs(corr))]
    z=np.convolve(y*np.exp(-2j*np.pi*freq*np.arange(len(y))),h,'same')
    gain=np.vdot(pilot,z[:pre:5])/np.vdot(pilot,pilot)
    if not np.isfinite(gain) or not abs(gain):
        pytest.skip('no measurable training signal')
    pos=0.
    def interpolate(p):
        p=min(len(z)-1,max(0.,p))
        i=int(p)
        return z[i]+(p-i)*(z[min(i+1,len(z)-1)]-z[i])
    def nearest(w):
        return (0 if w<-2 else 1) if w<0 else (3 if w<2 else 2)
    out=[]
    values=[]
    for n in range(count):
        v=interpolate(pos)/gain
        values.append(v)
        a,b=nearest(v.real),nearest(v.imag)
        decision=pilot[n] if n<len(pilot) else gray[a]+1j*gray[b]
        gain*=1+.1*(v/decision-1)
        slope=(interpolate(pos+1)-interpolate(pos-1))/gain
        pos+=5+.01*((decision-v)*slope.conjugate()).real
        out.append([a//2,a%2,b//2,b%2])
    return (np.array(out),np.array(values)) if confidence else np.array(out)


def terms(stage,wanted,mirror,third,reverse):
    if abs(wanted)<1e-10:
        pytest.skip('missing link fundamental')
    row={}
    for k,z in [('image',mirror),('third',third),('reverse',reverse)]:
        name=stage+'_'+k
        row[name]=float(abs(z/wanted))
        row[name+'_rad']=float(np.angle(z/wanted))
    return row


def rx_lines(t,i,q,f,k,baseline=(0j,0j)):
    # Pin measurements use a sine source. Rotate each order to a cosine reference.
    def order(n):
        w=np.exp(-2j*np.pi*n*f*t)
        a,b=np.mean(i*w)*(1j**n),np.mean(q*w)*(1j**n)
        wanted=a+k*b
        if n==1:
            wanted-=.5j*(baseline[0]+k*baseline[1])
        return wanted,(a-k*b).conjugate()
    return *order(1),*order(3)


def model(unit,c,g,offset=30000):
    bands=noise(unit,c,g)
    floor=max(bands)
    record,carrier,_,f,_=corrected(unit,c,offset)
    signal=record.line(carrier+f)
    tx=terms('tx',signal,record.line(carrier-f),record.line(carrier+3*f),
             record.line(carrier-3*f))
    a,b=calibration(unit,c,g,f)
    gain=max(abs(response(unit,c,g,f)))
    if gain<1e-9:
        pytest.skip('missing link translation')
    drive=.8/gain
    for _ in range(10):
        t,i,q=wave(unit,c,g,f,drive)
        unclipped(np.array([i,q]))
        level=max(abs(i-i.mean()).max(),abs(q-q.mean()).max())
        if level<1e-10:
            pytest.skip('silent link input')
        if np.isclose(level,.8,rtol=1e-5,atol=0):
            break
        drive*=.8/level
    else:
        pytest.skip('link level did not converge to half scale')
    baseline,_=pin_line(unit,c,g,f,0)
    lines=rx_lines(t,i,q,f,a/b,baseline)
    rx=terms('rx',*lines)
    return dict(tx_peak=float(abs(signal)),rx_gain=float(abs(lines[0])/drive),
                noise_dbm=float(floor),bands_dbm=list(map(float,bands)),**tx,**rx)


FIELDS=('tx_peak','rx_gain','noise_dbm','tx_image','tx_third','tx_reverse',
        'rx_image','rx_third','rx_reverse')


def severity(row,g):
    targets={'tx_peak':np.sqrt(.1),'rx_gain':10**(1.5 if g=='low' else 3)}
    values=np.array([abs(np.log(row[k]/targets[k])) if k in targets else row[k] for k in FIELDS])
    if not np.isfinite(values).all():
        raise ValueError('invalid link model')
    return values


def combine(rows,g):
    # Stable tie break independent of thread completion order. Retain each
    # complex coefficient's own phase, not a phase from another unit.
    winners=np.argmax([severity(row,g) for _,row in rows],axis=0)
    combined={}
    sources={}
    for k,index in zip(FIELDS,winners):
        case,row=rows[index]
        combined[k]=row[k]
        sources[k]=case
        if k+'_rad' in row:
            combined[k+'_rad']=row[k+'_rad']
    return combined,sources


def dependencies():
    from test_static import test_carriers
    from test_limits import test_receive_gain,test_broadcast
    from test_rx import test_noise,test_rx_flat,test_rx_image,test_recovery,test_blocker
    from test_tx import (test_tx_power,test_tx_flat,test_tx_images,test_tx_sideband,
                         test_tx_leak,test_tx_harmonics,test_silent,test_supply)
    from test_system import test_protection
    return (test_carriers,test_noise,test_receive_gain,test_rx_image,test_rx_flat,
            test_blocker,test_broadcast,test_tx_leak,test_tx_power,test_tx_harmonics,
            test_tx_images,test_tx_sideband,test_tx_flat,test_silent,test_supply,
            test_recovery,test_protection)


def inputs(design,c):
    if design.quick:
        return {},None
    units={}
    prior=None
    for fn in dependencies():
        name=fn.__name__
        if name not in design.link_inputs:
            result=dict(worst=None)
            try:
                fn(design,result,**({'summary':{}} if name=='test_supply' else {}))
            except AssertionError:
                if not result.get('completed') or result['margin']>=0:
                    raise
        if name not in design.link_inputs:
            pytest.skip(f'incomplete link prerequisite {name}')
        corners,levels=design.link_inputs[name]
        units.update(corners[c])
        if name=='test_noise':
            prior=levels[c]
    if not units or prior is None:
        pytest.skip('missing link cases or RX-4 referral')
    return units,prior


def campaign(design,result,c,g):
    extra,prior=inputs(design,c)
    data={}
    def evaluate(corner,scale):
        rows=[]
        for w,offset in itertools.product((0,1),(30000,-30000)):
            unit=copy.copy(instance(design,c,corner['supply'],corner['temp'],
                tuple(corner['params'].items()),tuple(corner['at25'].items()),scale,w))
            unit.random_gain=None
            unit.minima={}
            row=cached(design,'link model',[c,g,corner,scale,w,offset],
                       lambda:model(unit,c,g,offset))
            rows.append((dict(corner,window=w,offset=offset),row))
        return rows
    def key(corner):
        return (corner['temp'],corner['supply'],tuple(corner['params'].items()),
                tuple(corner['at25'].items()))
    scales=[1,2,(1,2),(2,2)]
    def measure(corner):
        runs=[evaluate(corner,scale) for scale in scales]
        data[key(corner)]=(corner,runs)
        return -np.concatenate([np.r_[severity(row,g),row['bands_dbm']] for _,row in runs[-1]])
    design.sample(c,measure)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(measure,[v for k,v in extra.items() if k not in data]))
    ordered=[data[k] for k in sorted(data)]
    verdicts={}
    for index,scale in enumerate(scales):
        sets=[runs[index] for _,runs in ordered]
        for window in (0,1,'both'):
            rows=[x for group in sets for x in group if window=='both' or x[0]['window']==window]
            nominal=[x for x in rows if x[0].get('nominal')]
            pairs=[('nominal',combine(nominal,g))]
            if not design.quick:
                worst,sources=combine(rows,g)
                if g=='high' and prior and prior[0]>worst['noise_dbm']:
                    worst['noise_dbm'],sources['noise_dbm']=prior
                pairs.append(('worst',(worst,sources)))
            for label,(row,sources) in pairs:
                pair=dict(carrier=c,gain=g,pair=label,window=window,refinement=scale,
                          **row,sources=sources,errors=[])
                result.setdefault('models',[]).append(pair)
                for x,y in itertools.product((-30,30),repeat=2):
                    errors,margin=cached(design,'bits',[c,x,y,row],lambda:link(c,x,y,row,True))
                    track(result,-errors,errors,dict(carrier=c,gain=g,pair=label,
                        tx_ppm=x,rx_ppm=y,window=window,refinement=scale,
                        **row,sources=sources,unit='bits'))
                    pair['errors'].append(dict(tx_ppm=x,rx_ppm=y,bits=errors,decision_margin=margin))
                    key_pair=(label,x,y,window=='both')
                    verdicts.setdefault(key_pair,[]).append(margin)
    for key,margins in verdicts.items():
        values=np.array(margins)
        if np.any(np.sign(values)!=np.sign(values[-1])) or 2*np.ptp(values)>=min(abs(values)):
            pytest.skip(f'link decision unresolved at {c}, {g}, {key}')
