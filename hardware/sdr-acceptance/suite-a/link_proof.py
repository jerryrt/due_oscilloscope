"""Independent ngspice transducer fixtures. No shield implementation."""
import os as _os
# This driver proves the transient instrument, not the steady state.
_os.environ.setdefault('SDR_ENGINE', 'transient')
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from core import ROOT,Design,instance,CARRIERS
from fullproof import prepare,fixture
from link_model import model, symbols_and_pulse, peak, impair
from signals import transient


class Instrument(Design):
    def simulate(self,corner,drive,stimulus,analysis,vectors,noise=None):
        # Give the test generator the requested tone, like a calibrated source.
        if noise is None:
            from check import lo
            # The sign probe runs on the TX grid, separately from the
            # receive carrier selected for the polynomial experiment.
            drive+=f"\n.param testlo={lo(drive)}"
            drive+=f"\n.param modulated={int('Vd0 DAC0' in stimulus)}"
            if 'Vtone src' in stimulus:
                a,hz=map(float,stimulus.split('SIN(0 ')[1].split(')')[0].split())
                drive+=f'\n.param testpeak={a/2} testhz={hz-CARRIERS[0]}'
            else:
                drive+='\n.param testpeak=0 testhz=30000'
        return super().simulate(corner,drive,stimulus,analysis,vectors,noise)


POLY="""Bi A1 GND V=1.6+v(x)+0.05*(v(x)*v(x)*v(x)-3*v(x)*v(y)*v(y))/.455625
Bq A0 GND V=1.6+v(y)+0.03*(3*v(x)*v(x)*v(y)-v(y)*v(y)*v(y))/.455625"""


def validate(path):
    c=CARRIERS[0]
    d=Instrument()
    d.quick=False
    net=path/'circuit.cir'
    # The RF generator is a pure upper tone plus a known third sideband.
    net.write_text(f""".param r_in=50
+ r_out=1k
.subckt sdr RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND TXEN GAIN
Rin RF_RX 0 {{r_in}}
Bx x 0 V=ngain*testpeak*sin(2*pi*testhz*time)
By y 0 V=-ngain*testpeak*cos(2*pi*testhz*time)
{POLY}
Btx RF_TX 0 V=modulated*sqrt(.1)*(cos(2*pi*(testlo+30000)*time)+.02*cos(2*pi*(testlo+90000)*time))
.ends
""")
    params=(('r_in',50.),('r_out',1000.))
    def probe(scale):
        u=instance(d,c,5,25,params,params,scale)
        u.random_gain=None
        u.minima={}
        r=model(u,c,'high')
        print('ngspice model',scale,r,flush=True)
        # At phase zero the I pin peaks at A + .05 A^3/.675^2 = .675.
        a=.675
        for _ in range(20):
            a=.675-.05*a**3/.455625
        assert np.isclose(r['rx_gain'],1000,rtol=1e-4)
        assert np.isclose(r['tx_peak'],np.sqrt(.1),rtol=.001)
        assert np.isclose(r['tx_third'],.02,rtol=.001)
        assert r['tx_image']<1e-5 and r['rx_image']<1e-5
        for k,value in [('rx_third',.04),('rx_reverse',.01)]:
            assert np.isclose(r[k],value*(a/.675)**2,rtol=.001)
            assert abs(r[k+'_rad'])<.001
        assert -113<r['noise_dbm']<-112
        return a,r
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(probe,(1,2)))

    # A second experiment feeds the polynomial a changing envelope, using
    # the first 1000 samples of the actual shaped sequence. Compare at knots.
    from behavioural.link_reference import check_signs
    check_signs(d)
    a,row=results[-1]
    validate_envelope(net,c,params,a,row)


def validate_envelope(net,c,params,a,row):
    _,_,_,h,raw=symbols_and_pulse()
    z=np.convolve(raw,h,'same')[:1000]
    z=z/peak(z)
    def source(node,values):
        return f'V{node} {node} 0 PWL(0 {values[0]}\n'+'\n'.join(
            f'+ {2*i}u {x}' for i,x in enumerate(values[1:],1))+'\n+ )'
    drive=source('x',z.real*a)+'\n'+source('y',z.imag*a)
    # Replace the tone generators, leaving the very same polynomial.
    net.write_text(net.read_text().split('Bx x')[0]+drive+'\n'+POLY+'\n.ends\n')
    d=Instrument()
    errors=[]
    for step in (100,50):
        t,i,q=transient(d,d.drive('rx',c,'high'),'','v(a1) v(a0)',0,2000,step,
                        dict(temp=25,supply=5,params=dict(params)))
        stride=2000//step
        assert np.allclose(t[::stride],np.arange(len(z))*2e-6,atol=1e-13,rtol=0)
        actual=((i[::stride]-1.6)+1j*(q[::stride]-1.6))/a
        mismatch=max(abs(actual-impair(z,row,'rx')))
        print('maximum normalized complex error',step,mismatch,flush=True)
        errors.append(mismatch)
    assert max(errors)+2*np.ptp(errors)<1e-4


def baseband(path):
    # Isolate conversion of pin harmonics into complex envelope coefficients.
    # Apply the known quadrature convention of the two independent generators.
    from link_model import rx_lines,terms
    c=CARRIERS[0]
    net=path/'circuit.cir'
    params=(('r_in',50.),('r_out',1000.))
    a=.675
    for _ in range(20):
        a=.675-.05*a**3/.455625
    net.write_text(f'''.param r_in=50 r_out=1k
.subckt sdr RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND TXEN GAIN
Rin RF_RX 0 {{r_in}}
Bx x 0 V={a}*sin(2*pi*30000*time)
By y 0 V=-{a}*cos(2*pi*30000*time)
{POLY}
.ends
''')
    d=Instrument()
    corner=dict(temp=25,supply=5,params=dict(params))
    for step in (20,10):
        t,i,q=transient(d,d.drive('rx',c,'high'),'','v(a1) v(a0)',0,200,step,corner)
        values=rx_lines(t,i,q,30000,np.eye(2))
        row=terms('rx',*values)
        print('RX polynomial',step,row,flush=True)
        assert abs(values[0]-a)<1e-5 and row['rx_image']<1e-5
        for k,value in [('rx_third',.04),('rx_reverse',.01)]:
            assert np.isclose(row[k],value*(a/.675)**2,rtol=.001)
            assert abs(row[k+'_rad'])<.001
    validate_envelope(net,c,params,a,row)


if __name__=='__main__':
    import sys
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        path=fixture(folder)
        prepare(path,False)
        os.environ['SDR_DESIGN']=str(path)
        (baseband if '--envelope' in sys.argv else validate)(path)
