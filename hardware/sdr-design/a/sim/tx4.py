# TX-4: small-signal admittance of each DAC pin, 1..250 kHz, rx and tx states
import math
exec(open("sim/run.py").read())
for mode in ("tx","rx"):
    for d,o in (("DAC0","DAC1"),("DAC1","DAC0")):
        ctl=f""".control
set units=radians
ac lin 250 1k 250k
let y = -i(vs)
let rr = 1/real(y)
let cc = imag(y)/(2*pi*frequency)
print vecmin(rr) vecmax(cc)
.endc"""
        out,_=run("t4","tx" if mode=="tx" else "rx",13.56e6,f"Vs {d} 0 DC 1.65 AC 1\nVo {o} 0 1.65\nRr RF_RX 0 50",[],0,0,ctl=ctl)
        print(mode,d," ".join(l for l in out.splitlines() if l.startswith("vec")))
