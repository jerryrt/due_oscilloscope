"""Run from acceptance/ or the workspace root. No review files are rewritten."""
import os, signal, subprocess, time
import tempfile
import shutil
import sys
from pathlib import Path


import numpy as np
import pytest

from core import ROOT,instance,campaign,track,CARRIERS
sys.path.insert(0,str(ROOT/'fixtures'))
from measure import design,unit,start,NOM
from signals import inactive,tx,transient,hold
from test_rx import response,noise,wave,test_recovery,apertures,image_ratio
from test_limits import full_scale,filter_pair,test_dac_load
from test_static import test_clock,test_tuning,test_cost
from transmit import corrected
from ramp import sequence

LAB=ROOT/'fixtures'
C=6765000


def board(name):
    return design(LAB/name)


def show(*args):
    print(*args,flush=True)


def verdict(fn,d,fail):
    r=start()
    try:
        fn(d,r)
    except AssertionError:
        assert fail and r['margin']<0,r
    else:
        assert not fail and r['margin']>=0,r
    show(fn.__name__,r['worst'],r['case'])


def static():
    d=board('clock')
    for fn in (test_clock,test_tuning):
        verdict(fn,d,True)


def cost():
    for name,expected in [('boundary',20.),('over',20.01),('underquote',19.91)]:
        d=board(name)
        r=start()
        summary={}
        if name=='underquote':
            with pytest.raises(pytest.skip.Exception,match='reconcile'):
                test_cost(d,r,summary)
        elif name=='over':
            with pytest.raises(AssertionError):
                test_cost(d,r,summary)
        else:
            test_cost(d,r,summary)
        assert summary['cost5']==expected
        show('CO-1',name,r['worst'],r['case'])


def load():
    from frequency import admittance
    from core import termination
    d=board('trap')
    src='Vprobe DAC0 0 DC 1.65 AC 1\nVquiet DAC1 0 1.65\n'+termination(d,'tx')
    conductance,capacitance=admittance(d,NOM,d.drive('tx',C,'low'),src)
    show('TX-4',conductance[2],1/conductance[1],capacitance[1])
    assert abs(conductance[2]-100500)<.01
    assert abs(1/conductance[1]-1/.00101)<.01
    for name in ['trap','parallel5000_50','parallel4999_50','parallel5000_50.01']:
        verdict(test_dac_load,board(name),name!='parallel5000_50')


def alias():
    d=board('mix')
    for scale in (1,2):
        floor=noise(unit(d,s=scale),C,'high')
        show('RX-4',scale,floor)
        assert -97<floor[0]<-96


def gain():
    d=board('gain')
    for scale in (1,2):
        for f in (-10000,10000):
            for w in (0,1):
                db=20*np.log10(abs(response(unit(d,s=scale,w=w),C,'low',f)))
                show('RX-1',scale,w,f,db)
                assert np.allclose(db,20*np.log10(21/(1+(2*np.pi*10000*318e-9)**2)),atol=.01)


def blocker():
    d=board('blocker')
    for scale in (1,2):
        u=unit(d,s=scale)
        g=max(abs(response(u,C,'low',10000,True)))
        t,i,q=wave(u,C,'low',400000,1.6/g,native=True,allow_clip=True)
        ref,a,b=wave(u,C,'low',0,0,native=True,allow_clip=True)
        peak=np.max(abs(q-np.interp(t,ref,b)))
        show('RX-6',scale,g,peak)
        assert .016<peak<.018


def adc():
    d=board('image')
    for scale in (1,2):
        def read(v,w):
            return apertures(instance(d,C,v,25,(),(),scale,w),C,'high',30000,.00016)
        cal=read(5,0)
        for w in (0,1):
            ratio=image_ratio(*cal,*read(5.25,w))
            show('RX-3',scale,w,ratio)
            assert abs(ratio-.0035/.3235)<1e-6


def residue():
    d=board('pinfit')
    for scale in (1,2):
        for w in (0,1):
            peak,ratio=full_scale(unit(d,s=scale,w=w),C,'high',1,.0016)[0]
            show('RX-5',scale,w,peak,ratio)
            assert abs(ratio-.05)<1e-4


def recovery():
    d=board('recovery')
    for scale in (1,2):
        u=unit(d,s=scale)
        u.quick=True
        r=start()
        test_recovery.__wrapped__(u,r)
        show('RX-7',scale,r['worst'],r['case'])
        assert r['worst']<-1.4 and 1000<r['case']['start_us']<1067


def broadcast():
    d=board('highpass')
    hi=29700000
    drive=d.drive('rx',hi,'low')
    for scale in (1,2,(2,2)):
        x,y=[np.array(filter_pair(d,hi,drive,5,25,(),hz,scale)) for hz in (1705000,hi)]
        db=20*np.log10(x/y)
        show('RX-8',scale,db)
        assert np.max(abs(db+30.04))<.02


def silent():
    for name,expected in [('quiet',[0,0]),('loud',[0,10*.00323**2]),('bins',[10*.003**2,10*.0033**2])]:
        d=board(name)
        for scale in (1,2,(2,2)):
            p,_=inactive(unit(d,s=scale),C,'idle','low')
            show('TX-8',name,scale,p)
            assert np.allclose(p,expected,atol=1e-11)


