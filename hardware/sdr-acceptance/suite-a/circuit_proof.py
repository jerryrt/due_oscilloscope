"""Additional end-to-end ngspice proofs. No test hooks or reduced grids."""
import os as _os
# This driver proves the transient instrument, not the steady state.
_os.environ.setdefault('SDR_ENGINE', 'transient')
import json
import math
import os
import subprocess
import sys
import tempfile


from prove import fixture,ROOT


def prepare(path,bad):
    # Translating mathematical probes, as in prove.receive. Isolated RCs
    # separate the difference and sum terms for the test instrument.
    with (path/'drive.py').open('a') as driver:
        print('print(f".param probe_lo={a.carrier}")',file=driver)
    source=path/'circuit.cir'
    lines=[]
    for line in source.read_text().splitlines():
        if line.startswith(('Bi ','Bq ')):
            local='-2*sin' if line.startswith('Bq ') else '2*cos'
            line=line.replace('V(FILT,GND)',f'{local}(2*pi*probe_lo*time)*V(FILT,GND)')
            if bad:
                line=line.replace('31.6','15.8')
                if line.startswith('Bq '):
                    line+='*(1+.005*(temper-25))'
        if line.startswith(('Ri ','Rq ')):
            _,a,b,_=line.split()
            lines.extend([f'R1{b} {a} pre{b} 1k',f'C1{b} pre{b} 0 159.155p',
                          f'E{b} buf{b} 0 pre{b} 0 1',
                          f'R2{b} buf{b} {b} {{r_out}}',f'C2{b} {b} 0 159.155p'])
        else:
            lines.append(line)
    source.write_text('\n'.join(lines)+'\n')
    noise=path/'noise.cir'
    noise.write_text(noise.read_text().replace('31.6','1000').replace(
        '{r_out}','{r_out*1e8}' if bad else '{r_out}'))


def verify(report,ids,bad):
    for k in ids:
        r=report[k]
        print(k,r['status'],r['worst'],r['case'],flush=True)
        assert r['status']==('fail' if bad and k!='RX-3' else 'pass') and r['sampled'],r
        if k=='RX-1':
            # RX-1 uses nominal temperature and the 10 kHz RC response.
            expected=-.00713+(20*math.log10(.5) if bad else 0)
            assert abs(r['worst']-expected)<.02
        if k=='RX-4':
            assert abs(r['worst']-(-77.6 if bad else -112.4))<.5
        if k=='RX-3':
            assert abs(r['worst']-0)<.003


def main(ids):
    tests={'RX-1':'test_carriers','RX-4':'test_noise','RX-3':'test_rx_image'}
    for bad in (False,True):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path=fixture(folder)
            prepare(path,bad)
            out=path.parent/'actual.json'
            env=dict(os.environ,SDR_DESIGN=str(path),SDR_RESULTS=str(out),
                     SDR_JOURNAL=str(path.parent/'resume'))
            cmd=[sys.executable,'-B',str(ROOT/'run.py'),'-k',' or '.join(tests[k] for k in ids),'--tb=no']
            p=subprocess.run(cmd,env=env,cwd=ROOT)
            report=json.loads(out.read_text())
            verify(report,ids,bad)
            assert p.returncode==int(bad and bool(set(ids)-{"RX-3"}))


if __name__=='__main__':
    main(sys.argv[1:] or ['RX-1','RX-4'])
