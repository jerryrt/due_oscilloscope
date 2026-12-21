# All parts at their worst together (SY-23 warning only). Ends per value from each value alone, per figure;
# U_MIX and U_CLK take the worst corner sy23.py found. usage: warn.py NPROC JOB...
import sys, re
from multiprocessing import Pool
exec(open("sim/sy23.py").read().split('if __name__')[0])
OUT = open("sim/sy23.out").read()
def block(j):
    return re.search(rf"^{j}\n((?:  .*\n)+)", OUT, re.M)[1]
def chipend(j, key, ref):
    m = re.search(rf"  {key}: \S+  by {ref} (.*)", block(j))
    return {a: float(b) for a, b in (x.split("=") for x in m[1].split())} if m else {}
def figs(P, fc, mode):
    if mode == "rx":
        o = {}
        for gain in ("low", "high"):
            u, l = rx(P, fc, gain, 10e3); t = 30 if gain == "low" else 60
            g = [db(abs(v)) - t for v in (*u, *l)]
            o[f"gain_{gain}_min"] = min(g); o[f"gain_{gain}_max"] = max(g)
        return o
    T = tx(P, fc, 30e3); cal = tx_cal(T); lo, hi, sb = tx_lvl(cal, T)
    return {"lvl_min": lo, "lvl_max": hi, "harm": harm(cal, T, fc, 30e3)[0]}
def job(j):
    mode, mhz = j.split(":"); fc = float(mhz) * 1e6
    base = figs(dict(NOM), fc, mode)
    params = [r for r in ROWS if r["param"] in USED and r["ref"] not in ("U_MIX", "U_CLK") and r["min"] != r["max"] and not r["param"].startswith("vos")]
    best = {k: {} for k in base}
    for r in params:
        lo, hi = (figs({**NOM, r["param"]: float(r[e])}, fc, mode) for e in ("min", "max"))
        for k in base:
            s = -1 if k.endswith("min") else 1
            a, b = s * (lo[k] - base[k]), s * (hi[k] - base[k])
            if max(a, b) > 1e-6: best[k][r["param"]] = float(r["min" if a > b else "max"])
    out = [j + " all together"]
    chips = {k: {**chipend(j, k, "U_CLK"), **chipend(j, k, "U_MIX")} for k in base}
    # a chip not named as the worst single part for a figure: take its ends from the figure's own search
    for k in base:
        s = -1 if k.endswith("min") else 1
        for ref in ("U_CLK", "U_MIX"):
            if ref == "U_CLK" or not any(p.startswith("ten") for p in chips[k]):
                if ref == "U_MIX": cands = corners(mode, ref)[::7]
                else: cands = corners(mode, ref)
                c = max(cands, key=lambda c: s * figs({**NOM, **best[k], **c}, fc, mode)[k])
                chips[k].update(c)
        P = {**NOM, **best[k], **chips[k]}
        for temp in (15, 35):
            for sg in (1, -1):
                v = figs(drift(P, list(best[k]), temp, sign=sg), fc, mode)[k]
                if temp == 15 and sg == 1: w = v
                w = max(w, v) if s > 0 else min(w, v)
        out.append(f"  {k}: {w:+.2f} (nominal {base[k]:+.2f})")
    return "\n".join(out)
if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, sys.argv[2:]): print(o, flush=True)
