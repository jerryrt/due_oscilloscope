# Combined protection extremes with RF and the mixer switching, FET thresholds split, both supply orders.
# usage: prot.py NPROC OUT NAME...   names: {i|v}_{A|B}_{mode}_{v5first|duefirst}
import sys, re
exec(open("sim/s14/common.py").read())          # pr1s split-threshold circuit in sim/_s13.cir
split_circuit = base
import subprocess
from multiprocessing import Pool
leak = split_circuit.replace("I = 100n*tanh(V(d,s)/0.1)", "I = 1u*tanh(V(d,s)/0.1)").replace("I = 1u*tanh(V(s,d)/0.1)", "I = 10u*tanh(V(s,d)/0.1)")
assert leak.count("I = 10u*") == 1 and "I = 100n*tanh(V(d,s)" not in leak
def val(n): return float(re.search(r"\.param " + n + r"=(\S+)", split_circuit)[1])
R = {n: val(n) * 1.01 for n in ("r_rgf","r_rgg","r_rpe","r_rpg","r_rswg","r_rpdrxen","r_rpdtxen","r_rpdgainl","r_rpdscln","r_rpdsdan")}
for n in ("c_csw","c_cswp","c_cswq","c_cpini","c_cpinip","c_cpiniq","c_cpinq","c_cpinqp","c_cpinqq","c_cad"): R[n] = val(n) * 0.95
R.update(c_crl=val("c_crl") * 1.1, c_cdc=1.1e-7, vldo=3.366)
CORN = {"A": dict(vth_si=0.5, vth_sq=0.5, vth_dt=0.5, vth_dr=0.5, vth_p=0.5, vth_q1=0.5, vth_q2=1.0, vth_q3=0.5, vth_qs=0.5, vth_qd=0.5, en_th=0.3),
        "B": corner(2)}
src = open("sim/s14/routine.py").read().split('def job(n):')[0]
src = src.replace('exec(h)\n', 'h = h.replace("../delivery/circuit.cir\\\\n", "_s15_leak.cir\\\\n"); assert "_s15_leak" in h\nexec(h)\n')
exec(src)
def job(n):
    global CLK
    d, k, m, order = n.split("_")
    CLK = OFFCLK if m == "reset" else RUNCLK
    a = dict(C[f"{d}_{m}_{order}"], params=dict(R, **CORN[k]))
    return case("r15_" + n, rf=2.0, step=float(os.environ.get("PROT_STEP", 5e-9)), **a)      # FILT clamp current included
if __name__ == "__main__":
    open("sim/_s15_leak.cir", "w").write(leak) if sys.argv[2] == "-prep" else None
    if sys.argv[2] != "-prep":
        out = open(sys.argv[2], "a")
        for n in sys.argv[3:]: out.write(job(n) + "\n"); out.flush()