def protection():
    for name in ('series','pins'):
        d=board(name)
        pins=['A0','A1','DAC0','DAC1']+d.controls
        src='Vrf src 0 SIN(0 2 6765000)\nRsrc src RF_RX 50\nRload RF_TX 0 50\n'+'\n'.join(
            f'Rpin{k} {pin} 0 1meg' for k,pin in enumerate(pins))
        drive=d.drive('rx',C,'high')
        for scale in (1,2):
            u=unit(d,s=scale)
            if name=='series':
                text=sequence(drive+'\n'+hold(drive),pins,5,True,False)
                t,x,y=transient(u,text,src,'v(txen) v(a1)',0,5000,10,dict(NOM,external=True))
                show(name,scale,x.min(),x.max(),y.max())
                assert x.min()<.01 and x.max()>3 and y.max()>3.99
            else:
                text='.param jumper=0\nVrail V5 0 PWL(0 0 1m 0 2m 5 3m 5 4m 0 5m 0)'
                t,y=transient(u,text,src,'v(a1)',0,10,10,dict(NOM,external=True))
                show(name,scale,y.min(),y.max())
                assert abs(y.min()+.3/1.1)<.001


def neighbours():
    for name,wanted in [('nearby',.316227766),('levelspur',.22)]:
        d=board(name)
        for scale in (1,2,(2,2)):
            for w in (0,1):
                rec,lo,_=tx(unit(d,s=scale,w=w),C,30000)
                signal=abs(rec.line(lo+30000))
                ratios=[abs(rec.line(lo+x))/signal for x in (0,-30000,530000)]
                show(name,scale,w,signal,ratios)
                assert abs(signal-wanted)<.0001
                assert np.allclose(ratios,.004/wanted,atol=1e-5)


def legal():
    d=board('legal')
    for scale in (1,2):
        rec,lo,ma,f,x=corrected(unit(d,s=scale),C,30000)
        ratio=abs(rec.line(lo-f)/rec.line(lo+f))
        show('legal independent',scale,x,ratio,10*np.log10(10*abs(rec.line(lo+f))**2))
        assert ratio<.001 and abs(x[2]-1/1.05)<.002


def bias():
    d=board('bias')
    for scale in (1,2):
        rec,lo,ma,f,x=corrected(unit(d,s=scale),C,30000)
        ratio=rec.peaks[26][1]/abs(rec.line(lo+f))
        show('bias',scale,x,ma,ratio)
        assert abs(ma-114)<.1 and abs(ratio-.01066)<.0002
        import test_tx
        from transmit import powered_drive
        u=unit(d,s=scale)
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(test_tx,'operating_offsets',lambda:[30000])
            patch.setattr(test_tx,'inactive',lambda *a:([0,0],5.))
            r=start()
            summary={}
            test_tx.test_supply.__wrapped__(u,r,summary)
            assert summary['v5_ma']==ma and r['margin']<0
        # Verify the corresponding powered PR drive before multiplying by
        # the Due envelope. The first I sample must include the LO null.
        dac=powered_drive(d.config['tx_amplitude_v'],30000,x)
        assert abs(float(dac.splitlines()[0].split()[-1])-2.37)<.001


def opus():
    # Only review.md was supplied from Opus. Rebuild the stated instruments.
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        root=Path(temp)/'fixture'
        shutil.copytree(LAB/'parallel5000_50',root)
        path=root/'circuit.cir'
        prefix=path.read_text().split('Rsup V5 GND 1k')[0]
        def instrument(body):
            path.write_text(prefix+body+'\n.ends sdr\n')
            return board(root)
        for r,cap,fail in [(4700,45,True),(5100,60,True),(5100,45,False)]:
            d=instrument(f'R0 DAC0 GND {r}\nC1 DAC1 GND {cap}p\nR1 DAC1 GND 100k')
            verdict(test_dac_load,d,fail)
        for count in (2,3):
            chain=[]
            node='RF_RX'
            for i in range(count):
                out='FILT' if i==count-1 else f'n{i}'
                chain+= [f'E{i} buf{i} 0 {node} 0 1',
                          f'C{i} buf{i} {out} {1/(2*np.pi*1e10)}',f'R{i} {out} 0 1k']
                node=out
            d=instrument('\n'.join(chain))
            f,x,y=d.simulate(NOM,d.drive('rx',C,'low'),
                         'Vsrc src 0 AC 2\nRsrc src RF_RX 50','ac lin 3 1705k 6765k','v(filt)')
            ratio=np.hypot(x[0],y[0])/np.hypot(x[-1],y[-1])
            reference=(np.hypot(1,1e7/C)/np.hypot(1,1e7/1705000))**count
            assert abs(ratio-reference)<1e-9
            show('Opus HP',count,20*np.log10(ratio))
        d=instrument('Btx RF_TX GND V=.56*((V(DAC0)-1.65)*cos(2*pi*fc*time)-(V(DAC1)-1.65)*sin(2*pi*fc*time))')
        rec,lo,ma=tx(unit(d),C,-100000)
        wanted=abs(rec.line(lo-100000))
        image=abs(rec.line(lo+4900000))/wanted
        hz,peak=next(rec.harmonics(lo))
        show('Opus ideal',hz,20*np.log10(image),20*np.log10(peak/wanted))
        assert abs(lo+4900000-2*lo)<2e6 and peak/wanted>.01 and image>.01


