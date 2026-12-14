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
    assert len(visits)==3*9*4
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
    with pytest.raises(pytest.skip.Exception):
        settings(.9,x)
    opts=settings(.8,x)
    assert opts['amplitude']*opts['scale']+abs(x[1])<=.9000000001
    # Closed-form counterpart of the review's 0.9 V mixer. Check every
    # solver trial for feasibility, including finite-difference probes.
    def boundary(z):
        settings(.9,z)
        i,q,u,v=z
        return .35*complex(i,1.05*q),.35*.9/2*(1-1.05*complex(u,v))
    x=minimize(boundary,amplitude=.9)
    assert np.allclose(x,(0,0,1/1.05,0),atol=1e-8)
    assert np.isclose(test_system.complex_noise(-100,1000),1000*np.sqrt(100*10**-11.7))
    with pytest.raises(pytest.skip.Exception):
        test_rx.verified_gain(np.ones(2)*1000,np.array([[1000,1000],[1200,1000]]))
    t=np.arange(6667)*1e-8
    v=1.65+.16*np.sin(2*np.pi*30000*t)
    assert np.allclose(test_rx.fitted(t,v,v),.16)
    t=np.arange(15000)/15e6
    v=1.6+.17*np.cos(2*np.pi*30000*t)
    assert np.allclose(test_rx.rolling_fits(t,v,v,(.01,.01)),.16)
    assert 60000 in test_rx.BAND


def receive_levels():
    # Unequal pin gains require two distinct RF amplitudes for full scale.
    seen=[]
    def tone(d,c,g,f,a,step=None,**kwargs):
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
    header=d.path/'header.csv'
    header.write_text(header.read_text().replace(',out',',in',1))
    with pytest.raises(AssertionError,match='input-labelled'):
        test_static.test_clock(d,dict(worst=None))
    driver=d.path/'drive.py'
    driver.write_text(driver.read_text().replace('print(f"Vtxen','print(f"* Vtxen'))
    d.drive.cache_clear()
    with pytest.raises(pytest.skip.Exception,match='review'):
        test_static.test_clock(d,dict(worst=None))

    from ramp import sequence
    from signals import HOLD,transient
    net.write_text(""".subckt sdr RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5 GND TXEN GAIN
Rd DAC0 0 5k
Cd DAC1 0 50p
Rp V5 0 51
Vbrief A1 0 PWL(0 1 102n 1 103n 3.7 104n 1)
.ends
""")
    d.jumper_arg.cache_clear()
    test_limits.test_dac_load(d,dict(worst=None))
    drive=d.drive('rx',29700000,'high','HIGH')
    for first in (True,False):
        for early in (True,False):
            ramp=sequence(drive+"\n"+HOLD,d.controls+["DAC0","DAC1"],5,first,early)
            t,v,x,y,p=transient(d,ramp,"","v(v5) v(dac0) v(gain) v(a1)",start=0,
                duration=5000,step=50,corner=dict(corner,params={},external=True))
            assert np.isclose(p.max(),3.7) and np.all(np.diff(t)>0),p.max()
            up=.0005 if first else .0015
            down=.0035 if early else .0045
            assert np.allclose([np.interp(up,t,v),np.interp(.002-up,t,x),
                np.interp(.002-up,t,y),np.interp(down,t,v)],[2.5,.825,1.65,2.5])
    ma=[]
    for rail in (5.,5.25):
        t,current=transient(d,drive,HOLD,"i(vbench)",duration=20,corner=dict(corner,supply=rail,params={}))
        ma.append(-1000*current.mean())
    assert ma[0]<100<ma[1]


def guards(d):
    import test_tx
    with pytest.MonkeyPatch.context() as patch:
        def silent(*args):
            return SimpleNamespace(line=lambda _:0j),6765000,0,30000,()
        patch.setattr(test_tx,'corrected',silent)
        unit=core.instance(d,6765000,4.5,35,(),(),1)
        unit.screen=False
        for kind in ('power','flat','leak','images','harmonics','sideband'):
            with pytest.raises(pytest.skip.Exception,match='wanted'):
                test_tx.spectrum(unit,dict(worst=None),kind)
        def sample(board,c,g,f):
            return 1,(-1j if g=='low' else 1j)*np.sign(f)
        patch.setattr(test_rx,'sampled',sample)
        a,b=test_rx.calibration(unit,6765000,'high',30000)
        assert (a,b)==(1,-1j)
        with pytest.raises(pytest.skip.Exception):
            test_rx.image_ratio(a,b,1,1j)
        with pytest.raises(pytest.skip.Exception):
            test_rx.image_ratio(1,-1j,0,0)
        with pytest.raises(pytest.skip.Exception):
            settings(.9,(0,0,1.2,0))
    from signals import dac
    for hz in (1000,1500,3500,7500,*range(10000,100001,2500)):
        for sign in (-1,1):
            for line in dac(.6,hz*sign).splitlines():
                if line.startswith('Vd'):
                    prev=0.
                elif line.startswith('+ ') and line!='+ )':
                    a,b=(float(line.split()[j][:-1])*1e-6 for j in (1,3))
                    assert prev<a<b,(hz,sign,line)
                    prev=b
    with pytest.raises(ValueError):
        core.override('.param v=1\n+ v=2',{'v':0})

    @core.campaign
    def unstable_nominal(design,result):
        nominal=design.corner['params']=={'r_in':50.,'r_out':1000.} and design.corner['temp']==25
        margin=(1 if design.refinement==1 else -1) if nominal else .5
        core.track(result,margin,margin,{})
    with pytest.raises(pytest.skip.Exception,match='halving'):
        unstable_nominal(d,dict(worst=None))


