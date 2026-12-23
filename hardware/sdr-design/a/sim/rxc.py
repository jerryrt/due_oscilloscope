FS = 1.1       # full scale at an ADC pin, peak about 1.65 V (SD-42; 1.35 under SD-41, 1.6 before)
exec(open("sim/rx1.py").read().split('if __name__')[0])
from multiprocessing import Pool
def gainjob(fc,gain,off,tag):
    T=100e-6+2/off
    r=rx(fc,gain,off=off,T=T,tag=tag)
    return "fc %g %s off %g: GI %.2f GQ %.2f dB (%.0fs)"%(fc/1e6,gain,off/1e3,20*math.log10(r[0]),20*math.log10(r[1]),r[2])
def rx6(fc,gain,off,tag):
    # level that gives full scale with a 10 kHz tone, applied at 'off'; largest excursion at the pins
    G=31.6 if gain=="low" else 1000
    Vm=FS/G
    o,lo=drive("rx",fc,gain)
    res={}
    for name,v in (("sig",Vm),("none",0)):
        extra=f"Vrf s 0 SIN(0 {2*v} {lo+off})\nRrf s RF_RX 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65"
        (ts,a1,a0),_=run(tag+name,"rx",fc,extra,["v(a1)","v(a0)"],130e-6,4e-9,gain=gain)
        res[name]=(ts,a1,a0)
    def interp(ts,y,t):
        import bisect
        i=min(max(bisect.bisect_left(ts,t),1),len(ts)-1)
        return y[i-1]+(y[i]-y[i-1])*(t-ts[i-1])/(ts[i]-ts[i-1])
    m=0
    for k in range(1,3):
        grid=[80e-6+i*25e-9 for i in range(2000)]
        m=max(m,max(abs(interp(res["sig"][0],res["sig"][k],t)-interp(res["none"][0],res["none"][k],t)) for t in grid))
    g=[80e-6+i*25e-9 for i in range(2000)]
    dv=[interp(res["sig"][0],res["sig"][1],t)-interp(res["none"][0],res["none"][1],t) for t in g]
    ln=abs(2*sum(v*cmath.exp(-2j*math.pi*off*t) for v,t in zip(dv,g))/len(g))
    return "RX-6 fc %g %s %g kHz: excursion %.1f mV = %.1f dBFS (A1 line at the offset %.1f mV, mean %.1f mV)"%(fc/1e6,gain,off/1e3,m*1e3,20*math.log10(m/FS),ln*1e3,sum(dv)/len(dv)*1e3)
def job(a):
    try: return a[0](*a[1:])
    except Exception as e: return f"{a[1:]} FAIL {str(e)[-300:]}"
if __name__=="__main__":
    J=[(gainjob,6.765e6,"low",50e3,"g1"),(gainjob,29.7e6,"low",50e3,"g2"),(gainjob,13.56e6,"high",100e3,"g3"),
       (rx6,13.56e6,"low",400e3,"s1"),(rx6,13.56e6,"high",400e3,"s2")]
    with Pool(5) as p:
        for o in p.imap_unordered(job,J): print(o,flush=True)
