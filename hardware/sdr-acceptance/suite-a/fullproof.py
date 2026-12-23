"""Full end-to-end verdict proofs with analytical voltage sources and real AC/noise."""
import os as _os
# This driver proves the transient instrument, not the steady state.
_os.environ.setdefault('SDR_ENGINE', 'transient')
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
import json
import subprocess
import sys
import tempfile
from functools import lru_cache
import numpy as np
import pytest
import core
from prove import fixture


def prepare(path,bad):
    def change(file,a,b):
        p=path/file
        assert a in p.read_text()
        p.write_text(p.read_text().replace(a,b))
    # Both varied values occur on continuation lines.
    for file in ['circuit.cir','noise.cir']:
        change(file,'r_in=50 r_out=1k','\n+ r_in=50\n+ r_out=1k')
    change('noise.cir','31.6','{ngain}')
    with (path/'drive.py').open('a') as f:
        print('print(".param ngain="+("1000" if a.gain=="high" else "31.622776601683793"))',file=f)
    change('circuit.cir','DAC0  GND 100k','DAC0 GND {r_out*'+('1' if bad else '100')+'}\nCprobe DAC1 GND 25p')
    if bad:
        change('noise.cir','{r_out}','{r_out*1e8}')
        # Seed RX-9 on receive only. A 2 kHz TX shift would put its
        # products below the record resolution and mask the TX-3 fault.
        change('drive.py','round(a.carrier',"(2000 if a.mode=='rx' else 0)+round(a.carrier")
        change('cost.csv','assembly,0,','assembly,30.01,')
        change('clocks.csv','R1,0,','R1,1000001,')
    else:
        change('cost.csv','assembly,0,','assembly,30,')


