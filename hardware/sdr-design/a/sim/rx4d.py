# RX-4 nominal on delivery/noise.cir with C at A1/A0 at the old 220 pF and the new 470 pF
exec(open("sim/rx4b.py").read().split('# figure name')[0])
for fc in FC:
    out = []
    for c in (220e-12, 470e-12):
        P = {"c_cpini": c, "c_cpinq": c}
        g = gains((fc, "high", P, 5, 25, "d"))
        out.append(noisedbm((fc, P, 5, 25, g["G30"], g["G100"], "dn")))
    print("RX-4 %g MHz nominal: %.2f dBm per 25 kHz at 220 pF, %.2f at 470 pF" % (fc / 1e6, *out), flush=True)
