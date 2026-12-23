# Steps 27 and 29. PR-1 with EVERY FET threshold taken at its own sheet end, independently: the five FETs of the gate network (Qsw1, Qsw2, Qsw3, Qxqdrv, Qp) in all
# 32 combinations of their two ends, each with the five other FETs (Q1, Q2, Q3, Q7, Q8) all low and all high, on the supply falls that read highest in
# sim/s14/extremes.py (50 us and 1,000 us, loaded, maximum leakage, Due side unpowered). current cases: 2 x 32 x 4 Q patterns = 256 runs, voltage cases: 2 x 32 x 2 = 128 runs; no part is tied to or bounded by another.
# usage: fullfact.py NPROC OUT
import sys, itertools
from multiprocessing import Pool
src = open("sim/s14/extremes.py").read().split('if __name__')[0]
exec(src)
G = (("vth_si", 0.5, 1.0), ("vth_sq", 0.5, 1.0), ("vth_dt", 0.5, 1.0), ("vth_dr", 0.5, 1.0), ("vth_p", 0.5, 1.3))
Q = ("vth_q1", "vth_q2", "vth_q3", "vth_qs", "vth_qd")
J = {}
# Q-block patterns (step 29): the five other FETs are four independent groups, not one: all low, all high, Q1-Q3 high with Q7/Q8 low, and Q7/Q8 high with Q1-Q3 low.
# Q1, Q2 and Q3 stay together and Q7 and Q8 stay together inside a pattern (10 FETs in 1024 combinations x 32 = 32,768 runs are not practical); say so wherever this is quoted.
QP = {"ql": dict.fromkeys(Q, 0.5), "qh": dict.fromkeys(Q, 1.0),
      "qa": dict(vth_q1=1.0, vth_q2=1.0, vth_q3=1.0, vth_qs=0.5, vth_qd=0.5), "qb": dict(vth_q1=0.5, vth_q2=0.5, vth_q3=0.5, vth_qs=1.0, vth_qd=1.0)}
for tag, qps in (("i", tuple(QP)), ("v", ("ql", "qh"))):       # current cases on all four patterns, voltage cases on the two outer ones
    for T in ("50us", "1000us"):
        lk, a = C[f"fall_{tag}_{T}_load_maxleak_c0"]
        for qb in qps:
            for bits in itertools.product((0, 1), repeat=5):
                n = f"r29f_{tag}_{T}_{qb}_" + "".join(map(str, bits))
                p = dict(a["params"], **{k: v[b] for (k, *v), b in zip(G, bits)}, **QP[qb])
                J[n] = (lk, dict(a, params=p))
def fjob(n):
    global CLK, CIR
    lk, a = J[n]; CLK = OFFCLK; CIR = "_s13.cir" if lk == "typleak" else "_s14_leak.cir"
    return re.sub(r"FILT.*?controls", "controls", case(n, **a))
if __name__ == "__main__":
    names = sorted(J, key=lambda n: ("1000us" in n, n))
    if len(sys.argv) > 3: names = [n for n in names if re.search(sys.argv[3], n)]
    with Pool(int(sys.argv[1])) as p, open(sys.argv[2], "w") as out:
        for o in p.imap_unordered(fjob, names): out.write(o + "\n"); out.flush()
