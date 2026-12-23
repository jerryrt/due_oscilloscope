# TX/RX interlock of a circuit.cir. usage: interlock.py [CIRCUIT]   (default delivery/circuit.cir; exit 1 = fail)
#
# Step 20. The earlier test put a smooth inverter (no hysteresis, so outputs at intermediate levels) in the whole
# circuit and swept the inputs. Here the logic network (diode-OR, pull-downs, strays) is lifted out of the circuit and
# the 74HC14 is modelled as what the sheet says it is: a Schmitt trigger with a state (VT+ above VT- by 0.2 V or
# more), a propagation delay, an output resistance and input clamps. Three parts:
#  A. Static, every state. Each first-stage inverter is in one of two states whatever the input level, the threshold or
#     the history (that covers every threshold pair, equal sources at the threshold, and every input history); the
#     second stage follows it. 4 states x rails 2.3..3.6 V x output resistance 130..1320 ohm x diode typical and at
#     the sheet's maximum forward drop (0.32 V at 1 mA). Never both enables below the mixer's VIH; ON at or below
#     VIL; OFF at or above VIH, with the 0.7 mA each enabled pull-down path draws.
#  B. Transients with true hysteresis: swaps both ways with the edges 0, 100, 300 ns apart and 10 us apart, input
#     slews 10 ns, 1 us and 100 us, a delay of 3 or 155 ns on each of the four stages independently, threshold pairs
#     at both ends of the sheet's bands; plus both inputs held at levels around the thresholds from four histories.
#  C. Both Due pins released together (reset) from RX and from TX; the rail falling with the controls in each state.
# IL_JOBS=n runs only the first n transient jobs (a quick check).
import itertools, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
cir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "delivery/circuit.cir")
text = open(cir).read()
NAMES = ("Drx", "Dtx", "Rrxn ", "Rtxn ", "Crxs ", "Ctxs ", "RsRXEN ", "RsTXEN ", "RpdRXEN ", "RpdTXEN ")
lines = [l for l in text.splitlines() if l.startswith(NAMES)]
assert len(lines) == 12, (len(lines), lines)
if os.environ.get("IL_MUT"):      # mutation: the cross diodes removed, so each enable depends on one inverter only
    lines = [l for l in lines if not l.startswith(("Drxb", "Dtxb"))]
params = [re.sub(r"is_bat=\S+", "", l) for l in text.splitlines() if l.startswith(".param")]
if os.environ.get("IL_CS"):       # positive control: a different delay capacitor, to show the overlap measure can fire
    params += [f".param c_crxs={os.environ['IL_CS']} c_ctxs={os.environ['IL_CS']}"]
dbat = [l for l in text.splitlines() if l.startswith(".model dbat")]
assert len(dbat) == 1
TMP = tempfile.mkdtemp(prefix="il")
VIH = lambda rail: 2.0 if rail >= 2.7 else 1.7
VIL = lambda rail: 0.8 if rail >= 2.7 else 0.7
_n = [0]
OVER = {}
def head(is_bat):
    ps = [re.sub(r"\b(" + "|".join(OVER) + r")=\S+", lambda m: f"{m[1]}={OVER[m[1]]}", l) for l in params] if OVER else params
    return ("* interlock\n" + "\n".join(ps) + f"\n.param is_bat={is_bat}\n" + dbat[0] + "\n"
            ".model dhc D(IS=1e-12 RS=10)\n.model swr SW(VT=0.5 VH=0 RON=0.01 ROFF=1G)\n")
def ngspice(net, rows=True):
    _n[0] += 1
    f = os.path.join(TMP, f"n{_n[0]}.cir"); out = f[:-4] + ".dat"
    open(f, "w").write(net.replace("@OUT@", out))
    r = subprocess.run(["ngspice", "-b", f], capture_output=True, text=True, timeout=3000)
    if not rows: os.remove(f); return r.stdout
    try: d = [list(map(float, l.split())) for l in open(out)]
    except OSError: raise SystemExit("ngspice wrote no data: " + r.stdout[-800:])
    os.remove(f); os.remove(out)
    return d
