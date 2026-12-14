# Filters: HPF (C, shunt L, C) + 5th-order elliptic LPF, all inductors multiples of ONE value.
import math, random, sys, json, itertools
E24=[1.0,1.1,1.2,1.3,1.5,1.6,1.8,2.0,2.2,2.4,2.7,3.0,3.3,3.6,3.9,4.3,4.7,5.1,5.6,6.2,6.8,7.5,8.2,9.1]
BASIC=[10,22,47,100,220,330]   # pF: only these capacitor types, in parallel up to three
CAPS=sorted({sum(c)*1e-12 for n in (1,2,3) for c in itertools.combinations_with_replacement(BASIC,n)})
MULT=[0.5,1,2,3]
Q=25; SRF_C=0.5e-12; ESL=0.8e-9; R=50
def zl(f,L):
    w=2*math.pi*f; z=complex(w*L/Q, w*L); return 1/(1/z+1j*w*SRF_C)
def zc(f,C):
    w=2*math.pi*f; return 1/(1j*w*C)+1j*w*ESL
def gain(f,p):   # p = [c1,lh,c2, c3, l2,c2t, c5, l4,c4t, c7]
    A,B,Cc,D=1,0,0,1
    def ser(z):
        nonlocal A,B,Cc,D; B=A*z+B; D=Cc*z+D
    def sh(y):
        nonlocal A,B,Cc,D; A=A+B*y; Cc=Cc+D*y
    ser(zc(f,p[0])); sh(1/zl(f,p[1])); ser(zc(f,p[2]))
    sh(1/zc(f,p[3])); ser(1/(1/zl(f,p[4])+1/zc(f,p[5]))); sh(1/zc(f,p[6]))
    ser(1/(1/zl(f,p[7])+1/zc(f,p[8]))); sh(1/zc(f,p[9]))
    return 20*math.log10(abs(2/(A+B/R+Cc*R+D))+1e-15)
AM=[0.53e6,0.75e6,1e6,1.35e6,1.705e6]
def lin(a,b,n): return [a+(b-a)*i/(n-1) for i in range(n)]
SPEC={ # pass points, stop points (f, need dB below worst carrier), carrier used for RX-8
 'BASE':(lin(6.665e6,6.865e6,5), [(f,42) for f in lin(13.3e6,13.75e6,6)]+[(f,30) for f in lin(11.5e6,15.6e6,8)]+[(f,42) for f in lin(20e6,20.6e6,3)]+[(f,35) for f in lin(16e6,200e6,40)]),
 'LOW':([6.665e6,6.765e6,6.865e6,13.46e6,13.56e6,13.66e6], [(f,36) for f in lin(26.9e6,27.3e6,3)]+[(f,40) for f in lin(40.4e6,41e6,3)]+[(f,30) for f in lin(25e6,200e6,40)]),
 'HIGH':([13.46e6,13.56e6,13.66e6,29.6e6,29.7e6,29.8e6], [(f,44) for f in lin(59.2e6,59.6e6,3)]+[(f,44) for f in lin(88.8e6,89.4e6,3)]+[(f,38) for f in lin(57e6,200e6,40)]),
}
def score(name,p):
    pas,stop=SPEC[name]; g=[gain(f,p) for f in pas]; ref=min(g)
    pen=max(0,-ref-2.0)*8+max(0,(max(g)-ref)-1.0)*8
    for f,n in stop: pen+=max(0,gain(f,p)-(ref-n))*(1 if n<40 else 1)
    for f in AM: pen+=max(0,gain(f,p)-(ref-36))
    return pen
def design(name,Lu,seed,iters=6000):
    rnd=random.Random(seed)
    Ls={1:MULT,4:MULT,7:MULT}
    f0={'BASE':7e6,'LOW':12e6,'HIGH':24e6}[name]
    def near(x): return min(range(len(CAPS)),key=lambda i:abs(CAPS[i]-x))
    C0=1/(2*math.pi*f0*R)
    hp={'BASE':5.5e6,'LOW':5.5e6,'HIGH':11.5e6}[name]; Ch=1/(2*math.pi*hp*R*1.4)
    idx={0:near(Ch),2:near(Ch),3:near(C0),5:near(C0/5),6:near(1.6*C0),8:near(C0/3),9:near(C0)}
    lm={1:1,4:1 if name!='BASE' else 2,7:1 if name!='BASE' else 2}
    def mk():
        p=[0]*10
        for k,i in idx.items(): p[k]=CAPS[i]
        for k,m in lm.items(): p[k]=Lu*m
        return p
    best=score(name,mk())
    for it in range(iters):
        old=(dict(idx),dict(lm))
        for _ in range(rnd.choice((1,1,2,3))):
            if rnd.random()<0.12:
                k=rnd.choice((1,4,7)); lm[k]=rnd.choice(MULT)
            else:
                k=rnd.choice(list(idx)); idx[k]=min(len(CAPS)-1,max(0,idx[k]+rnd.choice((-4,-2,-1,1,2,4))))
        s=score(name,mk())
        if s<=best: best=s
        else: idx,lm=old
        if best==0: break
    return best,mk()
if __name__=="__main__":
    from multiprocessing import Pool
    jobs=[(n,Lu,s) for Lu in (390e-9,470e-9,560e-9,680e-9) for n in SPEC for s in range(8)]
    with Pool() as pool: res=pool.starmap(design,jobs)
    out={}
    for Lu in (390e-9,470e-9,560e-9,680e-9):
        tot=0
        for n in SPEC:
            b=min((r for j,r in zip(jobs,res) if j[0]==n and j[1]==Lu),key=lambda r:r[0])
            out[f"{int(round(Lu*1e9))}_{n}"]=b; tot+=b[0]
        print(int(round(Lu*1e9)),"nH total penalty",round(tot,1),{n:round(out[f'{int(round(Lu*1e9))}_{n}'][0],1) for n in SPEC})
    json.dump(out,open("sim/filt.json","w"))
