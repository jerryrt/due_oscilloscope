# Radio limits under SY-23: typical, and each part alone at every corner of its own values.
# usage: sy23.py NPROC JOB...   JOB = rx:CARRIER_MHZ | tx:CARRIER_MHZ
import sys, math, itertools, json, numpy as np
from multiprocessing import Pool
sys.path.insert(0, "sim"); from hb import *
db = lambda x: 20 * math.log10(max(x, 1e-12))
USED = set(re.findall(r"[a-z]\w+", " ".join(" ".join(l[1:]) for l in LINES))) | {"ron", "cio_a", "cio_b", "duty0", "duty1", "skew", "ron_g"}
USED |= {p for p in NOM if p.startswith(("ten_", "tdis_", "gbw", "vos_"))}
AC = 1e-12
def corners(mode, ref):
    other = "_t" if mode == "rx" else "_r"
    rs = [r for r in PARTS[ref] if r["param"] in USED and r["min"] != r["max"] and not r["param"].startswith("vos")
          and not re.match(rf"(ten|tdis){other}", r["param"])]
    return [{r["param"]: float(r[e]) for r, e in zip(rs, c)} for c in itertools.product(("min", "max"), repeat=len(rs))] if rs else []
CACHE = {}
def net(P, fc, mode, gain, nu, H):
    # the linear part does not depend on the switch timing or ron
    key = (fc, mode, gain, nu, H, tuple((k, v) for k, v in P.items() if v != NOM[k] and not k.startswith(("ten_", "tdis_", "duty", "skew", "ron")) or (k == "ron_g" and v != NOM[k])))
    if key not in CACHE:
        if len(CACHE) > 60: CACHE.pop(next(iter(CACHE)))
        CACHE[key] = Net(P, fc, mode, gain, nu, H)
    return CACHE[key]
H = {"rx": 20, "tx": 34}
# ---- receive --------------------------------------------------------------
def rx(P, fc, gain, f):
    N = net(P, fc, "rx", gain, f, H["rx"])
    u, l = solve(N, P, [(0, 1), (0, -1)], ["A1", "A0"])
    return u[:, N.H], l[:, N.H]           # (A1, A0) phasors for +f and -f
def rx_cal(x1, x2):
    return np.array([x1[1], -x1[0]]), np.array([x2[1], -x2[0]])   # v, u
def rx_irr(cal, x1, x2):
    v, u = cal
    return min(db(abs(u @ x1) / max(abs(v @ x1), AC)), db(abs(v @ x2) / max(abs(u @ x2), AC)))
def rxfig(P, fc, full=True):
    out = {}
    for gain in ("low", "high"):
        x = {f: rx(P, fc, gain, f) for f in ((10e3, 30e3, 100e3) if full else (10e3, 100e3))}
        t = 30 if gain == "low" else 60
        g = [db(abs(v)) - t for s in x[10e3] for v in s]
        out[gain] = (min(g), max(g), min(db(abs(x[f][s][c]) / abs(x[10e3][s][c])) for f in x for s in (0, 1) for c in (0, 1)), x)
    return out
# ---- transmit -------------------------------------------------------------
def hold(nu):
    h = np.sinc(nu / FS) * np.exp(-1j * np.pi * nu / FS)
    return np.array([h, h * np.exp(-2j * np.pi * nu * 1e-6)])
def tx(P, fc, nu):
    """port voltage per DAC sample phasor at frequency nu: array [2, 2H+1] (harmonics -H..H)"""
    N = net(P, fc, "tx", "high", nu, H["tx"])
    r = solve(N, P, [(1, 0), (2, 0)], ["ant"])
    return np.array([r[0][0], r[1][0]]) * hold(nu)[:, None]
def scale(d): return 0.9 * d / np.abs(d).max()
def tx_cal(T):                          # drives for the +f and the -f tone at 25 C
    h = (T.shape[1] - 1) // 2; a, b = T[:, h + 1], T[:, h - 1]
    return scale(np.array([b[1], -b[0]])), scale(np.array([a[1], -a[0]]))
