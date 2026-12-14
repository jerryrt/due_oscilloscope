"""Run directly with python -B regress.py. No SDR_DESIGN needed."""
import os
import tempfile
from types import SimpleNamespace
import numpy as np
import pytest
import core, conftest, test_rx, test_system, test_static, test_limits
from prove import fixture
from check import validate
from reset import check_reset
from transmit import Record,orientation,minimize,settings
from signals import inactive


def report():
    data={k:dict(status='not run',tests=[]) for k in core.IDS+['interface']}
    for key,completed in [('RX-3',True),('RX-4',False)]:
        data[key]['tests']=[dict(status='fail',partial=True,margin=-20,worst=20,case='x',completed=completed)]
    os.environ.pop('SDR_RESULTS',None)
    conftest.pytest_sessionfinish(SimpleNamespace(config=SimpleNamespace(results=data)),1)
    assert data['RX-3']['status']=='fail' and data['RX-3']['sampled']
    assert data['RX-4']['status']=='not run' and data['RX-4']['observed_failure']


CARRIERS=core.CARRIERS


def corners(d):
    visits=set()
    @core.campaign
    def trial(design,result):
        a=design.corner
        b=design.cal.corner
        assert b["temp"]==25 and b["supply"]==5
        visits.add((design.carriers[0],a['temp'],a['supply'],design.refinement))
        delta=a['params']['r_in']-b['params']['r_in']
        drift=1.04 if delta>0 else 1.
        ratio=test_rx.image_ratio(1,-1j,1,-1j*drift)
        core.track(result,.01-ratio,ratio,dict(delta=delta))
    r=dict(worst=None)
    with pytest.raises(AssertionError):
        trial(d,r)
    assert np.isclose(r['worst'],.04/2.04) and r['completed']
    assert len(visits)==3*(9+2)
    @core.campaign
    def unstable(design,result):
        core.track(result,1.5-design.refinement,0,{})
    with pytest.raises(pytest.skip.Exception):
        unstable(d,dict(worst=None))
    with pytest.raises(pytest.skip.Exception):
        test_rx.image_ratio(1,1,1,1)


def lines():
    t=np.arange(100000)*2e-9
    lo=6765500
    rf=lambda f:np.cos(2*np.pi*f*t)
    for sign in (-1,1):
        rec=Record(t,.316228*rf(lo+sign*30000)+.004*rf(2*lo+2500))
        assert orientation(rec,lo)==sign
        assert abs(rec.line(lo-sign*30000))<1e-7
        freq,value=next(rec.harmonics(lo))
        assert abs(freq-2*lo-2500)<10 and abs(value-.004)<1e-6
    def residual(x):
        a,b,u,v=x
        return complex(a+.02,b-.03),complex(u-1.03,v+.04)
    x=minimize(residual)
    assert np.linalg.norm(residual(x))<1e-8
    opts=settings(.9,x)
    assert opts['amplitude']*opts['scale']+abs(x[1])<=.9000000001
    assert np.isclose(test_system.complex_noise(-100,1000),1000*np.sqrt(100*10**-11.7))
    with pytest.raises(pytest.skip.Exception):
        test_rx.verified_gain(np.ones(2)*1000,np.array([[1000,1000],[1200,1000]]))
    t=np.arange(6667)*1e-8
    v=1.65+.16*np.sin(2*np.pi*30000*t)
    assert np.allclose(test_rx.fitted(t,v,v),.16)
    assert 60000 in test_rx.BAND


def receive_levels():
    # Unequal pin gains require two distinct RF amplitudes for full scale.
    seen=[]
    def tone(d,c,g,f,a,step=2):
        gain=10**(1.5 if g=='low' else 3)
        if abs(f)==100000:
            seen.append(a*gain)
        t=np.arange(2000)*1e-7
        v=a*gain*np.cos(2*np.pi*f*t)
        return t,1.65+v,1.65+.8*v
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(test_rx,'wave',tone)
        patch.setattr(test_rx,"response",lambda d,c,g,f,exempt: np.array([1.,.8])*10**(1.5 if g=="low" else 3))
        d=core.Design.__new__(core.Design)
        d.quick=True
        test_limits.test_receive_gain.__wrapped__(core.instance(d,6765000,5,25,(),(),1),dict(worst=None))
    assert np.isclose(seen,2.).any() and np.isclose(seen,1.6).any()


def circuits(d):
    d.quick=True
    net=d.path/'circuit.cir'
    noise=d.path/'noise.cir'
    net.write_text(net.read_text().replace('.param r_in=50 r_out=1k','').replace('Rin    ','.param r_in=50 r_out=1k\nRin    '))
    noise.write_text(noise.read_text().replace('TXEN GAIN','TXEN GAIN params: jumper=0').replace('31.6','{10+jumper}'))
    validate(d)
    drive=d.drive('rx',29700000,'low','HIGH')
    corner=dict(temp=25,supply=5,params={'r_in':2000,'r_out':1000})
    stimulus='V1 RF_RX 0 AC 1'
    _,y,_=d.simulate(corner,drive,stimulus,'ac lin 1 1k 1k','i(V1)')
    assert np.isclose(-y[0],1/2000)
    _,y,_=d.simulate(corner,drive,stimulus,'ac lin 1 1k 1k','v(a1)',noise=29700000)
    assert np.isclose(y[0],11)
    noise.write_text(noise.read_text().replace('r_out','missing'))
    with pytest.raises(ValueError,match='missing noise'):
        validate(d)
    with pytest.raises(ValueError):
        check_reset('V1 TXEN 0 3.3',d.controls)
    (d.path/'clocks.csv').write_text('net,ref,freq_hz,rated_min_hz,rated_max_hz,source\nGAIN,U1,0,0,1,item\n')
    with pytest.raises(AssertionError):
        test_static.test_clock(d,dict(worst=None))
    (d.path/'parts.csv').write_text('ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock\nR,X,,,,,,0,0,0\n')
    def install(name):
        net.write_text((core.ROOT.parent/'review'/(name+'.cir')).read_text())
        d.jumper_arg.cache_clear()
    install('boundary')
    test_limits.test_dac_load(d,dict(worst=None))
    from ramp import sequence
    from signals import HOLD,transient
    drive=d.drive('rx',29700000,'high','HIGH')
    ramp=sequence(drive+"\n"+HOLD,d.controls+["DAC0","DAC1"],5,True,False)
    t,v,x,y=transient(d,ramp,"","v(v5) v(dac0) v(gain)",start=0,duration=5000,step=50,corner=dict(corner,params={},external=True))
    assert np.allclose([v[10000],x[30000],y[30000],v[90000]],[2.5,.825,1.65,2.5])
    install("switched")
    def filt(hz):
        return test_limits.filter_gain(d,drive,dict(corner,params={}),hz,4)
    assert 5<20*np.log10(filt(6765000)/filt(1705000))<8
    install("supply")
    ma=[]
    for rail in (5.,5.25):
        t,current=transient(d,drive,HOLD,"i(vbench)",duration=20,corner=dict(corner,supply=rail,params={}))
        ma.append(-1000*current.mean())
    assert ma[0]<100<ma[1]
    install('startup')
    assert max(inactive(d,6765000,'rx','low')[0])<1e-4


if __name__=='__main__':
    report()
    receive_levels()
    lines()
    with tempfile.TemporaryDirectory(dir=core.ROOT) as tmp:
        os.environ['SDR_DESIGN']=str(fixture(tmp))
        d=core.Design()
        d.quick=False
        corners(d)
        circuits(d)
    print('Run 4 regressions passed')
