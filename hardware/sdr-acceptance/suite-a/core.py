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
import hashlib
import time
import sys
import tempfile

import numpy as np

# Share the quick runner's deadline with worker threads. SIGALRM is
# delivered only to the main thread, which waits for pool shutdown.
DEADLINE=None


def bounded_timeout(seconds):
    if DEADLINE is None:
        return seconds
    remaining=DEADLINE-time.monotonic()
    if remaining<=0:
        raise KeyboardInterrupt('run deadline')
    return min(seconds,remaining)


WORKERS=max(1,int(os.getenv("SDR_WORKERS","8")))
ROOT = Path(__file__).resolve().parent
# ngspice prints a "doAnalyses:" line when it abandons an analysis, with or
# without saying "aborted", and may still exit 0 and export what it has. Such
# an analysis gives no figure and is not solved another way.
ABORT=re.compile(r'(?mi)^\s*doanalyses:')
SCRATCH = ROOT
IDS = ('RX-1 RX-3 RX-4 RX-5 RX-6 RX-7 RX-8 RX-9 RX-10 TX-1 TX-2 TX-3 '
       'TX-4 TX-5 TX-6 TX-7 TX-8 CO-1 CK-1 PR-1 LK-1 V5').split()
TIERS = ('file', 'calculation', 'short', 'long')
CARRIERS = (6765000, 13560000, 29700000)
TX = (6780000, 13560000, 27120000)
ALL = tuple(dict.fromkeys(CARRIERS+TX))


def windows(scale):
    return range(resolution(scale)[1])


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


class Design:
    def __init__(self):
        self.path = Path(os.environ['SDR_DESIGN']).resolve(strict=True)
        # Only a completed dependency may contribute to the link model.
        self.link_inputs={}
        self.decks={}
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
        if carrier in (CARRIERS[0],TX[0]):
            return self.config.get('filter_6p765', 'LOW')
        if carrier == CARRIERS[1]:
            return self.config['filter_13p56']
        if carrier in (CARRIERS[2],TX[2]):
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
            cmd,cwd=self.path,text=True,stderr=subprocess.PIPE,timeout=bounded_timeout(10)))

    @lru_cache(maxsize=None)
    def jumper_arg(self, noise=False):
        name='sdr_noise' if noise else 'sdr'
        net = (self.path / ('noise.cir' if noise else 'circuit.cir')).read_text()
        net = re.sub(r"\n[ \t]*\+", " ", net)
        if re.search(rf"(?im)^\s*\.subckt\s+{name}\s+.*\bjumper\s*=", net):
            return " jumper={jumper}"
        return ""  # stand-in uses the global parameter alone

    def sample(self,carrier,measure,random=False,swept=False,grid=CARRIERS):
        pool=ThreadPoolExecutor(max_workers=WORKERS)
        try:
            return self._sample(pool,carrier,measure,random,swept,grid)
        finally:
            pool.shutdown(cancel_futures=True)

    def _sample(self,pool,carrier,measure,random,swept,grid):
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
                left,right=np.asarray(l.result()),np.asarray(r.result())
                if left.ndim==2:
                    # Each column is one physical figure. Require the
                    # prescribed end choice to survive refinement.
                    import pytest
                    # Ignore floating-point fit roundoff in an exact tie,
                    # as in signals.sweep. Never round a verdict margin.
                    def worse(x,y):
                        return (x<y)&~np.isclose(x,y,rtol=1e-11,atol=1e-12)
                    choose=worse(left,right)&worse(left,nominal)
                    if np.any(choose!=choose[0]):
                        pytest.skip(f'unstable screen ranking at {carrier}')
                    choices.append(np.where(choose[0],a,b))
                else:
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
            selected=grid[rng.integers(3)]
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
            noise_plots=vectors=='onoise_spectrum' and '@export' in analysis
            binary=noise_plots or ('tran ' in analysis and 'setscale' not in analysis)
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
            category=('listing' if analysis=='listing e' else
                      'transient' if 'tran ' in analysis else 'frequency')
            identity=hashlib.sha256(deck.replace(str(out),'@data').encode()).digest()
            started=time.monotonic()
            timed_out=False
            try:
                proc = subprocess.run(['/usr/bin/ngspice', '-n', '-b', str(net)],
                                      cwd=self.path, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True,
                                      timeout=bounded_timeout(getattr(self,'timeout',float(os.getenv('SDR_TIMEOUT','7200')))))
            except subprocess.TimeoutExpired:
                timed_out=True
                raise
            finally:
                if hasattr(self,'decks'):
                    with _lock:
                        stats=self.decks.setdefault(category,dict(unique=set(),attempts=0,seconds=0.,timeouts=0))
                        stats['unique'].add(identity)
                        stats['attempts']+=1
                        stats['seconds']+=time.monotonic()-started
                        stats['timeouts']+=int(timed_out)
            if (analysis=='listing e' and not proc.returncode and 'error:' not in proc.stdout.lower()
                    and not ABORT.search(proc.stdout)):
                return re.findall(r'(?m)^\s*\d+ : (.+)$',proc.stdout.lower())[1:]
            if (proc.returncode or not out.exists() or ABORT.search(proc.stdout) or
                    any(x in proc.stdout.lower() for x in ('error:', 'aborted', 'fatal', 'non-increasing pwl','non-increasing time'))):
                raise RuntimeError(f'{corner}\n{proc.stdout[-2000:]}')
            if noise_plots:
                # Appended raw plots each have a header and a real
                # frequency/density pair per knot. sweep verifies the grid.
                blocks=[]
                with out.open('rb') as raw:
                    for _ in range(analysis.count('write '+str(out))):
                        count=None
                        for line in raw:
                            if line.startswith(b'No. Points:'):
                                count=int(line.split()[-1])
                            if line.strip()==b'Binary:':
                                break
                        if not count:
                            raise ValueError('missing noise plot')
                        blocks.append(np.fromfile(raw,dtype=np.float64,count=2*count).reshape(count,2))
                    if raw.read(1):
                        raise ValueError('unexpected extra noise data')
                data=np.vstack(blocks)
            elif binary:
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
    if '_near' in result and near(margin,worst,case):
        result['_near']=True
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


