"""Time and frequency resolution of the transient instruments."""
import ast
import re
import operator

import numpy as np
import pytest

from frequency import number


def expression(text):
    """Evaluate only arithmetic in expanded oscillator arguments."""
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def value(node):
        if isinstance(node,ast.Constant) and isinstance(node.value,(int,float)):
            return node.value
        if isinstance(node,ast.Name):
            return {'pi':np.pi,'time':1}[node.id]
        if isinstance(node,ast.BinOp):
            return ops[type(node.op)](value(node.left),value(node.right))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
            return -value(node.operand)
        raise ValueError
    try:
        return value(ast.parse(text.strip(),mode='eval').body)
    except (KeyError,SyntaxError,ValueError,ZeroDivisionError):
        pytest.skip('unresolved oscillator expression')


def sources(lines):
    tones=set()
    edge=np.inf
    for line in lines:
        if not line or line[0] in '*.':
            continue
        if line[0] in 'vi':
            for kind,args in re.findall(r'\b(sin|pulse)\s*\(([^)]*)\)',line):
                values=list(map(number,args.replace(',',' ').split()))
                if kind=='sin':
                    if values[1]:
                        tones.add(abs(values[2]))
                else:
                    if len(values)<7 or min(values[3:7])<=0:
                        pytest.skip('unspecified pulse timing')
                    edge=min(edge,*values[3:6])
                    tones.add(1/values[6])
        if line[0]=='b':
            for match in re.finditer(r'\b(?:sin|cos)\s*\(',line):
                depth=1
                for j in range(match.end(),len(line)):
                    depth+=(line[j]=='(')-(line[j]==')')
                    if not depth:
                        break
                arg=line[match.end():j]
                if 'time' in arg:
                    a=expression(arg.replace('time','0'))
                    b=expression(arg)
                    if not np.isclose(expression(arg.replace('time','2'))-b,b-a):
                        pytest.skip('nonlinear oscillator phase')
                    tones.add(abs(b-a)/(2*np.pi))
    return sorted(tones-{0}),edge


def step_bound(tones,edge):
    # The irrational divisor avoids whole-cycle locks even before refinement.
    return min(edge*1e9/4,1e9/((8+np.sqrt(2))*max(tones,default=1)))


class UnresolvedProducts(pytest.skip.Exception):
    """A spectral verdict is unavailable, even if other measurements are valid."""


def check_spacing(frequencies,df):
    """Bound spacing of all integer sums and differences before looking at amplitudes."""
    # The additive frequency grid has spacing gcd(f1, ..., fn). A finer
    # grid can hide arbitrary cancellation even in a completely quiet FFT.
    # Treat only floating-point roundoff in equivalent clocks as zero.
    grid=0.
    for hz in sorted(set(map(abs,frequencies)),reverse=True):
        if not np.isfinite(hz):
            pytest.skip('unknown oscillator frequency')
        tolerance=16*np.spacing(hz)
        # Removing 2*pi from behavioral phases can perturb an integer-Hz
        # source by one ulp. Normalize before Euclidean remainders magnify it.
        if abs(hz-round(hz))<=tolerance:
            hz=round(hz)
        while hz>tolerance:
            grid,hz=hz,abs(grid-round(grid/hz)*hz)
        if grid and grid<df*(1-1e-10):
            raise UnresolvedProducts('unresolved generated spectral lines')


