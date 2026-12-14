"""The interface's worst-case procedure, the same for every limit."""
import os, time, functools, hashlib, json, glob
import numpy as np
import harness as H
from harness import *
import measures as M

# id: (layer, function, kind, plain words, unit)
REQ = {
 "RX-1": ("short", M.rx1, "sim", "Carriers 6.765 to 29.7 MHz"),
 "CO-1": ("file", M.co1, "once", "A board costs at most 20 USD at 5 boards"),
 "CK-1": ("file", M.ck1, "once", "Every clock and control input is inside its rating"),
 "RX-9": ("calc", M.rx9, "once", "The LO can be set in steps of 1 kHz or finer"),
 "RX-4": ("short", M.rx4, "sim", "Receiver noise is at most -100 dBm in any 25 kHz"),
 "RX-8": ("short", M.rx8, "sim", "AM broadcast is at least 30 dB down after the filter"),
 "TX-4": ("short", M.tx4, "sim", "Each DAC pin sees at least 5 kohm and at most 50 pF"),
 "V5":   ("short", M.v5, "sim", "The shield draws at most 100 mA from 5 V"),
 "RX-10":("short", M.rx10, "sim", "In-band level is flat within 3 dB"),
 "RX-5": ("short", M.rx5, "sim", "Gains are 30 and 60 dB and clean up to full scale"),
 "PR-1": ("short", M.pr1, "sim", "The Due's pins stay safe, powered or not"),
 "RX-3": ("long", M.rx3, "sim", "Receive image is at least 40 dB down after correction"),
 "RX-6": ("long", M.rx6, "sim", "Far-off signals reach the ADC at least 40 dB below full scale"),
 "RX-7": ("long", M.rx7, "sim", "The receiver recovers within 1 ms after a strong signal"),
 "TX-1": ("long", M.txchain, "sim", "Transmit power is 0 dBm within 2 dB"),
 "TX-2": ("long", M.txchain, "sim", "The LO leak is at least 40 dB below the signal"),
 "TX-3": ("long", M.txchain, "sim", "Harmonics are at least 40 dB below the signal"),
 "TX-5": ("long", M.txchain, "sim", "DAC images are at least 40 dB below the signal"),
 "TX-6": ("long", M.txchain, "sim", "Transmit level is flat across the band"),
 "TX-7": ("long", M.txchain, "sim", "The unwanted sideband is at least 40 dB down"),
 "TX-8": ("long", M.tx8, "sim", "Nothing is transmitted in reset, idle or receive"),
 "LK-1": ("long", M.lk1, "sim", "16-QAM link with no bit error"),
}
DERIVED = {}
# cheapest first, so that limits finish one by one
ORDER = "CO-1 CK-1 RX-9 TX-4 V5 RX-1 RX-4 RX-8 RX-10 RX-3 RX-5 TX-8 RX-6 RX-7 PR-1 TX-2 TX-3 TX-5 TX-1 TX-7 TX-6 LK-1".split()

def rows(d):
    return [r for r in d.parts if r["param"] and r["min"]]
def values(d, choice, T):
    """choice: per varying row (end, sign); None = nominal / no drift. At 15 C the sign is reversed."""
    out = {}
    for r, ch in zip(rows(d), choice):
        if ch is None or ch == (None, None): continue
        end, sg = ch
        v = float(r["nominal" if end is None else "min" if end == 0 else "max"])
        if sg is not None:
            k = (1 if sg else -1)*(-1 if T == 15 else 1)
            v *= 1+k*float(r["tc_ppm_c"] or 0)*(T-25)/1e6
        out[r["param"]] = v
    return out
def make(d, fc, choice, T, h=1.0, label="", v5=5.0):
    return Case(fc, values(d, choice, T), T, h, tuple(sorted(values(d, choice, 25).items())), label, v5)

CODE = b"".join(open(f, "rb").read() for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "*.py"))))
@functools.lru_cache(None)
def fingerprint(d):
    h = hashlib.sha256(CODE + json.dumps(d.over, sort_keys=True).encode())
    for f in sorted(glob.glob(d.dir+"/**", recursive=True)):
        if os.path.isfile(f) and "__pycache__" not in f: h.update(open(f, "rb").read())
    return h.hexdigest()

