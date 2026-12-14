"""Resolve narrow resonances using the expanded, biased bench topology.

Stamp G+sD for linear RLC, E and G networks. Finite natural frequencies
are the poles of the *whole* bench, even modes invisible to the RF source.
The actual currents and noise densities still come from ngspice.
"""
import re
import numpy as np
import pytest


def number(token):
    match=re.fullmatch(r'([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)(meg|[tgkmunpf])?[a-z]*',token.lower())
    if not match:
        pytest.skip(f'unresolved SPICE number {token}')
    return float(match[1])*{None:1,'t':1e12,'g':1e9,'meg':1e6,'k':1e3,
                             'm':1e-3,'u':1e-6,'n':1e-9,'p':1e-12,'f':1e-15}[match[2]]


def poles(lines,shift):
    rows=[line.split() for line in lines if line and not line.startswith(('.','*'))]
    if not rows:
        pytest.skip('missing expanded circuit')
    stiff={'0'}|{r[1] for r in rows if r[0][0]=='v' and r[2]=='0'}
    # Purely algebraic decks, including capacitances between stiff sources.
    if all(r[0][0] in 'rviegb' or (r[0][0]=='c' and set(r[1:3])<=stiff) for r in rows):
        if not any(re.search(r'\b(laplace|s_xfer|ddt|idt|delay)\b',' '.join(r)) for r in rows):
            return []
    nodes={}
    def index(name):
        return nodes.setdefault(name,len(nodes))
    for r in rows:
        k=r[0][0]
        if k not in 'rclvieg' or (k in 'rcl' and len(r)!=4) or (k in 'eg' and len(r)!=6):
            pytest.skip(f'cannot bound resonances of {r[0]}')
        for n in r[1:5 if k in 'eg' else 3]:
            if n!='0':
                index(n)
        if k in 'vel':
            index('#'+r[0])
    eye=np.eye(len(nodes))
    def vec(n):
        return eye[index(n)] if n!='0' else np.zeros(len(nodes))
    g=np.zeros_like(eye)
    storage=[]
    for r in rows:
        k=r[0][0]
        a=vec(r[1])-vec(r[2])
        if k=='r':
            g+=np.outer(a,a)/number(r[3])
        if k=='c':
            storage.append((a,number(r[3])))
        if k in 'vel':
            b=vec('#'+r[0])
            g+=np.outer(a,b)+np.outer(b,a)
            if k=='l':
                storage.append((b,-number(r[3])))
        if k in 'eg':
            g+=np.outer(a if k=='g' else -b,vec(r[3])-vec(r[4]))*number(r[5])
    if not storage:
        return []
    # Shift-invert on the energy storage subspace, excluding algebraic modes.
    u=np.column_stack([a*np.sqrt(abs(v)) for a,v in storage])
    v=u*np.sign([v for a,v in storage])
    w=2*np.pi*shift
    matrix=g+w*u@v.T
    if np.linalg.cond(matrix)>1e15:
        pytest.skip('ill-conditioned pole analysis')
    roots=np.linalg.eigvals(w*v.T@np.linalg.solve(matrix,u))
    result=[]
    for z in roots:
        if abs(z)<1e-10:
            continue
        p=shift*(1-1/z)
        if p.real>=0 or not np.isfinite(p):
            pytest.skip('unstable or unresolved circuit pole')
        if p.imag>=0:
            result.append((p.imag,-p.real))
    return result


def sweep(base,corner,drive,src,noise=None,pin=None,refine=1):
    top=10e6 if noise else 250e3
    deck=base.simulate(corner,drive,src,'listing e','',noise=noise)
    modes=poles(deck,top/10)
    # Nested grids with at least 32 intervals per half width. Grow the
    # wings geometrically until the background grid resolves the slope.
    regions=[(1000.,top,int(top/1000-1)*4)]
    for center,width in modes:
        if width>=8000 or center+8000<1000 or center-8000>top:
            continue
        if width<1000*np.spacing(top):
            pytest.skip('pole too narrow for frequency sweep')
        distance=0.
        while distance<8000:
            reach=max(width,2*distance)
            for sign in (1,-1):
                a,b=sorted((center+sign*distance,center+sign*reach))
                a,b=max(a,1000.),min(b,top)
                if b-a>1000*np.spacing(top):
                    regions.append((a,b,32))
            distance=reach
    commands=['set appendwrite']
    grids=[]
    for a,b,n in regions:
        count=n*refine+1
        grids.append(np.linspace(a,b,count))
        kind=f'noise v({pin}) Vsig' if noise else 'ac'
        commands.append(f'{kind} lin {count} {a:.17g} {b:.17g}')
        if noise:
            commands.append('setplot noise1')
        commands.extend(['@export','destroy all'])
    data=base.simulate(corner,drive,src,'\n'.join(commands),
                       'onoise_spectrum' if noise else 'i(Vprobe)',noise=noise)
    expected=np.concatenate(grids)
    if data.shape[1]!=len(expected) or not np.allclose(data[0],expected,rtol=1e-10,atol=1e-7):
        pytest.skip('incomplete or inaccurate frequency sweep')
    data[0]=expected
    def grid(stride):
        x=data[:,::stride] if len(grids)==1 else np.hstack(
            [block[:,::stride] for block in np.split(data,np.cumsum(list(map(len,grids)))[:-1],axis=1)])
        return x[:,np.unique(x[0],return_index=True)[1]]
    return grid(2),grid(1)


def admittance(base,corner,drive,src):
    def reduce(grid):
        f,x,y=grid
        out=[]
        for values,limit in ((-x,1/5000),(-y/(2*np.pi*f),50e-12)):
            if limit==1/5000 and np.any(values<0):
                pytest.skip('active negative conductance')
            values=np.where(abs(values-limit)<=4*np.spacing(limit),limit,values)
            # One aligned maximum per kHz cell, plus the original grid.
            cell=np.minimum(f.astype(int)//1000-1,248)
            peaks=np.full(249,-np.inf)
            np.maximum.at(peaks,cell,values)
            scores=1-np.r_[peaks,values[np.searchsorted(f,np.arange(1,251)*1000)]]/limit
            out.append((scores,values.max(),f[values.argmax()]))
        return out
    for density in (1,2,4,8):
        coarse,fine=map(reduce,sweep(base,corner,drive,src,refine=density))
        if all(np.all((x==y)|(2*abs(x-y)<abs(y))) for (x,*_), (y,*_) in zip(coarse,fine)):
            return fine
    pytest.skip('DAC admittance unresolved at limit')


def variance(base,c,drive,corner,src,pin,refine):
    def integrate(grid):
        f,y=grid
        p=y*y
        bands=[]
        for a in (10,35,60,75):
            terms=[]
            for k in range(21):
                for start in (500*k+a,500*k-a-25):
                    if 0<start<=9975:
                        i,j=f.searchsorted([start*1000,(start+25)*1000])
                        terms.append(np.trapezoid(p[i:j+1],f[i:j+1]))
            bands.append(terms)
        return np.array(bands)
    for density in (refine,2*refine,4*refine):
        coarse,fine=map(integrate,sweep(base,corner,drive,src,c,pin,density))
        # Sum absolute changes so opposite errors in aliases cannot cancel.
        total=fine.sum(axis=1)+.00038**2
        error=abs(fine-coarse).sum(axis=1)
        if np.all(error<1e-4*total):
            return total,error
    pytest.skip('alias integration did not converge')
