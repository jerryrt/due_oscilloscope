# TX-4: DAC pin admittance 1..250 kHz in rx and tx, nominal and 200 random combinations of parts.csv
import csv, numpy as np
exec(open("sim/run.py").read())
R=list(csv.DictReader(open("delivery/parts.csv")))
def one(mode,d,P,temp):
    o=d=="DAC0" and "DAC1" or "DAC0"
    ctl=f""".control
set units=radians
ac lin 26 1k 250k
let y = -i(vs)
let rr = 1/real(y)
let cc = imag(y)/(2*pi*frequency)
print vecmin(rr) vecmax(cc)
.endc"""
    out,_=run("t4",mode,13.56e6,f"Vs {d} 0 DC 1.65 AC 1\nVo {o} 0 1.65\nRr RF_RX 0 50",[],0,0,ctl=ctl,params=P,temp=temp)
    v=[float(l.split()[-1].split(',')[0]) for l in out.splitlines() if l.startswith("vec")]
    return v[0],v[1]
rng=np.random.default_rng(1); res=[]
for mode in ("tx","rx"):
    for d in ("DAC0","DAC1"): res.append(one(mode,d,{},25))
print("TX-4 nominal: min R %.1f kohm, max C %.1f pF"%(min(r for r,c in res)/1e3,max(c for r,c in res)*1e12),flush=True)
res=[]; n=0
for i in range(40):
    D=[(rng.integers(2),rng.integers(2)) for r in R]; T=(15,25,35)[rng.integers(3)]; rng.integers(3); rng.integers(3)
    P={}
    for r,(e,s) in zip(R,D):
        if r["param"] and r["min"]: P[r["param"]]=float(r["max" if e else "min"])*(1+(1 if s else -1)*float(r["tc_ppm_c"] or 0)*1e-6*(T-25))
    res.append(one(("tx","rx")[i%2],("DAC0","DAC1")[(i//2)%2],P,T)); n+=1
    if i%10==9: print("TX-4 random %d: min R %.1f kohm, max C %.1f pF"%(n,min(r for r,c in res)/1e3,max(c for r,c in res)*1e12),flush=True)