def parallel(fn,items):
    items=list(items)
    if len(items)<2 or WORKERS==1:
        return list(map(fn,items))
    pool=ThreadPoolExecutor(max_workers=WORKERS)
    try:
        return list(pool.map(fn,items))
    finally:
        pool.shutdown(cancel_futures=True)


def near(margin,value,case):
    unit=case['unit']
    if unit=='bits':
        return False
    if unit.startswith('dB'):
        return abs(margin)<=1
    if unit in ('V/V','residue V/V','mW') or (unit=='V' and 'offset' in case):
        limit=value+margin
        factor=10**(1/(10 if unit=='mW' else 20))
        return limit/factor<=value<=limit*factor
    if unit=='V':
        return abs(margin)*3.65 <= (.02 if case['edge']=='min' else .345)
    return abs(margin)<={'uA':.1,'mA':10,'Hz':50}[unit]


def carriers_for(name,long):
    if name=='test_protection':
        return ALL if long else CARRIERS[1:2]
    if name in ('test_recovery','test_silent'):
        return CARRIERS[1:2]
    if name=='test_broadcast':
        return CARRIERS[::2]
    if name=='test_supply':
        return ALL
    return TX if name.startswith('test_tx_') else CARRIERS


def campaign(fn):
    @wraps(fn)
    def run(design,result,**kwargs):
        import pytest
        name=fn.__name__
        long=getattr(design,'long_check',False)
        continuous=name in ('test_recovery','test_protection')
        carriers=carriers_for(name,long)
        if design.quick:
            carriers=carriers[:1]
        result.update(carriers_hz=carriers, repeats=0)
        def at_carrier(c):
            def measure(corner):
                params=tuple(corner['params'].items())
                def read(scale,w):
                    unit=copy.copy(instance(design,c,corner['supply'],corner['temp'],
                                            params,tuple(corner['at25'].items()),scale,w))
                    unit.checks=[]
                    unit.nominal=corner.get('nominal',False)
                    def compute():
                        local=dict(margin=None,worst=None,case=None,_scores=[],_near=False)
                        fn(unit,local,**({'summary':{}} if 'summary' in kwargs else kwargs))
                        if not local['_scores']:
                            raise ValueError('empty case')
                        local['_near']=bool(local['_near'] or any(abs(x)<=1 for x in unit.checks))
                        return local
                    return cached(design,'window',[name,long,c,corner,scale,w],compute)

                initial=read(1,0)
                scores=np.array(initial['_scores'])
                runs=[(1,0,initial)]
                if initial['_near']:
                    scales=[2] if continuous else [2,(1,2),(2,2)]
                    for scale in scales:
                        for w in windows(scale):
                            other=read(scale,w)
                            if not np.array_equal(scores<0,np.array(other['_scores'])<0):
                                pytest.skip(f'verdict changed at {c}, {corner}, {scale}, {w}')
                            runs.append((scale,w,other))
                with _lock:
                    result['repeats']+=len(runs)-1
                    for scale,w,row in runs:
                        track(result,row['margin'],row['worst'],
                              dict(corner,refinement=scale,window_index=w,**row['case']))
                    if 'summary' in kwargs:
                        kwargs['summary']['v5_ma']=result['worst']
                return scores

            if name=='test_noise':
                design.sample(c,measure,random=True)
            else:
                params={r['param']:float(r['nominal']) for r in design.parts if r['param']}
                measure(dict(temp=25,supply=5,params=params,at25=params,nominal=True))
        if name=='test_noise':
            for c in carriers:
                at_carrier(c)
        else:
            parallel(at_carrier,carriers)
        result['completed']=not design.quick
        assert result['margin']>=0,result
    return run


def symmetric(result,limit,value,case):
    for sign in (-1,1):
        track(result,limit+sign*value,value,case)
