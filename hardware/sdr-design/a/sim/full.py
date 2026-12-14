# Transient: commutator with worst datasheet timing + worst-tolerance filter + clamp diodes; FFT of the antenna port.
import cmath, itertools, json, math, subprocess, random
exec(open("sim/filt.py").read().split('if __name__')[0])
F=json.load(open("sim/filt.json"))
D=(1,5.2); EN=(1,4); DIS=(1,5.5)
def corners(fc):
    """timing corner with the largest n-th harmonic (n=2,3), and with the smallest fundamental"""
    T=1e9/fc; best={}
    ph={s:[cmath.exp(1j*s*k*math.pi/2) for k in range(4)] for s in (1,-1)}
    for d in itertools.product(D,repeat=4):
      for e in itertools.product(EN,repeat=4):
        for f in itertools.product(DIS,repeat=4):
            on=[(k*T/4+d[k]+e[k])/T for k in range(4)]; off=[((k+1)*T/4+d[(k+1)%4]+f[k])/T for k in range(4)]
            def H(n,s): return abs(sum(p*(cmath.exp(-2j*math.pi*n*a)-cmath.exp(-2j*math.pi*n*b)) for p,a,b in zip(ph[s],on,off))/(2*math.pi*n))
            fu=max(H(1,1),H(1,-1))
            for key,val in (("H2",max(H(2,1),H(2,-1),H(-2,1),H(-2,-1))/fu),("H3",max(H(3,1),H(3,-1),H(-3,1),H(-3,-1))/fu),("low",-fu)):
                if key not in best or val>best[key][0]: best[key]=(val,d,e,f)
    best["nom"]=(0,(3,)*4,(2,)*4,(2,)*4)
    return best
def lc_corner(p,fc,n):
    best=None
    for sg in itertools.product((-1,1),repeat=10):
        q=[v*(1+0.05*s) for v,s in zip(p,sg)]
        side=min(gain(fc+x,q) for x in (-1e5,0,1e5))
        m=side-max(gain(n*fc+x,q) for x in (-3e5,0,3e5))
        if best is None or m<best[0]: best=(m,q)
    return best[1]
def sim(tag,fc,fb,q,d,e,f,ron,A=0.85,ccom=0,leg=39):
    T=1e9/fc; win=1/fb; t0=6e-6
    c=["* tx"]
    for k in range(4):
        c.append(f"B{k} b{k} 0 V=1.0+{A}*cos(2*pi*{fb}*time+{k}*pi/2)")
        on=k*T/4+d[k]+e[k]; off=(k+1)*T/4+d[(k+1)%4]+f[k]
        c.append(f"V{k} g{k} 0 PULSE(0 1 {on}n 0.1n 0.1n {off-on-0.1}n {T}n)")
        c.append(f"Rl{k} b{k} l{k} {leg}\nS{k} l{k} com g{k} 0 SW")
    c.append(f".model SW SW(VT=0.5 RON={ron} ROFF=1meg)")
    if ccom: c.append(f"Ccm com 0 {ccom}")
    def cap(n,a,b,v): c.append(f"C{n} {a} {n}x {v}\nLs{n} {n}x {b} {ESL}")
    def ind(n,a,b,v):
        r=2*math.pi*fc*v/Q
        c.append(f"L{n} {a} {n}y {v}\nR{n} {n}y {b} {r}\nCp{n} {a} {b} {SRF_C}")
    cap("a","com","n1",q[0]); ind("h","n1","0",q[1]); cap("b","n1","n2",q[2]); cap("c","n2","0",q[3])
    ind("x","n2","n3",q[4]); cap("d","n2","n3",q[5]); cap("e","n3","0",q[6])
    ind("z","n3","ant",q[7]); cap("g","n3","ant",q[8]); cap("j","ant","0",q[9])
    c.append("RL ant 0 50\nDa ant 0 DX\nDb 0 ant DX\n.model DX D(IS=4n N=1.9 CJO=4p)")
    c.append(f".tran 1n {t0+win+1e-7} {t0-1e-7} 0.4n uic")
    c.append(f".control\nrun\nwrdata sim/_{tag}.dat v(ant)\n.endc\n.end")
    open(f"sim/_{tag}.cir","w").write("\n".join(c))
    subprocess.run(["ngspice","-b",f"sim/_{tag}.cir"],capture_output=True)
    ts=[];vs=[]
    for l in open(f"sim/_{tag}.dat"):
        a=l.split(); ts.append(float(a[0])); vs.append(float(a[1]))
    N=1<<18; x=[0j]*N; j=0
    for i in range(N):
        t=t0+win*i/N
        while ts[j+1]<t: j+=1
        x[i]=complex(vs[j]+(vs[j+1]-vs[j])*(t-ts[j])/(ts[j+1]-ts[j]),0)
    # radix-2 FFT
    j=0
    for i in range(1,N):
        bit=N>>1
        while j&bit: j^=bit; bit>>=1
        j|=bit
        if i<j: x[i],x[j]=x[j],x[i]
    n=2
    while n<=N:
        w=cmath.exp(-2j*math.pi/n); h=n//2
        tw=[1]*h
        for k in range(1,h): tw[k]=tw[k-1]*w
        for s in range(0,N,n):
            for k in range(h):
                u=x[s+k]; v=x[s+k+h]*tw[k]; x[s+k]=u+v; x[s+k+h]=u-v
        n*=2
    amp=lambda b: 2*abs(x[b])/N
    nc=round(fc/fb); span=int(2e6/fb)
    sig=max(amp(nc+1),amp(nc-1))
    res={"sig_dBm":10*math.log10(sig**2/2/50*1000)}
    worst=(-999,0)
    for k in range(2,int(200e6/fc)+1):
        v,b=max((amp(b),b) for b in range(k*nc-span,k*nc+span+1) if b*fb<=200e6)
        r=20*math.log10(v/sig+1e-15)
        if k in (2,3): res[f"H{k}"]=r
        if r>worst[0]: worst=(r,b*fb/1e6)
    res["worst"]=worst
    return res
USE={6.765e6:("BASE",55e3),13.56e6:("LOW",40e3),29.7e6:("HIGH",100e3)}
def job(fc):
    name,fb=USE[fc]; p=F["560_"+name][1]; cs=corners(fc); out=[]
    for tag in ("nom","H2","H3","low"):
        _,d,e,f=cs[tag]
        q=p if tag=="nom" else lc_corner(p,fc,3 if tag=="H3" else 2)
        ron=7 if tag=="nom" else 15 if tag=="low" else 5
        r=sim(f"{name}_{tag}",fc,fb,q,d,e,f,ron)
        out.append(f"{fc/1e6} {name} {tag}: signal {r['sig_dBm']:.1f} dBm, H2 {r['H2']:.1f}, H3 {r['H3']:.1f} dBc, worst {r['worst'][0]:.1f} dBc at {r['worst'][1]:.2f} MHz  d={d} en={e} dis={f}")
    if fc==6.765e6:   # the two-filter design, for comparison
        _,d,e,f=cs["H2"]
        r=sim("cmp",fc,fb,F["560_LOW"][1],d,e,f,5)
        out.append(f"6.765 through LOW (no third filter), H2 corner: H2 {r['H2']:.1f} dBc")
    return "\n".join(out)
if __name__=="__main__":
    from multiprocessing import Pool
    with Pool(3) as pool:
        for o in pool.map(job,list(USE)): print(o,flush=True)
