# Mechanism check, no RF (fast): receive, switches on, the A1/A0 op-amp outputs held high (3.05 V, as a signal
# peak would) or idle, then the Due's 3.3 V falls in T. Current into the Due through its clamp diodes.
import sys
from multiprocessing import Pool
exec(open("sim/pr1k.py").read().split('R = dict(rf=2.0')[0])
def job(a):
    global CLK, CIR
    name, level, T = a; CLK = OFFCLK; CIR = "../delivery/circuit.cir"
    due = pwl([(0,0),(1e-9,0),(20e-6,3.3),(100e-6,3.3),(100e-6+T,0)])
    p = {"vos_skbi": level, "vos_skbq": level} if level else {}
    return case(name, v5=up(5,0,20e-6), due=due, mode="rxhi", tstop=100e-6+T+120e-6, step=50e-9, params=p)
if __name__ == "__main__":
    with Pool(4) as p:
        for o in p.imap_unordered(job, [(f"m_{n}_{int(T*1e6)}us", v, T) for n, v in (("idle", 0), ("peak", -1.4), ("top", -2.4), ("full", -3.0)) for T in (5e-6, 50e-6, 1e-3)]): print(o, flush=True)
