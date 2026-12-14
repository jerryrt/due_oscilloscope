"""Complex line measurements and transferable host settings."""
from functools import lru_cache
import numpy as np
import pytest
from signals import tx
from paired import paired


class Record:
    def __init__(self,t,v,tones=()):
        self.v=v
        self.dt=(t[-1]-t[0])/(len(t)-1)
        self.t=t
        self.lines={}
        self.tones=tones
        self.fft=None

    def line(self,hz):
        if hz not in self.lines:
            n=len(self.t)
            duration=n*self.dt
            k=round(hz*duration)
            if k<=0 or k>=n/2:
                pytest.skip('line outside resolved spectrum')
            # A coherent rectangular transform is a simultaneous fit of
            # every Fourier bin. In particular, adjacent bins are orthogonal.
            if all(abs(f*duration-round(f*duration))<1e-7 for f in (hz,*self.tones)):
                if self.fft is None:
                    self.fft=np.fft.rfft(self.v-self.v.mean())
                self.lines[hz]=2*self.fft[k]/n*np.exp(-2j*np.pi*hz*self.t[0])
            else:
                self.lines[hz]=self.joint(hz)
        return self.lines[hz]

    def joint(self,hz):
        # Fit explicitly present nearby frequencies with the requested line.
        # Hann weighting suppresses distant, non-coherent interferers.
        freq=[hz]+[x for x in self.tones if 1e-6<abs(x-hz)<12/(len(self.t)*self.dt)]
        if len(freq)>16:
            pytest.skip('unresolved spectral cluster')
        gram=rhs=0
        for i in range(0,len(self.t),65536):
            t=self.t[i:i+65536]
            phase=2*np.pi*np.outer(t,freq)
            a=np.column_stack((np.ones(len(t)),np.cos(phase),np.sin(phase)))
            adj=a.T*(1-np.cos(2*np.pi*(i+np.arange(len(t)))/len(self.t)))
            gram=gram+adj@a
            rhs=rhs+adj@self.v[i:i+65536]
        if np.linalg.cond(gram)>1e8:
            pytest.skip('unresolved neighbouring lines')
        x=np.linalg.solve(gram,rhs)
        return x[1]-1j*x[len(freq)+1]

    def harmonics(self,lo):
        # Resolve half-bin peaks, then refine each local maximum in log amplitude.
        n=len(self.t)
        from instrument import fit_named
        bands=[(h*lo-2e6,min(200e6,h*lo+2e6)) for h in range(2,int(200e6/lo)+1)]
        if not bands or .5/self.dt<=max(b for a,b in bands):
            pytest.skip('inadequate harmonic bandwidth')
        df=1/(8*n*self.dt)
        # Fit explicit neighbours throughout the band. A denser FFT grid
        # alone cannot recover two destructive lines within a single bin.
        known=[x for x in self.tones if any(a-64*df<=x<=b+64*df for a,b in bands)]
        residual,lines=fit_named(self.t,self.v,known)
        window=np.blackman(n)
        spectrum=abs(np.fft.rfft(residual*window,8*n))*2/window.sum()
        for low,high in bands:
            a=int(np.ceil(low/df-1e-6))
            b=int(high/df+1e-6)
            k=a+int(np.argmax(spectrum[a:b+1]))
            l,m,r=np.log(np.maximum(1e-30,spectrum[k-1:k+2]))
            delta=0 if k in (a,b) or 2*m==l+r else .5*(r-l)/(2*m-l-r)
            peak=(float((k+delta)*df),float(np.exp(m+.25*(r-l)*delta)))
            yield max([peak]+[(x,y) for x,y in lines if low<=x<=high],key=lambda p:p[1])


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
    differences=[]
    for scale in (1,2,(1,2),(2,2)):
        for w in (0,1):
            d=instance(base,c,5,25,params,params,scale,w)
            a,b,_=raw(d,c,30000)
            differences.append(abs(a)-abs(b))
    if min(map(abs,differences))<1e-9 or 2*np.ptp(differences)>=min(map(abs,differences)):
        pytest.skip('unresolved driven TX convention')
    return int(np.sign(differences[-1]))


def settings(a,x):
    # x is two DC voltages and the real/imaginary parts of relative Q gain.
    q=complex(*x[2:])
    amplitude=a
    if (not np.isfinite(x).all() or a<=0 or
            abs(x[0])+a>.9 or abs(x[1])+a*abs(q)>.9):
        pytest.skip('correction exceeds declared DAC headroom')
    return dict(bias=tuple(x[:2]),scale=abs(q),phase=float(np.angle(q)),amplitude=amplitude)