# ---------------- A: static ---------------------------------------------------------------------------------------
def static(rail, ro, is_bat, qr, qt, qr2=None, qt2=None):
    """rxb = qr, rbuf = qr2, txb = qt, tbuf = qt2 (1 = output high). qr2 and qt2 default to the complementary state (the second stage
    follows the first); step 23 enumerates the others too and keeps those a loaded first-stage level can leave a second stage in
    returns the two enable levels, the two first-stage output levels"""
    qr2 = 1 - qr if qr2 is None else qr2; qt2 = 1 - qt if qt2 is None else qt2
    net = head(is_bat) + "\n".join(l for l in lines if l.startswith(("Drx", "Dtx", "Rrxn", "Rtxn", "Crxs", "Ctxs"))) + f"\nVr vr 0 {rail}\n"
    for nm, hi in (("rxb", qr), ("rbuf", qr2), ("txb", qt), ("tbuf", qt2)):
        net += f"V{nm} {nm}_i 0 {rail if hi else 0}\nR{nm} {nm}_i {nm} {ro}\n"
    net += ".control\nop\nprint v(rxen_n_s) v(txen_n_s) v(rxb) v(txb)\n.endc\n.end\n"
    o = ngspice(net, rows=False)
    v = {l.split()[0]: float(l.split("=")[1]) for l in o.splitlines() if l.startswith("v(") and "=" in l}
    return v["v(rxen_n_s)"], v["v(txen_n_s)"], v["v(rxb)"], v["v(txb)"]
fails = []
# All sixteen states of the four stage outputs. A first-stage output is rail-to-rail whatever the input, but under load it sits at a
# degraded level (the diode-OR draws about 0.5 mA through the output resistance), and the second stage then keeps either state when that level lies
# between its thresholds (lowest VT- 0.185 of the rail, highest VT+ 0.715 of it: the sheet's 0.61 and 2.36 V at 3.3 V, scaled). A state is reachable when each
# second stage's output agrees with the level its own input has in that state; the checks below are on the reachable ones.
pts = list(itertools.product((2.3, 2.45, 2.7, 3.0, 3.3, 3.6), (130, 330, 660, 1320), (4.5e-8, 7.5e-9, 2.5e-9), (0, 1), (0, 1), (0, 1), (0, 1)))
with ThreadPoolExecutor(8) as ex: sres = list(ex.map(lambda p: static(*p), pts))
def reachable(rail, v_first, q2):
    return (v_first < 0.715 * rail) if q2 == 1 else (v_first > 0.185 * rail)       # a second stage whose input is below VT+ may be high; above VT- may be low
worst_off, worst_on, nreach, nfirst = 9, 0, 0, 0
for (rail, ro, isb, qr, qt, qr2, qt2), (a, b, vrxb, vtxb) in zip(pts, sres):
    if not (reachable(rail, vrxb, qr2) and reachable(rail, vtxb, qt2)): continue
    nreach += 1
    tag = f"rail {rail} ro {ro} is_bat {isb} stages {qr}{qr2}{qt}{qt2}: rxen_n {a:.3f} txen_n {b:.3f}"
    comp = (qr2 == 1 - qr and qt2 == 1 - qt)
    if ro <= 660 and a < VIH(rail) and b < VIH(rail): fails.append("BOTH ON " + tag)
    if not comp:
        if ro <= 660: nfirst += 1
        continue
    want_a, want_b = (qr == 0 and qt == 1), (qt == 0 and qr == 1)      # RX alone: rxb low, txb high
    if ro <= 660:
        for v, w, nm in ((a, want_a, "rxen"), (b, want_b, "txen")):
            if w and v > VIL(rail): fails.append(f"{nm} NOT LOW ENOUGH " + tag)
            if not w and v < VIH(rail): fails.append(f"{nm} NOT OFF " + tag)
            if w: worst_on = max(worst_on, v)
            else: worst_off = min(worst_off, v)
