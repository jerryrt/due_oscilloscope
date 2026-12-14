from core import campaign
from ramp import sequence
import itertools
import numpy as np
import pytest
from core import CARRIERS,track
from signals import transient,rf_step
from test_rx import GAINS,noise,response,wave


def peak_current(data,step):
    n=round(100000/step)
    charge=np.cumsum(np.r_[0.,abs(data).sum(axis=0)])
    return float(np.max(charge[n:]-charge[:-n])*1e6/n)


@pytest.mark.long
@pytest.mark.limit('PR-1',partial=True)
@campaign
def test_protection(design,result):
    import re
    from signals import hold,dac
    analog=['A0','A1','DAC0','DAC1']
    pins=analog+design.controls
    ports=['RF_RX','RF_TX'][:design.config['antenna_ports']]
    corner=dict(design.corner,external=True)
    v5=corner['supply']
    loads=[f'Rpin{n} {p} 0 1meg' for n,p in enumerate(pins)]
    diodes=['.model dcl D(IS=1e-14)']
    for n,p in enumerate(pins):
        diodes.extend([f'Vs{n} {p} x{n} 0',f'Dp{n} x{n} 0 dcl',f'Dn{n} 0 x{n} dcl'])
    currents=' '.join(f'i(vs{n})' for n in range(len(pins)))
    volts=' '.join(f'v({p.lower()})' for p in analog)
    modes=[('rx','low'),('rx','high'),('reset','low'),('tx','low')]
    for c in design.carriers:
        jumper=re.search(r'(?im)^\s*\.param\s+jumper\s*=.*',design.drive('rx',c,'low'))[0]
        for port in ports:
            for f in (c,c+10000):
                src=[f'Vrf src 0 SIN(0 2 {f})',f'Rsrc src {port} 50']
                src.extend(f'Rload {p} 0 50' for p in ports if p!=port)
                case=dict(carrier=c,hz=f,port=port)
                def voltage(drive,duration,**info):
                    data=transient(design,drive,'\n'.join(src+loads),volts,0,duration,rf_step(c),corner)[1:]
                    for p,x in zip(analog,data):
                        loc=dict(case,pin=p,unit='V',**info)
                        track(result,(x.min()+.2)/3.65,x.min(),loc)
                        track(result,(3.45-x.max())/3.65,x.max(),loc)

                off=jumper+f'\nVrail V5 0 PWL(0 0 100u 0 1100u {v5} 1200u {v5} 2200u 0 2300u 0)'
                voltage(off,2300,due=False)
                data=transient(design,off,'\n'.join(src+diodes),currents,0,2300,rf_step(c),corner)
                ua=peak_current(data[1:],rf_step(c)/design.refinement)
                track(result,1-ua/100,ua,dict(case,due=False,unit='uA'))
                del data
                for mode,g in modes:
                    drive=design.drive(mode,c,g)
                    targets=pins.copy()
                    if mode=='reset':
                        drive+='\nVreset pull 0 3.3\nR0bench DAC0 pull 100k\nR1bench DAC1 pull 100k'
                        targets.extend(re.findall(r'(?im)^v\S+\s+(\S+)',drive))
                    elif mode=='tx':
                        drive+='\n'+dac(design.config['tx_amplitude_v'],30000,stop=5000)
                    else:
                        drive+='\n'+hold(drive)
                    for first,early in itertools.product((False,True),repeat=2):
                        voltage(sequence(drive,targets,v5,first,early),5000,mode=mode,gain=g,
                                shield_first=first,shield_off_first=early)
                        if design.quick:
                            return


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


