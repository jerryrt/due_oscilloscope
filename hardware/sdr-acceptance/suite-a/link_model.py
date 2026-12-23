"""Measured complex envelope and blind (after training) receiver for LK-1."""
import copy
from journal import cached
import itertools
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from core import instance, track, WORKERS
from signals import unclipped
from test_rx import calibration, projections, noise, response, wave, pin_line
from transmit import corrected,drive_offset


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


def split_signs(z):
    """Partition the sampled envelope, sharing DC and Nyquist equally."""
    spectrum=np.fft.fft(z)
    freq=np.fft.fftfreq(len(z))
    spectrum[freq<0]*=0.5*(freq[freq<0]==-.5)
    spectrum[0]*=.5
    positive=np.fft.ifft(spectrum)
    return positive,z-positive


def coefficients(row,stage):
    # References are one normalized DAC tone and the RF input voltage
    # used in the half-scale measurement, respectively.
    def term(key):
        name=stage+'_'+key
        return row[name]*np.exp(1j*row[name+'_rad'])
    gain=row[stage+'_peak' if stage=='tx' else 'rx_gain']
    gain*=np.exp(1j*row.get(stage+'_rad',0.))
    ref=row.get('drive_v',.675/row['rx_gain']) if stage=='rx' else 1.
    return gain*np.array([1.,term('image'),term('third')/ref**2,term('reverse')/ref**2])


def components(parts,coeffs):
    # Apply the measured sign response to each order. Splitting after
    # cubing retains cross products and recovers z**3 for equal responses.
    linear=cubic=0.
    for z,cube,(a,b,u,v) in zip(*parts,coeffs):
        linear+=a*z+b*z.conj()
        cubic+=u*cube+v*cube.conj()
    return linear,cubic


def attenuate(parts,rows):
    corrected=[coefficients(row,'rx') for row in rows]
    pins=[np.array(row['pin_real'])+1j*np.array(row['pin_imag'])
          if 'pin_real' in row else co for row,co in zip(rows,corrected)]
    linear,cubic=components(parts,pins)
    # Solve at the pins, scaling the third order with input voltage cubed.
    scale=min(1.,.675/max(peak(linear),1e-20))
    for _ in range(40):
        level=peak(linear*scale+cubic*scale**3)
        if abs(level-.675)<1e-10:
            break
        if not np.isfinite(level) or level==0 or (level<.675 and scale==1):
            pytest.skip('link cannot reach half scale by attenuation')
        scale=min(1.,scale*.675/level)
    else:
        pytest.skip('unresolved link attenuation')
    a,b=components(parts,corrected)
    return a*scale+b*scale**3


def link(c,tx_ppm,rx_ppm,row,confidence=False):
    bits,symbols,gray,h,raw=symbols_and_pulse()
    rows=row.get('signed',[row,row])
    z=np.convolve(raw,h,'same')
    z/=peak(z)
    x=sum(components((split_signs(z),split_signs(z**3)),
                     [coefficients(r,'tx') for r in rows]))
    t=np.arange(len(x),dtype=float)
    skew=(tx_ppm-rx_ppm)*1e-6/(1+rx_ppm*1e-6)
    x=np.interp(t*(1+skew),t,x)*np.exp(2j*np.pi*c*skew*t/5e5)
    y=attenuate((split_signs(x),split_signs(x**3)),rows)
    noise_v=max(complex_noise(r['noise_dbm'],r['rx_gain']) for r in rows)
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


def rx_lines(t,i,q,f,matrix,baseline=(0j,0j)):
    # Pin measurements use a sine source. Rotate each order to a cosine reference.
    def order(n):
        w=np.exp(-2j*np.pi*n*f*t)
        a,b=np.mean(i*w)*(1j**n),np.mean(q*w)*(1j**n)
        wanted,mirror=projections(matrix,f,a,b)
        if n==1:
            wanted-=.5j*(projections(matrix,f,*baseline)[0])
        return wanted,mirror.conjugate()
    return *order(1),*order(3)


