# TX-1: frequency-domain level at the port (switch timing x filter), nominal and sampled corners
exec(open("sim/h3grid.py").read().split('def worst')[0])
import math, random, cmath
A=1.73*0.689*0.8
def lev(name,fc,T,c1,d): return 20*math.log10(A*c1*10**(level(fc,fc,d)/20)*50/(2*d[3])/math.sqrt(2)/math.sqrt(50)/math.sqrt(1e-3))
def nom(name,fc):
    T=1e9/fc; ed=[0,T/4,T/2,3*T/4,T]; w=[(ed[p]+2.5,ed[p+1]+3) for p in range(4)]
    c=max(abs(sum(1j**(s*p)*(cmath.exp(-2j*math.pi*a/T)-cmath.exp(-2j*math.pi*b/T)) for p,(a,b) in enumerate(w)))/(2*math.pi) for s in (1,-1))
    return lev(name,fc,T,c,draw(random.Random(0),F[name],False))
for name,fc in (("BASE",6.765e6),("LOW",13.56e6),("HIGH",29.7e6)):
    rnd=random.Random(3); v=[]
    for i in range(6000):
        T,c,s1=src(fc,rnd); v.append(lev(name,fc,T,c(1,s1),draw(rnd,F[name])))
    print("TX-1 %s %g: nominal %.2f dBm, sampled corners %.2f .. %.2f dBm"%(name,fc/1e6,nom(name,fc),min(v),max(v)))
