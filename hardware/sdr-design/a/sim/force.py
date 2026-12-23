# Step 23. Forced simultaneous conduction: the interlock is taken out of the circuit from 250 us on (both mixer enables held low through a 0.5 ohm switch,
# so both sections conduct for the rest of the run), in transmit and in receive, with RF at the antenna (2.0 V peak into 50 ohm, +10 dBm), loaded DACs (the transmit
# case drives them), and the Due's 3.3 V or V5 collapsing in the middle of it (both supply orders). This is the worst of what an overlap, an asynchronous reset or a
# brownout during a transmit could do, with no logic at all deciding anything, so it does not depend on the 74HC14 model. Judged like the protection runs (summary.py
# reads the output as prot-format lines). usage: force.py NPROC OUT NAME...   names: {i|v}_{A|B}_{tx|rxhi}_{v5first|duefirst}
import sys, re
exec(open("sim/s14/common.py").read())          # pr1s split-threshold circuit in sim/_s13.cir
split_circuit = base
import subprocess
from multiprocessing import Pool
leak = split_circuit.replace("I = 100n*tanh(V(d,s)/0.1)", "I = 1u*tanh(V(d,s)/0.1)").replace("I = 1u*tanh(V(s,d)/0.1)", "I = 10u*tanh(V(s,d)/0.1)")
assert leak.count("I = 10u*") == 1 and "I = 100n*tanh(V(d,s)" not in leak
TF = 250e-6
FORCE = (".model swf SW(VT=0.5 VH=0 RON=0.5 ROFF=1G)\nVfc fcc 0 PWL(0 0 %g 0 %g 1)\n" % (TF, TF + 1e-9)
         + "Sfr rxen_n_s 0 fcc 0 swf\nStf txen_n_s 0 fcc 0 swf\n")
i_ = leak.index(".ends sdr"); forced = leak[:i_] + FORCE + leak[i_:]
def val(n): return float(re.search(r"\.param " + n + r"=(\S+)", split_circuit)[1])
R = {n: val(n) * 1.01 for n in ("r_rgf","r_rgg","r_rpe","r_rpg","r_rswg","r_rpdrxen","r_rpdtxen","r_rpdgainl","r_rpdscln","r_rpdsdan")}
for n in ("c_csw","c_cswp","c_cswq","c_cpini","c_cpinip","c_cpiniq","c_cpinq","c_cpinqp","c_cpinqq","c_cad"): R[n] = val(n) * 0.95
R.update(c_crl=val("c_crl") * 1.1, c_cdc=1.1e-7, vldo=3.366)
CORN = {"A": dict(vth_si=0.5, vth_sq=0.5, vth_dt=0.5, vth_dr=0.5, vth_p=0.5, vth_q1=0.5, vth_q2=1.0, vth_q3=0.5, vth_qs=0.5, vth_qd=0.5, en_th=0.3),
        "B": corner(2)}
src = open("sim/s14/routine.py").read().split('def job(n):')[0]
src = src.replace('exec(h)\n', 'h = h.replace("../delivery/circuit.cir\\\\n", "_force.cir\\\\n"); assert "_force" in h\nexec(h)\n')
exec(src)
def job(n):
    global CLK
    d, k, m, order = n.split("_")
    CLK = OFFCLK if m == "reset" else RUNCLK
    a = dict(C[f"{d}_{m}_{order}"], params=dict(R, **CORN[k]))
    for st in (float(os.environ.get("PROT_STEP", 5e-9)), 6e-9, 4e-9, 7e-9, 3e-9):      # ngspice sometimes stops on one step size (two of eight stopped at 5 ns in step 23): the next size, and say which
        o = case("rF_" + n, rf=2.0, step=st, **a)      # FILT clamp current included
        if "NOT RUN" not in o: return o if st == 5e-9 else o + f" [step {st:g} s after a stop at the earlier size]"
    return o
if __name__ == "__main__":
    open("sim/_force.cir", "w").write(forced) if sys.argv[2] == "-prep" else None
    if sys.argv[2] != "-prep":
        out = open(sys.argv[2], "a")
        for n in sys.argv[3:]: out.write(job(n) + "\n"); out.flush()
