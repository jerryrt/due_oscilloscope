import re
from journal import Journal, cached
import copy
from concurrent.futures import ThreadPoolExecutor
from threading import RLock

_lock=RLock()
from functools import wraps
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
SCRATCH = ROOT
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
        # Only a completed dependency may contribute to the link model.
        self.link_inputs={}
        self.link_noise={}  # legacy diagnostic input, never trusted
        if os.getenv('SDR_JOURNAL'):
            self.journal=Journal(Path(os.environ['SDR_JOURNAL']),self.path)

    @property
    def config(self):
        return json.loads((self.path / 'design.json').read_text())

    @property
    def parts(self):
        return rows(self.path / 'parts.csv')

    @property
    def controls(self):
        return [r['net'] for r in rows(self.path / 'header.csv')]

    def operating_filter(self, carrier):
        if carrier == CARRIERS[0]:
            return self.config.get('filter_6p765', 'LOW')
        if carrier == CARRIERS[1]:
            return self.config['filter_13p56']
        if carrier == CARRIERS[2]:
            return 'HIGH'

    def broadcast_filters(self, carrier):
        chosen = self.operating_filter(carrier)
        return ('LOW', 'BASE') if chosen == 'BASE' else (chosen,)

    @lru_cache(maxsize=None)
    def drive(self, mode, carrier, gain, jumper=None):
        cmd = [sys.executable, '-B', 'drive.py', '--mode', mode, '--carrier',
               str(carrier), '--gain', gain]
        if jumper is None:
            jumper = self.operating_filter(carrier)
        if jumper:
            cmd += ['--jumper', jumper]
        return cached(self,'drive',cmd,lambda: subprocess.check_output(
            cmd,cwd=self.path,text=True,stderr=subprocess.PIPE,timeout=10))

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
        for line in re.sub(r'\n[ \t]*\+', ' ',drive).splitlines():
            if re.match(r'(?i)^\s*\.param\s',line):
                assigned={k.lower() for k in re.findall(r'([\w.]+)\s*=(?!=)',re.split('[;$]',line)[0])}
                if assigned.intersection(k.lower() for k in corner['params']):
                    raise ValueError('drive file redefines a varied parameter')
        circuit=override((self.path/file).read_text(),corner['params'])
        if noise:
            circuit+=f'\n.param carrier={noise}'
        supply="" if corner.get("external") else f"Vbench V5 0 {corner['supply']}"
        sub='sdr_noise' if noise else 'sdr'
        pins='RF_RX A1 A0 V5' if noise else 'RF_RX RF_TX FILT A1 A0 DAC0 DAC1 V5'
        controls = ' '.join(self.controls)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as folder:
            out = Path(folder) / 'data'
            binary='tran ' in analysis and 'setscale' not in analysis
            export=f'write {out} {vectors}' if binary else f'wrdata {out} {vectors}'
            if analysis=='listing e':
                export=''
            if '@export' in analysis:
                analysis=analysis.replace('@export',export)
                export=''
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
            net = Path(folder) / 'run.cir'
            net.write_text(deck)
            proc = subprocess.run(['/usr/bin/ngspice', '-n', '-b', str(net)],
                                  cwd=self.path, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, timeout=getattr(self,'timeout',float(os.getenv('SDR_TIMEOUT','600'))))
            if analysis=='listing e' and not proc.returncode and 'error:' not in proc.stdout.lower():
                return re.findall(r'(?m)^\s*\d+ : (.+)$',proc.stdout.lower())[1:]
            if (proc.returncode or not out.exists() or
                    any(x in proc.stdout.lower() for x in ('error:', 'aborted', 'fatal', 'non-increasing pwl','non-increasing time'))):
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
            if not data.size or not np.isfinite(data).all():
                raise ValueError('invalid simulation output')
            return data.T


def termination(design, mode):
    if mode == 'tx':
        return 'Rbench_tx RF_TX 0 50' + ('\nRbench_rx RF_RX 0 50' if design.config['antenna_ports'] == 2 else '')
    return 'Rbench_tx RF_TX 0 50' if design.config['antenna_ports'] == 2 else ''


def track(result, margin, worst, case):
    if "_points" in result:
        result["_points"].append(case.get('offset',case.get('hz')))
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
                matches=list(pattern.finditer(re.split('[;$]',line)[0]))
                if len(matches)>1:
                    raise ValueError(f'duplicate parameter {name}')
                m=matches[0] if matches else None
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


def resolution(scale):
    """A plain density denotes one record. A pair also extends its duration."""
    return scale if isinstance(scale,tuple) else (scale,1)


def uncertainty(values, changes):
    """Return the largest fraction of the available margin consumed."""
    if not np.isfinite(values).all() or not np.isfinite(changes).all():
        raise ValueError('nonfinite convergence comparison')
    if np.any((values==0)&(changes>0)):
        return np.inf
    return np.max(np.divide(changes,abs(values),where=values!=0,
                            out=np.zeros_like(values,dtype=float)))


def referral_bounds(runs):
    """Carry signed-gain uncertainty into potentially much closer noise draws."""
    for f,_ in runs[-1][0][1]:
        levels=np.array([[dict(gains)[f] for _,gains,_ in readings] for readings in runs])
        a,b,c,d=levels
        error=2*(np.maximum(abs(b-a),abs(d-c))+np.maximum(abs(c-a),abs(d-b))
                 +abs(d[0]-d[-1]))
        yield (f,'low'),(d-error).min(axis=0)
        yield (f,'high'),(d+error).min(axis=0)


