# TX-8 while calibrating: CLK2 on (drive.py --cal), 29.7 MHz, low gain, port loaded by a silent 50 ohm.
# With the argument `startup`: the start-up check's tone instead, CLK2 at LO + 30 kHz (drive.py --startup, a second receive state).
# Total port power = mean square of v(RF_RX) over 200 us / 50 (every line at once, DC included).
import sys, math, subprocess, numpy as np
src = open("sim/run.py").read().replace('o, lo = drive(mode, fc, gain, jumper)', 'o, lo = drive(mode, fc, gain, jumper)\n    o = subprocess.run(["python3","delivery/drive.py","--mode",mode,"--carrier",repr(fc),"--gain",gain,"--startup" if "startup" in sys.argv else "--cal"],capture_output=True,text=True,check=True).stdout').replace("timeout=1200", "timeout=4800").replace(".tran {tstep}", ".save {' '.join(save)}\n.tran {tstep}")
exec(src)
ex = "Rrf RF_RX 0 50\nVd0 DAC0 0 1.65\nVd1 DAC1 0 1.65"
(t, v, a1), _ = run("r14tx8" + ("s" if "startup" in sys.argv else ""), "rx", 29.7e6, ex, ["v(rf_rx)", "v(a1)"], 330e-6, 1.5e-9, gain="low", tstart=30e-6,
                    opts="method=gear klu interp reltol=5e-3 abstol=1e-9 vntol=1e-5 chgtol=1e-14")
t, v, a1 = map(np.array, (t, v, a1))
for a, b in ((100e-6, 300e-6), (130e-6, 330e-6)):
    n = int((b - a) / 1e-9); g = a + np.arange(n) * (b - a) / n; x = np.interp(g, t, v)
    print(f"window {a*1e6:.0f}..{b*1e6:.0f} us: total port power {10*math.log10(np.mean(x*x)/50*1e3):.1f} dBm, peak {np.abs(x).max()*1e3:.2f} mV", flush=True)
m = t >= 30e-6; print(f"A1 during tone: {a1[m].min():.3f}..{a1[m].max():.3f} V")
