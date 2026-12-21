# RX-1/4/5/6/10 by AC and noise on delivery/noise.cir: each value alone at its ends, then all worse ends
# together (with 10 K of drift), and for RX-4 the 200 random combinations of the interface.
import csv, math, os, subprocess, sys, numpy as np
from multiprocessing import Pool
RALL=list(csv.DictReader(open("delivery/parts.csv"))); import re
USED=set(re.findall(r"\w+", "\n".join(l for l in open("delivery/noise.cir") if not (l.startswith(".param") and l.split()[1].split("=")[0].startswith(("r_","c_","l_","rdc_","q_","v","g","s","t","d","e","i"))) )))
R=[r for r in RALL if r["param"] and r["param"] in USED]
NOM={r["param"]:float(r["nominal"]) for r in R}
FC={6.765e6:2,13.56e6:0,29.7e6:1}
PORTS="RF_RX A1 A0 V5 GND PWR_EN RXEN TXEN GAINL SCLN SDAN PWR_OFF DET"
def net(fc,gain,P,v5,temp,ctl,tag):
    pp="\n".join(f".param {k}={v:.10g}" for k,v in P.items())
    f=f"sim/n/_{tag}.cir"
    open(f,"w").write(f"""* lin
.include ../delivery/noise.cir
.param jumper={FC[fc]} carrier={fc}
{pp}
.temp {temp}
X1 {PORTS} sdr_noise
V5 V5 0 {v5}
Vpe PWR_EN 0 3.3
Vpo PWR_OFF 0 0
Vg GAINL 0 {0 if gain=='high' else 3.3}
Vrx RXEN 0 3.3
Vtx TXEN 0 0
Vsc SCLN 0 0
Vsd SDAN 0 0
Vs s 0 DC 0 AC 2
Rs s RF_RX 50
.control
{ctl}
.endc
.end
""")
    return subprocess.run(["ngspice","-b",f[4:]],cwd="sim",capture_output=True,text=True,timeout=300).stdout
FR=[10e3,30e3,100e3,400e3]+[f*1e3 for f in range(15,100,5)]
def gains(a):
    fc,gain,P,v5,temp,tag=a
    ctl="".join(f"ac lin 1 {f} {f}\nprint mag(v(a1)) mag(v(a0))\n" for f in FR)
    o=net(fc,gain,P,v5,temp,ctl,tag)
    v=[float(l.split()[2]) for l in o.splitlines() if l.startswith("mag(")]
    G=np.array(v).reshape(-1,2)
    flat=20*np.log10(G[[1,2]+list(range(4,len(FR)))]/G[0]); db=20*np.log10(G)
    tgt=30 if gain=="low" else 60
    return {"g10min":db[0].min()-tgt,"g10max":db[0].max()-tgt,"flatmin":flat.min(),"flatmax":flat.max(),
            "a400":(db[3]-db[0]).max(),"G30":G[1],"G100":G[2]}
BANDS=[(10e3,35e3),(35e3,60e3),(60e3,85e3),(75e3,100e3)]
def noisedbm(a):
    fc,P,v5,temp,G30,G100,tag=a
    vals={}
    for pin in ("a1","a0"):
        # one .noise run at 500 Hz spacing to 10.1 MHz, then the bands and their aliases are cut from it
        d=f"n/_{tag}{pin}.dat"
        net(fc,"high",P,v5,temp,f"noise v({pin}) Vs lin 1011 1k 10.101meg\nsetplot noise1\nwrdata {d} onoise_spectrum",tag+pin)
        x=np.loadtxt("sim/"+d); os.remove("sim/"+d); f,v=x[:,0],x[:,1]**2
        cum=np.concatenate([[0],np.cumsum((v[1:]+v[:-1])/2*np.diff(f))])
        vals[pin]=[]
        for f1,f2 in BANDS:
            rng=[(f1,f2)]+[r for k in range(1,21) for r in ((k*500e3-f2,k*500e3-f1),(k*500e3+f1,k*500e3+f2)) if r[1]<=10e6+100e3]
            vals[pin].append(sum(np.interp(h,f,cum)-np.interp(l,f,cum) for l,h in rng))
    N=[]
    for b in range(4):
        G=G30 if b<2 else G100
        vI,vQ=(math.sqrt(vals[p][b]+0.38e-3**2) for p in ("a1","a0"))
        N.append(10*math.log10(((vI/G[0])**2+(vQ/G[1])**2)/200)+30)
    return max(N)