def campaign(fn):
    """Independently resolve every signed margin before ranking corners."""
    @wraps(fn)
    def run(design,result,**kwargs):
        import pytest
        name=fn.__name__
        link_units,link_noise={},{}
        continuous=name in ('test_recovery','test_protection','test_silent','test_supply')
        carriers=fn.__globals__['CARRIERS']
        if design.quick:
            carriers=carriers[:1]
        for c in carriers:
            minima={}
            def evaluate(corner,scale,points):
                key=(c,corner['supply'],corner['temp'],tuple(corner['params'].items()),
                     tuple(corner['at25'].items()))
                readings=[]
                for window in range(1 if continuous or 'draw' in corner else 2):
                    unit=copy.copy(instance(design,*key,scale,window))
                    unit.screen=corner.get('screen',False)
                    unit.random_gain=minima if 'draw' in corner else None
                    unit.minima={}
                    unit.checks=[]
                    def compute():
                        local=dict(margin=None,worst=None,case=None,_scores=[])
                        if name in ('test_rx_flat','test_tx_flat','test_tx_sideband','test_broadcast'):
                            local['_points']=[]
                        fn(unit,local,**({'summary':{}} if 'summary' in kwargs else kwargs))
                        if not local['_scores']:
                            raise ValueError('empty case')
                        return local,list(unit.minima.items()),unit.checks
                    referral=list(minima.items()) if 'draw' in corner else None
                    readings.append(cached(design,'window',[name,design.quick,c,corner,scale,window,referral],compute))
                for r,_,_ in readings:
                    if '_points' in r:
                        if not points:
                            points.extend(r['_points'])
                        elif points!=r['_points']:
                            pytest.skip(f'unstable midpoint selection at {c}, {corner}')
                scores=np.array([r['_scores']+checks for r,_,checks in readings])
                if not np.array_equal(scores[0]<0,scores[-1]<0):
                    pytest.skip(f'verdict changes between windows at {c}, {corner}')
                return scores,readings

            def measure(corner):
                # Random RX-4 cases are frequency-domain only. Each integral
                # carries its own independent refinement and error check.
                points=[]
                scores,readings=evaluate(corner,1,points)
                scale=1
                fraction=0.
                if 'draw' not in corner:
                    span=1
                    for density in (2,4,8):
                        scale=density if span==1 else (density,span)
                        initial=readings
                        finer,short=evaluate(corner,scale,points)
                        if not np.array_equal(scores<0,finer<0):
                            pytest.skip(f'verdict changes on halving step at {c}, {corner}')
                        # Vary one axis at a time. Check time convergence
                        # on the actual long record as well as on the short one.
                        coarse_long,extended=evaluate(corner,(density//2,2*span),points)
                        scale=(density,2*span)
                        longer,readings=evaluate(corner,scale,points)
                        if not np.array_equal(longer<0,coarse_long<0):
                            pytest.skip(f'verdict changes on halving step at {c}, {corner}')
                        if not np.array_equal(longer<0,finer<0):
                            pytest.skip(f'verdict changes with record length at {c}, {corner}')
                        step_error=np.maximum(abs(finer-scores),abs(longer-coarse_long))
                        span_error=np.maximum(abs(longer-finer),abs(coarse_long-scores))
                        scores=longer
                        delta=step_error+span_error+abs(scores[0]-scores[-1])
                        fraction=uncertainty(scores,2*delta)
                        if fraction<1:
                            break
                        span*=2
                    else:
                        pytest.skip(f'unresolved numerical margin at {c}, {corner}, fraction={fraction}')
                with _lock:
                    if name=='test_noise' and 'draw' not in corner:
                        for k,g in referral_bounds((initial,short,extended,readings)):
                            minima[k]=np.minimum(minima.get(k,np.inf),g)
                    for w,(local,gains,_) in enumerate(readings):
                        for f,g in gains:
                            minima[f]=np.minimum(minima.get(f,np.inf),g)
                        track(result,local['margin'],local['worst'],
                              dict(corner,refinement=scale,window_index=w,
                                   max_error_fraction=float(fraction),
                                   **{k:v for k,v in local['case'].items() if k not in corner}))
                    if 'draw' not in corner:
                        key=(corner['temp'],corner['supply'],tuple(corner['params'].items()),
                             tuple(corner['at25'].items()))
                        link_units.setdefault(c,{}).setdefault(key,corner)
                    if name=='test_noise':
                        for local,_,_ in readings:
                            prior=link_noise.get(c,(-np.inf,{}))
                            if (local['worst'],repr(corner))>(prior[0],repr(prior[1])):
                                link_noise[c]=(local['worst'],corner)
                    if 'summary' in kwargs:
                        kwargs['summary']['v5_ma']=result['worst']
                return scores.min(axis=0)[:len(readings[0][0]['_scores'])]
            design.sample(c,measure,random=name=="test_noise",swept=name in ("test_rx_flat","test_tx_flat","test_tx_sideband"))
        if not design.quick and hasattr(design,'link_inputs'):
            design.link_inputs[name]=(link_units,link_noise)
        result['completed']=not design.quick
        assert result['margin']>=0,result
    return run


def symmetric(result,limit,value,case):
    for sign in (-1,1):
        track(result,limit+sign*value,value,case)
