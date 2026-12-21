# Receive-state port power (TX-8): LO leakage with op-amp offsets at their ends, and the CLK2 test tone;
# and the tone's level at A1/A0 (the start-up check that the clock chip runs).
import sys, math, numpy as np
sys.path.insert(0, "sim"); from hb import *
rng = np.random.default_rng(5)
dbm = lambda p: 10 * math.log10(max(p, 1e-30) * 1e3)
for fc in (6.765e6, 13.56e6, 29.7e6):
    lo = lo_of(fc); H = 32
    worst = 0
    for trial in range(8):      # offsets of all op amps, random signs (more than one part at once)
        P = {**NOM, **{p: (0.0016 if rng.integers(2) else -0.0016) for p in NOM if p.startswith("vos")}}
        N = Net(P, fc, "rx", "high", 1.0, H, load=True, src={"vr": 3.3, "DAC0": 1.65, "DAC1": 1.65})
        v = solve(N, P, [(4, 0)], ["ant"])[0][0]
        worst = max(worst, sum((2 * abs(v[H + m])) ** 2 / 100 for m in range(1, H + 1) if m * lo <= 200e6))
    ft = lo + 30e3; tone = 0; adc = {}
    for n in range(1, int(200e6 / ft) + 1, 2):
        N = Net(NOM, fc, "rx", "high", n * ft, H if n < 8 else 1)
        if n == 1:
            a1, a0, ant = solve(N, NOM, [(3, 0)], ["A1", "A0", "ant"])[0]
            adc["high"] = (abs(a1[H - 1]), abs(a0[H - 1]))
            v = ant
        else:
            v = N.Ws[:, N.ids["ant"], 3]       # direct path only for the tone's harmonics
            v = v[N.H:N.H + 1]
        amp = 2 * 3.3 / (math.pi * n)
        tone += (amp * np.linalg.norm(v)) ** 2 / 100
    N = Net(NOM, fc, "rx", "low", ft, H)
    a1, a0 = solve(N, NOM, [(3, 0)], ["A1", "A0"])[0]
    k = 2 * 3.3 / math.pi
    print(f"{fc/1e6:g} MHz: LO leakage {dbm(worst):.1f} dBm, tone {dbm(tone):.1f} dBm, total {dbm(worst + tone):.1f} dBm; "
          f"tone 30 kHz at A1 {k*abs(a1[H-1])*1e3:.1f} mV pk low gain, {k*adc['high'][0]*1e3:.0f} mV pk high gain", flush=True)
