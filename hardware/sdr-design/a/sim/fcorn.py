# Sampled tolerance analysis of the three filters, per physical part, as in delivery/parts.csv
import json, math, random, itertools
F=json.load(open("sim/filt2.json"))
BASIC=[10,22,47,100,220,330]; COMBO={}
for n in (1,2,3):
    for c in itertools.combinations_with_replacement(BASIC,n): COMBO.setdefault(sum(c),c)
def draw(rnd,p,worst=True):
    u=(lambda lo,hi: rnd.choice((lo,hi))) if worst else (lambda lo,hi:(lo+hi)/2)
    caps={k:[c*1e-12*u(.95,1.05) for c in COMBO[int(round(p[k]*1e12))]] for k in (0,2,3,5,6,8,9)}
    ind={}
    for k in (1,4,7):
        m=p[k]/560e-9; n=2 if abs(m-.5)<1e-6 else int(round(m))
        ind[k]=(m<1,[(560e-9*u(.95,1.05),u(.9,1.9),u(23,60)) for _ in range(n)])
    return caps,ind,u(15e-12,22e-12)+u(15e-12,22e-12),43*u(.99,1.01)+u(5,15)
def level(f,fc,d):
    caps,ind,cio,R=d; w=2*math.pi*f
    cz=lambda k:1/sum(1/(1/(1j*w*c)+1j*w*.8e-9) for c in caps[k])
    def lz(k):
        par,l=ind[k]; z=[1/(1/complex(r+2*math.pi*fc*L/q,w*L)+1j*w*.3e-12) for L,r,q in l]
        return 1/sum(1/x for x in z) if par else sum(z)
    V=1; I=1/R+1j*w*cio
    def ser(z):
        nonlocal V; V=V+I*z
    def sh(y):
        nonlocal I; I=I+V*y
    ser(cz(0)); sh(1/lz(1)); ser(cz(2)); sh(1/cz(3)); ser(1/(1/lz(4)+1/cz(5))); sh(1/cz(6)); ser(1/(1/lz(7)+1/cz(8))); sh(1/cz(9))
    return 20*math.log10(1/abs(V+I*50)*2)
AM=[.53e6,.75e6,1e6,1.35e6,1.705e6]
if __name__=="__main__":
    rnd=random.Random(1)
    for n,cars in (("BASE",[6.765e6]),("LOW",[6.765e6,13.56e6]),("HIGH",[13.56e6,29.7e6])):
        p=F[n]
        for fc in cars:
            g=[];am=[]
            for i in range(4000):
                d=draw(rnd,p); c=level(fc,fc,d); g.append(c)
                am.append(c-max(level(f,fc,d) for f in AM))
            nom=level(fc,fc,draw(rnd,p,False))
            print(n,fc/1e6,"level re matched: nom %.2f, %.2f..%.2f dB; AM rejection min %.1f dB"%(nom,min(g),max(g),min(am)))
