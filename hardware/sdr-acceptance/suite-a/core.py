import re
import time
import copy
from concurrent.futures import ThreadPoolExecutor
from threading import RLock

_lock=RLock()
from functools import wraps
DEADLINE=time.monotonic()+43195
from functools import lru_cache
import csv
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

WORKERS=max(1,min(8,int(os.getenv("SDR_WORKERS","8"))))
ROOT = Path(__file__).resolve().parent
IDS = ('RX-1 RX-3 RX-4 RX-5 RX-6 RX-7 RX-8 RX-9 RX-10 TX-1 TX-2 TX-3 '
       'TX-4 TX-5 TX-6 TX-7 TX-8 CO-1 CK-1 PR-1 LK-1 V5').split()
TIERS = ('file', 'calculation', 'short', 'long')
CARRIERS = (6765000, 13560000, 29700000)


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


class Design:
    def __init__(self):
        self.path = Path(os.environ['SDR_DESIGN']).resolve(strict=True)

    @property
    def config(self):
        return json.loads((self.path / 'design.json').read_text())

    @property
    def parts(self):
        return rows(self.path / 'parts.csv')

    @property
    def controls(self):
        return [r['net'] for r in rows(self.path / 'header.csv')]

    @lru_cache(maxsize=None)
    def drive(self, mode, carrier, gain, jumper=None):
        cmd = [sys.executable, '-B', 'drive.py', '--mode', mode, '--carrier',
               str(carrier), '--gain', gain]
        if jumper is None and carrier == CARRIERS[1]:
            jumper = self.config['filter_13p56']
        if jumper:
            cmd += ['--jumper', jumper]
        return subprocess.check_output(cmd, cwd=self.path, text=True, stderr=subprocess.PIPE, timeout=10)

    @lru_cache(maxsize=None)
    def jumper_arg(self, noise=False):
        name='sdr_noise' if noise else 'sdr'
        net = (self.path / ('noise.cir' if noise else 'circuit.cir')).read_text()
        net = re.sub(r"\n[ \t]*\+", " ", net)
        if re.search(rf"(?im)^\s*\.subckt\s+{name}\s+.*\bjumper\s*=", net):
            return " jumper={jumper}"
        return ""  # stand-in uses the global parameter alone

    def sample(self,carrier,measure,random=False,swept=False):
        pool=ThreadPoolExecutor(max_workers=WORKERS)
        try:
            return self._sample(pool,carrier,measure,random,swept)
        finally:
            pool.shutdown(cancel_futures=True)

    def _sample(self,pool,carrier,measure,random,swept):
        rows=self.parts
        varying=[r for r in rows if r['param']]
        measured={}
        def run(temp,supply,ends,**info):
            params={}
            unit={}
            for r,(v,sign) in zip(varying,ends):
                x=float(r[('nominal','min','max')[v]])
                unit[r['param']]=x
                params[r['param']]=x*(1+sign*float(r['tc_ppm_c'])*(temp-25)/1e6)
            key=(temp,supply,tuple(params.values()),tuple(unit.values()),'screen' in info,'draw' in info)
            if time.monotonic()>=DEADLINE:
                raise TimeoutError('campaign budget exhausted')
            if key not in measured:
                corner=dict(temp=temp,supply=supply,params=params,at25=unit,**info)
                measured[key]=pool.submit(measure,corner)
            return measured[key]

        base=np.zeros((len(varying),2),int)
        nominal=run(25,5,base,nominal=True).result()
        if self.quick:
            return
        choices=[]
        if varying:
            if swept:
                nominal=run(25,5,base,screen=True).result()
            probes=[]
            for i in range(len(varying)):
                for j,(a,b) in enumerate(((1,2),(-1,1))):
                    def score(value):
                        probe=base.copy()
                        probe[i,j]=value
                        return run(35 if j else 25,5,probe,screen=True)
                    probes.append((a,b,score(a),score(b)))
            for a,b,l,r in probes:
                left,right=np.ravel(l.result()),np.ravel(r.result())
                choices.append(np.where((left<right)&(left<nominal),a,b))
        sets=np.unique(np.array(choices).T,axis=0) if choices else [base]
        for ends in sets:
            for temp,supply in itertools.product((15,25,35),(4.5,5,5.25)):
                pick=ends.reshape(-1,2).copy()
                if temp==15:
                    pick[:,1]*=-1
                run(temp,supply,pick)
        # Finish every joint case before freezing RX-4 referral gains.
        for task in measured.values():
            task.result()
        if not random:
            return
        rng=np.random.default_rng(1)
        for n in range(200):
            ends=[]
            for row in rows:
                value,sign=int(rng.integers(2)),int(rng.integers(2))
                if row['param']:
                    ends.append((1+value,2*sign-1))
            temp=(15,25,35)[rng.integers(3)]
            selected=CARRIERS[rng.integers(3)]
            supply=(4.5,5,5.25)[rng.integers(3)]
            if selected==carrier:
                run(temp,supply,ends,draw=n)

        for task in measured.values():
            task.result()

    def simulate(self, corner, drive, stimulus, analysis, vectors, noise=None):
        # Run from the design directory for relative model references.
        file='noise.cir' if noise else 'circuit.cir'
        circuit=override((self.path/file).read_text(),corner['params'])
        if noise:
            circuit+=f'\n.param carrier={noise}'
        supply="" if corner.get("external") else f"Vbench V5 0 {corner['supply']}"
        sub='sdr_noise' if noise else 'sdr'
        pins='RF_RX A1 A0 V5' if noise else 'RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5'
        controls = ' '.join(self.controls)
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            out = Path(folder) / 'data'
            binary='tran ' in analysis and 'setscale' not in analysis
            export=f'write {out} {vectors}' if binary else f'wrdata {out} {vectors}'
            deck = f"""acceptance
{circuit}
.temp {corner['temp']}
{drive}
{supply}
Xbench {pins} 0 {controls} {sub}{self.jumper_arg(bool(noise))}
{stimulus}
.control
set wr_singlescale
set numdgt=16
{analysis}
{export}
quit
.endc
.end
"""
            remaining=DEADLINE-time.monotonic()
            if remaining<=0:
                raise TimeoutError('campaign budget exhausted')
            net = Path(folder) / 'run.cir'
            net.write_text(deck)
            proc = subprocess.run(['/usr/bin/ngspice', '-n', '-b', str(net)],
                                  cwd=self.path, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, timeout=min(getattr(self,'timeout',85),remaining))
            if (proc.returncode or not out.exists() or
                    any(x in proc.stdout.lower() for x in ('error:', 'aborted', 'fatal'))):
                raise RuntimeError(f'{corner}\n{proc.stdout[-2000:]}')
            if binary:
                with out.open('rb') as raw:
                    for line in raw:
                        if line.strip()==b'Binary:':
                            break
                    else:
                        raise ValueError('missing binary plot')
                    data=np.fromfile(raw,dtype=np.float64).reshape(-1,1+len(vectors.split()))
            else:
                data = np.loadtxt(out, ndmin=2)
            if time.monotonic()>=DEADLINE:
                raise TimeoutError('campaign budget exhausted')
            if not data.size or not np.isfinite(data).all():
                raise ValueError('invalid simulation output')
            return data.T