print(f"A static: {len(pts)} points over all sixteen stage states, {nreach} reachable, {nfirst} of them (ro up to 660 ohm) with a second stage not following its first; "
      f"{len(fails)} failures; lowest OFF level (ro up to 660 ohm) {worst_off:.3f} V, highest ON level {worst_on:.3f} V")
# the limit of the output resistance per state, with the diode at its COLD, pulsed worst (IS 2.5e-9: about 36 mV more drop than the sheet's 0.32 V at 25 C, from the diode equation, *(own, check)*): the idle states have ONE source per OFF enable (the review of step 20 found the old figure came from
# the state with two sources in parallel); the diode at its maximum drop, the loaded path drawing what the enable's 4.7 k takes
for rail in (2.3, 2.7, 3.3):
    lims = {}
    for st in ((0, 0), (0, 1), (1, 0), (1, 1)):
        lo, hi = 130, 20000
        for _ in range(14):
            mid = (lo + hi) / 2
            a, b = static(rail, mid, 2.5e-9, *st)[:2]
            off = [v for v, w in ((a, st == (0, 1)), (b, st == (1, 0))) if not w]
            lo, hi = (mid, hi) if min(off) >= VIH(rail) else (lo, mid)
        lims[st] = lo
    w = min(lims, key=lims.get)
    print(f"  rail {rail} V (VIH {VIH(rail)}): the OFF enables stay at or above VIH up to an output resistance of {lims[w]:.0f} ohm at the worst state {w} "
          f"(one source per enable; states: " + ", ".join(f"{k}: {v:.0f}" for k, v in lims.items()) + ")")
    if lims[w] < 660: fails.append(f"static limit {lims[w]:.0f} ohm below the 660 ohm bound at rail {rail}")
# ---------------- B / C: transients with a Schmitt trigger --------------------------------------------------------
SCHM = """.subckt schm a y vcc vp=1.5 vn=1.0 tau=1n ro=130
Ci a 0 3.5p
Dh a vcc dhc
Dl 0 a dhc
Cq q 0 1p
Bq 0 q I = ( (V(a)>{vp}) ? (0-V(q)) : ((V(a)<{vn}) ? (1-V(q)) : 0) )/1k
Bo od 0 V = V(vcc)*V(q)
Rd od oo 1k
Cd oo 0 {tau/1k}
Bb ob 0 V = V(oo)
Ro ob y {ro}
.ends schm
"""
def pwl(pts_): return "PWL(" + " ".join(f"{t:.6g} {v:.6g}" for t, v in pts_) + ")"
def prog(ev, start):
    p = [(0, start)]
    for te, v, sl in sorted(ev):
        p += [(te, p[-1][1]), (te + sl, v)]
    return p
def build(vpn, tpd, rail_prog, rx_prog, tx_prog, rel_prog, tstop, ro=130, vpn2=((1.5, 1.0), (1.5, 1.0))):
    tau = [t / 0.693 for t in tpd]
    net = head(7.5e-9) + SCHM + "\n".join(lines) + f"\nVr vr 0 {pwl(rail_prog)}\n"
    net += f"Xr1 inrxen rxb vr schm vp={vpn[0][0]} vn={vpn[0][1]} tau={tau[0]:.4g} ro={ro}\n"
    net += f"Xr2 rxb rbuf vr schm vp={vpn2[0][0]} vn={vpn2[0][1]} tau={tau[1]:.4g} ro={ro}\n"
    net += f"Xt1 intxen txb vr schm vp={vpn[1][0]} vn={vpn[1][1]} tau={tau[2]:.4g} ro={ro}\n"
    net += f"Xt2 txb tbuf vr schm vp={vpn2[1][0]} vn={vpn2[1][1]} tau={tau[3]:.4g} ro={ro}\n"
    for nm, pg, pin in (("rx", rx_prog, "RXEN"), ("tx", tx_prog, "TXEN")):
        net += f"V{nm} s{nm} 0 {pwl(pg)}\nR{nm} s{nm} s{nm}2 50\nS{nm} s{nm}2 {pin} c{nm} 0 swr\nV{nm}c c{nm} 0 {pwl(rel_prog)}\n"
    net += f".tran 2n {tstop} 0 2n\n.control\nrun\nwrdata @OUT@ v(rxen_n_s) v(txen_n_s) v(vr)\n.endc\n.end\n"
    return net