@functools.lru_cache(maxsize=None)
def run_case(d, rid, fn, key):
    """both settling windows; finished cases are kept on disk (SDR_CACHE, empty string = off)."""
    fc, choice, T, v5, h, screen, random = key
    cache = os.environ.get("SDR_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache"))
    group = rid if fn is M.txchain else fn.__name__
    name = cache and os.path.join(cache, hashlib.sha256(repr((fingerprint(d), group, key, M.RUN_GAINS, M.OFFS_TX, M.LINK_CLOCKS)).encode()).hexdigest()+".json") if hasattr(d, "dir") and rid != "RX-4" else None   # RX-4 keeps G for its random cases
    if name and os.path.exists(name): return {k: tuple(v) for k, v in json.load(open(name)).items()}
    M.SCREEN[0] = screen; M.ONLY[0] = rid
    c = make(d, fc, choice, T, h, v5=v5); c.random = random
    extra = {"random": True} if random else {}
    continuous = fn in (M.co1, M.ck1, M.rx9, M.rx7, M.pr1, M.v5)
    res = []
    for w in ((0,) if continuous else (0, 1)):
        H.W[0] = w
        try: res.append(fn(d, c, **extra))
        finally: H.W[0] = 0
    out = dict(res[0])
    for k, x in (res[1].items() if len(res) > 1 else ()):
        if k not in out: continue
        if fn is not M.lk1 and (out[k][0] >= 0) != (x[0] >= 0): raise NotRun(f"the two windows disagree on {k}")
        if x[0] < out[k][0]: out[k] = x
    if name:
        os.makedirs(cache, exist_ok=True); json.dump({k: [float(a) for a in v] for k, v in out.items()}, open(name, "w"))
    return out

SCREENED = ("RX-10", "TX-6", "TX-7")
SUPPLIES = (4.5, 5.0, 5.25)
JOBS = int(os.environ.get("SDR_JOBS", os.cpu_count() or 1))
WORK = {}
def _worker(key):
    H.SERIAL[0] = True
    d, rid, fn = WORK["now"]
    try: out = run_case(d, rid, fn, key)
    except NotRun as e: out = e
    except Exception as e: out = NotRun(f"test error: {type(e).__name__}: {str(e)[:200]}")
    return key, out, {fc: g for (dd, fc), g in M.FOUND.items() if dd is d}

def parallel(d, rid, fn, keys):
    """run the cases on all cores; results by key."""
    keys = list(dict.fromkeys(keys)); done = {}
    if JOBS < 2 or len(keys) < 2 or not hasattr(d, "dir"): return done
    import multiprocessing as mp
    WORK["now"] = (d, rid, fn)
    with mp.get_context("fork").Pool(JOBS) as pool:
        for key, out, found in pool.imap_unordered(_worker, keys):
            done[key] = out
            for fc, g in found.items():
                low = M.FOUND.setdefault((d, fc), {})
                for f, x in g.items(): low[f] = [min(a) for a in zip(x, low.get(f, x))]
            if isinstance(out, NotRun): pool.terminate(); break
    return done