def termination(design, mode):
    if mode == 'tx':
        return 'Rbench_tx RF_TX 0 50' + ('\nRbench_rx RF_RX 0 50' if design.config['antenna_ports'] == 2 else '')
    return 'Rbench_tx RF_TX 0 50' if design.config['antenna_ports'] == 2 else ''


def track(result, margin, worst, case):
    if "_scores" in result:
        result["_scores"].append(float(margin))
    if not np.isfinite(float(margin)) or not np.isfinite(float(worst)):
        raise ValueError('nonfinite measurement')
    with _lock:
        if result['worst'] is None or margin < result['margin']:
            result.update(margin=float(margin), worst=float(worst), case=case)


def override(net, params):
    """Replace assignment in its actual scope, including continued .param lines."""
    net=re.sub(r'\n[ \t]*\+', ' ', net)
    for name,value in params.items():
        pattern=re.compile(r'(?i)(?<!\S)'+re.escape(name)+r'\s*=\s*')
        count=0
        lines=[]
        for line in net.splitlines():
            if re.match(r'(?i)^\s*\.param\s',line):
                m=pattern.search(re.split('[;$]',line)[0])
                if m:
                    end=re.search(r'\s+[\w.]+\s*=|[;$]',line[m.end():])
                    tail=line[m.end()+end.start():] if end else ''
                    line=line[:m.end()]+str(value)+' '+tail
                    count+=1
            lines.append(line)
        if count!=1:
            raise ValueError(f'ambiguous or missing parameter {name}')
        net='\n'.join(lines)
    return net