def dbm(v): return 10 * math.log10(max(abs(v), 1e-12) ** 2 / 100 * 1e3)
def tx_lvl(cal, T):
    h = (T.shape[1] - 1) // 2; d1, d2 = cal
    w1, i1 = T[:, h + 1] @ d1, T[:, h - 1] @ d1
    w2, i2 = T[:, h - 1] @ d2, T[:, h + 1] @ d2
    return min(dbm(w1), dbm(w2)), max(dbm(w1), dbm(w2)), min(db(abs(w1 / i1) if abs(i1) > AC else 1e6), db(abs(w2 / i2) if abs(i2) > AC else 1e6))
def harm(cal, T, fc, nu):
    """worst line within 2 MHz of a harmonic, re the wanted line (k = 0 drive component only)"""
    h = (T.shape[1] - 1) // 2; lo = lo_of(fc); worst = (-999, 0)
    for d, side in zip(cal, (1, -1)):
        sig = abs(T[:, h + side] @ d)
        for m in range(-h, h + 1):
            fr = abs(m * lo + nu)
            if abs(m) >= 2 and fr <= 200e6:
                worst = max(worst, (db(abs(T[:, h + m] @ d) / sig), abs(m)))
    return worst
SENSE = {}
def uncal(P, fc):
    """level before correction at +10, +30, +100 kHz re +10 kHz"""
    v = {}
    for f in (10e3, 30e3, 100e3):
        T = tx(P, fc, f); h = H["tx"]
        if fc not in SENSE:
            SENSE[fc] = max((1j, -1j), key=lambda s: abs(T[:, h + 1] @ np.array([1, s])))
        v[f] = dbm(T[:, h + 1] @ (0.9 * np.array([1, SENSE[fc]])))
    return max(abs(v[f] - v[10e3]) for f in v)
# ---- jobs -----------------------------------------------------------------
def drift(P, params, temp, rng=None, sign=1):
    s = {p: (sign if rng is None else (1 if rng.integers(2) else -1)) for p in params}
    tc = {r["param"]: float(r["tc_ppm_c"] or 0) for r in ROWS}
    Q = dict(P)
    for p, sg in s.items(): Q[p] = Q[p] * (1 + sg * tc[p] * 1e-6 * (temp - 25))
    return Q
