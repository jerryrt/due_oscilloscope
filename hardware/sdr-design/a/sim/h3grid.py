# TX-3 over the whole carrier range, frequency domain: switch-timing harmonics x filter, sampled corners.
# Ignores switch overlap and the diode clamps; the transient runs (txb.py, txc.py) carry those.
exec(open("sim/fcorn.py").read().split('if __name__')[0])
import cmath, math, random
def src(fc,rnd):
    T=1e9/fc; u=lambda a,b:rnd.choice((a,b))
    d0,d1,sk=u(.45,.55),u(.45,.55),u(-.5,.5)
    ed=[0,T/4+sk,d0*T,T/4+sk+d1*T,T]
    ten=[u(1,4) for _ in range(4)]; td=[u(1,5.5) for _ in range(4)]
    w=[(ed[p]+ten[p],ed[p+1]+td[p]) for p in range(4)]
    def c(n,s): return abs(sum(1j**(s*p)*(cmath.exp(-2j*math.pi*n*a/T)-cmath.exp(-2j*math.pi*n*b/T)) for p,(a,b) in enumerate(w)))/(2*math.pi*n)
    s1=max((1,-1),key=lambda s:c(1,s))
    return T,c,s1
def worst(name,fc,N=400):
    rnd=random.Random(2); p=F[name]; res=(-999,0)
    for i in range(N):
        T,c,s1=src(fc,rnd); d=draw(rnd,p); ref=c(1,s1); g1=level(fc,fc,d)
        for n in range(2,int(200e6/fc)+1):
            r=20*math.log10(max(c(n,1),c(n,-1))/ref+1e-12)+level(n*fc,fc,d)-g1
            if r>res[0]: res=(r,n)
    return res
if __name__=="__main__":
    from multiprocessing import Pool
    J=[("BASE",f*1e6) for f in (6.765,7.0,7.3,7.6,8.0)]+[("LOW",f*1e6) for f in (6.765,7.3,8,9,10,11,12,13.56,14.35)]+[("HIGH",f*1e6) for f in (13.56,16,18,21,24,27,29.7)]
    with Pool(4) as pool:
        for j,r in zip(J,pool.starmap(worst,J)): print(j[0],j[1]/1e6,"worst %.1f dBc (n=%d)"%r,flush=True)