def operating_drive(d):
    """Check routing of a known DC null independently of its solver."""
    import re
    import test_tx,transmit
    u=core.instance(d,CARRIERS[0],5.,25,(),(),1)
    u.quick=False
    seen=[]
    def correction(d,c,f):
        return f,(.12,0.,1.,0.)
    def measure(d,c,f):
        return None,c,(114. if f==-30000 else 90.),*correction(d,c,f)
    def terminals(d,drive,src,nodes,start,duration,step,corner):
        if 'Vd0 ' in drive:
            x=float(re.search(r'Vd0 raw_\d+ 0 PWL\(0 (\S+)',drive)[1])
            seen.append(x)
        times=np.arange(501)*1e-5
        return np.array([times]+[np.zeros(len(times)) for node in nodes.split()])
    with pytest.MonkeyPatch.context() as patch:
        for module in (test_tx,transmit):
            patch.setattr(module,'operating_offsets',lambda:[30000,-30000])
        patch.setattr(test_tx,'inactive',lambda *args:([0.,0.],5.))
        patch.setattr(test_tx,'corrected',measure)
        patch.setattr(transmit,'correction',correction)
        patch.setattr(test_system,'transient',terminals)
        summary={}
        r=dict(worst=None)
        test_tx.test_supply.__wrapped__(u,r,summary)
        assert r['margin']==-14 and summary['v5_ma']==114 and r['case']['offset']==-30000
        test_system.test_protection.__wrapped__(u,dict(worst=None))
        assert len(seen)==2*d.config['antenna_ports']*2*4 and np.allclose(seen,2.37)



def referral_guard(d):
    # A draw at -100.01 dBm looks acceptable on its own. A one percent
    # gain change in the transient referral is already larger than its margin.
    def reading(g):
        return [({},[(f,np.full(2,g)) for f in (30000,100000)],[]) for _ in range(2)]
    gains=dict(core.referral_bounds(list(map(reading,(99.,100.,99.,100.)))))
    for f in (30000,100000):
        gains[f]=np.full(2,100.)
        assert np.allclose(gains[f,'low'],98.)
        assert np.allclose(gains[f,'high'],102.)
    u=core.instance(d,CARRIERS[0],5,25,(),(),1)
    def fake(*args):
        return np.full(4,-100.01+20*np.log10(100/args[-1][0]))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(u,'random_gain',gains,raising=False)
        patch.setattr(test_rx,'referred',fake)
        with pytest.raises(pytest.skip.Exception,match='referral uncertainty'):
            test_rx.noise(u,CARRIERS[0],'high')


def convergence(d):
    # All readings individually pass. The numerical change is larger
    # than the final margin in just one figure, on a non-nominal unit.
    for axis in ('step','length','window'):
        @core.campaign
        def trial(unit,result):
            density,span=core.resolution(unit.refinement)
            value={'step':density,'length':span,'window':1+unit.window}[axis]
            core.track(result,.01,1.,dict(metric='stable'))
            margin=1/value if unit.corner['supply']==4.5 else 2.
            core.track(result,margin,1.,dict(metric='unresolved'))
        result=dict(worst=None)
        with pytest.raises(pytest.skip.Exception,match='unresolved numerical margin'):
            trial(d,result)
        assert not result.get('completed')
    from instrument import band_power
    from transmit import driven
    import transmit
    t=np.arange(500000)*2e-9
    for hz in (9500,9988,10000,10500,199999875,200000000,200000011):
        v=.006*np.cos(2*np.pi*hz*t)
        power=band_power(t,v,[hz])
        assert abs(power-(.00036 if 10000<=hz<=200000000 else 0))<1e-10
    # Deliberately noncoherent neighbour much closer than one bin.
    a=6765000
    b=a+173
    v=.004*np.cos(2*np.pi*a*t)+.008*np.cos(2*np.pi*b*t)
    rec=Record(t,v,[a,b])
    assert abs(rec.line(a)-.004)<1e-9
    # Two opposite-phase emissions in the middle of the second harmonic
    # band. Each is 4 mV peak, hence 0.00032 mW in total into 50 ohms.
    f=2*a
    pair=.004*(np.cos(2*np.pi*f*t)-np.cos(2*np.pi*(f+173)*t))
    assert abs(band_power(t,pair,[f,f+173])-.00032)<1e-10
    harm=Record(t[:100000],pair[:100000],[f,f+173])
    assert abs(next(harm.harmonics(a))[1]-.004)<1e-9
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(transmit,'unmodulated',lambda *args:(.004,0))
        assert abs(driven(rec,d,a,30000,'low',(0,0),a-30000)[0])<1e-9


if __name__=='__main__':
    report()
    receive_levels()
    lines()
    with tempfile.TemporaryDirectory(dir=core.ROOT) as tmp:
        os.environ['SDR_DESIGN']=str(fixture(tmp))
        d=core.Design()
        d.quick=False
        corners(d)
        guards(d)
        operating_drive(d)
        referral_guard(d)
        convergence(d)
        circuits(d)
    print('Review regressions passed')
