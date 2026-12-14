"""Complex line measurements and transferable host settings."""
from functools import lru_cache
import numpy as np
import pytest
from signals import tx
from paired import paired


class Record:
    def __init__(self,t,v):
        self.v=v.copy()
        self.dt=t[1]-t[0]
        self.t=t.copy()
        # A periodic Hann has zeros at every other 5 kHz bin and beyond.
        self.weighted=(self.v-self.v.mean())*(1-np.cos(2*np.pi*np.arange(len(t))/len(t)))
        self.lines={}

    def line(self,hz):
        if hz not in self.lines:
            self.lines[hz]=2*np.mean(self.weighted*np.exp(-2j*np.pi*hz*self.t))
        return self.lines[hz]

    def harmonics(self,lo):
        # Resolve half-bin peaks, then refine each local maximum in log amplitude.
        n=len(self.t)
        window=np.blackman(n)
        spectrum=abs(np.fft.rfft((self.v-self.v.mean())*window,8*n))*2/window.sum()
        df=1/(8*n*self.dt)
        for h in range(2,int(200e6/lo)+1):
            a=int(np.ceil((h*lo-2e6)/df))
            b=int(min(200e6,h*lo+2e6)/df+1e-6)
            k=a+int(np.argmax(spectrum[a:b+1]))
            l,m,r=np.log(np.maximum(1e-30,spectrum[k-1:k+2]))
            delta=0 if k in (a,b) or 2*m==l+r else .5*(r-l)/(2*m-l-r)
            yield float((k+delta)*df),float(np.exp(m+.25*(r-l)*delta))


def orientation(record,lo):
    a,b=[abs(record.line(lo+s*30000)) for s in (1,-1)]
    if max(a,b)<1e-9 or np.isclose(a,b,rtol=1e-5):
        pytest.skip('no distinct TX sideband to establish I/Q sign')
    return 1 if a>b else -1


@lru_cache(8)
def convention(base):
    from core import instance
    params=tuple((r['param'],float(r['nominal'])) for r in base.parts if r['param'])
    c=6765000
    d=instance(base,c,5,25,params,params,1)
    record,lo,_=spectra(d,c,30000,"low",IDENTITY)
    return orientation(record,lo)


def settings(a,x):
    # x is two DC voltages and the real/imaginary parts of relative Q gain.
    q=complex(*x[2:])
    amplitude=min(a,.9-abs(x[0]),(.9-abs(x[1]))/max(abs(q),1e-12))
    if amplitude<=0:
        pytest.skip('no legal DAC excursion')
    return dict(bias=tuple(x[:2]),scale=abs(q),phase=float(np.angle(q)),amplitude=amplitude)


def minimize(read,fixed=False):
    """Damped finite-difference solve for the two complex unwanted lines."""
    x=np.array([0.,0.,1.,0.])
    def residual(z):
        a,b=read(z)
        return np.array([a.real,a.imag,b.real,b.imag])
    y=residual(x)
    for _ in range(5):
        if np.linalg.norm(y)<1e-6:
            break
        h=.001
        axes=np.eye(4)[2:] if fixed else np.eye(4)
        jac=np.column_stack([(residual(x+dx)-y)/h for dx in h*axes])
        if np.linalg.norm(jac)<1e-3:
            break
        update=np.linalg.lstsq(jac,-y,rcond=1e-6)[0]@axes
        if np.linalg.norm(update)<1e-6:
            break
        for weight in (1,.5,.25,.125):
            trial=x+weight*update
            trial[:2]=np.clip(trial[:2],-.89,.89)
            v=residual(trial)
            if np.linalg.norm(v)<np.linalg.norm(y):
                x,y=trial,v
                break
        else:
            break
    return tuple(float(v) for v in x)


@lru_cache(8192)
def calibrate(d,c,f,gain,side):
    # One common DC null from +30 kHz, then only the two Q coefficients move.
    bias=calibrate(d,c,30000,gain,side)[:2] if f!=30000 else None
    def read(x):
        if bias is not None:
            x=(*bias,*x[2:])
        record,lo,_=spectra(d,c,f,gain,tuple(x))
        return record.line(lo) if bias is None else 0j,record.line(lo-side*f)
    x=minimize(read,bias is not None)
    return (*bias,*x[2:]) if bias is not None else x


def images(lo,f):
    return [lo+k*500000+s*f for k in range(-4,5) if k for s in (-1,1)
            if abs(k*500000+s*f)<=2e6]


class Spectrum:
    """Keep only measured lines, shared by all TX limits."""
    def __init__(self,record,lo,f):
        frequencies=[lo,lo+f,lo-f,lo+3*f,lo-3*f]
        self.peaks=[]
        if abs(f) in (10000,30000,100000):
            frequencies.extend(images(lo,f))
            self.peaks=list(record.harmonics(lo))
        self.lines={hz:record.line(hz) for hz in frequencies}

    def line(self,hz):
        return self.lines[hz]

    def harmonics(self,lo):
        return self.peaks


IDENTITY=(0.,0.,1.,0.)


@paired
def spectra(d,c,f,gain,x):
    record,lo,ma=tx(d,c,f,gain=gain,**settings(d.config['tx_amplitude_v'],x))
    return Spectrum(record,lo,f),lo,ma


def raw(d,c,f):
    record,lo,ma=spectra(d,c,f,"low",IDENTITY)
    return record.line(lo+f),record.line(lo-f),ma


def corrected(d,c,f,gain='low'):
    side=convention(d.base)
    x=calibrate(d.cal,c,abs(f),gain,side)
    if f<0:
        x=(*x[:3],-x[3])
    return (*spectra(d,c,f,gain,x),side*f,x)
