FS = 1.1       # full scale at an ADC pin, peak about 1.65 V (SD-42; 1.35 under SD-41, 1.6 before)
# RX-7 on the linear-mixer receive chain (noise.cir run as a transient: the port voltage is the signal
# already at its baseband offset, so 10 ms is cheap). Op amps keep their clipping and slew.
import subprocess, cmath, math, bisect
PORTS="RF_RX A1 A0 V5 GND PWR_EN RXEN TXEN GAINL SCLN SDAN PWR_OFF DET"
def run(fc,j,burst,tag):
    small=2*0.1*FS/1000
    n=f"""* rx7
.include ../delivery/noise.cir
.param jumper={j} carrier={fc}
X1 {PORTS} sdr_noise
V5 V5 0 5
Vpe PWR_EN 0 3.3
Vpo PWR_OFF 0 0
Vg GAINL 0 0
Vrx RXEN 0 3.3
Vtx TXEN 0 0
Vsc SCLN 0 0
Vsd SDAN 0 0
Bs s 0 V = (time<10m) ? {2*burst}*sin(6.283185307*20k*time) : {small}*sin(6.283185307*30k*time)
Rs s RF_RX 50
.options reltol=1e-3
.tran 1u 12.2m 10.9m 0.3u
.control
run
wrdata _{tag}.dat v(a1)
.endc
.end
"""
    open(f"sim/_{tag}.cir","w").write(n)
    subprocess.run(["ngspice","-b",f"_{tag}.cir"],cwd="sim",capture_output=True,timeout=600)
    return [list(c) for c in zip(*[[float(x) for x in l.split()] for l in open(f"sim/_{tag}.dat")])]
for fc,j in ((6.765e6,2),(13.56e6,0),(29.7e6,1)):
    out={"with":run(fc,j,0.316,"r7w"),"without":run(fc,j,0.0,"r7o")}
    r=[]
    for k in range(15):
        t0=11e-3+k*66.7e-6; a={}
        for name,(t,y) in out.items():
            v=[]; g=[t0+i*66.7e-6/400 for i in range(400)]
            for x in g:
                i=min(max(bisect.bisect_left(t,x),1),len(t)-1); v.append(y[i-1]+(y[i]-y[i-1])*(x-t[i-1])/(t[i]-t[i-1]))
            dc=sum(v)/400; a[name]=abs(2*sum((q-dc)*cmath.exp(-2j*math.pi*30e3*x) for q,x in zip(v,g))/400)
        r.append(20*math.log10(a["with"]/a["without"]))
    print("RX-7 %.3f MHz: 30 kHz tone re no-overload, windows 1..2 ms after, worst %.2f dB (amplitude %.0f mV)"%(fc/1e6,max(r,key=abs),a["without"]*1e3),flush=True)
