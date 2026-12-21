# image after trim at 29.7 MHz: trim and I/Q correction at 25 C, applied at 15 and 35 C (random drift signs),
# for the typical unit and four extreme mixer corners (the trimmed sweep's ends: code 19, 28, 37)
exec(open("sim/trim.py").read().split('if __name__ == "__main__":\n    mix')[0])
mix = corners("rx", "U_MIX"); R = [job(("m", o)) for o in mix[::16]]
pick = [("typ", {})] + [(w[0], w[1]) for w in (min(R, key=lambda r: r[5]), max(R, key=lambda r: r[6]), min(R, key=lambda r: r[2]), max(R, key=lambda r: r[2]))]
rng = np.random.default_rng(7); irr = 999
tcp = [r["param"] for r in ROWS if r["param"] in USED and not r["param"].startswith(("vos", "ten", "tdis", "duty", "skew"))]
for _, over in pick:
    P = dict(NOM); P.update(over); P = shift(P, trim(P)[0])
    for temp in (15, 35):
        Q = drift(P, tcp, temp, rng)
        for gain in ("low", "high"):
            for f in (10e3, 30e3, 100e3):
                irr = min(irr, rx_irr(rx_cal(*rx(P, fc, gain, f)), *rx(Q, fc, gain, f)))
    print(f"corner done, worst image so far {irr:.1f} dB", flush=True)