def install(bad):
    import signals,transmit,test_rx,test_system,link_model
    from check import lo

    def wave(d,c,g,f,a,step=None,**kwargs):
        # An ideal translating voltage source, subject to the input divider.
        r=d.corner['params']['r_in']
        gain=10**(1.5 if g=='low' else 3)*2*r/(50+r)
        if bad and g=='low' and ((f==-100000 and a*gain<1) or (f==100000 and a*gain>1)):
            gain*=.5
        if abs(f)>=400000:
            gain*=.02 if bad else .001
        density,span=core.resolution(d.refinement)
        # Exact analytic sinusoids. Keep ADC instants and extrema on-grid,
        # including the 5 MHz blocker, with both densities and both spans.
        if kwargs.get('adc'):
            dt=50/density
        elif abs(f)>=400000:
            dt=25/density
        else:
            dt=500/density
        t=(.0001 if span==1 else .001)+d.window*.0002+np.arange(round(200000/dt)+int(kwargs.get('native',False)))*dt*1e-9
        theta=2*np.pi*f*t
        q=1.05 if bad and f==-30000 and g=='low' else 1
        return np.array([t,1.6+a*gain*np.cos(theta),1.6+a*gain*q*np.sin(theta)])

    test_rx.wave=test_system.wave=link_model.wave=wave


    def transient(d,drive,src,nodes,start=None,duration=200,step=2,corner=None,**kwargs):
        if corner and corner.get('external'):
            # Exact PWL knots, including a sub-grid excursion on just one ramp.
            assert duration in ((5000,) if d.long_check else (300,500))
            t=np.array([0,.001,.002,.0020000001,.0020000002,.003,.004,.005])*duration/5000
            if nodes.startswith('i'):
                return np.array([t]+[np.full(len(t),10e-6)]*len(nodes.split()))
            x=np.ones((4,len(t)))
            if bad and 'Vshield power_shield 0 PWL(0u 0' in drive:
                x[1,3]=3.65
            return np.vstack((t,x))
        density,span=core.resolution(d.refinement)
        if start is None:
            duration=200
        n=(15000 if src.startswith('Bsrc') else duration*(500 if nodes.startswith('v(rf_rx)') else 100))*density
        t=(((100 if span==1 else 1000)+d.window*duration if start is None else start)*1e-6+
           np.arange(n)*(duration*1e-6/n))
        if nodes.startswith('v(filt)'):
            a,hz=src.split('SIN(0 ')[1].split(')')[0].split()
            hz=float(hz)
            peak=50e-6*(1 if hz>6e6 else .1 if bad else .01)
            return t,(peak if a!='0' else 0)*np.sin(2*np.pi*hz*t),t*0+1.6,t*0+1.6
        if src.startswith('Bsrc'):
            assert (start,duration)==((11000,1000) if d.long_check else (200,100))
            assert ('time<10000u' if d.long_check else 'time<100u') in src
            peak=.08 if bad and '? 0*sin' not in src else .16
            return t,1.6+peak*np.cos(2*np.pi*30000*t),1.6+peak*np.sin(2*np.pi*30000*t)
        if nodes.startswith('v(rf_rx)'):
            return t,0*t,.01*np.sin(2*np.pi*100000*t) if bad else 0*t,0*t-d.corner['supply']/(40 if bad else 100)
        raise ValueError(nodes)

    signals.transient=test_rx.transient=test_system.transient=transient
    import test_limits
    filter_pair=test_limits.filter_pair
    # This analytical filter is independent of parts and supply.
    @lru_cache(None)
    def identical_filter(base,c,drive,hz,scale):
        return filter_pair(base,c,drive,5,25,(),hz,scale)
    test_limits.filter_pair=lambda base,c,drive,supply,temp,params,hz,scale:identical_filter(base,c,drive,hz,scale)
    # This analytical TX source has no dependence on bias, gain trim or temperature.
    # Share *identical* waveforms only, retaining both windows and both steps.
    def tx(d,c,f,**kwargs):
        density,span=core.resolution(d.refinement)
        duration=200
        dt=(2 if abs(f) in (10000,30000,100000) else 10)/density
        t=(.0001 if span==1 else .001)+d.window*duration*1e-6+np.arange(round(duration*1000/dt))*dt*1e-9
        carrier=lo(d.drive('tx',c,'low'))
        peak=.1 if bad and abs(f)!=10000 else np.sqrt(.1)
        v=peak*np.cos(2*np.pi*(carrier+f)*t)
        if kwargs.get('amplitude')==0:
            return transmit.Record(t,v*0),carrier,50
        if bad:
            for freq in (carrier,carrier-f,2*carrier+f,carrier+500000+f):
                v+=.02*np.cos(2*np.pi*freq*t)
        return transmit.Record(t,v),carrier,50

    transmit.tx=tx
    unmodulated=transmit.unmodulated
    @lru_cache(None)
    def quiet(base,c,f,scale,window):
        return unmodulated(core.instance(base,c,5,25,(),(),scale,window),c,f,'low',(0,0))
    transmit.unmodulated=lambda d,c,f,g,b:quiet(d.base,c,f,d.refinement,d.window)
    spectra=transmit.spectra
    @lru_cache(None)
    def identical(base,c,f,scale,window):
        d=core.instance(base,c,5,25,(),(),scale,window)
        return spectra(d,c,f,'low',transmit.IDENTITY)
    def shared(d,c,f,gain,x):
        transmit.settings(d.config['tx_amplitude_v'],x)
        return identical(d.base,c,f,d.refinement,d.window)
    transmit.spectra=shared


