# 5 V current per mode from delivery/circuit.cir: what the model draws (every resistive load, the dividers, the gate
# feeds) plus the current each amplifier output really sources, read by a 0 V source in its output lead. The model's
# fixed 55 mA is set to 0; the chips' own currents are added from their datasheets in the report.
# usage: supply.py MODE...   MODE = reset idle rxlo rxhi tx cal
import sys, re, math, subprocess, numpy as np
mode = sys.argv[1]
cir = open("delivery/circuit.cir").read()
amps = [l.split()[0] for l in cir.splitlines() if l.startswith("X") and " opa " in l]
assert len(amps) == 20
assert "Ro y out 100" in cir
open(f"sim/_sup_{mode}.cir", "w").write(cir.replace("Ro y out 100", "Ro y ob 100\nVs ob out 0").replace(".param i_fixed=0.055", ".param i_fixed=0"))
dmode = {"reset": "reset", "idle": "idle", "rxlo": "rx", "rxhi": "rx", "tx": "tx", "cal": "rx"}[mode]
gain = "low" if mode in ("rxlo", "cal") else "high"
fc = 29.7e6 if mode == "cal" else 13.56e6
save = ["i(v5)"] + [f"i(v.x1.{a.lower()}.vs)" for a in amps]
src = open("sim/run.py").read()
src = re.sub(r'\.include \{.*?\}\n', '.include _sup_{MODE}.cir\n', src).replace("{MODE}", mode)
if mode == "cal":
    src = src.replace('o, lo = drive(mode, fc, gain, jumper)', 'o = subprocess.run(["python3","delivery/drive.py","--mode","rx","--carrier",repr(fc),"--gain","low","--cal"],capture_output=True,text=True,check=True).stdout; lo = 29.7e6')
src = src.replace("timeout=1200", "timeout=2500").replace(".tran {tstep}", ".save " + " ".join(save) + "\n.tran {tstep}")
exec(src)
lo = drive(dmode, fc, gain)[1]
T, t0 = (260e-6, 160e-6) if mode == "tx" else (160e-6, 60e-6)
if mode == "tx":
    ex = "Rrf RF_RX 0 50\nVd0 DAC0 0 SIN(1.65 0.9 10k)\nVd1 DAC1 0 SIN(1.65 0.9 10k 0 0 90)"
else:
    rf = 2 * 1.6 / 10 ** ({"rxlo": 30, "rxhi": 60}[mode] / 20) if mode in ("rxlo", "rxhi") else 0
    ex = (f"Vrf s 0 SIN(0 {rf} {lo+1e5})\nRrf s RF_RX 50" if rf else "Rrf RF_RX 0 50") + ("\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65" if mode != "reset" else "")
try:
    cols, _ = run("sup" + mode, dmode, fc, ex, save, T, 5e-9, gain=gain, opts="method=gear klu interp reltol=1e-2 abstol=1e-9 vntol=1e-4 chgtol=1e-13 trtol=10")
    c = np.array(cols); t = c[0]; m = t >= t0
    avg = lambda y: np.trapezoid(y[m], t[m]) / (t[m][-1] - t[m][0])
    i5 = -avg(c[1]); io = sum(avg(np.maximum(c[2 + k], 0)) for k in range(20))
    print(f"{mode}: 5 V current of the model {i5*1e3:.2f} mA, amplifier outputs source {io*1e3:.2f} mA", flush=True)
except Exception as e:
    print(f"{mode}: NOT RUN ({type(e).__name__} {str(e)[-300:]})")
