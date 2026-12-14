"""One independent optimizer run per invocation, with reusable trial spectra.

The sign of the supplied trigonometric mixer is known. Only the requested
density is simulated, including every trial, both windows and the quiet run.
"""
import argparse
import os
from pathlib import Path
import sys
import time
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from core import CARRIERS, instance
from check import checked
from transmit import calibrate, spectra, driven, settings


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture',choices=('legal','bias'))
    parser.add_argument('density',type=int,choices=(1,2))
    args=parser.parse_args()
    start=time.monotonic()
    name=args.fixture
    os.environ['SDR_DESIGN']=str(root/'fixtures'/name)
    os.environ['SDR_JOURNAL']=str(root/'behavioural'/'calibration-journal')
    d=checked()
    d.quick=False
    c=CARRIERS[0]
    f=30000
    unit=instance(d,c,5,25,(),(),args.density)
    # The circuit computes I*cos - Q*sin, so positive f translates up.
    raw,lo,_=spectra(unit,c,f,'low',(0.,0.,1.,0.))
    assert abs(raw.line(lo+f))>abs(raw.line(lo-f))
    x=calibrate(unit,c,f,'low',1)
    print(name,args.density,'from identity',x,settings(d.config['tx_amplitude_v'],x),flush=True)
    for window in (0,1):
        u=instance(d,c,5,25,(),(),args.density,window)
        rec,lo,ma=spectra(u,c,f,'low',x)
        wanted=abs(driven(rec,u,c,f,'low',x[:2],lo)[0])
        image=abs(rec.line(lo-f))/wanted
        leak=abs(rec.line(lo))/wanted
        dbm=10*np.log10(10*wanted**2)
        h28=rec.peaks[26][1]/wanted
        print('window',window,'dBm',dbm,'image',image,'leak',leak,'mA',ma,'H28',h28,flush=True)
        assert image<.001 and leak<.001 and abs(dbm)<3
        if name=='legal':
            assert abs(x[2]-1/1.05)<.002
        else:
            assert abs(ma-114)<.1 and abs(h28-.01066)<.0002
    if name=='bias':
        # Reuse the measured sign. Only the one reviewed operating point
        # contributes, matching review_proof.bias.
        from unittest.mock import patch
        import transmit
        import test_tx
        with (patch.object(transmit,'convention',return_value=1),
              patch.object(test_tx,'operating_offsets',return_value=[f]),
              patch.object(test_tx,'inactive',return_value=([0,0],5.))):
            r=dict(worst=None)
            summary={}
            test_tx.test_supply.__wrapped__(unit,r,summary)
            assert r['margin']<0 and abs(summary['v5_ma']-114)<.1
        dac=transmit.powered_drive(d.config['tx_amplitude_v'],f,x)
        assert abs(float(dac.splitlines()[0].split()[-1])-2.37)<.001
    print('PASS',name,args.density,'saved',d.journal.writes,'reused',d.journal.hits,
          'seconds',round(time.monotonic()-start,2))


if __name__=='__main__':
    main()
