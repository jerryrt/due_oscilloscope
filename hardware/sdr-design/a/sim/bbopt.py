# Receive baseband, one channel, small nodal analysis in numpy; picks E24 capacitors for RX-6 and RX-10.
import numpy as np, random, sys
E24=[1.0,1.1,1.2,1.3,1.5,1.6,1.8,2.0,2.2,2.4,2.7,3.0,3.3,3.6,3.9,4.3,4.7,5.1,5.6,6.2,6.8,7.5,8.2,9.1]
VALS=sorted(v*10**d*1e-12 for d in range(1,4) for v in E24)
F=np.array([10e3,20e3,30e3,50e3,70e3,85e3,100e3,400e3,500e3,700e3,1e6,2e6,5e6])
NP=7
def H(c,gain,dev=None):
    d=dev or {}; g=lambda n,v: v*d.get(n,1.0)
    names={};  els=[]
    def n(x):
        if x in ("0","vm","vb"): return -1
        return names.setdefault(x,len(names))
    s=2j*np.pi*F
    G=[]; V=[]
    def y(a,b,val): G.append((n(a),n(b),val))
    def R(nm,a,b,v): y(a,b,np.ones_like(s)/g(nm,v))
    def C(nm,a,b,v): y(a,b,s*g(nm,v))
    ops=[]
    def op(inp,inn,out,gbw): ops.append((n(inp),n(inn),n(out+"_i"),n(out),gbw))
    cn,cf,cd,c1a,c2a,c1b,c2b=c
    for t,a in (("a","na0"),("b","na2")):
        C("cn"+t,a,"0",cn); R("rn"+t,a,"0",400); R("rf"+t,a,"t"+t,1200); C("cf"+t,a,"t"+t,cf)
        op("vb",a,"t"+t,d.get("gbw1",10e6))
    R("r1","ta","dn",3300); R("r2","dn","do",14000); C("cd2","dn","do",cd)
    R("r3","tb","dp",3300); R("r4","dp","vm",14000); C("cd4","dp","vm",cd)
    op("dp","dn","do",d.get("gbw1",10e6))
    C("cac","do","ac",22e-9); R("rac","ac","vm",10000)
    R("rpf","po","pn",182000); C("cpn","pn","0",4e-12)
    if gain=="high": R("rpg","pn","0",5760+d.get("rong",200))
    op("ac","pn","po",d.get("gbw1",10e6))
    R("r1a","po","s1",4700); R("r2a","s1","s2",4700); C("c1a","s1","f1",c1a); C("c2a","s2","0",c2a); op("s2","f1","f1",d.get("gbw2",10e6))
    R("r1b","f1","s3",4700); R("r2b","s3","s4",4700); C("c1b","s3","f2",c1b); C("c2b","s4","0",c2b); op("s4","f2","f2",d.get("gbw2",10e6))
    R("ro","f2","o",1000); C("cpin","o","0",30e-12)
    N=len(names); M=np.zeros((len(F),N,N),complex); b=np.zeros((len(F),N),complex)
    for a,bb,v in G:
        if a>=0: M[:,a,a]+=v
        if bb>=0: M[:,bb,bb]+=v
        if a>=0 and bb>=0: M[:,a,bb]-=v; M[:,bb,a]-=v
    for ip,im,oi,o,gbw in ops:
        # internal node oi = A(s)*(vp-vn), output o through 100 ohm
        A=1e5/(1+s*1e5/(2*np.pi*gbw))
        M[:,oi,:]=0; M[:,oi,oi]=1
        if ip>=0: M[:,oi,ip]-=A
        if im>=0: M[:,oi,im]+=A
        M[:,o,o]+=1/100; M[:,o,oi]-=1/100
    b[:,n("na0")]=1; b[:,n("na2")]=-1
    x=np.linalg.solve(M,b[...,None])[...,0]
    return 20*np.log10(np.abs(x[:,n("o")])+1e-30)
def figs(c,dev=None):
    out=[]
    for gain in ("low","high"):
        h=H(c,gain,dev); r=h-h[0]; out.append((r[:7].min(),r[:7].max(),r[7:].max()))
    a=np.array(out); return a[:,0].min(),a[:,1].max(),a[:,2].max()
def corners(k=40,seed=3,ctol=0.01,rtol=0.001):
    rnd=random.Random(seed); names=["cna","cfa","cnb","cfb","cd2","cd4","cac","c1a","c2a","c1b","c2b"]
    rn=["rfa","rfb","r1","r2","r3","r4","rpf","rpg","r1a","r2a","r1b","r2b"]
    out=[]
    for i in range(k):
        d={x:1+rnd.choice((-1,1))*(ctol+0.0006) for x in names}
        d.update({x:1+rnd.choice((-1,1))*(rtol+0.0025) for x in rn})
        d.update(gbw1=rnd.choice((7.8e6,12.2e6)),gbw2=rnd.choice((7.8e6,12.2e6)),rong=rnd.choice((100,350)))
        out.append(d)
    return out
CS=corners(10)
def score(c,full=False):
    lo,hi,st=figs(c)
    p=max(0,-1.5-lo)*3+max(0,hi-0.7)*3+max(0,st+45.5)
    if full or p<0.6:
        for d in CS:
            l,h,s=figs(c,d); p+= (max(0,-2.55-l)*3+max(0,h-1.5)*3+max(0,s+42.5))*0.3
    else: p+=50
    return p
def search(seed,iters):
    rnd=random.Random(seed)
    near=lambda v:min(range(len(VALS)),key=lambda i:abs(np.log(VALS[i]/v)))
    idx=[near(v) for v in (2.2e-9,560e-12,39e-12,240e-12,220e-12,560e-12,82e-12)]
    for k in range(7): idx[k]+=rnd.randint(-4,4)
    val=lambda ix:[VALS[i] for i in ix]
    best=score(val(idx))
    import time; t=time.time()
    while time.time()-t<iters and best>0:
        t2=list(idx)
        for _ in range(rnd.choice((1,2,2,3))):
            k=rnd.randrange(7); t2[k]=min(len(VALS)-1,max(0,t2[k]+rnd.choice((-4,-2,-1,1,2,4))))
        s=score(val(t2))
        if s<=best: best,idx=s,t2
    return best,val(idx)
if __name__=="__main__":
    from multiprocessing import Pool
    print("old", figs((2.2e-9,560e-12,39e-12,240e-12,220e-12,560e-12,82e-12)))
    with Pool(3) as p: res=p.starmap(search,[(s,float(sys.argv[1])) for s in range(3)])
    for s,c in sorted(res):
        print("score %.2f"%s, ["%.3g"%v for v in c], "nom min %.2f max %.2f stop %.1f"%figs(c))
        ws=[figs(c,d) for d in corners(400,7)]
        print("  400 corners: min %.2f max %.2f stop %.1f"%(min(w[0] for w in ws),max(w[1] for w in ws),max(w[2] for w in ws)))
