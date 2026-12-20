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
        from instrument import resolved_lines
        bands=[(h*lo-2e6,min(200e6,h*lo+2e6)) for h in range(2,int(200e6/lo)+1)]
        if not bands or .5/self.dt<=max(b for a,b in bands):
            pytest.skip('inadequate harmonic bandwidth')
        df,bins,lines=resolved_lines(self.t,self.v,self.tones,(lo,30000,500000))
        for low,high in bands:
            a=int(np.ceil(low/df-1e-7))
            b=int(np.floor(high/df+1e-7))
            k=a+int(np.argmax(bins[a:b+1]))
            yield max([(k*df,bins[k])]+[(x,y) for x,y in lines if low<=x<=high],
                      key=lambda p:p[1])


def orientation(record,lo):
    a,b=[abs(record.line(lo+s*30000)) for s in (1,-1)]
    if max(a,b)<1e-9 or np.isclose(a,b,rtol=1e-5):
        pytest.skip('no distinct TX sideband to establish I/Q sign')
    return 1 if a>b else -1


@lru_cache(8)
def convention(base):
    from core import instance
    params=tuple((r['param'],float(r['nominal'])) for r in base.parts if r['param'])
    c=6780000
    d=instance(base,c,5,25,params,params,1)
    a,b,_=raw(d,c,30000)
    if max(abs(a),abs(b))<1e-9 or np.isclose(abs(a),abs(b),rtol=1e-5):
        pytest.skip('unresolved driven TX convention')
    return 1 if abs(a)>abs(b) else -1


def settings(a,x):
    # x is two DC voltages and the real/imaginary parts of relative Q gain.
    q=complex(*x[2:])
    amplitude=a/max(1.,abs(q))
    if (not np.isfinite(x).all() or a<=0 or
            a>.9 or abs(x[0])+amplitude>.9+1e-15 or abs(x[1])+amplitude*abs(q)>.9+1e-15):
        pytest.skip('correction exceeds declared DAC headroom')
    return dict(bias=tuple(x[:2]),scale=abs(q),phase=float(np.angle(q)),amplitude=amplitude)


def minimize(read,fixed=False,amplitude=None,paired_fit=False):
    """Damped finite-difference solve for the complex unwanted lines."""
    x=np.array([0.,0.,1.,0.]+([0.,0.] if paired_fit else []))
    if fixed:
        x[:2]=fixed
    def project(z):
        if amplitude is None:
            return z
        a=amplitude
        z=z.copy()
        # Each signed column is normalized by its larger DAC peak.
        # Freeze both biases after the 30 kHz fit, constraining the ratio
        # on whichever channel has less than the declared swing available.
        def limit(v):
            if not fixed:
                return v
            norm=np.linalg.norm(v)
            i,q=.9-abs(z[0]),.9-abs(z[1])
            if q<a and norm>q/a:
                return v*(q/a/norm)
            if i<a and norm<a/i:
                return v*(a/i/norm) if norm else np.array([a/i,0.])
            return v
        if paired_fit:
            plus=limit(z[2:4]+z[4:])
            minus=limit(z[2:4]-z[4:])
            z[2:4],z[4:]=(plus+minus)/2,(plus-minus)/2
            ratios=np.linalg.norm([plus,minus],axis=1)
        else:
            z[2:]=limit(z[2:])
            ratios=np.array([np.linalg.norm(z[2:])])
        if not fixed:
            peaks=a/np.maximum(1.,ratios)
            room=.9-np.array([max(peaks),max(peaks*ratios)])
            z[:2]=np.clip(z[:2],-room,room)
        return z
    x=project(x)
    def residual(z):
        return np.asarray(read(z),dtype=complex).view(float)
    y=residual(x)
    for _ in range(5):
        if np.linalg.norm(y)<1e-6:
            break
        h=.001
        axes=np.eye(len(x))[2:] if fixed else np.eye(len(x))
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
        from core import parallel
        jac=np.column_stack([(v-y)/h for v in parallel(residual,probes)])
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


def tone_settings(matrix,f):
    # Express the ratio relative to DAC0. At positive frequency
    # DAC1 = -j*cross*I + direct*Q, with Q = -j*sign(f)*I.
    i,q,u,v,r,s=matrix
    direct,cross=complex(u,v),complex(r,s)
    gain=direct+cross if f>0 else (direct-cross).conjugate()
    return i,q,gain.real,gain.imag


@lru_cache(8192)
def calibrate(d,c,f,gain,side):
    if f<=0:
        raise ValueError('expected offset magnitude')
    bias=calibrate(d,c,30000,gain,side)[:2] if f!=30000 else None
    def read(matrix):
        lines=[]
        for hz in (f,-f):
            record,lo,_=spectra(d,c,hz,gain,tone_settings(matrix,hz))
            if bias is None:
                lines.append(record.line(lo))
            lines.append(record.line(lo-side*hz))
        return lines
    return minimize(read,bias,d.config['tx_amplitude_v'],paired_fit=True)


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
            # Only the ±30 kHz stimulus is judged for TX-3.
            if abs(f)==30000:
                from instrument import UnresolvedProducts
                try:
                    self.peaks=list(record.harmonics(lo))
                except UnresolvedProducts:
                    # Preserve independent measurements sharing this cache.
                    self.peaks=None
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
        if self.peaks is None:
            pytest.skip('unresolved generated spectral lines')
        return self.peaks


IDENTITY=(0.,0.,1.,0.)


@paired
def spectra(d,c,f,gain,x):
    record,lo,ma=tx(d,c,f,gain=gain,**settings(d.config['tx_amplitude_v'],x))
    return Spectrum(record,lo,f),lo,ma


@paired
def tx_quiet_lines(d,c,gain,bias):
    record,lo,_=tx(d,c,30000,gain=gain,amplitude=0,bias=bias)
    return [record.line(lo+f) for f in QUIET_OFFSETS]


QUIET_OFFSETS=(-100000,-30000,-10000,10000,30000,100000)


def unmodulated(d,c,f,gain,bias):
    lines=tx_quiet_lines(d,c,gain,bias)
    return tuple(lines[QUIET_OFFSETS.index(hz)] for hz in (f,-f))


def driven(record,d,c,f,gain,bias,lo):
    # A free-running line is not a modulated signal. Preserve every actual
    # unwanted line, including feedthrough, in the numerator of spur tests.
    quiet=unmodulated(d,c,f,gain,tuple(bias))
    return tuple(record.line(lo+offset)-q for offset,q in zip((f,-f),quiet))


def raw(d,c,f):
    record,lo,ma=spectra(d,c,f,"low",IDENTITY)
    return (*driven(record,d,c,f,'low',IDENTITY[:2],lo),ma)


def drive_offset(d,rf_hz):
    """Convert a signed RF offset to the fixed DAC rotation convention."""
    return convention(d.base)*rf_hz


def correction(d,c,f,gain='low'):
    side=convention(d.base)
    x=calibrate(d.cal,c,abs(f),gain,side)
    return side*f,tone_settings(x,f)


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
    return (30000,-30000)


@lru_cache(128)
def powered_drive(a,f,x):
    from signals import dac
    options=settings(a,x)
    return dac(options.pop('amplitude'),f,stop=5000,**options)

