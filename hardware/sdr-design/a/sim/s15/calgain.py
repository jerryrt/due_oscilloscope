# RX gain after calibration (delivery/calib.py through sim/trim.py): code picked at 29.7 MHz, low gain, CLK2
# fundamental into the open port; one stored shift used at three carriers. Mixer corners, both gains, both signs.
import json
exec(open("sim/s13/calgain.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("def one(over):", "def one0(over):"))
def one(over):
    P = dict(NOM); P.update(over); code, r0, r1, ok = trim(P, check=True); dt = (code - 28) * STEP
    out = []
    for f in (6.765e6, 13.56e6, 29.7e6):
        n = min(int(870e6 // f) // 2 * 2, 118); step = 1 / (4 * n * lo_of(f))
        Q = dict(P); Q["skew"] = P["skew"] + (calib.hold(n + round(dt / step), n) - n) * step
        out.append(gains(Q, f))
    return out + [code, ok, abs(r1)]
if __name__ == "__main__":
    M = corners("rx", "U_MIX")
    with Pool(3) as p: R = p.map(one, M, chunksize=16)
    for i, f in enumerate((6.765, 13.56, 29.7)):
        print(f"{f} MHz: {min(r[i][0] for r in R):+.2f}..{max(r[i][1] for r in R):+.2f} dB ({len(R)} cases)", flush=True)
    print("codes", min(r[3] for r in R), max(r[3] for r in R), "at an end", sum(r[3] in (19, 37) for r in R),
          "write check failed", sum(not r[4] for r in R), "worst |I/Q| left", round(max(r[5] for r in R), 2))
    K = json.load(open("sim/s14/corner.json"))
    for k, (c, o) in K.items():
        P = dict(NOM); P.update(o); print("corner", k, "was", c, "now", trim(P, check=True)[0::3])