def job(j):
    mode, mhz = j.split(":"); fc = float(mhz) * 1e6; rec = []
    refs = [r for r in PARTS if r not in ("U_MIX", "U_CLK") and corners(mode, r)]
    cases = [("typ", {})] + [(r, c) for r in refs for c in corners(mode, r)] + [("U_CLK", c) for c in corners(mode, "U_CLK")] + [("U_MIX", c) for c in corners(mode, "U_MIX")]
    worst = {}
    def note(k, v, big, who, over):
        if k not in worst or (v > worst[k][0] if big else v < worst[k][0]): worst[k] = (v, who, over)
    for i, (ref, over) in enumerate(cases):
        P = dict(NOM); P.update(over)
        if mode == "rx":
            r = rxfig(P, fc, full=ref != "U_MIX")
            for gain in r:
                lo, hi, flat, x = r[gain]
                note(f"gain_{gain}_min", lo, False, ref, over); note(f"gain_{gain}_max", hi, True, ref, over)
                note("flat", flat, False, ref, over)
                if ref == "typ": rec.append(f"  typ {gain}: gain {lo:+.2f}..{hi:+.2f} dB, flat {flat:+.2f} dB")
            if ref == "typ": note("typ_flat", r["low"][2], False, ref, over)
        else:
            T = tx(P, fc, 30e3); cal = tx_cal(T); lo, hi, sb = tx_lvl(cal, T)
            note("lvl_min", lo, False, ref, over); note("lvl_max", hi, True, ref, over)
            hv = harm(cal, T, fc, 30e3); note("harm", hv[0], True, ref, over)
            if ref != "U_MIX":
                note("uncal", uncal(P, fc), True, ref, over)
            if ref == "typ": rec.append(f"  typ: {lo:+.2f}..{hi:+.2f} dBm, sideband after cal {sb:.0f} dB, worst harmonic {hv[0]:.1f} dBc (m={hv[1]})")
        if i % 500 == 499: print(f"{j}: {i+1}/{len(cases)}", flush=True)
    # correction measured at 25 C on the unit, applied at 15 and 35 C; all drift signs random
    rng = np.random.default_rng(7); irr = 999; lofs = -999; lv = []
    units = [{}] + [w[2] for k, w in worst.items() if k.startswith(("gain", "lvl", "flat", "harm"))]
    for n in range(16):
        P = dict(NOM); P.update(units[n % len(units)])
        for temp in (15, 35):
            Q = drift(P, [r["param"] for r in ROWS if r["param"] in USED and not r["param"].startswith(("vos", "ten", "tdis", "duty", "skew"))], temp, rng)
            if mode == "rx":
                for gain in ("low", "high"):
                    for f in (10e3, 30e3, 100e3):
                        cal = rx_cal(*rx(P, fc, gain, f)); irr = min(irr, rx_irr(cal, *rx(Q, fc, gain, f)))
            else:
                for f in (10e3, 30e3, 100e3):
                    cal = tx_cal(tx(P, fc, f)); lo, hi, sb = tx_lvl(cal, tx(Q, fc, f)); irr = min(irr, sb)
                    if f == 30e3: lv += [lo, hi]
                # LO line: DAC offsets nulled at 25 C, then the drifted circuit
                src = {"vr": 3.3, "DAC0": 1.65, "DAC1": 1.65}
                def lo_parts(R):
                    N = Net(R, fc, "tx", "high", 1.0, 12, src=src)
                    r = solve(N, R, [(4, 0), (1, 0), (2, 0)], ["ant"])
                    return [r[0][0][13], r[1][0][13], r[2][0][13]]
                vosP = {p: (0.0016 if rng.integers(2) else -0.0016) for p in NOM if p.startswith("vos")}
                c, h0, h1 = lo_parts({**P, **vosP})
                M = np.array([[h0.real, h1.real], [h0.imag, h1.imag]])
                o = np.linalg.solve(M, [-2 * c.real, -2 * c.imag])
                c2, g0, g1 = lo_parts({**Q, **vosP})
                res = 2 * c2 + g0 * o[0] + g1 * o[1]
                T = tx(Q, fc, 30e3); sig = abs(T[:, H["tx"] + 1] @ tx_cal(tx(P, fc, 30e3))[0])
                lofs = max(lofs, db(abs(res) / sig))
                if n == 0 and temp == 15: rec.append(f"  null offsets (vos at ends) {o[0]:+.3f} {o[1]:+.3f} V")
    out = [j] + rec
    for k, (v, who, over) in worst.items():
        out.append(f"  {k}: {v:+.2f}  by {who}" + ("" if who == "typ" else " " + " ".join(f"{a}={b:.3g}" for a, b in over.items())))
    out.append(f"  after correction at 25 C, at 15/35 C: worst image/sideband {irr:.1f} dB" + (f", worst LO line {lofs:.1f} dBc, level {min(lv):+.2f}..{max(lv):+.2f} dBm" if mode == "tx" else ""))
    if mode == "tx":
        # full drive spectrum for the worst units: DAC images up to 2 MHz, harmonics with all sidebands
        img = -999; hw = -999
        for ref, over in [("typ", {})] + [(w[1], w[2]) for k, w in worst.items() if k in ("lvl_min", "lvl_max", "harm", "uncal")]:
            P = dict(NOM); P.update(over); cal = tx_cal(tx(P, fc, 30e3)); lo_ = lo_of(fc)
            for d, side in zip(cal, (1, -1)):
                sig = abs(tx(P, fc, 30e3)[:, H["tx"] + side] @ d)
                for k in range(-4, 5):
                    nu = 30e3 + k * FS
                    V = tx(P, fc, nu) if k else None
                    if V is None: continue
                    for m in range(-H["tx"], H["tx"] + 1):
                        off = abs(m * lo_ + nu); v = db(abs(V[:, H["tx"] + m] @ d) / sig)
                        if abs(m) == 1 and abs(off - lo_) <= 2e6: img = max(img, v)
                        elif abs(m) >= 2 and off <= 200e6: hw = max(hw, v)
        out.append(f"  DAC images <=2 MHz {img:.1f} dBc; harmonic sidebands from DAC images {hw:.1f} dBc")
    return "\n".join(out)
if __name__ == "__main__":
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job, sys.argv[2:]): print(o, flush=True)
