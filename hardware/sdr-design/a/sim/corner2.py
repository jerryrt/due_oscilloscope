# one-at-a-time worst ends (as the test does) for the filter parts, from the analytic ladder
import csv, math, itertools
exec(open("sim/fcorn.py").read().split('def draw')[0])
exec("def _l():\n pass")
R={x["param"]:x for x in csv.DictReader(open("delivery/parts.csv")) if x["param"]}
P0={k:float(v["nominal"]) for k,v in R.items()}
def lvl(name,fc,P,f=None):
    f=f or fc; p=F[name]; t=name[0].lower()+("s" if name=="BASE" else ""); w=2*math.pi*f
    def cz(ref,val): return 1/sum(1/(1/(1j*w*P[f"c_{ref}{'abc'[j]}".lower()])+1j*w*.8e-9) for j,_ in enumerate(COMBO[int(round(val*1e12))]))
    def lz(ref,val):
        k=val/560e-9; par=abs(k-.5)<1e-6; n=2 if par else int(round(k)); z=[]
        for i in range(n):
            r=f"l{ref}{i}".lower(); L=P["l_"+r]
            z.append(1/(1/complex(P["rdc_"+r]+2*math.pi*fc*L/P["q_"+r],w*L)+1j*w*.3e-12))
        return 1/sum(1/x for x in z) if par else sum(z)
    Rl=P["r_rlt0"]+P["ron"]
    V=1; I=1/Rl+1j*w*2*P["cio_a"]
    def ser(z):
        nonlocal V; V=V+I*z
    def sh(y):
        nonlocal I; I=I+V*y
    ser(cz(f"ca{t}",p[0])); sh(1/lz(f"1{t}",p[1])); ser(cz(f"cb{t}",p[2])); sh(1/cz(f"cc{t}",p[3])); ser(1/(1/lz(f"2{t}",p[4])+1/cz(f"cd{t}",p[5]))); sh(1/cz(f"ce{t}",p[6])); ser(1/(1/lz(f"3{t}",p[7])+1/cz(f"cg{t}",p[8]))); sh(1/cz(f"ch{t}",p[9]))
    return 20*math.log10(abs(1/(V+I*50))*50/Rl)
def ends(name,fc,sign):
    out={}; base=lvl(name,fc,P0)
    for k,r in R.items():
        if k not in ("r_rlt0","ron","cio_a") and not k.startswith(("c_c","l_l","rdc_","q_")): continue
        best=None
        for e in ("min","max"):
            P=dict(P0); P[k]=float(r[e])
            try: d=(lvl(name,fc,P)-base)*sign
            except KeyError: d=0
            if d>1e-6 and (best is None or d>best[0]): best=(d,float(r[e]))
        if best: out[k]=best[1]
    P=dict(P0); P.update(out)
    return out, lvl(name,fc,P)-base