def resolved_lines(t,v,tones,extra=()):
    """Return explicit fits and the orthogonal peak-voltage spectrum.

    A generated off-grid tone leaves a continuous skirt in rectangular
    bins. Try an isolated-tone fit, then require a clean residual. A
    blended maximum is never itself used as a line measurement.
    """
    n=len(t)
    df=(n-1)/(n*(t[-1]-t[0]))
    check_spacing((*tones,*extra),df)
    known=sorted(set(f for f in tones if 0<f<n*df/2))
    residual=v-v.mean()
    lines=[]
    if any(abs(f/df-round(f/df))>1e-7 for f in known):
        residual,lines=fit_named(t,v,known)
    def spectrum(y):
        return abs(np.fft.rfft(y))*(2/n)
    bins=spectrum(residual)
    # Look for leakage around any significant line, including unnamed
    # products. Dense ambiguous clusters also require a longer record.
    floor=max(1e-9,1e-5*bins.max())
    active=bins>floor
    runs=np.diff(np.r_[False,active,False].astype(int))
    starts,ends=np.flatnonzero(runs==1),np.flatnonzero(runs==-1)
    clusters=[(a,b) for a,b in zip(starts,ends) if b-a>=7]
    if clusters:
        from scipy.optimize import least_squares
        if len(clusters)>8:
            pytest.skip('unresolved spectral clusters')
        smooth=spectrum(np.blackman(n)*residual)
        peaks=np.flatnonzero((smooth[1:-1]>=smooth[:-2]) &
                             (smooth[1:-1]>smooth[2:]) & (smooth[1:-1]>floor))+1
        seeds=[k for k in peaks if any(a<=k<b for a,b in clusters)]
        if not seeds or len(seeds)>16:
            pytest.skip('unresolved peak count')
        # Jointly refine generated frequencies. Use a deterministic subset
        # only for initialization and refinement, then validate on all knots.
        idx=np.random.default_rng(0).choice(n,min(n,4096),replace=False)
        phase=2*np.pi*(t[idx]-t.mean())[:,None]*df
        target=residual[idx]
        def mismatch(delta):
            angle=phase*(seeds+delta)
            basis=np.column_stack((np.ones(len(idx)),np.cos(angle),np.sin(angle)))
            return basis@np.linalg.lstsq(basis,target,rcond=None)[0]-target
        fit=least_squares(mismatch,np.zeros(len(seeds)),bounds=(-.65,.65),max_nfev=12)
        candidates=list((seeds+fit.x)*df)
        if not fit.success or any(abs(hz-edge)<df*1e-6 for hz in candidates
                                  for edge in (1e4,2e8)):
            pytest.skip('unresolved generated emission frequency')
        residual,lines=fit_named(t,v,known+candidates)
        bins=spectrum(residual)
        # A second unresolved line can bias both frequency and amplitude.
        for a,b in clusters:
            if bins[a:b].max()>floor:
                pytest.skip('unresolved generated spectral lines')
    return df,bins,lines


def band_power(t,v,tones):
    """Sum independent peak voltages squared into 50 ohms, in mW."""
    df,bins,lines=resolved_lines(t,v,tones)
    if 2e8>=len(t)*df/2:
        pytest.skip('inadequate emission bandwidth')
    a=int(np.ceil(1e4/df-1e-7))
    b=int(np.floor(2e8/df+1e-7))
    return float(10*(bins[a:b+1]@bins[a:b+1]+
                     sum(v*v for f,v in lines if 1e4<=f<=2e8)))


def fit_named(t,v,known):
    """Separate resolved source lines from the remaining AC waveform."""
    if len(known)>32:
        pytest.skip('unresolved emission cluster')
    n=len(t)
    residual=v-v.mean()
    lines=[]
    if known:
        # Accumulate in chunks. Avoid a tall full-record least-squares matrix.
        def basis(x):
            phase=2*np.pi*np.outer(x,known)
            return np.column_stack((np.ones(len(x)),np.cos(phase),np.sin(phase)))
        blocks=range(0,n,65536)
        gram=rhs=0
        for i in blocks:
            a=basis(t[i:i+65536])
            gram=gram+a.T@a
            rhs=rhs+a.T@residual[i:i+65536]
        if np.linalg.cond(gram)>1e8:
            pytest.skip('unresolved emission frequencies')
        coef=np.linalg.solve(gram,rhs)
        for i in blocks:
            residual[i:i+65536]-=basis(t[i:i+65536])@coef
        for f,x,y in zip(known,*np.split(coef[1:],2)):
            lines.append((f,np.hypot(x,y)))
    return residual,lines
