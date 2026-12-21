# RX gain at 29.7 MHz with CLK1's phase code trimmed per unit: the code (nominal 28, one step = a quarter
# VCO period) that makes |I| = |Q| for a +10 kHz tone at high gain, then both gains and both signs judged.
# Cases as SY-23: typical, each part alone at every corner (U_MIX: 2048; U_CLK: 8), plus U_MIX x U_CLK.
import sys, itertools, numpy as np
from multiprocessing import Pool
exec(open("sim/sy23.py").read().split('if __name__')[0])
fc = 29.7e6; STEP = 1 / (4 * 28 * lo_of(fc))
def shift(P, code): Q = dict(P); Q["skew"] = P["skew"] + (code - 28) * STEP; return Q
def ratio(P):
    p, m = rx(P, fc, "high", 10e3); return db(abs(p[0]) / abs(p[1]))    # A1 (I) over A0 (Q), +10 kHz
def trim(P):
    r0 = ratio(P); seen = {28: r0}
    c = min(37, max(19, 28 - round(1.6 * r0)))
    while True:
        for k in (c - 1, c, c + 1):
            if 19 <= k <= 37 and k not in seen: seen[k] = ratio(shift(P, k))
        best = min(seen, key=lambda k: abs(seen[k]))
        if best == c: return c, r0, seen[c]
        c = best
def span(P):
    g = []
    for gain, t in (("low", 30), ("high", 60)):
        u, l = rx(P, fc, gain, 10e3); g += [db(abs(v)) - t for v in (*u, *l)]
    return min(g), max(g)
def job(c):
    ref, over = c; P = dict(NOM); P.update(over)
    u0 = span(P); code, r0, r1 = trim(P); lo, hi = span(shift(P, code))
    return ref, over, code, r0, r1, lo, hi, u0
if __name__ == "__main__":
    mix = corners("rx", "U_MIX"); clk = corners("rx", "U_CLK")
    one = [("typ", {})] + [(r, c) for r in PARTS if r not in ("U_MIX", "U_CLK") and corners("rx", r) for c in corners("rx", r)] + [("U_CLK", c) for c in clk] + [("U_MIX", c) for c in mix]
    both = [("MIXxCLK", {**a, **b}) for a in mix for b in clk]
    with Pool(int(sys.argv[1])) as p:
        def rep(name, cases):
            R = p.map(job, cases, chunksize=8)
            lo = min(R, key=lambda r: r[5]); hi = max(R, key=lambda r: r[6])
            print(f"{name}: {len(R)} cases")
            print(f"  untrimmed {min(r[7][0] for r in R):+.2f}..{max(r[7][1] for r in R):+.2f} dB; I/Q before trim {min(r[3] for r in R):+.2f}..{max(r[3] for r in R):+.2f} dB")
            print(f"  trimmed   {lo[5]:+.2f}..{hi[6]:+.2f} dB; codes {min(r[2] for r in R)}..{max(r[2] for r in R)}; worst |I/Q| left {max(abs(r[4]) for r in R):.2f} dB")
            print(f"  low end by {lo[0]} code {lo[2]}, high end by {hi[0]} code {hi[2]}", flush=True)
            return [lo, hi, max(R, key=lambda r: r[2]), min(R, key=lambda r: r[2])]
        W = rep("one part at a time (SY-23)", one)
        # image: trim, correct at 25 C, drift to 15/35 C
        rng = np.random.default_rng(7); irr = 999; flat = 999; unc = []
        tcp = [r["param"] for r in ROWS if r["param"] in USED and not r["param"].startswith(("vos", "ten", "tdis", "duty", "skew"))]
        units = [({}, 28)] + [(w[1], w[2]) for w in W]
        for n in range(15):
            over, code = units[n % 5]; P = dict(NOM); P.update(over); P = shift(P, code)
            for temp in (15, 35):
                Q = drift(P, tcp, temp, rng)
                for gain in ("low", "high"):
                    for f in (10e3, 30e3, 100e3):
                        x = rx(P, fc, gain, f); irr = min(irr, rx_irr(rx_cal(*x), *rx(Q, fc, gain, f)))
                        if temp == 15: unc.append(rx_irr((np.array([1, -1j]) / 1, np.array([1, 1j])), *x))
                        a = rx(P, fc, gain, 10e3); flat = min(flat, min(db(abs(x[s][c]) / abs(a[s][c])) for s in (0, 1) for c in (0, 1)))
        print(f"after trim, I/Q correction at 25 C, at 15/35 C: worst image {irr:.1f} dB; level re 10 kHz {flat:+.2f} dB")
        rep("mixer and clock corners together (extra)", both)