def model(unit,c,g,offset=30000):
    # The noise model's 1 dB agreement check has its own limit.
    # Repeat just those measurements, sharing RX-4's reduced pin lines.
    probe=copy.copy(unit)
    probe.checks=[]
    bands=noise(probe,c,g)
    if any(abs(margin)<=1 for margin in probe.checks):
        params=tuple(unit.corner['params'].items())
        for scale in (2,(1,2),(2,2)):
            for w in range(scale[1] if isinstance(scale,tuple) else 1):
                noise(instance(unit.base,c,5,25,params,params,scale,w),c,g)
    floor=max(bands)
    record,carrier,_,f,_=corrected(unit,c,drive_offset(unit,offset))
    signal=record.line(carrier+f)
    tx=terms('tx',signal,record.line(carrier-f),record.line(carrier+3*f),
             record.line(carrier-3*f))
    matrix=calibration(unit.cal,c,g,abs(f))
    gain=max(abs(response(unit,c,g,f)))
    if gain<1e-9:
        pytest.skip('missing link translation')
    drive=.675/gain
    for _ in range(10):
        t,i,q=wave(unit,c,g,f,drive)
        unclipped(np.array([i,q]))
        level=max(abs(i-i.mean()).max(),abs(q-q.mean()).max())
        if level<1e-10:
            pytest.skip('silent link input')
        if np.isclose(level,.675,rtol=1e-5,atol=0):
            break
        drive*=.675/level
    else:
        pytest.skip('link level did not converge to half scale')
    baseline,_=pin_line(unit,c,g,f,0)
    lines=rx_lines(t,i,q,f,matrix,baseline)
    rx=terms('rx',*lines)
    # A1 + j A0 before correction, in volts per RF volt (or volt cubed).
    raw=rx_lines(t,i,q,f,np.eye(2),baseline)
    pins=np.asarray(raw)/np.array([drive,drive,drive**3,drive**3])
    return dict(pin_real=pins.real.tolist(),pin_imag=pins.imag.tolist(),drive_v=float(drive),
                tx_rad=float(np.angle(signal)),rx_rad=float(np.angle(lines[0])),
                tx_peak=float(abs(signal)),rx_gain=float(abs(lines[0])/drive),
                noise_dbm=float(floor),bands_dbm=list(map(float,bands)),**tx,**rx)


FIELDS=('tx_peak','rx_gain','noise_dbm','tx_image','tx_third','tx_reverse',
        'rx_image','rx_third','rx_reverse')


def combine(rows,g):
    """Keep both complete measurements in positive, negative RF order."""
    ordered=sorted(rows,key=lambda item: item[0]['offset'] if isinstance(item[0],dict)
                   else item[0],reverse=True)
    return dict(signed=[row for _,row in ordered]),[case for case,_ in ordered]


def campaign(design,result,c,g):
    params=tuple((r['param'],float(r['nominal'])) for r in design.parts if r['param'])
    def replay(scale,w):
        unit=instance(design,c,5,25,params,params,scale,w)
        rows=[]
        for offset in (30000,-30000):
            row=cached(design,'link model',[c,g,scale,w,offset],
                       lambda:model(unit,c,g,offset))
            rows.append((dict(nominal=True,offset=offset),row))
        row,sources=combine(rows,g)
        case=dict(carrier=c,gain=g,pair='nominal',window=w,refinement=scale,
                  **row,sources=sources)
        pair=dict(case,measurements=rows,errors=[])
        result.setdefault('models',[]).append(pair)
        for x,y in itertools.product((-30,30),repeat=2):
            errors,margin=cached(design,'bits',[c,x,y,row],lambda:link(c,x,y,row,True))
            track(result,-errors,errors,dict(case,tx_ppm=x,rx_ppm=y,unit='bits'))
            pair['errors'].append(dict(tx_ppm=x,rx_ppm=y,bits=errors,decision_margin=margin))
    replay(1,0)
