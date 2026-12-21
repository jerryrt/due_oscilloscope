exec(open("sim/run.py").read())
import time, sys
def rx(fc, gain, off=30e3, level=None, T=300e-6, tstep=4e-9, tag="rx1", **kw):
    o, lo = drive("rx", fc, gain, kw.get("jumper"))
    G = 31.6 if gain == "low" else 1000
    Vm = level if level is not None else 0.5 / G
    extra = f"""Vrf s 0 SIN(0 {2*Vm} {lo+off})
Rrf s RF_RX 50
Vd0 DAC0 0 1.65
Vd1 DAC1 0 1.65"""
    t = time.time()
    (ts, a1, a0, filt), lo = run(tag, "rx", fc, extra, ["v(a1)", "v(a0)", "v(filt)"], T, tstep, gain=gain, **kw)
    n = int((T - 100e-6) * abs(off) + 1e-9); t0 = T - n / abs(off)
    gi = abs(line(ts, a1, abs(off), t0, T)) / Vm; gq = abs(line(ts, a0, abs(off), t0, T)) / Vm
    return gi, gq, time.time() - t, max(a1), min(a1), len(ts)
if __name__ == "__main__":
    fc = float(sys.argv[1]); gain = sys.argv[2]
    r = rx(fc, gain)
    print("fc %g %s: GI %.1f dB GQ %.1f dB  t=%.0fs A1 max %.2f min %.2f pts %d" % (fc, gain, 20*math.log10(r[0]), 20*math.log10(r[1]), r[2], r[3], r[4], r[5]))
