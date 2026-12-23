# One stored number: the time shift found at 29.7 MHz, applied at the other carriers. Mixer corners.
exec(open("sim/trim.py").read().split('if __name__ == "__main__":\n    mix')[0])
def gains(P, f):
    g = []
    for gain, t in (("low", 30), ("high", 60)):
        u, l = rx(P, f, gain, 10e3); g += [db(abs(v)) - t for v in (*u, *l)]
    return min(g), max(g)
def one(over):
    P = dict(NOM); P.update(over); code = trim(P)[0]; dt = (code - 28) * STEP
    out = []
    for f in (6.765e6, 13.56e6):
        n = min(int(870e6 // f) // 2 * 2, 118); step = 1 / (4 * n * lo_of(f))
        Q = dict(P); Q["skew"] = P["skew"] + max(-9, min(9, round(dt / step))) * step
        out.append(gains(Q, f))
    return out
if __name__ == "__main__":
    M = corners("rx", "U_MIX")
    with Pool(3) as p: R = p.map(one, M, chunksize=16)
    for i, f in enumerate((6.765, 13.56)):
        print(f"{f} MHz, mixer corners, 29.7 MHz shift applied: {min(r[i][0] for r in R):+.2f}..{max(r[i][1] for r in R):+.2f} dB ({len(R)} cases)", flush=True)