def link(c,ppm,noise_v,image,distortion):
    bits=np.random.default_rng(1).integers(2,size=(26000,4))
    gray=np.array([-3,-1,3,1])
    def axis(k):
        return gray[2*bits[:,k]+bits[:,k+1]]
    symbols=axis(0)+1j*axis(2)
    h=pulse()
    raw=np.zeros(len(symbols)*5,complex)
    raw[::5]=symbols
    x=np.convolve(raw,h,'same')
    x+=image*x.conj()+distortion*x*abs(x)**2/np.max(abs(x))**2
    x*=.8/max(abs(x.real).max(),abs(x.imag).max())
    t=np.arange(len(x),dtype=float)
    y=np.interp(t*(1+ppm*1e-6),t,x)*np.exp(2j*np.pi*c*ppm*1e-6*t/5e5)
    rng=np.random.default_rng(2)
    y+=noise_v*(rng.normal(size=len(x))+1j*rng.normal(size=len(x)))/np.sqrt(2)
    y-=y.mean()
    pre=5000
    corr=np.fft.fft(y[:pre]*x_reference(raw,h,pre).conj(),65536)
    freq=np.fft.fftfreq(len(corr))[np.argmax(abs(corr))]
    z=np.convolve(y*np.exp(-2j*np.pi*freq*t),h,'same')
    out=[]
    pilot=symbols[:1000]
    gain=np.vdot(pilot,z[:pre:5])/np.vdot(pilot,pilot)
    pos=0.
    def interpolate(p):
        p=min(len(z)-1,max(0.,p))
        i=int(p)
        return z[i]+(p-i)*(z[min(i+1,len(z)-1)]-z[i])
    for n in range(len(symbols)):
        v=interpolate(pos)/gain
        def nearest(w):
            return np.argmin(abs(gray-w))
        a,b=nearest(v.real),nearest(v.imag)
        decision=pilot[n] if n<1000 else gray[a]+1j*gray[b]
        gain*=1+.1*(v/decision-1)
        slope=(interpolate(pos+1)-interpolate(pos-1))/gain
        pos+=5+.01*((decision-v)*slope.conjugate()).real
        out.append([a//2,a%2,b//2,b%2])
    return int(np.count_nonzero(bits[1000:]!=np.array(out[1000:])))


def x_reference(raw,h,n):
    return np.convolve(raw[:n],h,'same')


def model(unit,c,g):
    from transmit import corrected
    floor=max(noise(unit,c,g))
    record,carrier,_,f,_=corrected(unit,c,30000)
    power=abs(record.line(carrier+f))
    a,b=response(unit,c,g,f)
    ac,bc=response(unit.cal,c,g,abs(f))
    if abs(bc)<1e-9 or power<1e-9:
        pytest.skip('singular link')
    k=ac/bc
    if f<0:
        k=-k.conjugate()
    gain=abs(a+k*b)/2
    if gain<1e-9:
        pytest.skip('singular corrected link')
    drive=.8/max(abs(a),abs(b))
    t,i,q=wave(unit,c,g,f,drive)
    from signals import unclipped
    unclipped(np.array([i,q]))
    third=abs(np.mean((i+k*q)*np.exp(-2j*np.pi*3*f*t)))/(gain*drive)
    return dict(tx_peak=power,rx_gain=gain,noise_dbm=floor,
                tx_image=abs(record.line(carrier-f))/power,rx_image=abs(a-k*b)/(2*gain),
                tx_third=abs(record.line(carrier+3*f))/power,rx_third=third)


@pytest.mark.long
@pytest.mark.limit('LK-1',partial=True)
def test_link(design,result):
    from core import instance
    for c in (CARRIERS[:1] if design.quick else CARRIERS):
        for g in GAINS:
            cases=[]
            def measure(corner):
                unit=instance(design,c,corner['supply'],corner['temp'],tuple(corner['params'].items()),
                              tuple(corner['at25'].items()),1)
                unit.random_gain=None
                unit.minima={}
                row=model(unit,c,g)
                cases.append(row)
                return [-abs(np.log(row['tx_peak']/.316227766)),
                        -abs(np.log(row['rx_gain'])-np.log(10)*(1.5 if g=='low' else 3)),
                        -row['noise_dbm'],-row['tx_image'],-row['rx_image'],-row['tx_third'],-row['rx_third']]
            design.sample(c,measure)
            worst={k:max(row[k] for row in cases) for k in cases[0]}
            for k,target in [('tx_peak',np.sqrt(.1)),('rx_gain',10**(1.5 if g=='low' else 3))]:
                worst[k]=max((row[k] for row in cases),key=lambda x:abs(np.log(x/target)))
            pairs=[('nominal',cases[0])]
            if not design.quick:
                pairs.append(('worst',worst))
            for label,row in pairs:
                rms=complex_noise(row['noise_dbm'],row['rx_gain'])
                image=row['tx_image']+row['rx_image']
                distortion=row['tx_third']+row['rx_third']
                for x,y in itertools.product((-30,30),repeat=2):
                    errors=link(c,x-y,rms,image,distortion)
                    track(result,-errors,errors,dict(carrier=c,gain=g,pair=label,tx_ppm=x,rx_ppm=y,
                          **row,unit='bits'))
    # Worst-pair synthesis and the third-order model still need validation.
    assert result['margin']>=0,result
