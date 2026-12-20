import json, os, subprocess, sys, tempfile
from prove import ROOT, fixture
with tempfile.TemporaryDirectory(dir=ROOT) as folder:
    path=fixture(folder)
    p=path/'parts.csv'
    p.write_text(p.read_text().splitlines()[0]+'\nR1,X,,,,,,0,0,0\n')
    f=path/'circuit.cir'
    f.write_text(f.read_text().replace('DAC0  GND 100k','DAC0  GND 1k'))
    env=dict(os.environ,SDR_DESIGN=str(path),SDR_RESULTS=str(path/'r.json'),PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    cmd=[sys.executable,'-B','-m','pytest','-q','-k','test_dac_load','--tb=no']
    ret=subprocess.run(cmd,cwd=ROOT,env=env,timeout=480)
    r=json.loads((path/'r.json').read_text())['TX-4']
    print(r['status'],r['sampled'],r['worst'])
    assert ret.returncode==1 and r['status']=='fail' and r['sampled'] and r['worst']==.001
