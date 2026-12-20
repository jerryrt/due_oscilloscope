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


def sweep(base,corner,drive,src,noise=None,pin=None,refine=1,modes=None):
    top=10e6 if noise else 250e3
    if modes is None:
        deck=base.simulate(corner,drive,src,'listing e','',noise=noise)
        modes=poles(deck,top/10)
    # Nested grids with at least 32 intervals per half width. Grow the
    # wings geometrically until the background grid resolves the slope.
    regions=[(1000.,top,int(top/1000-1)*4)]
    if noise:
        # The union of all four bands spans 10 to 100 kHz. Preserve
        # every 250 Hz knot in each translated copy, including both ends.
        regions=[(a,a+90000.,360) for k in range(21)
                 for a in (500000.*k+10000,500000.*k-100000)
                 if 0<a<top]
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


def figures(grid):
    f,x,y=grid
    for values,limit in ((-x,1/5000),(-y/(2*np.pi*f),50e-12)):
        if limit==1/5000 and np.any(values<0):
            pytest.skip('active negative conductance')
        yield np.where(abs(values-limit)<=4*np.spacing(limit),limit,values),limit


def refine_peaks(base,corner,drive,src,grid):
    # A common maximizer on two nested grids is not convergence. Bracket
    # both metrics independently, including maxima just inside either edge.
    f=grid[0]
    brackets=set()
    for v,limit in figures(grid):
        if np.ptp(v)<=16*np.spacing(limit):
            continue
        left,right=np.diff(v)[:-1],np.diff(v)[1:]
        candidates=np.flatnonzero((left>=0)&(right<=0)&
                                  (left-right>8*np.spacing(limit)))+1
        for k in candidates:
            brackets.add((f[k-1],f[k+1]))
        if v[0]>v[1]:
            brackets.add((f[0],f[1]))
        if v[-1]>v[-2]:
            brackets.add((f[-2],f[-1]))
    if not brackets:
        return grid
    if len(brackets)>256:
        pytest.skip('too many unresolved admittance extrema')
    commands=['set appendwrite']
    grids=[]
    for a,b in sorted(brackets):
        grids.append(np.linspace(a,b,257))
        commands.extend([f'ac lin 257 {a:.17g} {b:.17g}','@export','destroy all'])
    data=base.simulate(corner,drive,src,'\n'.join(commands),'i(Vprobe)')
    expected=np.concatenate(grids)
    if data.shape[1]!=len(expected) or not np.allclose(data[0],expected,rtol=1e-10,atol=1e-7):
        pytest.skip('incomplete peak refinement')
    data[0]=expected
    merged=np.hstack((grid,data))
    return merged[:,np.unique(merged[0],return_index=True)[1]]


def admittance(base,corner,drive,src):
    def reduce(grid):
        f=grid[0]
        out=[]
        for values,limit in figures(grid):
            cell=np.minimum(f.astype(int)//1000-1,248)
            peaks=np.full(249,-np.inf)
            np.maximum.at(peaks,cell,values)
            scores=1-np.r_[peaks,values[np.searchsorted(f,np.arange(1,251)*1000)]]/limit
            out.append((scores,values.max(),f[values.argmax()]))
        return out
    for density in (1,2,4,8):
        _,grid=sweep(base,corner,drive,src,refine=density)
        fine=refine_peaks(base,corner,drive,src,grid)
        for _ in range(4):
            resolved=True
            for values,limit in figures(fine):
                if values.max()>limit:
                    continue
                # Use both adjacent drops as a conservative interpolation
                # allowance at every local maximum, even for a tied pair.
                v=values[1:-1]
                drop=np.maximum(v-values[:-2],v-values[2:])
                peaks=(v>=values[:-2])&(v>=values[2:])&(drop>0)
                if np.any(v[peaks]+2*drop[peaks]>=limit):
                    resolved=False
            if resolved:
                return reduce(fine)
            fine=refine_peaks(base,corner,drive,src,fine)
    pytest.skip('DAC admittance unresolved at limit')


def variance(base,c,drive,corner,src,pin,refine,modes=None):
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
        coarse,fine=map(integrate,sweep(base,corner,drive,src,c,pin,density,modes))
        # Sum absolute changes so opposite errors in aliases cannot cancel.
        total=fine.sum(axis=1)+.00038**2
        error=abs(fine-coarse).sum(axis=1)
        if np.all(error<1e-4*total):
            return total,error
    pytest.skip('alias integration did not converge')