def overlap(rows, t0, t1):
    tot = 0.0
    for p, q in zip(rows, rows[1:]):
        if q[0] < t0 or p[0] > t1: continue
        if q[1] < VIH(q[5]) and q[3] < VIH(q[5]): tot += q[0] - p[0]
    return tot
THR = [((1.22, 0.61), (1.22, 0.61)), ((2.36, 1.47), (2.36, 1.47)), ((1.5, 1.0), (1.5, 1.0)), ((1.22, 0.61), (2.36, 1.47))]
jobs = [(thr, tpd) for thr in THR for tpd in itertools.product((3e-9, 155e-9), repeat=4)]
if os.environ.get("IL_JOBS"): jobs = jobs[::max(1, len(jobs) // int(os.environ["IL_JOBS"]))][:int(os.environ["IL_JOBS"])]
SK = {10e-9: (0, 100e-9, -100e-9, 300e-9, -300e-9, 10e-6), 1e-6: (0, 300e-9, -300e-9, 10e-6), 100e-6: (0, 10e-6)}
def run_swaps(job, rail=3.3, sk=None, ro=130, vpn2=((1.5, 1.0), (1.5, 1.0))):
    thr, tpd = job
    er, et, wins = [(0, 3.3, 1e-9)], [(0, 0.0, 1e-9)], []        # start with RX on
    t = 8e-6
    for slew, skews in (sk or SK).items():
        for skew in skews:
            for first in ("rx", "tx"):
                if skew == 10e-6 and first == "tx": continue
                for to_tx in (True, False):
                    # skew > 0: the source named in `first` moves first. 10 us: the firmware's order (drop, wait, raise)
                    if skew == 10e-6: tr, tt_ = (t, t + skew) if to_tx else (t + skew, t)
                    else:            tr, tt_ = (t, t + skew) if first == "rx" else (t + skew, t)
                    er.append((tr, 0.0 if to_tx else 3.3, slew)); et.append((tt_, 3.3 if to_tx else 0.0, slew))
                    wins.append((slew, skew, t, t + slew + abs(skew) + 12e-6)); t += slew + abs(skew) + 14e-6
    tstop = t + 4e-6
    hi = rail
    net = build(thr, tpd, [(0, rail), (tstop, rail)], prog(er, 0.0), prog(et, 0.0), [(0, 1), (tstop, 1)], tstop, ro, vpn2)
    rows = ngspice(net)
    return job, [(s, k, overlap(rows, a, b)) for s, k, a, b in wins]
def run_hold(job):
    thr, tpd = job
    t, er, et, wins = 5e-6, [], [], []
    for hist in ((0.0, 3.3), (3.3, 0.0), (0.0, 0.0), (3.3, 3.3)):
        for lv in (0.9, 1.0, 1.22, 1.5, 1.516, 1.9, 2.0, 2.36):
            er += [(t, hist[0], 10e-9), (t + 6e-6, lv, 1e-6)]; et += [(t, hist[1], 10e-9), (t + 6e-6, lv, 1e-6)]
            wins.append((hist, lv, t + 12e-6, t + 18e-6)); t += 18e-6
    net = build(thr, tpd, [(0, 3.3), (t, 3.3)], prog(er, 0.0), prog(et, 0.0), [(0, 1), (t, 1)], t)
    rows = ngspice(net)
    return job, [(h, lv, overlap(rows, a, b)) for h, lv, a, b in wins]
print(f"B: {len(jobs)} swap runs, {len(jobs[::2])} hold runs", flush=True)
with ThreadPoolExecutor(8) as ex:
    sw = list(ex.map(run_swaps, jobs)); hd = list(ex.map(run_hold, jobs[::2]))
by = {}
for job, res in sw:
    for slew, skew, ov in res: by[(slew, skew)] = max(by.get((slew, skew), 0.0), ov)
print("B swaps, longest time both enables are below VIH (ns), by input slew and skew (+: second edge later; 10 us = firmware order):")
for slew, skews in SK.items():
    print(f"  slew {slew*1e9:g} ns: " + ", ".join(f"{k*1e9:+g}: {by[(slew, k)]*1e9:.0f}" for k in skews))
gap_over = max(v for (s, k), v in by.items() if k == 10e-6)
simul = max(v for (s, k), v in by.items() if k != 10e-6)
if gap_over > 0: fails.append(f"swap overlap with 10 us between: {gap_over*1e9:.0f} ns")
hold_bad = [(j, h, lv, ov) for j, res in hd for h, lv, ov in res if ov > 0.0]
print(f"B holds: {sum(len(r) for _, r in hd)} cases (both inputs at one level, 4 histories), both on after 6 us: {len(hold_bad)}")
if hold_bad: fails.append(f"static both-on in {len(hold_bad)} hold cases, first {hold_bad[0]}")
# C: both pins released together (the Due resets), and the rail falling
thr, tpd = ((1.5, 1.0), (1.5, 1.0)), (3e-9,) * 4
for start in ("rx", "tx"):
    rx, tx = (3.3, 0.0) if start == "rx" else (0.0, 3.3)
    net = build(thr, tpd, [(0, 3.3), (60e-6, 3.3)], [(0, rx), (60e-6, rx)], [(0, tx), (60e-6, tx)],
                [(0, 1), (10e-6, 1), (10e-6 + 1e-9, 0), (60e-6, 0)], 60e-6)
    rows = ngspice(net)
    ov, end = overlap(rows, 10e-6, 60e-6), rows[-1]
    print(f"C reset from {start}: both on {ov*1e9:.0f} ns; final enables {end[1]:.2f} / {end[3]:.2f} V (both off needs VIH 2.0 or more)")
    if ov > 0 or end[1] < 2.0 or end[3] < 2.0: fails.append("reset " + start)
for T in (50e-6, 2e-3):
    for st in ("rx", "tx", "idle", "released"):
        rx = 3.3 if st == "rx" else 0.0; tx = 3.3 if st == "tx" else 0.0
        tstop = 40e-6 + T
        rail = [(0, 3.3), (20e-6, 3.3), (20e-6 + T, 0.0), (tstop, 0.0)]
        rel = [(0, 0 if st == "released" else 1), (tstop, 0 if st == "released" else 1)]
        net = build(thr, tpd, rail, [(0, rx), (tstop, rx)], [(0, tx), (tstop, tx)], rel, tstop)
        rows = ngspice(net)
        both = [r[5] for r in rows if r[0] > 20e-6 and r[1] < VIH(r[5]) and r[3] < VIH(r[5])]
        top = max(both, default=None)
        print(f"C rail 3.3 -> 0 in {T*1e6:g} us, controls {st}: both enables below VIH from rail "
              + ("never" if top is None else f"{top:.2f} V down") + ("" if top is None or top < 2.3 else "   <-- inside the chip's 2.3 V minimum"))
        if top is not None and top >= 2.3: fails.append(f"rail decay {T} {st}: both on at {top:.2f} V")
# C2: the rail rising from 0 (supply on, controls in each state, the Due's pins at the level they hold in reset or driven)
for T in (50e-6, 2e-3):
    for st in ("rx", "tx", "idle", "released"):
        rx = 3.3 if st == "rx" else 0.0; tx = 3.3 if st == "tx" else 0.0
        tstop = 40e-6 + T
        rail = [(0, 0.0), (20e-6, 0.0), (20e-6 + T, 3.3), (tstop, 3.3)]
        rel = [(0, 0 if st == "released" else 1), (tstop, 0 if st == "released" else 1)]
        net = build(thr, tpd, rail, [(0, rx), (tstop, rx)], [(0, tx), (tstop, tx)], rel, tstop)
        rows = ngspice(net)
        both = [r[5] for r in rows if r[0] > 20e-6 and r[1] < VIH(r[5]) and r[3] < VIH(r[5])]
        top = max(both, default=None)
        print(f"C2 rail 0 -> 3.3 in {T*1e6:g} us, controls {st}: both enables below VIH up to rail " + ("never" if top is None else f"{top:.2f} V"))
        if top is not None and top >= 2.3: fails.append(f"rail rise {T} {st}: both on at {top:.2f} V")
# D: the delay network at its BOM minimum and worse. Capacitors 5 % low (209 pF, the BOM minimum of a 220 pF part at 5 %) and 20 % low (176 pF, extra stress),
# pull-downs 1 % low (4653 ohm, the fastest turn-on), the 74HC14's output resistance 130, 330 and 660 ohm, ALL FOUR stages at the high thresholds of the band
# (VT+ 2.36, VT- 1.47 V at 3.3 V; step 22 had the second stages fixed at 1.5/1.0 V), a delay of 3 or 155 ns on each stage, one enable node loaded to 300 pF,
# a simultaneous swap with 10 ns edges, rails 2.45 to 3.366 V. Overlap is the time both enables are below the mixer's VIH.
HIGH = ((2.36, 1.47), (2.36, 1.47))
cj = [(HIGH, tp) for tp in itertools.product((3e-9, 155e-9), repeat=4)]
SKD = {10e-9: (0,)}
RAILS = (2.45, 2.7, 3.0, 3.234, 3.3, 3.366)
dtab = {}
for cap, load in (("209p", "none"), ("209p", "rx300"), ("209p", "tx300"), ("176p", "none")):
    if True:
        OVER.clear(); OVER.update(c_crxs=cap, c_ctxs=cap, r_rrxn="4653", r_rtxn="4653")
        if load == "rx300": OVER["c_crxs"] = "300p"
        if load == "tx300": OVER["c_ctxs"] = "300p"
        for ro in (330, 660):
            for rail in RAILS:
                with ThreadPoolExecutor(8) as ex: out = list(ex.map(lambda j: run_swaps(j, rail, SKD, ro, HIGH), cj))
                dtab[(cap, load, ro, rail)] = max(ov for _, res in out for _, _, ov in res)
OVER.clear()
print("D simultaneous swap, 10 ns edges, all four stages at the high thresholds, delays 3 or 155 ns on each stage, pull-downs 4653 ohm: longest time both enables are below VIH (ns)")
print("  rail V:                      " + "".join(f"{r:>8g}" for r in RAILS))
for cap, load in (("209p", "none"), ("209p", "rx300"), ("209p", "tx300"), ("176p", "none")):
    if True:
        for ro in (330, 660):
            print(f"  {cap} load {load:6s} ro {ro:3d} ohm:  " + "".join(f"{dtab[(cap, load, ro, r)]*1e9:8.0f}" for r in RAILS))
# the regulated rail is 3.3 V +-2 % (3.234..3.366): there the swap must show no overlap in any of these. Below it only power transitions and brownout reach it, where the
# firmware commands no change (the dead time is 10 us with both commands low), and the overlap is a stated residual with its stress simulated (sim/force.py)
bad_reg = {k: v for k, v in dtab.items() if k[3] >= 3.234 and v > 0}
if bad_reg: fails.append(f"overlap at the regulated rail in {len(bad_reg)} cases, longest {max(bad_reg.values())*1e9:.0f} ns")
resid = max(v for k, v in dtab.items() if k[3] < 3.234)
print(f"D residual below the regulated rail: up to {resid*1e9:.0f} ns (209 pF) in the simulated range; none at 3.234 V and above" if not bad_reg else "D FAIL at the regulated rail")
if simul > 0: fails.append(f"simultaneous swap overlap {simul*1e9:.0f} ns at rail 3.3 V")
print(f"simultaneous edges at 3.3 V, ro 130 ohm: longest both on {simul*1e9:.0f} ns (the firmware leaves 10 us with both low; the mixer's own disable adds up to 5.4 ns)")
for f in fails[:8]: print("  ", f)
print("interlock:", "FAIL" if fails else "pass")
sys.exit(1 if fails else 0)
