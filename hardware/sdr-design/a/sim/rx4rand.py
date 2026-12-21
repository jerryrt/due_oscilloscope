# RX-4, 200 random combinations; GI/GQ taken as nominal lowered by the worse-ends change found in rxlin.py
# (-2.4 dB at 30 kHz, -3.6 dB at 100 kHz), which raises the noise figure reported.
import sys; sys.path.insert(0,'sim'); from rxlin import *
if __name__=="__main__":
    G={}
    for fc in FC:
        b=gains((fc,"high",{},5,25,"b")); G[fc]=(b["G30"]*10**(-2.4/20),b["G100"]*10**(-3.6/20))
    rng=np.random.default_rng(1); J=[]
    for i in range(200):
        e=[];s=[]
        for r in R: e.append(rng.integers(2)); s.append(rng.integers(2))
        T=(15,25,35)[rng.integers(3)]; fc=list(FC)[rng.integers(3)]; v=(4.5,5.0,5.25)[rng.integers(3)]
        P={r["param"]:(float(r["max" if a else "min"]) if r["min"] else float(r["nominal"]))*(1+(1 if b else -1)*float(r["tc_ppm_c"] or 0)*1e-6*(T-25)) for r,a,b in zip(R,e,s)}
        J.append((fc,P,v,T,*G[fc],f"r{i}"))
    worst=-999
    with Pool(4) as pool:
        for n,x in enumerate(pool.imap_unordered(noisedbm,J),1):
            worst=max(worst,x)
            if n%20==0 or n==200: print("RX-4 random %d done: worst %.1f dBm per 25 kHz"%(n,worst),flush=True)
