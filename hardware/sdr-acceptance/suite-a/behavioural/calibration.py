"""Solve the two ideal mixers by integrating DAC ramps, then verify in ngspice."""
import argparse
import os
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from core import TX,instance
from check import checked
import transmit
from transmit import spectra,driven,settings,tone_settings


def coefficient(a,f,phase,bias,hz):
    """Fourier series of one periodic 500 ks/s DAC with a 6 V/us ramp."""
    t=np.arange(50)*2e-6
    v=a*np.cos(2*np.pi*f*t+phase)
    delta=v-np.roll(v,1)
    width=abs(delta)/6e6
    if hz==0:
        return bias+v.mean()-np.dot(width,delta)/2e-4
    # Integrate the rectangular pulses of dv/dt, then divide by j omega.
    edge=np.exp(-2j*np.pi*hz*(t+width/2))*np.sinc(hz*width)
    return np.dot(edge,delta)/(2j*np.pi*hz*1e-4)


def solve(d,c,name):
    def trial(unit,c,f,gain,x):
        opts=settings(d.config['tx_amplitude_v'],x)
        a=opts['amplitude']
        def line(hz):
            def iq(k):
                i=coefficient(a,f,0,x[0]-(.12 if name=='bias' else 0),k)
                q=coefficient(a*opts['scale'],f,2*np.pi*f*1e-6-np.pi/2+opts['phase'],x[1],k)
                q*=np.exp(-2j*np.pi*k*1e-6)
                return i,q
            i,q=iq(hz-c)
            j,r=iq(hz+c)
            return (.35 if name=='legal' else .55)*(i+j+1j*(q-r)*(1.05 if name=='legal' else 1))
        return transmit.Spectrum.restore([(hz,line(hz)) for hz in (c,c-f)],[]),c,0
    with patch.object(transmit,'spectra',trial):
        matrix=transmit.calibrate(d,c,30000,'low',1)
    # Avoid sharing the analytical solve with any later simulation.
    transmit.calibrate.cache_clear()
    return matrix


def verify(name,density):
    os.environ['SDR_DESIGN']=str(root/'fixtures'/name)
    d=checked()
    d.quick=False
    c=TX[0]
    f=30000
    u=instance(d,c,5,25,(),(),density)
    raw,lo,_=spectra(u,c,f,'low',transmit.IDENTITY)
    assert abs(raw.line(lo+f))>abs(raw.line(lo-f))
    matrix=solve(u,c,name)
    x=tone_settings(matrix,f)
    rec,lo,ma=spectra(u,c,f,'low',x)
    wanted=abs(driven(rec,u,c,f,'low',x[:2],lo)[0])
    image=abs(rec.line(lo-f))/wanted
    leak=abs(rec.line(lo))/wanted
    dbm=10*np.log10(10*wanted**2)
    h28=rec.peaks[26][1]/wanted
    print(name,density,x,'dBm',dbm,'image',image,'leak',leak,'mA',ma,'H28',h28,flush=True)
    assert image<.001 and leak<.001 and abs(dbm)<3
    if name=='legal':
        assert abs(x[2]-1/1.05)<.002
    else:
        assert abs(ma-114)<.1 and abs(h28-.01066)<.0002
        import test_tx
        with (patch.object(transmit,'convention',return_value=1),
              patch.object(transmit,'calibrate',return_value=matrix),
              patch.object(test_tx,'operating_offsets',return_value=[f]),
              patch.object(test_tx,'inactive',return_value=([0,0],5.))):
            r=dict(worst=None)
            summary={}
            test_tx.test_supply.__wrapped__(u,r,summary)
            assert r['margin']<0 and abs(summary['v5_ma']-114)<.1
        dac=transmit.powered_drive(d.config['tx_amplitude_v'],f,x)
        assert abs(float(dac.splitlines()[0].split()[-1])-2.37)<.001


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture',choices=('legal','bias'))
    parser.add_argument('density',type=int,choices=(1,2))
    args=parser.parse_args()
    verify(args.fixture,args.density)
