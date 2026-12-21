# RX gain at 10 kHz, periodic solve: typical three carriers; 29.7 MHz mixer corners without and with the phase trim
exec(open("sim/trim.py").read().split('if __name__ == "__main__":\n    mix')[0])
def gains(P, f):
    g = []
    for gain, t in (("low", 30), ("high", 60)):
        u, l = rx(P, f, gain, 10e3); g += [db(abs(v)) - t for v in (*u, *l)]
    return min(g), max(g)
for f in (6.765e6, 13.56e6, 29.7e6): print("typ %g MHz: %+.2f..%+.2f dB" % (f / 1e6, *gains(dict(NOM), f)), flush=True)
R = [job(("m", o)) for o in corners("rx", "U_MIX")]
print("29.7 mixer corners without trim %+.2f..%+.2f dB, with %+.2f..%+.2f dB" % (min(r[7][0] for r in R), max(r[7][1] for r in R), min(r[5] for r in R), max(r[6] for r in R)))
