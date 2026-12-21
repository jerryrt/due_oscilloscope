# Targeted re-check after the value combinations: RX gain at 10 kHz (typical and each part alone; 29.7 MHz
# trimmed), RX-10, and TX typical plus the changed parts alone. usage: chk.py NPROC
import sys, numpy as np
from multiprocessing import Pool
exec(open("sim/trim.py").read().split('if __name__ == "__main__":\n    mix')[0])
def gains(P, f):
    g = []
    for gain, t in (("low", 30), ("high", 60)):
        u, l = rx(P, f, gain, 10e3); g += [db(abs(v)) - t for v in (*u, *l)]
    return min(g), max(g)
def one(j):
    f, ref, over = j; P = dict(NOM); P.update(over)
    if f == 29.7e6: P = shift(P, trim(P)[0])
    return f, ref, gains(P, f)
def txj(j):
    f, ref, over = j; P = dict(NOM); P.update(over)
    T = tx(P, f, 30e3); cal = tx_cal(T); lo, hi, sb = tx_lvl(cal, T)
    u = uncal(P, f) if ref == "typ" else 0
    return f, ref, lo, hi, sb, harm(cal, T, f, 30e3)[0], u
if __name__ == "__main__":
    refs = [r for r in PARTS if r not in ("U_MIX", "U_CLK") and corners("rx", r)]
    with Pool(int(sys.argv[1])) as p:
        for f, c in ((6.78e6, "tx"), (13.56e6, "tx"), (27.12e6, "tx")):
            changed = [r for r in PARTS if re.match(r"(Rk1|C[134]t)", r)]
            R = p.map(txj, [(f, "typ", {})] + [(f, r, o) for r in changed for o in corners("tx", r)], chunksize=2)
            print(f"tx {f/1e6}: typ {R[0][2]:+.2f}..{R[0][3]:+.2f} dBm, sideband {R[0][4]:.0f} dB, harm {R[0][5]:.1f} dBc, uncal {R[0][6]:.2f} dB; changed parts alone {min(r[2] for r in R):+.2f}..{max(r[3] for r in R):+.2f} dBm, harm {max(r[5] for r in R):.1f}", flush=True)
        for f in (29.7e6, 6.765e6, 13.56e6):
            P0 = dict(NOM); typ = one((f, "typ", {}))[2]
            a, b = rx(P0, f, "high", 10e3), rx(P0, f, "high", 100e3)
            flat = min(db(abs(b[s][c]) / abs(a[s][c])) for s in (0, 1) for c in (0, 1))
            print(f"rx {f/1e6}: typ {typ[0]:+.2f}..{typ[1]:+.2f} dB, 100 kHz re 10 kHz {flat:+.2f} dB", flush=True)
            R = p.map(one, [(f, r, o) for r in refs for o in corners("rx", r)], chunksize=4)
            lo = min(R, key=lambda r: r[2][0]); hi = max(R, key=lambda r: r[2][1])
            print(f"rx {f/1e6}: {len(R)} one-part cases {lo[2][0]:+.2f} ({lo[1]})..{hi[2][1]:+.2f} ({hi[1]}) dB", flush=True)
            if f != 29.7e6:
                R = p.map(one, [(f, "U_MIX", o) for o in corners("rx", "U_MIX")], chunksize=32)
                print(f"rx {f/1e6}: U_MIX {len(R)} corners {min(r[2][0] for r in R):+.2f}..{max(r[2][1] for r in R):+.2f} dB", flush=True)