def minimize(read,fixed=False,amplitude=None):
    """Damped finite-difference solve for the two complex unwanted lines."""
    x=np.array([0.,0.,1.,0.])
    if fixed:
        x[:2]=fixed
    def project(z):
        if amplitude is None:
            return z
        a=amplitude
        z=z.copy()
        if not fixed:
            z[0]=np.clip(z[0],a-.9,.9-a)
            z[1]=np.clip(z[1],-.9,.9)
        radius=(.9-abs(z[1]))/a
        norm=np.linalg.norm(z[2:])
        if norm>radius:
            z[2:]*=radius/norm*(1-1e-14)
        return z
    x=project(x)
    def residual(z):
        a,b=read(z)
        return np.array([a.real,a.imag,b.real,b.imag])
    y=residual(x)
    for _ in range(5):
        if np.linalg.norm(y)<1e-6:
            break
        h=.001
        axes=np.eye(4)[2:] if fixed else np.eye(4)
        probes=[]
        for axis in axes:
            # Prefer an inward trial. Tangential Q steps may require a
            # radial adjustment, so solve in the actual feasible directions.
            z=max((project(x+h*axis),project(x-h*axis)),
                  key=lambda p:abs((p-x)@axis))
            if abs((z-x)@axis)>h/2:
                probes.append(z)
        if not probes:
            break
        jac=np.column_stack([(residual(z)-y)/h for z in probes])
        if np.linalg.norm(jac)<1e-3:
            break
        update=np.linalg.lstsq(jac,-y,rcond=1e-6)[0]@((np.array(probes)-x)/h)
        if np.linalg.norm(update)<1e-6:
            break
        for weight in (1,.5,.25,.125):
            trial=project(x+weight*update)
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
    x=minimize(read,bias,d.config['tx_amplitude_v'])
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

    @classmethod
    def restore(cls,values,peaks):
        record=cls.__new__(cls)
        record.lines=dict(values)
        record.peaks=peaks
        return record

    def line(self,hz):
        return self.lines[hz]

    def harmonics(self,lo):
        return self.peaks


IDENTITY=(0.,0.,1.,0.)


@paired
def spectra(d,c,f,gain,x):
    record,lo,ma=tx(d,c,f,gain=gain,**settings(d.config['tx_amplitude_v'],x))
    return Spectrum(record,lo,f),lo,ma


@paired
def unmodulated(d,c,f,gain,bias):
    record,lo,_=tx(d,c,f,gain=gain,amplitude=0,bias=bias)
    return record.line(lo+f),record.line(lo-f)


def driven(record,d,c,f,gain,bias,lo):
    # A free-running line is not a modulated signal. Preserve every actual
    # unwanted line, including feedthrough, in the numerator of spur tests.
    quiet=unmodulated(d,c,f,gain,tuple(bias))
    return tuple(record.line(lo+offset)-q for offset,q in zip((f,-f),quiet))


def raw(d,c,f):
    record,lo,ma=spectra(d,c,f,"low",IDENTITY)
    return (*driven(record,d,c,f,'low',IDENTITY[:2],lo),ma)


def correction(d,c,f,gain='low'):
    side=convention(d.base)
    x=calibrate(d.cal,c,abs(f),gain,side)
    if f<0:
        x=(*x[:3],-x[3])
    return side*f,x


def corrected(d,c,f,gain='low'):
    wanted,x=correction(d,c,f,gain)
    record,lo,ma=spectra(d,c,f,gain,x)
    signal=driven(record,d,c,f,gain,x[:2],lo)[int(f!=wanted)]
    if abs(signal)<1e-10 or abs(record.line(lo+wanted))<1e-10:
        pytest.skip('no modulated wanted line')
    copy=Spectrum.restore(record.lines.items(),record.peaks)
    copy.actual=record.line(lo+wanted)
    copy.lines[lo+wanted]=signal
    return copy,lo,ma,wanted,x


def operating_offsets():
    # Include both signs and every possible TX-6 midpoint, regardless of
    # which level, flatness or image point selected it for spectral testing.
    points=[1000,2000,5000,*range(10000,100001,5000)]
    mid=[(a+b)//2 for a,b in zip(points,points[1:])]
    return [s*f for f in dict.fromkeys([30000,*points,*mid]) for s in (1,-1)]


@lru_cache(128)
def powered_drive(a,f,x):
    from signals import dac
    options=settings(a,x)
    return dac(options.pop('amplitude'),f,stop=5000,**options)

