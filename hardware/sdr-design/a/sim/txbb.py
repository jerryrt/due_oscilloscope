# TX baseband alone (clocks static): response and stability
exec(open("sim/run.py").read())
import time
for fb in (30e3,100e3):
    t=time.time()
    ex=f"Vd0 DAC0 0 SIN(1.65 0.8 {fb} 0 0 90)\nVd1 DAC1 0 SIN(1.65 0.8 {fb})\nRl RF_TX 0 50"
    (ts,a,b,c),lo=run("bb","idle",13.56e6,ex,["v(x1.v0)","v(x1.v2)","v(x1.yi)"],100e-6,20e-9,opts="method=gear reltol=2e-3")
    sel=[i for i,x in enumerate(ts) if x>60e-6]
    print(fb,"v0 %.3f..%.3f v2 %.3f..%.3f yi %.3f..%.3f amp v0 %.3f v2 %.3f pts %d %.0fs"%(min(a[i] for i in sel),max(a[i] for i in sel),min(b[i] for i in sel),max(b[i] for i in sel),min(c[i] for i in sel),max(c[i] for i in sel),abs(line(ts,a,fb,100e-6-2/fb,100e-6)),abs(line(ts,b,fb,100e-6-2/fb,100e-6)),len(ts),time.time()-t))
