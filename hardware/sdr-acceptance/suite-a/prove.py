"""Exercise real collection, assertions and reporting on disposable test doubles."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from core import ROOT

STANDIN = ROOT.parent / 'stand-in'


def fixture(directory):
    path = Path(directory) / 'fixture'
    shutil.copytree(STANDIN, path)
    return path


def mixer_source(scale,capacitance):
    """Exact steady waveform of the two buffered RC poles in receive()."""
    import numpy as np
    import test_rx
    from core import resolution

    def wave(d,c,g,f,a,step=None,**kwargs):
        density,span=resolution(d.refinement)
        start=(100 if span==1 else 1000)+200*d.window
        n=40000*density
        t=start*1e-6+np.arange(n+int(kwargs.get('native',False)))*200e-6/n
        def tone(hz):
            s=2j*np.pi*hz
            return (np.exp(s*t)/(1+s*1000*capacitance)**2).imag
        # Equal I/Q here. The real product contains sum and difference.
        v=1.65+a*(1000 if g=='high' else 31.6*scale)*(tone(f)+tone(2*c+f))
        return np.array([t,v,v])
    test_rx.wave=wave


def check(path, name, expected, answer=None, mixer=None):
    output = path.parent / 'proof.json'
    env = dict(os.environ, SDR_DESIGN=str(path), SDR_RESULTS=str(output),
               PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    invocation=['-m','pytest']
    if mixer is not None:
        invocation=['-c',f'import pytest,prove; prove.mixer_source{mixer}; raise SystemExit(pytest.main())']
    if name=='test_clock':
        from journal import fingerprint
        env.pop('SDR_CLOCK_REVIEW',None)
        if expected=='pass':
            env['SDR_CLOCK_REVIEW']=fingerprint(path)
    if name in ('test_protection','test_supply','test_recovery','test_link','test_rx_image'):
        # The stand-in has no modulated quadrature TX or overload memory.
        # Use explicit time-domain sources for these quick collection checks.
        code=f"""import pytest,fullproof
fullproof.install({expected=='fail'})
"""
        if name=='test_rx_image' and expected=='fail':
            # Freeze the calibration, then perturb Q only in the measurement.
            code+="""
import test_rx
sample=test_rx.sampled
def drift(u,*args):
    i,q=sample(u,*args)
    return i,q*(1.05 if hasattr(u,'checks') else 1)
test_rx.sampled=drift
"""
        if name=='test_link':
            code+="""
import link_model
measure=link_model.model
def noisy(*args):
    row=measure(*args)
    row['noise_dbm']=-40.
    return row
