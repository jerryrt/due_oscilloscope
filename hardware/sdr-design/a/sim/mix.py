# Switch mixer gain at corners of switch enable/disable time (CBTLV3253: ten 1-4, tdis 1-5.5 ns)
import subprocess
def gain(f, ten, tdis, ron, leg=0.001):
    T=1e9/f; w=T/4-ten+tdis
    cir=f"""* mix
Vs s 0 SIN(0 1 {f+10e3})
Rs s c 50
"""
    for k,(n) in enumerate("abde"):
        cir+=f"V{k} g{k} 0 PULSE(0 1 {k*T/4+ten}n 0.1n 0.1n {w-0.1}n {T}n)\nS{k} c {n}x g{k} 0 SW\nRl{k} {n}x {n} {leg}\nC{k} {n} 0 2.2n\nR{k} {n} 0 1k\n"
    cir+=f""".model SW SW(VT=0.5 RON={ron} ROFF=10meg)
.tran 1n 130u 20u 1n uic
.control
run
let diff=v(a)-v(d)
meas tran pk MAX diff
meas tran mn MIN diff
let g=(pk-mn)/2/0.5
print g
.endc
.end
"""
    n=f"sim/_m{int(f)}_{ten}_{tdis}_{ron}_{int(leg)}.cir"; open(n,"w").write(cir)
    o=subprocess.run(["ngspice","-b",n],capture_output=True,text=True).stdout
    return float([l for l in o.splitlines() if l.startswith("g =")][0].split()[2])
import math
from concurrent.futures import ThreadPoolExecutor
cases=[(f,t,d,r,leg) for leg in (0.001,100,220) for f in (6.765e6,29.7e6) for t,d in ((2,2),(1,5.5)) for r in (5,15)]
with ThreadPoolExecutor(8) as ex: res=list(ex.map(lambda c: gain(*c), cases))
ref={}
for c,g in zip(cases,res):
    ref.setdefault(c[4],g)
    print("leg %.0f ohm, %.3f MHz, ten %s tdis %s ron %s: %.1f dB (abs %.1f)"%(c[4],c[0]/1e6,c[1],c[2],c[3],20*math.log10(g/ref[c[4]]),20*math.log10(g)))
