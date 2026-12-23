# RX gain after calibration with the mixer's delay corners AND the clock corners (duty, skew) together, and the
# shortest select state those give. usage: corners.py NPROC
import itertools, sys
exec(open("sim/s15/calgain.py").read().rsplit('if __name__ == "__main__":', 1)[0])
opencache[(NOM["cio_a"], NOM["cio_b"])] = Net(dict(NOM), fc, "rx", "low", 10e3, 20, load=False)   # nominal mixer
if __name__ == "__main__":
    M = corners("rx", "U_MIX"); C = corners("rx", "U_CLK")
    cases = [{**m, **c} for m in M for c in C]
    with Pool(int(sys.argv[1])) as p: R = p.map(one, cases, chunksize=32)
    for i, f in enumerate((6.765, 13.56, 29.7)):
        print(f"{f} MHz: {min(r[i][0] for r in R):+.2f}..{max(r[i][1] for r in R):+.2f} dB ({len(R)} cases)")
    with Pool(int(sys.argv[1])) as p: K = p.map(one, C)
    for i, f in enumerate((6.765, 13.56, 29.7)):
        print(f"clock chip alone, {f} MHz: {min(r[i][0] for r in K):+.2f}..{max(r[i][1] for r in K):+.2f} dB ({len(K)} cases)")
    print("codes", min(r[3] for r in R), max(r[3] for r in R), "write check failed", sum(not r[4] for r in R),
          "worst |I/Q| left", round(max(r[5] for r in R), 2))
    T = 1e9 / 29.7e6; least = []                        # ns: CLK0 and CLK1 edges over one period
    for code, d0, d1, sk in itertools.product(range(19, 38), (.45, .55), (.45, .55), (-.5, .5)):
        a = code * T / 112 + sk
        e = sorted([0, d0 * T, a % T, (a + d1 * T) % T]); e.append(e[0] + T)
        least.append((min(y - x for x, y in zip(e, e[1:])), code, d0, d1, sk))
    s = min(least)
    print(f"shortest select state {s[0]:.2f} ns (code {s[1]}, duty {s[2]}/{s[3]}, skew {s[4]:+} ns);"
          f" nominal at code 28 {T / 4:.2f}, at code 19 {19 * T / 112:.2f}")
    print(f"a channel's closed time in that state = state + tdis - ten: {s[0] + 1 - 4:.2f}..{s[0] + 5.5 - 1:.2f} ns")
