import time, sys
exec(open("sim/s14/common.py").read())
open("sim/_s14_t.cir","w").write(trimcir(base))
for cir in ("_s13.cir", "_s14_t.cir"):
    for st in (5e-9, 8e-9):
        CLK, CIR = RUNCLK, cir; t0 = time.time()
        o = case(f"time{int(st*1e9)}{cir[1:4]}", up(5,0,5e-6), up(3.3,0,5e-6), "rxhi", rf=2.0, step=st, tstop=20e-6)
        print(cir, st, time.time()-t0, o[-90:], flush=True)
