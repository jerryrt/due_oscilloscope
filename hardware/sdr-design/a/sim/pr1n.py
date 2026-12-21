# Candidates for the falling-rail fault, no RF: A1/A0 op-amp outputs forced to the top, the Due's 3.3 V falls
# in T; then D2 low by firmware (pin dip). Switch and gate thresholds at both ends.
# usage: pr1n.py NPROC CIRCUIT...   (old, roi2k2, roi4k7, divider, new)
import sys, re
from multiprocessing import Pool
exec(open("sim/pr1k.py").read().split('R = dict(rf=2.0')[0])
old = open("sim/old_step11/circuit.cir").read()
def sub(t, a, b): assert a in t, a; return t.replace(a, b)
CIRS = {"old": old, "new": open("delivery/circuit.cir").read(),
    "roi2k2": sub(sub(old, ".param r_roi=1000", ".param r_roi=2200"), ".param r_roq=1000", ".param r_roq=2200"),
    "roi4k7": sub(sub(old, ".param r_roi=1000", ".param r_roi=4700"), ".param r_roq=1000", ".param r_roq=4700"),
    "divider": sub(old, "Xqdrv pg PWR_EN 0 nsw", "Xqdrv pg gd 0 nsw\nRg1 PWR_EN gd 22k\nRg2 gd 0 10k")}
for k, t in CIRS.items(): open(f"sim/_cand_{k}.cir", "w").write(t)
LO = {"vth_sw": 0.5, "vth_p": 0.5}; HI = {"vth_sw": 1.0, "vth_p": 1.3}
def job(a):
    global CLK, CIR
    cand, kind, tag, q, T = a; CLK = OFFCLK; CIR = f"_cand_{cand}.cir"
    p = dict(q)
    if kind == "fall":
        p.update(vos_skbi=-3.0, vos_skbq=-3.0)
        due = pwl([(0,0),(1e-9,0),(20e-6,3.3),(100e-6,3.3),(100e-6+T,0)])
        return case(f"{cand}_{kind}_{tag}_{T*1e6:g}us", v5=up(5.25,0,20e-6), due=due, mode="rxhi", tstop=100e-6+T+120e-6, step=50e-9 if T < 5e-4 else 200e-9, params=p)
    return case(f"{cand}_{kind}_{tag}", v5="5", due="3.3", mode="rxhi", en=pwl([(0,3.3),(1.0e-3,3.3),(1.00001e-3,0)]),
                loose=("A0","A1","DET","DAC0","DAC1"), diodes=False, step=50e-9, tstop=1.3e-3, params=p)
if __name__ == "__main__":
    A = [(c, "fall", tag, q, T) for c in sys.argv[2:] for tag, q in (("lo", LO), ("hi", HI)) for T in (2e-6, 50e-6, 1e-3)]
    A += [(c, "d2off", tag, q, 0) for c in sys.argv[2:] for tag, q in (("lo", LO), ("hi", HI))]
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, A): print(re.sub(r"FILT.*rail max [0-9.]+ V,?", "", o), flush=True)
