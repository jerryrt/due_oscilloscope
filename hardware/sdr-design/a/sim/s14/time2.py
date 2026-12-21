import time, sys
exec(open("sim/s14/common.py").read())
open("sim/_s14_t.cir","w").write(trimcir(base))
src = open("sim/pr1h.py").read()
for name, cir, opt in (("full", "_s13.cir", ""), ("full_klu", "_s13.cir", " klu"), ("trim", "_s14_t.cir", ""), ("trim_klu", "_s14_t.cir", " klu")):
    exec(compile(src.split('M = ("reset"')[0].split('exec(open("sim/run.py").read())')[0], "h", "exec")) if False else None
    CLK, CIR = RUNCLK, cir; t0 = time.time()
    if opt:
        import subprocess as sp
        real = sp.run
        def patched(a, **k):
            if a[0] == "ngspice":
                p = "sim/" + a[2]; s = open(p).read(); open(p, "w").write(s.replace("method=gear", "method=gear klu"))
            return real(a, **k)
        sp.run = patched
    o = case("tm_" + name, up(5,0,2e-6), up(3.3,0,2e-6), "rxhi", rf=2.0, step=5e-9, tstop=18e-6)
    if opt: sp.run = real
    print(name, time.time()-t0, o[-90:], flush=True)