"""
            if expected=='fail':
                # Keep nominal gain agreement, seed only the payload noise.
                code=code.replace('install(True)','install(False)')+'link_model.model=noisy\n'
        invocation=['-c',code+'raise SystemExit(pytest.main())']
    p = subprocess.run([sys.executable,'-B',*invocation,'--quick','-q',str(ROOT),
                        '-k',name],env=env,cwd=ROOT,text=True,stdout=subprocess.PIPE)
    report=json.loads(output.read_text())
    if name=='test_delivery' and expected=='fail':
        assert report['interface']['status']=='fail' and p.returncode==2, p.stdout
        print(name,expected,flush=True)
        return report
    if expected=='not run':
        row=report['CK-1']
        assert p.returncode==0 and row['status']=='not run'
        assert 'require review' in row['tests'][0]['error']
        return report
    matches=[t for r in report.values() if isinstance(r,dict) for t in r.get('tests',[])
             if t['status']!='not run']
    assert len(matches)==1,p.stdout
    test=matches[0]
    assert test['status']==expected and p.returncode==int(expected=='fail'),p.stdout
    if answer is not None:
        assert math.isclose(test['worst'], answer, rel_tol=.02 if name=="test_broadcast" else 1e-7, abs_tol=1e-10), test
    print(name, expected, test['worst'], flush=True)
    return report


def delivery(path):
    check(path, 'test_delivery', 'pass')
    (path / 'design.json').write_text('{"antenna_ports": 3}')
    check(path, 'test_delivery', 'fail')


def cost(path):
    for price, status in [(20, 'pass'), ('20.01', 'fail')]:
        (path / 'parts.csv').write_text(
            'ref,distributor_no,param,nominal,min,max,tc_ppm_c,price5,price20,stock\n'
            f'R1,X,r_in,50,49.5,50.5,100,{price},5,5\n'
            'R1,X,extra,1,0,2,0,,,\n'
            'R2,X,r_out,1000,990,1010,100,10,5,5\n')
        circuit=path/'circuit.cir'
        circuit.write_text(circuit.read_text().replace('.param r_in','.param extra=1 r_in'))
        noise_file=path/'noise.cir'
        noise_file.write_text(noise_file.read_text().replace('.param jumper','.param extra=1 jumper'))
        costs=path/'cost.csv'
        costs.write_text('\n'.join(f'parts,{float(price)+10},10,oracle' if row.startswith('parts,') else row
                                    for row in costs.read_text().splitlines())+'\n')
        r = check(path, 'test_cost', status, float(price) + 10)
        assert (r['part_types'], r['cost20'], r['boards_from_stock']) == (1, 10, {'X': 2})
        assert r['CO-1']['status'] == status
        assert r['interface']['status'] == 'not run'


def load(path):
    net = path / 'circuit.cir'
    original = net.read_text()
    for pin, resistor, cap, expected, answer in [
            (1, '100k', '25p', 'pass', 25e-12),
            (0, '1k', '25p', 'fail', .001),
            (1, '100k', '100p', 'fail', 100e-12)]:
        net.write_text(original.replace(f'Rd{pin}    DAC{pin}  GND 100k',
                                        f'Rd{pin} DAC{pin} GND {resistor}\n'
                                        f'Ctest DAC{pin} GND {cap}'))
        r = check(path, 'test_dac_load', expected, answer)
        case = r['TX-4']['case']
        assert case['dac'] == pin
        assert math.isclose(r['TX-4']['worst'], answer, rel_tol=1e-7)


def broadcast(path):
    # Constant input/output resistances in the oracle.
    parts = path / 'parts.csv'
    parts.write_text(parts.read_text().splitlines()[0] + '\nR1,X,,,,,,0,0,0\n')
    check(path, 'test_broadcast', 'fail', 1)
    net = path / 'circuit.cir'
    fc = 6765000
    cap = 1 / (2*math.pi*1000*fc)
    lines = []
    prev = 'RF_RX'
    for n in range(4):
        lines.extend([f'E{n} buf{n} 0 {prev} 0 1',
                      f'C{n} buf{n} out{n} {cap}', f'R{n} out{n} 0 1k'])
        prev = f'out{n}'
    lines.append('Eref FILT 0 out3 0 1')
    net.write_text(net.read_text().replace('Efilt  FILT  GND RF_RX GND 1', '\n'.join(lines))
                   .replace('TXEN GAIN\n', 'TXEN GAIN jumper=0\n'))
    x = 1705000 / fc
    ratio = (2*x*x/(1+x*x))**2
    r = check(path, 'test_broadcast', 'pass', ratio)
    case = r['RX-8']['case']
    assert case['hz'] == 1705000 and case['carrier'] == fc


def clock(path):
    check(path,'test_clock','not run')
    check(path,'test_clock','pass',0)
    table=path/'clocks.csv'
    table.write_text(table.read_text().replace('R1,0,','R1,1000001,'))
    check(path,'test_clock','fail',1000001)


def carriers(path):
    receive(path,'carriers')


def receive(path,mode="gain"):
    drive=path/'drive.py'
    drive.write_text(drive.read_text()+'\nprint(f".param oracle={a.carrier}")\n')
    net=path/'circuit.cir'
    original=net.read_text().replace('V(FILT,GND)','2*cos(2*pi*oracle*time)*V(FILT,GND)')
    for scale,expected in [(1,'pass'),(.5,'fail')]:
        cap='159.155p'
        if mode=='flat' and scale==.5:
            cap='3.1831n'
        if mode=='blocker':
            cap='5.30516n' if scale==1 else '159.155p'
        circuit=original.replace('31.6)',f'{31.6*scale})')
        for n,pin in [('ni','A1'),('nq','A0')]:
            circuit=circuit.replace(n+'    '+pin+'  {r_out}',n+' pre'+pin+' 1k')
            circuit=circuit.replace('.ends',f'C1{pin} pre{pin} 0 159.155p\nE{pin} b{pin} 0 pre{pin} 0 1\nR2{pin} b{pin} {pin} 1k\nC2{pin} {pin} 0 159.155p\n.ends')
        net.write_text(circuit.replace('159.155p',cap))
        if mode=='noise':
            source=path/'noise.cir'
            source.write_text(source.read_text().replace('31.6','1000').replace('{r_out}','100g' if scale==.5 else '{r_out}'))
        # Keep the carrier check on real ngspice. For quick collection,
        # use the independent RC equation on repeated waveform sweeps.
        from frequency import number
        mixer=None if mode=='carriers' else (scale,number(cap))
        check(path,{'carriers' :'test_carriers','gain':'test_receive_gain','noise':'test_noise','flat':'test_rx_flat','blocker':'test_blocker'}[mode],expected,mixer=mixer)


def image(path):
    for status in ('pass','fail'):
        check(path,'test_rx_image',status)


def link(path):
    from fullproof import prepare
    prepare(path,False)
    for status in ('pass','fail'):
        check(path,'test_link',status)


def recovery(path):
    for status in ('pass','fail'):
        check(path,'test_recovery',status)


def flat(path):
    receive(path,'flat')


def noise(path):
    receive(path,'noise')


def blocker(path):
    receive(path,'blocker')


def protection(path):
    for status in ('pass','fail'):
        check(path,'test_protection',status)


def silent(path):
    check(path,'test_silent','pass',0)
    net=path/'circuit.cir'
    net.write_text(net.read_text().replace('V(TXEN,GND) > 1.65 ? (V(DAC0,GND) - 1.65) : 0',
                                           '0.02*sin(2*pi*100000*time)'))
    check(path,'test_silent','fail')


def supply(path):
    for resistor,expected in [(100,'pass'),(40,'fail')]:
        r=check(path,'test_supply',expected,5000/resistor)
        assert math.isclose(r['v5_ma'],5000/resistor)


def spectrum(path):
    # The analytical generator emits both rotations and silences the
    # undriven record. Check every actual quick TX verdict independently.
    for broken in (False,True):
        output=path.parent/'proof.json'
        env=dict(os.environ,SDR_DESIGN=str(path),SDR_RESULTS=str(output),PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
        code=f'import pytest,fullproof; fullproof.install({broken}); raise SystemExit(pytest.main())'
        p=subprocess.run([sys.executable,'-B','-c',code,'-q','--quick','test_tx.py','-k','test_tx_'],
                         env=env,cwd=ROOT,text=True,stdout=subprocess.PIPE)
        report=json.loads(output.read_text())
        for k in (1,2,3,5,6,7):
            test=report[f'TX-{k}']['tests'][0]
            print(k,test['status'],test['worst'],flush=True)
            assert test['status']==('fail' if broken else 'pass'),p.stdout
            answer=(-10 if k in (1,6) else .2) if broken else 0
            assert math.isclose(test['worst'],answer,rel_tol=.02,abs_tol=1e-7),test
        assert p.returncode==int(broken)


def tuning(path):
    check(path,'test_tuning','pass')
    drive=path/'drive.py'
    drive.write_text(drive.read_text().replace('round(a.carrier','2000+round(a.carrier'))
    check(path,'test_tuning','fail')


if __name__=='__main__':
    for proof in (delivery,cost,clock,carriers,load,broadcast,receive,supply,spectrum,tuning,flat,noise,blocker,protection,silent,recovery,link,image):
        if len(sys.argv)==1 or proof.__name__ in sys.argv:
            with tempfile.TemporaryDirectory(dir=ROOT) as directory:
                proof(fixture(directory))
