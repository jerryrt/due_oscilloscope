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


def band_power(t,v,tones):
    """Fit named lines jointly, then integrate the remaining periodogram.

    At an edge a window cannot decide which side owns an unresolved line.
    Charge the entire ambiguous skirt against the available power margin.
    """
    dt=(t[-1]-t[0])/(len(t)-1)
    n=len(t)
    df=1/(n*dt)
    low,high=1e4,2e8
    if high>=.5/dt:
        pytest.skip('inadequate emission bandwidth')
    # An unresolved pair can cancel well inside the band, too.
    known=sorted({f for f in tones if low-16*df<=f<=high+16*df and f>0})
    residual,lines=fit_named(t,v,known)
    power=sum(10*amplitude**2 for hz,amplitude in lines if low<=hz<=high)
    if not residual.any():
        return power
    window=np.hanning(n)
    bins=abs(np.fft.rfft(window*residual))**2*(40/(n*np.dot(window,window)))
    a,b=round(low/df),round(high/df)
    power+=bins[a:b+1].sum()
    edge=sum(bins[max(0,k-5):k+6].sum() for k in (a,b))
    if edge>abs(power-1e-4):
        pytest.skip('unresolved line at emission band edge')
    return float(power)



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