def link():
    import link_model as model
    from link import Fixed,clean
    class Fixture(Fixed):
        def sample(self,c,measure,random=False,**kwargs):
            super().sample(c,measure)
            if random:
                measure(dict(NOM,at25={},draw=1))
            if kwargs.get('swept'):
                measure(dict(NOM,at25={},supply=5.25))
    def source(unit,c,g,offset):
        row=clean(unit,c,g,offset)
        if unit.corner['supply']==5.25:
            row['tx_peak']=.25
        return row
    @campaign
    def test_tx_flat(d,result):
        track(result,1.,d.corner['supply'],dict(carrier=d.carriers[0]))
    @campaign
    def test_noise(d,result):
        floor=-70. if d.random_gain is not None else -110.
        track(result,-100-floor,floor,dict(carrier=d.carriers[0]))
    results=[]
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp, pytest.MonkeyPatch.context() as patch:
        patch.setenv('SDR_DESIGN',str(LAB/'mix'))
        patch.setattr(model,'model',source)
        patch.setattr(model,'dependencies',lambda:(test_noise,test_tx_flat))
        for prior in (False,True):
            patch.setenv('SDR_JOURNAL',str(Path(tmp)/str(prior)))
            d=Fixture()
            d.quick=False
            if prior:
                test_tx_flat(d,start())
                with pytest.raises(AssertionError):
                    test_noise(d,start())
            r=start()
            model.campaign(d,r,C,'high')
            show('LK-1',prior,r['worst'])
            assert r['worst']==49469 and r['case']['sources']['noise_dbm']['draw']==1
            assert r['case']['sources']['tx_peak']['supply']==5.25
            results.append(r)
    assert results[0]==results[1]



def link_pair():
    """Full LK-1 verdict with known coefficients and a fault on RX-4 draws."""
    import link_model as model
    from link import clean
    from core import Design
    from test_system import test_link
    from prove import fixture

    def source(unit,c,g,offset):
        row=clean(unit,c,g,offset)
        row['rx_gain']=10**(1.5 if g=='low' else 3)
        return row

    @campaign
    def test_noise(d,result):
        floor=-70. if bad and d.random_gain is not None else -110.
        track(result,-100-floor,floor,dict(carrier=d.carriers[0]))

    with tempfile.TemporaryDirectory(dir=ROOT) as tmp, pytest.MonkeyPatch.context() as patch:
        patch.setenv('SDR_DESIGN',str(fixture(tmp)))
        patch.setattr(model,'model',source)
        patch.setattr(model,'dependencies',lambda:(test_noise,))
        for bad in (False,True):
            patch.setenv('SDR_JOURNAL',str(Path(tmp)/str(bad)))
            records=[]
            for replay in (False,True):
                d=Design()
                d.quick=False
                r=start()
                if bad:
                    with pytest.raises(AssertionError):
                        test_link(d,r)
                else:
                    test_link(d,r)
                assert r['completed'] and len(r['models'])==144
                assert all(len(row['errors'])==4 for row in r['models'])
                assert (r['worst']>0)==bad
                if bad:
                    assert 'draw' in r['case']['sources']['noise_dbm']
                if replay:
                    assert d.journal.writes==0
                show('LK-1 pair',bad,replay,r['worst'],d.journal.writes)
                records.append(r)
            assert records[0]==records[1]


CASES = "static cost load alias gain blocker adc residue recovery broadcast silent protection neighbours legal bias link link_pair opus".split()


def run_case(name):
    # Include Python startup, solver children, transforms and assertions.
    limit=int(os.getenv("REVIEW_SECONDS","1800"))
    start=time.monotonic()
    show("START",name,"deadline",limit,"s")
    with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
        env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
        env.pop("SDR_JOURNAL",None)
        with subprocess.Popen([sys.executable,"-B",__file__,"--worker",name,scratch],
                              start_new_session=True,env=env) as child:
            try:
                code=child.wait(timeout=limit)
                status="PASS" if code==0 else f"ERROR exit={code}"
            except subprocess.TimeoutExpired:
                status="TIMEOUT"
            finally:
                if child.poll() is None:
                    os.killpg(child.pid,signal.SIGKILL)
                    child.wait()
    show(status,name,round(time.monotonic()-start,2),"s")
    return status=="PASS"


if __name__=="__main__":
    if not __debug__:
        sys.exit("proofs require assertions")
    if sys.argv[1:2]==["--worker"]:
        import core
        name=sys.argv[2]
        assert name in CASES
        core.SCRATCH=ROOT=Path(sys.argv[3])
        globals()[name]()
    else:
        names=sys.argv[1:] or CASES
        if set(names)-set(CASES):
            sys.exit("choose from "+" ".join(CASES))
        results=[run_case(name) for name in names]
        sys.exit(int(not all(results)))