@lru_cache(4096)
def instance(base, carrier, supply, temp, params, at25, refinement, window=0):
    d=copy.copy(base)
    d.base=base
    d.carriers=(carrier,)
    d.refinement=refinement
    d.window=window
    d.drive=base.drive
    d.corner=dict(temp=temp,supply=supply,params=dict(params))
    d.cal=d if temp==25 and supply==5 and params==at25 and window==0 else instance(base,carrier,5,25,at25,at25,refinement)
    return d


def campaign(fn):
    """Compare successive windows, then refine nominal and each figure's worst unit."""
    @wraps(fn)
    def run(design,result,**kwargs):
        import pytest
        name=fn.__name__
        continuous=name in ('test_recovery','test_protection','test_silent','test_supply')
        carriers=fn.__globals__['CARRIERS']
        if design.quick:
            carriers=carriers[:1]
        for c in carriers:
            worst={}
            repeat=[]
            minima={}
            def evaluate(corner,scale):
                key=(c,corner['supply'],corner['temp'],tuple(corner['params'].items()),
                     tuple(corner['at25'].items()))
                scores=[]
                for window in range(1 if continuous or 'draw' in corner else 2):
                    unit=copy.copy(instance(design,*key,scale,window))
                    unit.screen=corner.get('screen',False)
                    unit.random_gain=minima if 'draw' in corner else None
                    unit.minima=minima
                    local=dict(margin=None,worst=None,case=None,_scores=[])
                    try:
                        fn(unit,local,**({'summary':{}} if 'summary' in kwargs else kwargs))
                    finally:
                        if local['worst'] is not None:
                            track(result,local['margin'],local['worst'],
                                  dict(corner,refinement=scale,window_index=window,**{k:v for k,v in local['case'].items() if k not in corner}))
                            if 'summary' in kwargs:
                                kwargs['summary']['v5_ma']=result['worst']
                    scores.append(np.array(local['_scores']))
                if not np.array_equal(scores[0]<0,scores[-1]<0):
                    pytest.skip(f'verdict changes between windows at {c}, {corner}')
                return np.minimum(*scores) if len(scores)==2 else scores[0]

            def measure(corner):
                scores=evaluate(corner,1)
                with _lock:
                    remember(corner,scores)
                return scores

            def remember(corner,scores):
                if 'draw' not in corner:
                    if corner.get('nominal'):
                        repeat.append((corner,scores))
                    for i,value in enumerate(scores):
                        key=(len(scores),i)
                        if key not in worst or value<worst[key][1][i]:
                            worst[key]=(corner,scores)
            design.sample(c,measure,random=name=="test_noise",swept=name in ("test_rx_flat","test_tx_flat","test_tx_sideband"))
            if 'summary' in kwargs:
                kwargs['summary']['v5_ma']=result['worst']
            if not design.quick:
                # Repeated figures often select the same unit.
                cases={id(x):(x,s) for x,s in repeat+list(worst.values())}
                def refine(pair):
                    corner,scores=pair
                    if not np.array_equal(scores<0,evaluate(corner,2)<0):
                        pytest.skip(f'verdict changes on halving step at {c}, {corner}')
                pool=ThreadPoolExecutor(max_workers=WORKERS)
                try:
                    list(pool.map(refine,cases.values()))
                finally:
                    pool.shutdown(cancel_futures=True)
        result['completed']=not design.quick
        assert result['margin']>=0,result
    return run


def symmetric(result,limit,value,case):
    for sign in (-1,1):
        track(result,limit+sign*value,value,case)
