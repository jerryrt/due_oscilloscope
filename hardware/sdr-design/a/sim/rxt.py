FS = 1.1       # full scale at an ADC pin, peak about 1.65 V (SD-42; 1.35 under SD-41, 1.6 before)
# Receive by transient on delivery/circuit.cir, nominal. usage: rxt.py JOB...  JOB = kind:carrier:gain:kHz
#  g  = switched gain at an offset   f = 100 kHz at full scale (RX-5)   s = 400 kHz excursion (RX-6)
import sys, math, numpy as np
exec(open("sim/run.py").read())
# receive-only copy for speed: transmit and detector lines left out
import re
L=[]; skip=False
for l in open("delivery/circuit.cir").read().split("\n"):
    w=l.split()
    n=w[0] if w else ""
    if n=="Bsdi": skip=True
    if n=="Rm1": skip=False
    if skip or n.startswith(("Rlt","Stx","Clt")): continue
    if n.startswith(("Xq1","Xq2","Xq3")): 
        if n=="Xq1": L.append("Vce ce 0 5")
        continue
    L.append(l)
open("sim/circuit_rx.cir","w").write("\n".join(L))
def sim(fc,gain,Vm,off,T,tag):
    o,lo=drive("rx",fc,gain)
    ex=(f"Vrf s 0 SIN(0 {2*Vm} {lo+off})\n" if Vm else "Vrf s 0 0\n")+"Rrf s RF_RX 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65"
    (ts,a1,a0),_=run(tag,"rx",fc,ex,["v(a1)","v(a0)"],T,5e-9,gain=gain,rxonly=True)
    return np.array(ts),np.array(a1),np.array(a0)
def fit(t,y,off,t0,T):
    n=int(round((T-t0)/2e-8)); g=t0+np.arange(n)*(T-t0)/n; v=np.interp(g,t,y)
    A=np.c_[np.ones(n),np.cos(2*math.pi*off*g),np.sin(2*math.pi*off*g)]
    c=np.linalg.lstsq(A,v,rcond=None)[0]; r=v-A@c
    return math.hypot(c[1],c[2]),math.sqrt(np.mean(r*r)),v
TGT={"low":30,"high":60}
def job(j):
    k,fc,gain,off=j.split(":"); fc=float(fc)*1e6; off=float(off)*1e3; G=10**(TGT[gain]/20)
    tag=f"x{k}{int(fc/1e6)}{gain}{int(off/1e3)}"
    if k=="g":
        T=100e-6+max(1/off,100e-6); Vm=0.3/G; t,a1,a0=sim(fc,gain,Vm,off,T,tag)
        gi,gq=(20*math.log10(fit(t,y,off,T-1/off,T)[0]/Vm) for y in (a1,a0))
        return f"gain {fc/1e6:g} {gain} {off/1e3:g} kHz: I {gi-TGT[gain]:+.2f} Q {gq-TGT[gain]:+.2f} dB re {TGT[gain]}"
    if k=="f":
        T=160e-6; t,a1,a0=sim(fc,gain,0.1*FS/G,off,T,tag+"s")
        Gm=[fit(t,y,off,100e-6,T)[0]/(0.1*FS/G) for y in (a1,a0)]; Vm=FS/max(Gm)
        t,a1,a0=sim(fc,gain,Vm,off,T,tag)
        out=[]
        for y,g in zip((a1,a0),Gm):
            h,res,v=fit(t,y,off,100e-6,T); out.append((20*math.log10(h/Vm/g),20*math.log10(res/(h/math.sqrt(2))),v.min(),v.max()))
        return f"RX-5 {fc/1e6:g} {gain}: full-scale gain re small I {out[0][0]:+.2f} Q {out[1][0]:+.2f} dB, residue {max(o[1] for o in out):.1f} dBc, pins {min(o[2] for o in out):.2f}..{max(o[3] for o in out):.2f} V"
    if k=="s":
        T=140e-6; Vm=FS/G     # level a 10 kHz tone needs at the target gain
        t,a1,a0=sim(fc,gain,Vm,off,T,tag); tq,q1,q0=sim(fc,gain,0,off,T,tag+"n")
        g=np.arange(80e-6,130e-6,5e-9)
        m=max(np.abs(np.interp(g,t,y)-np.interp(g,tq,z)).max() for y,z in ((a1,q1),(a0,q0)))
        return f"RX-6 {fc/1e6:g} {gain} {off/1e3:+g} kHz: excursion {m*1e3:.1f} mV = {20*math.log10(m/FS):.1f} dBFS"
def safe(j):
    try: return job(j)
    except Exception as e: return f"{j} FAIL {type(e).__name__} {str(e)[-150:]}"
if __name__=="__main__":
    for j in sys.argv[1:]: print(safe(j),flush=True)
