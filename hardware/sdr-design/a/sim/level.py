# TX-1: output level at the timing corners of largest and smallest fundamental, with best/worst pass-band loss.
exec(open("sim/full.py").read().rsplit('if __name__',1)[0])
def fundcorners(fc):
    T=1e9/fc; lo=hi=None
    for d in itertools.product(D,repeat=4):
      for e in itertools.product(EN,repeat=4):
        for f in itertools.product(DIS,repeat=4):
            on=[(k*T/4+d[k]+e[k])/T for k in range(4)]; off=[((k+1)*T/4+d[(k+1)%4]+f[k])/T for k in range(4)]
            u=abs(sum((1j)**k*(cmath.exp(-2j*math.pi*a)-cmath.exp(-2j*math.pi*b)) for k,(a,b) in enumerate(zip(on,off))))
            if lo is None or u<lo[0]: lo=(u,d,e,f)
            if hi is None or u>hi[0]: hi=(u,d,e,f)
    return lo,hi
def lc(p,fc,pick):
    return pick((( [v*(1+0.05*s) for v,s in zip(p,sg)]) for sg in itertools.product((-1,1),repeat=10)), key=lambda q:gain(fc,q))
def job(fc):
    name,fb=USE[fc]; p=F["560_"+name][1]; lo,hi=fundcorners(fc); out=[]
    for tag,c,pick,ron in (("min",lo,min,15),("max",hi,max,5)):
        r=sim(f"lv_{name}_{tag}",fc,fb,lc(p,fc,pick),c[1],c[2],c[3],ron)
        out.append(f"{fc/1e6} {tag}: {r['sig_dBm']:.2f} dBm (drive 0.85 V), H2 {r['H2']:.1f}, worst {r['worst'][0]:.1f} dBc")
    return "\n".join(out)
if __name__=="__main__":
    from multiprocessing import Pool
    with Pool(3) as pool:
        for o in pool.map(job,list(USE)): print(o,flush=True)
