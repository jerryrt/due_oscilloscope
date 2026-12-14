# Envelope detector on the antenna node: can it see a line 40 dB below the TX signal? 6.765/29.7 MHz, f = 50 kHz.
import cmath, math, subprocess
def run(fc, leak_db, img_db):
    f=50e3; A=0.632   # open circuit behind 50 ohm: 0.316 V peak on the port
    a=A*10**(leak_db/20) if leak_db is not None else 0
    b=A*10**(img_db/20) if img_db is not None else 0
    cir=f"""* det
B1 s 0 V={A}*cos(2*pi*{fc+f}*time)+{a}*cos(2*pi*{fc}*time)+{b}*cos(2*pi*{fc-f}*time)
Rs s ant 50
RL ant 0 50
Cc ant x 100p
Rb bias x 100k
Vb bias 0 0.25
D1 x y DS
Cd y 0 47p
Rd y 0 47k
.model DS D(IS=2e-7 N=1.05 CJO=8p RS=2)
.tran 2n 260u 200u 2n
.control
run
wrdata sim/_det.dat v(y)
.endc
.end
"""
    open("sim/_det.cir","w").write(cir)
    subprocess.run(["ngspice","-b","sim/_det.cir"],capture_output=True)
    T=[];V=[]
    for l in open("sim/_det.dat"):
        t,v=map(float,l.split()); T.append(t); V.append(v)
    def line(fr):   # trapezoid DFT over 3 periods of f
        t0,t1=200e-6,260e-6; s=0
        for i in range(len(T)-1):
            if T[i]>=t0 and T[i+1]<=t1:
                dt=T[i+1]-T[i]
                s+=dt*(V[i]*cmath.exp(-2j*math.pi*fr*T[i])+V[i+1]*cmath.exp(-2j*math.pi*fr*T[i+1]))/2
        return 2*abs(s)/(t1-t0)
    return line(f), line(2*f)
for fc in (6.765e6,29.7e6):
    for name,l,i in (("clean",None,None),("LO leak -40 dB",-40,None),("sideband -40 dB",None,-40)):
        h1,h2=run(fc,l,i)
        print(fc/1e6,name,"line at f %.3f mV, at 2f %.3f mV"%(h1*1e3,h2*1e3))
