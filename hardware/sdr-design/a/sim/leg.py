# RX gain span at 10 kHz against the leg resistance, at the mixer's and clock chip's worst corners
import sys, itertools
exec(open("sim/sy23.py").read().split('if __name__')[0])
def span(fc, over):
    g = []
    for gain in ("low", "high"):
        u, l = rx({**NOM, **over}, fc, gain, 10e3); t = 30 if gain == "low" else 60
        g += [db(abs(v)) - t for v in (*u, *l)]
    return min(g), max(g)
def mix(ron, ca, cb, alt, a=1e-9, b=5.5e-9, c=4e-9, d=1e-9):
    o = {"ron": ron, "cio_a": ca, "cio_b": cb}
    for k in range(4):
        w = k % 2 == 0
        o[f"ten_r{k}"], o[f"tdis_r{k}"] = (a, b) if w != alt else (c, d)
    return o
for R in (43, 68, 100, 150):
    leg = {f"r_rlr{k}": R for k in range(4)}
    for fc in (6.765e6, 29.7e6):
        C = [{}, mix(15, 22e-12, 4e-12, False), mix(5, 15e-12, 4e-12, False), mix(15, 22e-12, 4e-12, True), mix(5, 15e-12, 4e-12, True)]
        C += [dict(duty0=.45, duty1=.55, skew=5e-10), dict(duty0=.55, duty1=.45, skew=-5e-10)]
        r = [span(fc, {**leg, **c}) for c in C]
        print(R, fc / 1e6, "nom %+.2f..%+.2f" % r[0], "worst %+.2f..%+.2f" % (min(x[0] for x in r), max(x[1] for x in r)), flush=True)
