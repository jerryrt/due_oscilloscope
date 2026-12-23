# RX-5 full scale by transient on a gate-clamp variant. usage: rx5.py NPROC JOB...
# JOB = variant:carrier:gain:vth_sw:trim   (variant new, mix, one, old; trim = CLK1 code or n)
FS = 1.1       # full scale at an ADC pin, peak about 1.65 V (SD-42; 1.35 under SD-41, 1.6 before)
import sys, math, re, subprocess, numpy as np
from multiprocessing import Pool
src = open("sim/run.py").read().replace('"circuit_rx.cir" if rxonly', 'CIRNAME if rxonly')
src = src.replace('o, lo = drive(mode, fc, gain, jumper)', 'o, lo = drive(mode, fc, gain, jumper)\n    if TRIM: o = subprocess.run(["python3","delivery/drive.py","--mode",mode,"--carrier",repr(fc),"--gain",gain,"--trim",TRIM],capture_output=True,text=True,check=True).stdout')
src = src.replace("timeout=1200", "timeout=1300")
exec(src)
rxt = open("sim/rxt.py").read()
exec(rxt[rxt.index("def fit"):rxt.index("TGT=")])
def one(j):
    global CIRNAME, TRIM
    var, fc, gain, vth, trim, v5 = j.split(":"); fc = float(fc) * 1e6; TRIM = None if trim == "n" else trim
    base = open("delivery/circuit.cir" if var == "new" else f"sim/_cand_{var}.cir").read()
    L = []
    for l in base.split("\n"):
        w = l.split(); n = w[0] if w else ""
        if n.startswith(("Rlt", "Stx", "Clt", "Xq1", "Xq2", "Xq3")):
            if n == "Xq1": L.append("Vce ce 0 5")
            continue
        L.append(l)
    CIRNAME = f"_rx5_{var}{int(fc/1e6)}{gain}{int(float(v5)*100)}.cir"; open("sim/" + CIRNAME, "w").write("\n".join(L))
    G = 10 ** ({"low": 30, "high": 60}[gain] / 20); off = 100e3; T = 160e-6
    tag = f"f{var}{int(fc/1e6)}{gain}{int(float(vth)*100)}{trim}v{int(float(v5)*100)}"
    def sim(Vm, tag):
        o, lo = drive("rx", fc, gain)
        ex = f"Vrf s 0 SIN(0 {2*Vm} {lo+off})\nRrf s RF_RX 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65"
        (ts, a1, a0, sw), _ = run(tag, "rx", fc, ex, ["v(a1)", "v(a0)", "v(x1.swg)"], T, 5e-9, gain=gain, rxonly=True, params={"vth_sw": float(vth)}, v5=f"V5 V5 0 {v5}")
        return np.array(ts), np.array(a1), np.array(a0), np.array(sw)
    try:
        t, a1, a0, sw = sim(0.1 * FS / G, tag + "s")
        Gm = [fit(t, y, off, 100e-6, T)[0] / (0.1 * FS / G) for y in (a1, a0)]; Vm = FS / max(Gm)
        t, a1, a0, sw = sim(Vm, tag)
    except Exception as e:
        return f"{j}: NOT RUN ({type(e).__name__})"
    out = []
    for y, g in zip((a1, a0), Gm):
        h, res, v = fit(t, y, off, 100e-6, T); out.append((20 * math.log10(h / Vm / g), 20 * math.log10(res / (h / math.sqrt(2))), v.min(), v.max()))
    return (f"{j}: gain re small {out[0][0]:+.2f}/{out[1][0]:+.2f} dB, residue {max(o[1] for o in out):.1f} dBc, pins {min(o[2] for o in out):.2f}..{max(o[3] for o in out):.2f} V, "
            f"small-signal {20*math.log10(Gm[0]):.2f}/{20*math.log10(Gm[1]):.2f} dB, gate {sw[t > 100e-6].min():.2f} V")
if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(one, sys.argv[2:], chunksize=1): print(o, flush=True)
