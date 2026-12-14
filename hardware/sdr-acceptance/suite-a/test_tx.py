from core import campaign,symmetric
import pytest
import numpy as np
from core import track,CARRIERS
from signals import sweep,tx,inactive,db,OFF


from transmit import corrected,images,raw


def spectrum(d,r,kind):
    for c in d.carriers:
        gain='low'
        for sign in (-1,1):
            def measure(hz):
                f=sign*hz
                record,lo,_,wanted,x=corrected(d,c,f,gain)
                signal=abs(record.line(lo+wanted))
                case=dict(carrier=c,offset=wanted,gain=gain,unit='dB',correction=x)
                if signal<1e-10:
                    pytest.skip('missing wanted line')
                if kind in ('power','flat'):
                    symmetric(r,2,db(signal)+10,dict(case,unit='dBm'))
                    if kind=='flat':
                        ref=int(np.sign(f))*10000
                        index=int(wanted!=f)
                        delta=db(abs(raw(d,c,f)[index]/raw(d,c,ref)[index]))
                        symmetric(r,3,delta,dict(case,correction='raw'))
                        return max(abs(delta)/3,abs(db(signal)+10)/2)
                    return abs(db(signal)+10)
                if kind=='harmonics':
                    lines=record.harmonics(lo)
                else:
                    if kind=='images':
                        candidates=images(lo,f)
                    else:
                        candidates=[lo if kind=='leak' else lo-wanted]
                    lines=((hz,abs(record.line(hz))) for hz in candidates)
                for freq,value in lines:
                    ratio=float(value/signal)
                    track(r,.01-ratio,ratio,dict(case,unit='V/V',spur_hz=freq))
                return ratio
            if kind in ('flat','sideband') and not (d.quick or d.screen):
                points=list(range(10000,100001,5000))
                if kind=='flat':
                    points=[1000,2000,5000]+points
                sweep(points,measure)
            else:
                for hz in ((30000,) if kind=='leak' else sorted({abs(x) for x in OFF})):
                    measure(hz)


@pytest.mark.long
@pytest.mark.limit('TX-1',partial=True)
@campaign
def test_tx_power(design,result):
    spectrum(design,result,'power')


@pytest.mark.long
@pytest.mark.limit('TX-2',partial=True)
@campaign
def test_tx_leak(design,result):
    spectrum(design,result,'leak')


@pytest.mark.long
@pytest.mark.limit('TX-3',partial=True)
@campaign
def test_tx_harmonics(design,result):
    spectrum(design,result,'harmonics')


@pytest.mark.long
@pytest.mark.limit('TX-5',partial=True)
@campaign
def test_tx_images(design,result):
    spectrum(design,result,'images')


@pytest.mark.long
@pytest.mark.limit('TX-6',partial=True)
@campaign
def test_tx_flat(design,result):
    spectrum(design,result,'flat')


@pytest.mark.long
@pytest.mark.limit('TX-7',partial=True)
@campaign
def test_tx_sideband(design,result):
    spectrum(design,result,'sideband')


MODES=[('reset','low'),('idle','low'),('rx','low'),('rx','high')]


@pytest.mark.long
@pytest.mark.limit('TX-8',partial=True)
@campaign
def test_silent(design,result):
    for c in design.carriers:
        for mode,g in MODES:
            for pin,p in enumerate(inactive(design,c,mode,g)[0]):
                track(result,1e-4-p,p,dict(carrier=c,mode=mode,gain=g,port=pin,unit='mW'))


@pytest.mark.long
@pytest.mark.limit('V5',partial=True)
@campaign
def test_supply(design,result,summary):
    for c in design.carriers:
        for mode,g in MODES+[('tx','low')]:
            ma=raw(design,c,30000)[2] if mode=='tx' else inactive(design,c,mode,g)[1]
            track(result,100-ma,ma,dict(carrier=c,mode=mode,gain=g,unit='mA'))
            summary['v5_ma']=result['worst']
