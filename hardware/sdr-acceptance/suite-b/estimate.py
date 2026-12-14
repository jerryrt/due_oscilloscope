#!/usr/bin/env python3
"""SDR_DESIGN=<dir> estimate.py: time one ngspice run of each kind at 6.765 MHz, multiply by the run counts.
   Assumes 30 varying values, 6 distinct combined sets of ends per limit, 8 runs at once (the case pool), no sharing between limits
   (an upper bound there). The run counts per case below are counted by hand from measures.py."""
import re, time
import harness as H, measures as M
FC, N, SETS = 6.765e6, 30, 6
# limit: (kind, runs per screening case, runs per combined case)
RUNS = {"RX-1": ("tone", 4, 4), "RX-3": ("tone", 6, 6), "RX-4": ("tone", 7, 7), "RX-5": ("tone", 16, 16),
 "RX-6": ("tone", 26, 26), "RX-7": ("rx7", 12, 12), "RX-8": ("tone", 8, 8), "RX-10": ("tone", 4, 12),
 "TX-1": ("tx", 98, 98), "TX-2": ("tx", 8, 8), "TX-3": ("tx", 18, 18), "TX-4": ("ac", 8, 8), "TX-5": ("tx", 18, 18),
 "TX-6": ("tx", 24, 171), "TX-7": ("tx", 24, 150), "TX-8": ("tx", 4, 4), "V5": ("v5", 5, 5), "PR-1": ("pr1", 64, 64), "LK-1": ("tx", 14, 14)}
def one(d, kind):
    c = H.Case(FC, {}, 25); st = H.sup(c) + M.load(d, "RF_TX")
    H.DEADLINE[0] = time.time() + H.SIM_CAP; t = time.time()
    if kind == "tone": H.sim(d, "rx", FC, "low", st+H.rf(.005, FC+1e5), ["A1", "A0"], {}, 25, tran=(H.SETTLE+2*H.WIN, 1/(H.PPC_RX*(FC+1e5))), start=H.SETTLE)
    if kind == "tx": H.sim(d, "tx", FC, "low", H.sup(c)+H.stairs("DAC0", lambda x: 1.65+.4*M.np.cos(2e5*x), 0, H.SETTLE+2*H.WIN)
                          + "Vd1 DAC1 0 1.65\nRl RF_TX 0 50\n", ["RF_TX"], {}, 25, tran=(H.SETTLE+2*H.WIN, 1/(H.PPC_TX*FC)), start=H.SETTLE)
    if kind == "ac": H.sim(d, "rx", FC, "low", st+"Iz 0 DAC0 AC 1\n", ["DAC0"], {}, 25, ac="dec 20 1k 250k")
    if kind == "v5": H.sim(d, "rx", FC, "low", st, ["A1"], {}, 25, tran=(100e-6, 1/(14*FC)))
    if kind == "rx7": H.sim(d, "rx", FC, "low", st+H.rf(.005, FC+3e4), ["A1", "A0"], {}, 25, tran=(12.07e-3, 1/(8*FC)), start=11e-3)
    if kind == "pr1": H.sim(d, "rx", FC, "low", st+H.rf(2, FC), ["A1", "A0"], {}, 25, tran=(3.3e-3, 1/(10*FC)))
    return time.time() - t
def show(d, ids=None):
    secs, total, missing = {}, 0.0, []
    for rid, (kind, a, b) in RUNS.items():
        if ids and rid not in ids: continue
        if kind not in secs:
            try: secs[kind] = one(d, kind)
            except H.NotRun as e: secs[kind] = None; print(f"estimate: one {kind} run not timed: {str(e)[:80]}")
            finally: H.DEADLINE[0] = float("inf")
            if secs[kind] is not None: print(f"estimate: one {kind} run {secs[kind]:.1f} s", flush=True)
        if secs[kind] is None: missing.append(rid); continue
        screen, comb = 3*(2+4*N), SETS*9 + (200 if rid in ("RX-4", "TX-4") else 0) + 8
        h = (screen*a + comb*b)*secs[kind]/8/3600; total += h
        print(f"estimate {rid:6s} {h:8.1f} h", flush=True)
    print(f"estimate total {total:.0f} h" + (f", without {' '.join(missing)}" if missing else ""), flush=True)
if __name__ == "__main__": show(H.Design())
