"""Interrupt an actual AC campaign, restart twice, then change the input."""
import json
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time

from core import ROOT
from prove import fixture


def test(folder):
    path=fixture(folder)
    # Fixed parts keep the real AC restart test bounded while retaining
    # the temperature, supply, carrier and both pin sweeps.
    p=path/'parts.csv'
    p.write_text(p.read_text().splitlines()[0]+'\nR1,X,,,,,,0,0,0\n')
    journal=path.parent/'resume'
    out=path.parent/'r.json'
    env=dict(os.environ,SDR_DESIGN=str(path),SDR_JOURNAL=str(journal),
             SDR_RESULTS=str(out),SDR_WORKERS='4')
    cmd=[sys.executable,'-B',str(ROOT/'run.py'),'-k','test_dac_load','--tb=no']
    def run():
        return subprocess.run(cmd,env=env,cwd=ROOT,stdout=subprocess.PIPE,text=True,timeout=480)
    proc=subprocess.Popen(cmd,env=env,cwd=ROOT,stdout=subprocess.PIPE,text=True)
    def count():
        files=list(journal.glob('*.sqlite3'))
        if not files:
            return 0
        with sqlite3.connect(files[0]) as db:
            return db.execute("SELECT count(*) FROM cases WHERE kind='admittance'").fetchone()[0]
    try:
        stop=time.monotonic()+60
        while time.monotonic()<stop and proc.poll() is None:
            time.sleep(.05)
            try:
                if count()>=10:
                    break
            except sqlite3.OperationalError:
                continue
        proc.send_signal(signal.SIGINT)
        proc.communicate(timeout=120)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=120)
    n=count()
    assert n>=10 and proc.returncode==2,(n,proc.returncode)
    assert json.loads(out.read_text())['TX-4']['status']=='not run'
    resumed=run()
    r=json.loads(out.read_text())
    assert resumed.returncode==0 and r['TX-4']['status']=='pass',resumed.stdout
    assert r['restart']['reused']>=n
    total=count()
    assert total>n
    assert run().returncode==0
    replay=json.loads(out.read_text())
    assert replay['restart']['saved']==0
    assert replay['restart']['reused']>=total
    for field in ('status','margin','worst'):
        assert r['TX-4'][field]==replay['TX-4'][field]
    net=path/'circuit.cir'
    net.write_text(net.read_text().replace('DAC0  GND 100k','DAC0  GND 1k'))
    broken=run()
    b=json.loads(out.read_text())
    assert broken.returncode==1 and b['TX-4']['status']=='fail',broken.stdout
    assert b['restart']['fingerprint']!=r['restart']['fingerprint']
    print(n,'AC records before restart,',total,'after, second replay',replay['restart'],
          'new input',b['TX-4']['worst'])


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        test(folder)
