# RX gain after the step-13 calibration: code picked at 29.7 MHz, low gain, CLK2 fundamental into the open port,
# N capped at 118 so the stored shift never needs a code above 127. Mixer corners, both gains, both signs.
exec(open("sim/trim.py").read().split('if __name__ == "__main__":\n    mix')[0])
opencache={(o["cio_a"],o["cio_b"]):Net(dict(NOM,**o),fc,"rx","low",10e3,20,load=False) for o in [dict(cio_a=a,cio_b=b) for a in (1.5e-11,2.2e-11) for b in (4e-12,6e-12)]}
def ratio(P):
    Nopen=opencache[tuple(P[x] for x in ("cio_a","cio_b"))]
    p=solve(Nopen,P,[(3,1)],["A1","A0"])[0][:,20]
    return db(abs(p[0])/abs(p[1]))
def gains(P, f):
    g = []
    for gain, t in (("low", 30), ("high", 60)):
        u, l = rx(P, f, gain, 10e3); g += [db(abs(v)) - t for v in (*u, *l)]
    return min(g), max(g)
def one(over):
    P = dict(NOM); P.update(over); code = trim(P)[0]; dt = (code - 28) * STEP
    out = []
    for f in (6.765e6, 13.56e6, 29.7e6):
        n = min(int(870e6 // f) // 2 * 2, 118); step = 1 / (4 * n * lo_of(f))
        Q = dict(P); Q["skew"] = P["skew"] + max(-9, min(127-n,9, round(dt / step))) * step
        out.append(gains(Q, f))
    return out+[code]
if __name__ == "__main__":
    M = corners("rx", "U_MIX")
    with Pool(3) as p: R = p.map(one, M, chunksize=16)
    for i, f in enumerate((6.765, 13.56,29.7)):
        print(f"{f} MHz, mixer corners, 29.7 MHz shift applied: {min(r[i][0] for r in R):+.2f}..{max(r[i][1] for r in R):+.2f} dB ({len(R)} cases)", flush=True)
    print(sum(r[3]>29 for r in R),min(r[3] for r in R),max(r[3] for r in R))
