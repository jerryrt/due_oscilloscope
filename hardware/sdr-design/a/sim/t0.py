import sys, time, math, numpy as np
sys.path.insert(0, "sim"); from hb import *
db = lambda x: 20 * math.log10(x)
for H in (24, 40, 64):
    for fc in (6.765e6, 13.56e6, 29.7e6):
        t = time.time(); out = []
        for gain in ("low", "high"):
            for f in (10e3, 100e3):
                N = Net(NOM, fc, "rx", gain, f, H)
                u, l = solve(N, NOM, [(0, 1), (0, -1)], ["A1", "A0"])
                out += [db(abs(x[k, H])) - (30 if gain == "low" else 60) for x in (u, l) for k in (0, 1)]
        print(H, fc, " ".join(f"{v:+.2f}" for v in out), f"{time.time()-t:.2f}s", flush=True)
