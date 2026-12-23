# Combined extremes (thresholds, leakage, RC, rail) and the D3-D7 shutdown voltages. Clocks off.
# usage: extremes.py NPROC OUT
import sys, re
from multiprocessing import Pool
exec(open("sim/s14/common.py").read())
leak = base.replace("I = 100n*tanh(V(d,s)/0.1)", "I = 1u*tanh(V(d,s)/0.1)").replace("I = 1u*tanh(V(s,d)/0.1)", "I = 10u*tanh(V(s,d)/0.1)")
assert leak != base and leak.count("I = 10u*") == 1
open("sim/_s14_leak.cir", "w").write(leak)
def val(n): return float(re.search(r"\.param " + n + r"=(\S+)", base)[1])
def rc(k, hi=True):   # every listed resistor and capacitor at one end
    p = {}
    for n in ("r_rgf","r_rgg","r_rpe","r_rpg","r_rswg","r_rpdrxen","r_rpdtxen","r_rpdgainl","r_rpdscln","r_rpdsdan"): p[n] = val(n) * (1.01 if k else 0.99)
    for n in ("c_csw","c_cswp","c_cswq","c_cpini","c_cpinip","c_cpiniq","c_cpinq","c_cpinqp","c_cpinqq","c_cad"): p[n] = val(n) * (0.95 if k else 1.05)
    p.update(c_crl=val("c_crl") * (1.1 if hi else 0.9), c_cdc=1e-7 * (1.1 if hi else 0.9))
    return p
def down(v, at, t): return pwl([(0,0),(1e-9,0),(20e-6,v),(at,v),(at+t,0)])
C = {}
for T in (50e-6, 1e-3):
    for ld, i_fixed in (("noload", 0.001), ("load", 0.072)):
        for lk in ("typleak", "maxleak"):
            for d, tag in ((True,"i"),(False,"v")):
                for c in (0, 2):
                    p = dict(corner(c), vldo=3.366, i_fixed=i_fixed, vos_skbi=-3.0, vos_skbq=-3.0, **rc(c == 0))
                    C[f"fall_{tag}_{T*1e6:g}us_{ld}_{lk}_c{c}"] = (lk, dict(v5=up(5.25,0,20e-6), due=down(3.3,100e-6,T), mode="rxhi", tstop=220e-6+T, step=100e-9 if T < 5e-4 else 400e-9, params=p, diodes=d))
for m in ("rxhi","rxlo","tx"):
    for d, tag in ((True,"i"),(False,"v")):
        for v5 in (4.5, 5.25):
            p = dict(corner(0), vth_qs=0.5, vth_qd=0.5, vth_q1=0.5, vth_q2=1.0, vldo=3.366, **rc(True))
            C[f"ctl_{tag}_{m}_v{int(v5*100)}"] = ("typleak", dict(v5=up(v5,0,20e-6), due=down(3.3,100e-6,50e-6), mode=m, tstop=270e-6, step=25e-9, params=p, diodes=d))
for c in (0, 1):
    p = dict(corner(c), en_th=10, **rc(c == 0))
    C[f"dip_c{c}"] = ("maxleak", dict(v5="5.25", due="3.3", mode="rxhi", en=pwl([(0,3.3),(1.0e-3,3.3),(1.00001e-3,0)]), loose=("A0","A1","DET","DAC0","DAC1"), diodes=False, step=50e-9, tstop=1.3e-3, params=p))
def job(n):
    global CLK, CIR
    lk, a = C[n]; CLK = OFFCLK; CIR = "_s13.cir" if lk == "typleak" else "_s14_leak.cir"
    return re.sub(r"FILT.*?controls", "controls", case("r14x_" + n, **a))
if __name__ == "__main__":
    out = open(sys.argv[2], "w")
    names = sorted(C, key=lambda n: (not n.startswith("ctl"), "1000us" in n))
    import os
    if os.environ.get("EXT_ONLY"): names = [n for n in names if re.search(os.environ["EXT_ONLY"], n)]      # a screening filter; the complete run sets nothing
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, names): out.write(o + "\n"); out.flush()
