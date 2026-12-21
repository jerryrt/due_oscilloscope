# PR-1 falling rail and D2-off dip for clamp feed resistors (A pins forced to the top, thresholds low)
import sys, re
exec(open("sim/pr1n.py").read().split('if __name__')[0])
def j2(a):
    global CLK, CIR
    R, kind, T = a; CLK = OFFCLK; CIR = "../delivery/circuit.cir"
    p = dict(LO, r_rgf=R)
    if kind == "fall":
        p.update(vos_skbi=-3.0, vos_skbq=-3.0)
        due = pwl([(0,0),(1e-9,0),(20e-6,3.3),(100e-6,3.3),(100e-6+T,0)])
        o = case(f"R{R}_fall_{T*1e6:g}us", v5=up(5.25,0,20e-6), due=due, mode="rxhi", tstop=220e-6+T, step=50e-9 if T<5e-4 else 200e-9, params=p)
    else:
        p["en_th"] = 10
        o = case(f"R{R}_d2off_railoff", v5="5.25", due="3.3", mode="rxhi", en=pwl([(0,3.3),(1.0e-3,3.3),(1.00001e-3,0)]), loose=("A0","A1","DET","DAC0","DAC1"), diodes=False, step=50e-9, tstop=1.3e-3, params=p)
    return re.sub(r"FILT.*rail max [0-9.]+ V,?", "", o)
if __name__ == "__main__":
    with Pool(4) as p:
        for o in p.imap_unordered(j2, [(R, k, T) for R in (1000, 470, 330) for k, T in (("fall", 1e-3), ("fall", 50e-6), ("fall", 5e-6), ("d2off", 0))]): print(o, flush=True)
