# RX-4 at 29.7 MHz (worse ends) and the 200 random combinations; same method as rxlin.py.
import sys; sys.path.insert(0,'sim'); from rxlin import *
def ends_for(pool,fc):
    base=gains((fc,"high",{},5,25,"b"))
    J=[(fc,"high",{r["param"]:float(r[e])},5,25,f"s{i}{e}") for i,r in enumerate(R) if r["min"]!=r["max"] for e in ("min","max")]
    res=pool.map(gains,J,chunksize=4)
    names=[r for r in R if r["min"]!=r["max"]]; P={}
    for i,r in enumerate(names):
        e="min" if res[2*i]["g10min"]<res[2*i+1]["g10min"]-1e-9 else "max"
        P[r["param"]]=float(r[e])*(1+float(r["tc_ppm_c"] or 0)*1e-5*(1 if e=="max" else -1))
    W=gains((fc,"high",P,4.5,35,"wg"))
    return base,np.minimum(W["G30"],base["G30"]),np.minimum(W["G100"],base["G100"]),names
if __name__=="__main__":
    with Pool(4) as pool:
        GW={}
        for fc in FC:
            base,G30,G100,names=ends_for(pool,fc); GW[fc]=(G30,G100)
        fc=29.7e6
        bn=noisedbm((fc,{},5,25,base["G30"],base["G100"],"nn"))
        NS=pool.map(noisedbm,[(fc,{r["param"]:float(r[e])},5,25,base["G30"],base["G100"],f"ns{i}{e}") for i,r in enumerate(names) for e in ("min","max")],chunksize=4)
        P={r["param"]:float(r["min" if NS[2*i]>NS[2*i+1]+1e-9 else "max"]) for i,r in enumerate(names)}
        wn=max(pool.map(noisedbm,[(fc,P,v,t,*GW[fc],f"nw{t}{int(v*10)}") for v in (4.5,5.25) for t in (15,35)]))
        print("RX-4 29.700: nominal %.1f, all worse ends %.1f dBm per 25 kHz"%(bn,wn),flush=True)
        rng=np.random.default_rng(1); J=[]
        for i in range(200):
            e=[];s=[]
            for r in R: e.append(rng.integers(2)); s.append(rng.integers(2))
            T=(15,25,35)[rng.integers(3)]; fc=list(FC)[rng.integers(3)]; v=(4.5,5.0,5.25)[rng.integers(3)]
            P={}
            for r,a,b in zip(R,e,s):
                x=float(r["max" if a else "min"]) if r["min"] else float(r["nominal"])
                P[r["param"]]=x*(1+(1 if b else -1)*float(r["tc_ppm_c"] or 0)*1e-6*(T-25))
            J.append((fc,P,v,T,*GW[fc],f"r{i}"))
        print("RX-4 200 random: worst %.1f dBm per 25 kHz"%max(pool.map(noisedbm,J)),flush=True)