# figure name -> True if larger is worse
FIG={"g10min":False,"g10max":True,"flatmin":False,"flatmax":True,"a400":True}
if __name__=="__main__":
    with Pool(1) as pool:
        GW={}
        for fc in FC:
            for gain in ("low","high"):
                base=gains((fc,gain,{},5,25,"b"))
                J=[(fc,gain,{r["param"]:float(r[e])},5,25,f"s{i}{e}") for i,r in enumerate(R) if r["min"]!=r["max"] for e in ("min","max")]
                S=dict(zip([(list(j[2])[0],j[5][-3:]) for j in J],pool.map(gains,J,chunksize=4)))
                names=list(dict.fromkeys(k[0] for k in S)); ends={}
                for fig,up in FIG.items():
                    P={}
                    for n in names:
                        r=next(x for x in R if x["param"]==n)
                        lo,hi=(S[(n,e)][fig] for e in ("min","max"))
                        e="min" if (lo-hi)*(1 if up else -1)>1e-9 else "max"
                        P[n]=float(r[e])*(1+float(r["tc_ppm_c"] or 0)*1e-6*10*(1 if e=="max" else -1))
                    ends[fig]=P
                W=dict(zip(FIG,pool.map(gains,[(fc,gain,ends[f],4.5,35,f"w{f}") for f in FIG])))
                print("%.3f %s: nom gain@10k %+.2f dB, worst %+.2f/%+.2f; flat nom %+.2f..%+.2f worst %+.2f..%+.2f; 400k re 10k nom %.1f worst %.1f dB"%(
                    fc/1e6,gain,base["g10min"],W["g10min"]["g10min"],W["g10max"]["g10max"],base["flatmin"],base["flatmax"],W["flatmin"]["flatmin"],W["flatmax"]["flatmax"],base["a400"],W["a400"]["a400"]),flush=True)
            G30=np.minimum(W["g10min"]["G30"],base["G30"]); G100=np.minimum(W["g10min"]["G100"],base["G100"])
            GW[fc]=(G30,G100)
            base_n=noisedbm((fc,{},5,25,base["G30"],base["G100"],"nn"))
            NJ=[(fc,{n:float(next(x for x in R if x["param"]==n)[e])},5,25,base["G30"],base["G100"],f"ns{i}{e}") for i,n in enumerate(names) for e in ("min","max")]
            NS=pool.map(noisedbm,NJ,chunksize=4)
            P={}
            for i,n in enumerate(names):
                r=next(x for x in R if x["param"]==n)
                e="min" if NS[2*i]>NS[2*i+1]+1e-9 else "max"
                P[n]=float(r[e])
            wn=max(noisedbm((fc,P,v,t,G30,G100,f"nw{t}{int(v*10)}")) for v in (4.5,5.25) for t in (15,35))
            print("RX-4 %.3f: nominal %.1f, all worse ends %.1f dBm per 25 kHz"%(fc/1e6,base_n,wn),flush=True)
        rng=np.random.default_rng(1); J=[]
        for i in range(200):
            D=[(rng.integers(2),rng.integers(2)) for r in RALL]
            T=(15,25,35)[rng.integers(3)]; fc=list(FC)[rng.integers(3)]; v=(4.5,5.0,5.25)[rng.integers(3)]
            P={}
            for r,(e,sg) in zip(RALL,D):
                if not r["param"]: continue
                x=float(r["max" if e else "min"] or r["nominal"])
                P[r["param"]]=x*(1+(1 if sg else -1)*float(r["tc_ppm_c"] or 0)*1e-6*(T-25))
            J.append((fc,P,v,T,*GW[fc],f"r{i}"))
        out=[]
        for i,o in enumerate(pool.imap(noisedbm,J)):
            out.append(o)
            if i%50==49: print("RX-4 random %d of 200: worst %.1f dBm"%(i+1,max(out)),flush=True)
