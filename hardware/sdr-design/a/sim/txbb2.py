# TX-5 (DAC images) and TX-6 (flatness): DAC held at 500 ks/s, transmit baseband only (clocks static),
# measured on the mixer drive v0 - v2 (the port follows it through the mixer)
exec(open("sim/run.py").read())
def stair(f,T,A,delay,ph):
    pts=[]; k=0; prev=1.65+A*math.cos(ph)
    pts.append((0,prev))
    while k*2e-6+delay<T:
        t=k*2e-6+delay; v=1.65+A*math.cos(2*math.pi*f*(k*2e-6)+ph); edge=max(abs(v-prev)/6e6,1e-9)
        if t>0: pts+= [(t,prev),(t+edge,v)]
        prev=v; k+=1
    return "PWL("+" ".join(f"{a:.10g} {b:.6f}" for a,b in pts)+")"
base={}
for f in (10e3,30e3,100e3):
    T=160e-6
    ex=f"Vd0 DAC0 0 {stair(f,T,0.85,1e-7,0)}\nVd1 DAC1 0 {stair(f,T,0.85,1.1e-6,-math.pi/2)}\nRl RF_TX 0 50"
    (ts,a,b),lo=run(f"bb{int(f/1e3)}","idle",13.56e6,ex,["v(x1.v0)","v(x1.v2)"],T,20e-9,opts="method=gear reltol=1e-3")
    d=[x-y for x,y in zip(a,b)]; t0=T-100e-6
    sig=abs(line(ts,d,f,t0,T)); base[f]=sig
    ims=[(fi,abs(line(ts,d,fi,t0,T))) for k in range(1,5) for fi in (k*500e3-f,k*500e3+f) if fi<=2e6]
    w=max(ims,key=lambda x:x[1])
    print("f %g kHz: drive %.3f V diff peak (%.2f dB re 10 kHz), worst image %.1f dBc at %g kHz"%(f/1e3,sig,20*math.log10(sig/base[10e3]),20*math.log10(w[1]/sig),w[0]/1e3),flush=True)
