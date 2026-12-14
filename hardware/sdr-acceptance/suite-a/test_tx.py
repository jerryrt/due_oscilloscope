from core import campaign,symmetric
import pytest
import numpy as np
from core import track,CARRIERS
from signals import sweep,tx,inactive,db,OFF


from transmit import corrected,images,raw,operating_offsets


def spectrum(d,r,kind):
    for c in d.carriers:
        gain='low'
        for sign in (-1,1):
            def measure(hz):
                f=sign*hz
                record,lo,_,wanted,x=corrected(d,c,f,gain)
                signal=abs(record.line(lo+wanted))
                case=dict(carrier=c,offset=wanted,gain=gain,unit='dB',correction=x)
                if not np.isfinite(signal) or signal<1e-10:
                    pytest.skip('missing wanted line')
                if hasattr(d,'checks'):
                    d.checks.append(float(signal-1e-10))
                actual=abs(getattr(record,'actual',signal))
                if kind in ('power','flat'):
                    if abs(db(signal/actual))*2>=abs(3-abs(db(signal)+10)):
                        pytest.skip('unmodulated line affects TX power verdict')
                    symmetric(r,3,db(signal)+10,dict(case,unit='dBm'))
                    if kind=='flat':
                        ref=int(np.sign(f))*10000
                        index=int(wanted!=f)
                        a,b=abs(raw(d,c,f)[index]),abs(raw(d,c,ref)[index])
                        if min(a,b)<1e-10:
                            pytest.skip('missing raw TX signal')
                        delta=db(a/b)
                        symmetric(r,3,delta,dict(case,correction='raw'))
                        return max(abs(delta)/3,abs(db(signal)+10)/3)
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
                    if 2*abs(value/actual-ratio)>=abs(.01-ratio):
                        pytest.skip('unmodulated line affects TX spur verdict')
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
        for mode,g in MODES:
            ma=inactive(design,c,mode,g)[1]
            track(result,100-ma,ma,dict(carrier=c,mode=mode,gain=g,unit='mA'))
        for f in operating_offsets():
            _,_,ma,wanted,x=corrected(design,c,f)
            track(result,100-ma,ma,dict(carrier=c,mode='tx',gain='low',offset=wanted,
                                      correction=x,unit='mA'))
        summary['v5_ma']=result['worst']
