# Worst-case harmonic content of the commutator itself (no filter), corners of datasheet timing.
import cmath, itertools, math
D=(1,5.2); EN=(1,4); DIS=(1,5.5)
def src(fc):
    T=1e9/fc
    def W(n,on,off):
        return [(cmath.exp(-2j*math.pi*n*a/T)-cmath.exp(-2j*math.pi*n*b/T))/(2j*math.pi*n) for a,b in zip(on,off)]
    ph={s:[cmath.exp(1j*s*k*math.pi/2) for k in range(4)] for s in (1,-1)}
    worst={n:-999 for n in range(2,7)}; fmin=1e9; fmax=-1e9
    for d in itertools.product(D,repeat=4):
      for e in itertools.product(EN,repeat=4):
        for f in itertools.product(DIS,repeat=4):
            on=[k*T/4+d[k]+e[k] for k in range(4)]
            off=[(k+1)*T/4+d[(k+1)%4]+f[k] for k in range(4)]
            w1=W(1,on,off); w1m=W(-1,on,off)
            fund=abs(sum(p*w for p,w in zip(ph[-1],w1m)))  # wanted line at +fc+df
            fund=max(fund,abs(sum(p*w for p,w in zip(ph[1],w1))))
            fmin=min(fmin,fund); fmax=max(fmax,fund)
            for n in worst:
                wn=W(n,on,off)
                h=max(abs(sum(p*w for p,w in zip(ph[s],wn))) for s in (1,-1))
                worst[n]=max(worst[n],20*math.log10(h/fund+1e-12))
    return worst, 20*math.log10(fmin/(math.sqrt(2)/math.pi*2)), 20*math.log10(fmax/(math.sqrt(2)/math.pi*2))
for fc in (6.765e6,13.56e6,29.7e6):
    w,a,b=src(fc)
    print(fc/1e6, {n:round(v,1) for n,v in w.items()}, "fund spread %.1f %.1f dB"%(a,b))
