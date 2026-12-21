# pr1h with the clocks running (mixer commutating) and +10 dBm at 13.56 MHz; also D2-off with the FET
# capacitances scaled. usage: pr1k.py NPROC NAME...
import sys, subprocess
from multiprocessing import Pool
src = open("sim/pr1h.py").read().split('M = ("reset"')[0]
src = src.replace("timeout=500", "timeout=TMO")
src = src.replace('Vclk0 clk0 0 0\\nVclk1 clk1 0 0\\n', '{CLK}\\n')
src = src.replace("../delivery/circuit.cir\\n", "{CIR}\\n")
TMO = 1500
exec(src)
o = subprocess.run(["python3","delivery/drive.py","--mode","rx","--carrier","13.56e6","--gain","high"],capture_output=True,text=True,check=True).stdout
RUNCLK = "\n".join(l for l in o.splitlines() if l.startswith(("Vclk0","Vclk1")))
OFFCLK = "Vclk0 clk0 0 0\nVclk1 clk1 0 0"
txt = open("delivery/circuit.cir").read()
for m in (1.5, 2, 2.5, 3):
    open(f"sim/_cir_x{m}.cir","w").write(txt.replace("Cg g s 55p", f"Cg g s {55*m}p").replace("Cgd g d 5.4p", f"Cgd g d {5.4*m}p"))
R = dict(rf=2.0, step=4e-9)
up5 = up(5,0,50e-6); 
both = dict(v5=up(5,0,20e-6), due=pwl([(0,0),(1e-9,0),(20e-6,3.3),(120e-6,3.3),(170e-6,0)]))
C = {}
for m in ("rxhi","tx"):
    C[f"c_{m}_v5_first"]  = dict(v5=up(5,0,50e-6), due=up(3.3,100e-6,50e-6), mode=m, tstop=260e-6, **R)
    C[f"c_{m}_due_first"] = dict(v5=up(5,100e-6,50e-6), due=up(3.3,0,50e-6), mode=m, tstop=260e-6, **R)
    C[f"c_{m}_due_down"]  = dict(mode=m, tstop=280e-6, **both, **R)
    C[f"cv_{m}_due_down"] = dict(mode=m, tstop=280e-6, diodes=False, **both, **R)
C["c_rxhi_v5_down"] = dict(mode="rxhi", tstop=280e-6, due=up(3.3,0,20e-6), v5=pwl([(0,0),(20e-6,5),(120e-6,5),(170e-6,0)]), **R)
# short forms (5 us ramps, one 100 us window and a bit), in case the long ones hit their cap
Q = dict(rf=2.0, step=5e-9)
for m in ("rxhi","tx"):
    C[f"q_{m}_v5_first"] = dict(v5=up(5,0,5e-6), due=up(3.3,10e-6,5e-6), mode=m, tstop=115e-6, **Q)
    C[f"q_{m}_due_down"] = dict(mode=m, tstop=140e-6, v5=up(5,0,5e-6), due=pwl([(0,0),(5e-6,0),(10e-6,3.3),(30e-6,3.3),(40e-6,0)]), **Q)
# shortest form: 2 us ramps, 60 us in all; the average is then over the whole run, not 100 us
for m in ("rxhi","tx"):
    C[f"z_{m}_due_down"] = dict(mode=m, tstop=60e-6, v5=up(5,0,2e-6), due=pwl([(0,0),(2e-6,0),(4e-6,3.3),(35e-6,3.3),(37e-6,0)]), rf=2.0, step=5e-9)
    C[f"z_{m}_v5_first"] = dict(mode=m, tstop=60e-6, v5=up(5,0,2e-6), due=up(3.3,30e-6,2e-6), rf=2.0, step=5e-9)
# step 12: the failing cases on the clamped gate, at the switch threshold's low end
for n in ("z_rxhi_due_down", "q_rxhi_due_down"):
    C["n" + n] = dict(C[n], params={"vth_sw": 0.5, "vth_p": 0.5})
C["n_rf_50us"] = dict(mode="rxhi", tstop=160e-6, rf=2.0, step=5e-9, v5=up(5,0,5e-6), due=pwl([(0,0),(5e-6,0),(10e-6,3.3),(30e-6,3.3),(80e-6,0)]), params={"vth_sw": 0.5, "vth_p": 0.5})
S = {}
for m in (1, 1.5, 2, 2.5, 3):
    for rail, mode in (("on","rxhi"),("off","rxhi")):
        q = dict(en_th=10) if rail=="off" else {}
        q.update(vth_sw=1.0, vth_p=1.3, vth_q=2.5)
        S[f"s_x{m}_rail{rail}"] = dict(v5="5", due="3.3", mode=mode, en=pwl([(0,3.3),(1.0e-3,3.3),(1.00001e-3,0)]),
            loose=("A0","A1","DET","DAC0","DAC1"), diodes=False, step=50e-9, tstop=1.3e-3, params=q, _m=m)
C.update(S)
def job(n):
    global CLK, CIR
    a = dict(C[n]); m = a.pop("_m", 1)
    CLK = RUNCLK if n[0] in "cqzn" else OFFCLK
    CIR = "../delivery/circuit.cir" if m == 1 else f"_cir_x{m}.cir"
    return case(n, **a)
if __name__ == "__main__":
    names = [k for a in sys.argv[2:] for k in C if k.startswith(a)]
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, names): print(o, flush=True)
