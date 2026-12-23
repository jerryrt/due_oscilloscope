FS = 1.1       # full scale at an ADC pin, peak about 1.65 V (SD-42; 1.35 under SD-41, 1.6 before)
exec(open("sim/rx1.py").read().split('if __name__')[0])
from multiprocessing import Pool
def fit(ts,y,f,t0,t1): return abs(line(ts,y,f,t0,t1))
def rx5(fc,gain,tag):
    # small-signal gain at 100 kHz, then a 100 kHz tone at the level that gain says reaches full scale
    off=100e3; T=160e-6
    g=rx(fc,gain,off=off,level=0.1*FS/(31.6 if gain=="low" else 1000),T=T,tag=tag+"s")
    G=g[0]; Vm=FS/G
    o,lo=drive("rx",fc,gain)
    extra=f"Vrf s 0 SIN(0 {2*Vm} {lo+off})\nRrf s RF_RX 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65"
    (ts,a1),_=run(tag,"rx",fc,extra,["v(a1)"],T,4e-9,gain=gain)
    t0=T-6/off; h=fit(ts,a1,off,t0,T)
    dc=sum((a1[i]+a1[i-1])/2*(ts[i]-ts[i-1]) for i in range(1,len(ts)) if ts[i-1]>=t0)/(T-t0)
    ph=line(ts,a1,off,t0,T)
    p=sum(((a1[i]-dc-(ph*cmath.exp(2j*math.pi*off*ts[i])).real)**2)*(ts[i]-ts[i-1]) for i in range(1,len(ts)) if ts[i-1]>=t0)/(T-t0)
    return "RX-5 fc %g %s: full-scale gain re small %.2f dB, residue %.1f dBc, peak %.2f..%.2f"%(fc/1e6,gain,20*math.log10(h/Vm/G),10*math.log10(p/(h*h/2)),min(a1),max(a1))
def rx7(fc,tag):
    # 0 dBm tone (0.316 V peak matched) for 300 us then off; 30 kHz tone 20 dB below full scale
    o,lo=drive("rx",fc,"high")
    small=0.1*FS/1000
    out={}
    for name,burst in (("with",0.316),("without",0.0)):
        extra=f"""Vb s s1 SIN(0 {2*burst} {lo+20e3})
Vsw g 0 PWL(0 1 300u 1 300.05u 0)
Vr s1 0 0
Bs s2 0 V = V(s)*V(g) + {2*small}*sin(6.283185307*{lo+30e3}*time)*(time>300u ? 1 : 0)
Rrf s2 RF_RX 50
Vd0 DAC0 0 1.65
Vd1 DAC1 0 1.65"""
        (ts,a1),_=run(tag+name,"rx",fc,extra,["v(a1)"],1.56e-3,4e-9,gain="high",tstart=1.25e-3)
        out[name]=(ts,a1)
    # fit 30 kHz plus DC in 66.7 us windows from 1 ms after the tone stops
    r=[]
    for k in range(3):
        t0=1.3e-3+k*66.7e-6; t1=t0+66.7e-6
        a={}
        for name,(ts,y) in out.items():
            import bisect
            grid=[t0+i*(t1-t0)/400 for i in range(400)]
            vals=[]
            for t in grid:
                i=min(max(bisect.bisect_left(ts,t),1),len(ts)-1); vals.append(y[i-1]+(y[i]-y[i-1])*(t-ts[i-1])/(ts[i]-ts[i-1]))
            dc=sum(vals)/400
            a[name]=abs(2*sum((v-dc)*cmath.exp(-2j*math.pi*30e3*t) for v,t in zip(vals,grid))/400)
        r.append(20*math.log10(a["with"]/a["without"]))
    return "RX-7 fc %g: level after 0 dBm re without, windows from 1 ms: %s dB"%(fc/1e6,["%.2f"%x for x in r])
def job(a):
    try: return a[0](*a[1:])
    except Exception as e: return f"{a[1:]} FAIL {str(e)[-300:]}"
if __name__=="__main__":
    J=[(rx5,13.56e6,"high","l1"),(rx5,13.56e6,"low","l2"),(rx7,13.56e6,"o1")]
    with Pool(3) as p:
        for o in p.imap_unordered(job,J): print(o,flush=True)