def verify(report,bad,ids):
    assert report['quick'] is False
    assert report['long_check']==('--long-check' in sys.argv)
    answers={'CO-1':30.01 if bad else 30,'CK-1':1000001 if bad else 0,
             'RX-9':2500 if bad else 500,'TX-4':1/(990*.999) if bad else 25e-12,
             'RX-3':0,'RX-6':.027 if bad else .00135,
             'RX-7':20*np.log10(.5) if bad else 0,'RX-8':.1 if bad else .01,
             'RX-10':20*np.log10(.5) if bad else 0,'TX-8':.001 if bad else 0,
             'V5':5000/(40 if bad else 100),'PR-1':3.65 if bad else 1}
    for n in (1,2,3,5,6,7):
        answers[f'TX-{n}']=(-10 if n in (1,6) else .2) if bad else 0
    answers.update({'RX-1':2000 if bad else 0,
                    'RX-5':20*np.log10(.5) if bad else 0})
    for key in ids:
        r=report[key]
        print(key,r['status'],r['worst'],flush=True)
        if key=='LK-1' and bad:
            # The seeded low-gain -100 kHz response violates nominal
            # noise-model agreement, so a link verdict would be invalid.
            assert r['status']=='not run' and 'noise model disagrees' in r['tests'][0]['error'],r
            continue
        assert r['status']==('fail' if bad and key!='RX-3' else 'pass'),r
        if key not in ('CO-1','CK-1','RX-9'):
            assert r['sampled'] and r['tests'][0]['completed'],r
        if key=='RX-4':
            assert abs(r['worst']-(-77.6 if bad else -112.4))<.5
        if key=='LK-1':
            models=r['tests'][0]['models']
            assert len(models)==3*2 and all(len(m['errors'])==4 for m in models)
        if key in answers:
            assert np.isclose(r['worst'],answers[key],rtol=1e-5,atol=1e-7),r


from contextlib import contextmanager
from pathlib import Path


@contextmanager
def workspace(bad):
    if not os.getenv('PROOF_DIR'):
        with tempfile.TemporaryDirectory(dir=core.ROOT) as folder:
            yield folder
        return
    folder=Path(os.environ['PROOF_DIR']).resolve()/('seeded' if bad else 'clean')
    folder.mkdir(exist_ok=True,parents=True)
    yield folder


def main(ids):
    for bad in (False,True):
        with workspace(bad) as folder:
            path=Path(folder)/'fixture'
            # Rebuild the expected input in isolation before reusing records.
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                expected=fixture(tmp)
                prepare(expected,bad)
                if path.exists():
                    def files(root):
                        return {p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
                    if files(expected)!=files(path):
                        raise ValueError('proof fixture changed, select a new PROOF_DIR')
                else:
                    expected.rename(path)
            out=path.parent/'results.json'
            env=dict(os.environ,SDR_DESIGN=str(path),SDR_RESULTS=str(out),SDR_JOURNAL=str(path.parent/'journal'))
            from journal import fingerprint
            env['SDR_CLOCK_REVIEW']=fingerprint(path)  # synthetic declaration fixture only
            args=[sys.executable,'-B',__file__,'worker',str(int(bad)),*ids]
            if '--long-check' in sys.argv:
                args.append('--long-check')
                out=path.parent/'results-long.json'
            p=subprocess.run(args,cwd=core.ROOT,env=env)
            if p.returncode not in (0,1):
                sys.exit(p.returncode)
            report=json.loads(out.read_text())
            verify(report,bad,ids)
            assert p.returncode==int(bad and bool(set(ids)-{'LK-1','RX-3'}))
            print("journal",report["restart"],flush=True)
            if os.getenv('PROOF_REPLAY'):
                p=subprocess.run(args,cwd=core.ROOT,env=env)
                replay=json.loads(out.read_text())
                verify(replay,bad,ids)
                assert p.returncode==int(bad and bool(set(ids)-{'LK-1','RX-3'}))
                print("replay",replay["restart"],flush=True)
                assert replay['restart']['saved']==0
                for k in ids:
                    assert replay[k]['worst']==report[k]['worst']


if __name__=='__main__':
    if sys.argv[1:2]==['worker']:
        install(bool(int(sys.argv[2])))
        ids=[i for i in sys.argv[3:] if i!='--long-check']
        class Selection:
            def pytest_collection_modifyitems(self,items):
                items[:]=[t for t in items if t.get_closest_marker('limit').args[0] in ids]
        sys.exit(pytest.main(['-q','--tb=no',str(core.ROOT),*(['--long-check'] if '--long-check' in sys.argv else [])],plugins=[Selection()]))
    main(['RX-7','PR-1'] if '--long-check' in sys.argv else sys.argv[1:] or core.IDS)
