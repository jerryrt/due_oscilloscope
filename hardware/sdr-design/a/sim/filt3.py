# Filters re-done: 50 ohm both ends, switch off-capacitance 41 pF at FILT, coil loss = 1.9 ohm + wL/23.
import math, random, json, itertools
from multiprocessing import Pool
BASIC=[10,22,47,100,220,330]
CAPS=sorted({sum(c)*1e-12 for n in (1,2,3) for c in itertools.combinations_with_replacement(BASIC,n)})
CIO=41e-12; L1=560e-9
def gain(f,p,fc,ci=CIO):
    w=2*math.pi*f
    def zl(L): z=complex(1.9+2*math.pi*fc*L/23, w*L); return 1/(1/z+1j*w*0.3e-12)
    def zc(C): return 1/(1j*w*C)+1j*w*0.8e-9
    A,B,C,D=1,0,0,1
    def ser(z):
        nonlocal A,B,C,D; B=A*z+B; D=C*z+D
    def sh(y):
        nonlocal A,B,C,D; A=A+B*y; C=C+D*y
    sh(1j*w*ci)
    ser(zc(p[0])); sh(1/zl(p[1])); ser(zc(p[2]))
    sh(1/zc(p[3])); ser(1/(1/zl(p[4])+1/zc(p[5]))); sh(1/zc(p[6]))
    ser(1/(1/zl(p[7])+1/zc(p[8]))); sh(1/zc(p[9]))
    return 20*math.log10(abs(2/(A+B/50+C*50+D))+1e-15)
AM=[0.53e6,0.75e6,1e6,1.35e6,1.705e6]
def lin(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
# name: (carriers that must pass, stop points (f, dB below carrier), tx centre)
SPEC={'BASE':([6.665e6,6.765e6,6.865e6,7.3e6],[(f,36) for f in lin(13.4e6,15.0e6,6)]+[(f,32) for f in lin(16e6,200e6,40)]),
 'LOW':([6.665e6,6.765e6,6.865e6,8e6,10e6,11.5e6,13.46e6,13.56e6,13.66e6,14.35e6],[(f,32) for f in lin(26.9e6,27.3e6,3)]+[(f,36) for f in lin(40.4e6,41e6,3)]+[(f,26) for f in lin(24e6,200e6,40)]),
 'HIGH':([13.56e6,18e6,21e6,25e6,29.6e6,29.7e6,29.8e6],[(f,28) for f in lin(42e6,55e6,5)]+[(f,42) for f in lin(59e6,60e6,3)]+[(f,42) for f in lin(88.8e6,89.4e6,3)]+[(f,36) for f in lin(56e6,200e6,40)])}
def score(n,p):
    pas,stop=SPEC[n]
    g=[gain(f,p,f) for f in pas]
    main={'BASE':[1],'LOW':[7],'HIGH':[5]}[n]
    gm=g[main[0]]; pen=max(0,-gm-2.5)*10
    for x in g: pen+=max(0,gm-2.5-x)*6+max(0,x-gm-1.5)*6
    ref=min(g)
    for f,d in stop: pen+=max(0,gain(f,p,main and pas[main[0]])-(ref-d))*0.3
    for f in AM: pen+=max(0,gain(f,p,pas[main[0]])-(ref-36))
    return pen
def design(a):
    n,seed=a; rnd=random.Random(seed)
    f0={'BASE':7.5e6,'LOW':13e6,'HIGH':27e6}[n]
    near=lambda x:min(range(len(CAPS)),key=lambda i:abs(CAPS[i]-x))
    C0=1/(2*math.pi*f0*50); Ch=1/(2*math.pi*{'BASE':5.5e6,'LOW':6e6,'HIGH':11e6}[n]*70)
    idx={0:near(Ch),2:near(Ch),3:near(C0),5:near(C0/5),6:near(1.6*C0),8:near(C0/3),9:near(C0)}
    lm={1:1,4:{'BASE':2,'LOW':1,'HIGH':.5}[n],7:{'BASE':2,'LOW':1,'HIGH':.5}[n]}
    if n=='BASE': lm[1]=2
    mk=lambda:[L1*lm[k] if k in lm else CAPS[idx[k]] for k in range(10)]
    best=score(n,mk())
    for it in range(3500):
        old=(dict(idx),dict(lm))
        for _ in range(rnd.choice((1,1,2,3))):
            if rnd.random()<0.1: lm[rnd.choice((1,4,7))]=rnd.choice((0.5,1,2,3))
            else:
                k=rnd.choice(list(idx)); idx[k]=min(len(CAPS)-1,max(0,idx[k]+rnd.choice((-4,-2,-1,1,2,4))))
        s=score(n,mk())
        if s<=best: best=s
        else: idx,lm=old
        if best==0: break
    return best,n,mk()
if __name__=="__main__":
    with Pool(8) as pool: res=pool.map(design,[(n,s) for n in ['LOW'] for s in range(32)])
    out=json.load(open('sim/filt2.json'))
    for n in ['LOW']:
        b=min((r for r in res if r[1]==n)); out[n]=b[2]
        pas,stop=SPEC[n]
        print(n,"pen %.1f"%b[0],["%.3g"%v for v in b[2]])
        print("  pass",{f/1e6:round(gain(f,b[2],f),1) for f in pas})
        fc={'BASE':6.765e6,'LOW':6.765e6,'HIGH':29.7e6}[n]
        print("  AM rel",round(gain(fc,b[2],fc)-max(gain(f,b[2],fc) for f in AM),1),"2f rel",round(gain(fc,b[2],fc)-gain(2*fc,b[2],fc),1),"3f rel",round(gain(fc,b[2],fc)-gain(3*fc,b[2],fc),1))
    json.dump(out,open("sim/filt2.json","w"))