def evaluate(d, rid, carriers=CARRIERS, budget=None):
    layer, fn, kind, words = REQ[rid]
    worst, where, t0 = {}, {}, time.time()
    budget = budget or float(os.environ.get("SDR_BUDGET_S", 1800))
    DEADLINE[0] = t0+budget
    nom = (None,)*len(rows(d))
    def take(fc, choice, T=25, v5=5.0, h=1.0, screen=False, random=False):
        if time.time()-t0 > budget: raise NotRun(f"over the {budget:g} s budget for this limit")
        key = (fc, choice, T, v5, h, screen and rid in SCREENED, random)
        out = done[key] if key in done else run_case(d, rid, fn, key)
        if isinstance(out, NotRun): raise out
        if fn is M.txchain: out = {k: v for k, v in out.items() if k.startswith(rid+"|")}
        for k, (m, v) in out.items():
            if not np.isfinite(float(m)): raise NotRun(f"non-numeric figure {k}")
            if h == 1.0 and (k not in worst or m < worst[k][0]):
                worst[k] = (float(m), float(v), f"{k} at {fc/1e6:g} MHz, {T} C, {v5} V, {values(d, choice, T) or 'nominal parts'}")
                where[k] = key
        return out
    done = {}
    def key_of(fc, choice, T=25, v5=5.0, h=1.0, screen=False, random=False):
        return (fc, choice, T, v5, h, screen and rid in SCREENED, random)
    def ahead(keys): done.update(parallel(d, rid, fn, [k for k in keys if k not in done]))
    def result(status, note=""):
        how = "with random" if rid in ("RX-4", "TX-4") else "without random"
        if not worst: return {"status": status, "worst": None, "margin": None, "case": note, "sampled": False, "method": how}
        m, v, case = min(worst.values())
        r = {"status": status, "worst": v, "margin": m, "case": case + (f"; {note}" if note else ""),
             "sampled": status == "pass" and kind == "sim", "method": how}
        bad = [x[2] for x in worst.values() if x[0] < 0]
        if status == "not run" and bad: r["observed_failure"] = bad[0]
        return r
    try:
        if kind == "once":
            take(CARRIERS[-1], nom)
        elif rid == "LK-1":
            return link_limit(d, take, carriers, result, nom)
        else:
            n = len(rows(d))
            ahead([key_of(fc, nom) for fc in carriers])
            for fc in carriers: take(fc, nom)                                     # 1 nominal
            ahead([key_of(fc, nom[:j]+(ch,)+nom[j+1:], T, screen=True) for fc in carriers for j in range(n)
                   for ch, T in (((0, None), 25), ((1, None), 25), ((None, 0), 35), ((None, 1), 35))]
                  + [key_of(fc, nom, T, screen=True) for fc in carriers for T in (25, 35)])
            ends = {}                                                             # 2 screening
            def alone(fc, j, ch, T): return take(fc, nom[:j]+(ch,)+nom[j+1:], T, screen=True)
            for fc in carriers:
                base = take(fc, nom, screen=True); drift = take(fc, nom, 35, screen=True)
                for j in range(n):
                    lo, hi = alone(fc, j, (0, None), 25), alone(fc, j, (1, None), 25)
                    neg, pos = alone(fc, j, (None, 0), 35), alone(fc, j, (None, 1), 35)
                    for k in base:                                                # 3 worse ends
                        e = 0 if k in lo and lo[k][0] < hi[k][0] and lo[k][0] < base[k][0] else 1
                        sg = 0 if k in neg and neg[k][0] < pos[k][0] and neg[k][0] < drift[k][0] else 1
                        ends.setdefault((fc, k), []).append((e, sg))
            combos = {(fc, tuple(x)) for (fc, k), x in ends.items()} or {(fc, nom) for fc in carriers}
            ahead([key_of(fc, combo, T, v5) for fc, combo in combos for T in TEMPS for v5 in SUPPLIES])
            for fc, combo in sorted(combos, key=repr):                            # 4 all together
                for T in TEMPS:
                    for v5 in SUPPLIES: take(fc, combo, T, v5)
            if rid in ("RX-4", "TX-4"):                                           # 5 random
                rng = np.random.default_rng(1); drawn = []
                for _ in range(200):
                    combo = []
                    for r in d.parts:
                        e, s = int(rng.integers(2)), int(rng.integers(2))
                        if r["param"] and r["min"]: combo.append((e, s))
                    T = TEMPS[rng.integers(3)]; fc = CARRIERS[rng.integers(3)]; v5 = SUPPLIES[rng.integers(3)]
                    if fc in carriers: drawn.append((fc, tuple(combo), T, v5))
                ahead([key_of(*x, random=rid == "RX-4") for x in drawn])
                for x in drawn: take(*x, random=rid == "RX-4")
        halves = {}                                                               # half step
        for k, key in where.items(): halves.setdefault(key, []).append(k)
        if kind != "once":
            again = {where[k] for k in where} | {(fc, nom, 25, 5.0, 1.0, False, False) for fc in carriers}
            ahead([(k[0], k[1], k[2], k[3], 0.5, k[5], k[6]) for k in again])
            for key in again:
                fc, choice, T, v5, h, screen, random = key
                half = take(fc, choice, T, v5, 0.5, screen, random)
                for k in halves.get(key, ()):
                    if (half[k][0] >= 0) != (worst[k][0] >= 0): return result("not run", f"halving the time step changes the verdict of {k}")
    except NotRun as e:
        return result("not run", str(e))
    except Exception as e:
        return result("not run", f"test error: {type(e).__name__}: {str(e)[:200]}")
    finally:
        DEADLINE[0] = float("inf")
    if not worst: return result("not run", "no figure was produced")
    if any(x[0] < 0 for x in worst.values()): return result("fail")
    if tuple(carriers) != CARRIERS and kind == "sim": return result("not run", "not all carriers")
    return result("pass")

def link_limit(d, take, carriers, result, nom):
    """LK-1: worst units from the errors of every case of the procedure, then the link."""
    worst_e = ""
    bad, figure = [], None
    for fc in carriers:
        first = take(fc, nom); seen = dict(first)
        def add(x):
            for k, v in x.items():
                if v[0] < seen[k][0]: seen[k] = v
        ends = []
        for j in range(len(rows(d))):
            a = [take(fc, nom[:j]+(ch,)+nom[j+1:], T) for ch, T in (((0, None), 25), ((1, None), 25), ((None, 0), 35), ((None, 1), 35))]
            for x in a: add(x)
            ends.append((0 if sum(v[1] > a[1][k][1] for k, v in a[0].items()) > len(a[0])/2 else 1, int(sum(v[1] > a[2][k][1] for k, v in a[3].items()) >= len(a[0])/2)))
        for T in TEMPS:
            for v5 in SUPPLIES: add(take(fc, tuple(ends), T, v5))
        half = take(fc, tuple(ends), 35, h=0.5)
        links = [M.lk1_link(fc, {k: v[1] for k, v in first.items()}, {k: v[1] for k, v in u.items()}) for u in (seen, {**seen, **{k: half[k] for k in half if half[k][0] < seen[k][0]}})]
        for k, (m, v) in links[0].items():
            if (m >= 0) != (links[1][k][0] >= 0): return result("not run", "halving the time step changes the verdict")
            if figure is None or m < figure[0]: figure = (m, v, f"{k} at {fc/1e6:g} MHz: bit errors")
    if figure is None: return result("not run", "no figure was produced")
    r = result("fail" if figure[0] < 0 else "pass" if tuple(carriers) == CARRIERS else "not run")
    r.update(worst=figure[1], margin=figure[0], case=figure[2], sampled=r["status"] == "pass")
    return r
