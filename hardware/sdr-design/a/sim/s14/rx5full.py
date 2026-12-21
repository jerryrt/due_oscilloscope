# Calibrated RX-5 on the whole delivery/circuit.cir: 300 us transients, fit over 100..300 us.
# usage: rx5full.py NPROC carrier:gain:corner:vth:v5...   corner = nom, lo or hi (mixer corner needing the end codes)
import sys, math, json, subprocess, numpy as np
from multiprocessing import Pool
src = open("sim/run.py").read().replace('o, lo = drive(mode, fc, gain, jumper)', 'o, lo = drive(mode, fc, gain, jumper)\n    o = subprocess.run(["python3","delivery/drive.py","--mode",mode,"--carrier",repr(fc),"--gain",gain,"--trim",str(TRIM)],capture_output=True,text=True,check=True).stdout').replace("timeout=1200", "timeout=4800").replace(".tran {tstep}", ".save {' '.join(save)}\n.tran {tstep}")
exec(src)
rxt = open("sim/rxt.py").read(); exec(rxt[rxt.index("def fit"):rxt.index("TGT=")])
K = json.load(open("sim/s14/corner.json")); K["nom"] = [28, {}]
def one(j):
    global TRIM
    fc, gain, corner, vth, v5 = j.split(":"); fc = float(fc) * 1e6; code, params = K[corner]
    n = min(int(870e6 // fc) // 2 * 2, 118)
    TRIM = n + round((code - 28) / (4 * 28 * 29.7e6) * 4 * n * fc)
    G = 10 ** ({"low": 30, "high": 60}[gain] / 20); off = 100e3; T = 300e-6; tag = "r14" + j.replace(":", "_").replace(".", "p")
    def sim(Vm, tag):
        o, lo = drive("rx", fc, gain)
        ex = f"Vrf s 0 SIN(0 {2*Vm} {lo+off})\nRrf s RF_RX 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65"
        (ts, a1, a0), _ = run(tag, "rx", fc, ex, ["v(a1)", "v(a0)"], T, 5e-9, gain=gain, params=dict(params, vth_sw=float(vth)), v5=f"V5 V5 0 {v5}",
            opts="method=gear klu interp reltol=1e-2 abstol=1e-9 vntol=1e-4 chgtol=1e-13 trtol=10")
        return np.array(ts), np.array(a1), np.array(a0)
    try:
        t, a1, a0 = sim(0.1 * 1.6 / G, tag + "s")
        Gm = [fit(t, y, off, 100e-6, T)[0] / (0.1 * 1.6 / G) for y in (a1, a0)]; Vm = 1.6 / max(Gm)
        print(f"{j} code {TRIM}: small-signal {20*math.log10(Gm[0]):.2f}/{20*math.log10(Gm[1]):.2f} dB", flush=True)
        t, a1, a0 = sim(Vm, tag)
    except Exception as e:
        return f"{j}: NOT RUN ({type(e).__name__} {str(e)[-100:]})"
    out = []
    for y, g in zip((a1, a0), Gm):
        h, res, v = fit(t, y, off, 100e-6, T); out.append((20 * math.log10(h / Vm / g), 20 * math.log10(res / (h / math.sqrt(2))), v.min(), v.max()))
    return (f"{j} code {TRIM}: gain re small {out[0][0]:+.2f}/{out[1][0]:+.2f} dB, residue {max(o[1] for o in out):.1f} dBc, pins {min(o[2] for o in out):.2f}..{max(o[3] for o in out):.2f} V")
if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(one, sys.argv[2:], chunksize=1): print(o, flush=True)
