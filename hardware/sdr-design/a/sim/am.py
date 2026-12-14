# AM rejection: doubly terminated 3rd/5th order Chebyshev 0.5 dB high-pass, fc 5.8 MHz, L +-5 %, C +-2 %
import itertools, math
R=50; fc=5.8e6; w=2*math.pi*fc
g={3:[1.5963,1.0967,1.5963],5:[1.7058,1.2296,2.5408,1.2296,1.7058]}
def gain(f,parts):
    s=2j*math.pi*f; A,B,C,D=1,0,0,1
    for kind,v in parts:
        if kind=='C': m=(1,1/(s*v),0,1)
        else: m=(1,0,1/(s*v),1)
        A,B,C,D=A*m[0]+B*m[2],A*m[1]+B*m[3],C*m[0]+D*m[2],C*m[1]+D*m[3]
    return abs(2/(A+B/R+C*R+D))
for n in (3,5):
    base=[('C',1/(R*w*x)) if i%2==0 else ('L',R/(w*x)) for i,x in enumerate(g[n])]
    worst=1e9
    for sg in itertools.product((-1,1),repeat=n):
        p=[(k,v*(1+s*(0.02 if k=='C' else 0.05))) for (k,v),s in zip(base,sg)]
        car=min(gain(f,p) for f in (6.765e6,13.56e6))
        rej=min(20*math.log10(gain(6.765e6,p)/gain(f,p)) for f in (0.53e6,0.75e6,1e6,1.35e6,1.705e6))
        worst=min(worst,rej)
    print(n,"worst AM rejection re 6.765 MHz: %.1f dB"%worst)
