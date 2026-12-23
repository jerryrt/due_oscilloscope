# Checks one run_all.sh output directory. usage: summary.py OUTDIR
# Every result line must carry every field (a missing field is a failure, not a skipped check), every case appears once
# and the set of cases is the one the jobs list names, and each figure is inside the limit it is judged by:
#   pins -0.2..3.45 V (A0, A1, DAC0, DAC1, A2), controls -0.3..4.0 V (lowest and highest), current over every sliding
#   100 us at most 100 uA wherever the Due's diodes were in the run, no NOT RUN or traceback in any file.
# The extrema in the lines are the raw samples of the simulation refined by a parabola through each extreme (pr1h.peak).
import itertools, math, glob, os, re, sys
F = r"(-?\d+\.?\d*)"
PIN, CTL_LO, CTL_HI, CUR = (-0.2, 3.45), -0.3, 4.0, 100.0
HEAD = (r"^(?P<name>\S+): min A0/A1/DAC0/DAC1 (?P<lo>\S+/\S+/\S+/\S+), max (?P<hi>" + F + r") V, "
        r"A2 (?P<a2lo>" + F + r")\.\.(?P<a2hi>" + F + r"), ")
FULL = (r"FILT (?P<flo>" + F + r")\.\.(?P<fhi>" + F + r") V, FILT clamp (?P<clamp>\d+\.?\d*) mA pk, "
        r"gate node max (?P<gate>" + F + r") V, D2 max (?P<d2>" + F + r") V, ")
TAIL = (r"controls min (?P<cmin>" + F + r") V \((?P<cminn>\w+)\), controls max (?P<cmax>" + F + r") V \((?P<cmaxn>\w+)\), "
        r"rail max (?P<rail>" + F + r") V")
CURRENT = r", worst sliding 100 us sum (?P<cur>\d+\.?\d*) uA from \d+\.?\d* ms, peak \d+ uA$"
def pattern(full, current):
    # the extremes script strips the FILT, gate and D2 fields; the others carry them
    # force.py and the protection runs may say at which other step size a stopped case was rerun; nothing else may follow
    return re.compile(HEAD + (FULL if full else "") + TAIL + (CURRENT[:-1] if current else "") + NOTE + "$")
NOTE = r"(?: \[step \d+(?:\.\d+)?e-09 s after a stop at the earlier size\])?"
D2_LEVELS = (('3.234', True), ('3.2', True), ('3.17', False), ('3.0', False))      # (level of the D2 node, judged against -30 dBc)
def judge(name, text, expected=None, count=None, full=True):
    """returns (list of failures, list of parsed rows)"""
    bad, rows, seen = [], [], {}
    lines = [l for l in text.splitlines() if l.strip()]
    if re.search(r"NOT RUN|Traceback", text): bad.append(f"{name}: NOT RUN or traceback")
    for l in lines:
        nm = l.split(":")[0]
        if nm in seen: bad.append(f"{name}: {nm} appears twice"); continue
        seen[nm] = l
        cur = re.search(r"_i_", nm) is not None
        m = pattern(full, cur).match(l)
        if not m: bad.append(f"{name}: {nm}: a field is missing or malformed"); continue
        d = m.groupdict()
        try: lo = [float(v) for v in d["lo"].split("/")]
        except ValueError: bad.append(f"{name}: {nm}: pin minima"); continue
        pins = lo + [float(d["hi"]), float(d["a2lo"]), float(d["a2hi"])]
        if len(lo) != 4 or not all(math.isfinite(x) for x in pins + [float(d["cmin"]), float(d["cmax"])]): bad.append(f"{name}: {nm}: a pin or control extreme is not a finite number (min {d['lo']})"); continue
        if min(pins) < PIN[0] or max(pins) > PIN[1]: bad.append(f"{name}: {nm}: pin {min(pins)}..{max(pins)} outside {PIN}")
        if float(d["cmin"]) < CTL_LO: bad.append(f"{name}: {nm}: control {d['cminn']} at {d['cmin']} V")
        if float(d["cmax"]) > CTL_HI: bad.append(f"{name}: {nm}: control {d['cmaxn']} at {d['cmax']} V")
        if cur and float(d["cur"]) > CUR: bad.append(f"{name}: {nm}: current {d['cur']} uA")
        rows.append((nm, d))
    if expected is not None and set(seen) != set(expected):
        bad.append(f"{name}: cases missing {sorted(set(expected) - set(seen))[:4]} or extra {sorted(set(seen) - set(expected))[:4]}")
    if count is not None and len(seen) != count: bad.append(f"{name}: {len(seen)} cases, {count} expected")
    return bad, rows
def expected_names():
    routine = ["r14_i_off", "r14_v_off"] + [f"r14_{t}_{m}_{o}" for t in "iv" for m in ("reset", "rxlo", "rxhi", "tx") for o in ("v5first", "duefirst")]
    prot = [f"r15_{d}_{k}_{m}_{o}" for d in "iv" for k in "AB" for m in ("rxhi", "tx", "reset", "rxlo") for o in ("v5first", "duefirst")]
    return routine, prot
def extremes_names():
    """the 46 cases of sim/s14/extremes.py, by name: 32 supply falls, 12 control shutdowns, 2 dips"""
    fall = [f"r14x_fall_{t}_{T}_{ld}_{lk}_c{c}" for t in "iv" for T in ("50us", "1000us") for ld in ("noload", "load") for lk in ("typleak", "maxleak") for c in (0, 2)]
    ctl = [f"r14x_ctl_{t}_{m}_v{v}" for t in "iv" for m in ("rxhi", "rxlo", "tx") for v in (450, 525)]
    return fall + ctl + ["r14x_dip_c0", "r14x_dip_c1"]
def gains(text, key):
    """(carrier MHz, gain setting) -> the two small-signal gains of one rx5full line"""
    return {(fc, g): [float(x) for x in v.split("/")] for fc, g, v in re.findall(r"^(\S+?):(high|low):\S+ code \d+: " + key + r" (\S+) dB$", text, re.M)}
if __name__ == "__main__":
    O = sys.argv[1]; bad = []; flags = []
    def read(name):
        try: return open(f"{O}/{name}").read()
        except FileNotFoundError: bad.append(f"{name} missing"); return ""
    for f in glob.glob(f"{O}/*.out") + glob.glob(f"{O}/*.log"):
        if os.path.basename(f) != "summary.out" and re.search(r"NOT RUN|Traceback", open(f).read()): bad.append(f"{f}: NOT RUN or traceback")
    routine, prot = expected_names()
    for name, exp, cnt, full in (("routine_all", routine, 18, True), ("prot_all", prot, 32, True), ("extremes", extremes_names(), 46, False)):
        b, rows = judge(name, read(name + ".out"), exp, cnt, full); bad += b
        if rows:
            cur = [float(d["cur"]) for _, d in rows if d.get("cur")]
            pins = [float(x) for _, d in rows for x in d["lo"].split("/") + [d["hi"], d["a2lo"], d["a2hi"]]]
            print(f"{name}: {len(rows)} runs; pins {min(pins)}..{max(pins)} V; current runs {len(cur)}, at most {max(cur, default=0)} uA/100us; "
                  f"controls {min(float(d['cmin']) for _, d in rows)}..{max(float(d['cmax']) for _, d in rows)} V" +
                  (f"; FILT {min(float(d['flo']) for _, d in rows)}..{max(float(d['fhi']) for _, d in rows)} V, clamp at most {max(float(d['clamp']) for _, d in rows)} mA" if full else ""))
    # forced simultaneous conduction (sim/force.py): both mixer enables held low from 250 us, RF, loaded DACs, a supply collapsing in the middle: the same pin and current limits
    fnames = [f"rF_{t}_{k}_{m}_{o}" for t in "iv" for k in "AB" for m in ("tx", "rxhi") for o in ("v5first", "duefirst")]
    b, rows = judge("force_all", read("force_all.out"), fnames, 16, True); bad += b
    if rows: print(f"force_all: {len(rows)} runs; pins {min(float(x) for _, d in rows for x in d['lo'].split('/') + [d['hi'], d['a2lo'], d['a2hi']])}..{max(float(x) for _, d in rows for x in d['lo'].split('/') + [d['hi'], d['a2lo'], d['a2hi']])} V; "
                       f"current at most {max((float(d['cur']) for _, d in rows if d.get('cur')), default=0)} uA/100us; controls {min(float(d['cmin']) for _, d in rows)}..{max(float(d['cmax']) for _, d in rows)} V")
    t5 = read("rx5full.out")
    res = [float(v) for v in re.findall(r"residue (-?[\d.]+) dBc", t5)]
    gain = [float(v) for m in re.findall(r"gain re small (\S+) dB", t5) for v in m.split("/")]
    if len(res) != 4 or max(res) > -30 or not gain or max(map(abs, gain)) > 1: bad.append(f"rx5full: {len(res)} of 4 results, or a limit")
    # RX-5: gain within 3 dB of 30 or 60 dB at 10 kHz from the LO. RX-10: the level at 100 kHz within 3 dB of the level at 10 kHz (RX-5 sets no absolute gain at 100 kHz)
    g10, g100 = gains(t5, "small-signal10"), gains(t5, "small-signal")
    CASES = {("13.56", "high"), ("6.765", "high"), ("29.7", "high"), ("29.7", "low")}      # the four whole-circuit radio cases of run_all.sh, exactly
    if set(g10) != CASES or set(g100) != CASES: bad.append(f"rx5full: carrier/gain cases {sorted(g10)} and {sorted(g100)}, exactly {sorted(CASES)} expected")
    for key_, d_ in (("10 kHz", g10), ("100 kHz", g100)):
        for k_, v_ in d_.items():
            if len(v_) != 2 or not all(math.isfinite(x) for x in v_): bad.append(f"rx5full: {k_} at {key_}: {v_} is not two finite channels")
    lines5 = re.findall(r"^(\S+?):(high|low):\S+ code \d+: gain re small (\S+) dB, residue (-?[\d.]+) dBc", t5, re.M)
    if sorted((a, b_) for a, b_, _, _ in lines5) != sorted(CASES): bad.append(f"rx5full: compression lines {[(a, b_) for a, b_, _, _ in lines5]} are not the four cases")
    for a, b_, gv, _ in lines5:
        gl = [float(x) for x in gv.split("/")]
        if len(gl) != 2 or not all(math.isfinite(x) for x in gl) or max(map(abs, gl)) > 1: bad.append(f"rx5full: {a} {b_}: gain change {gv} dB is not two finite values within 1 dB")
    if len(g10) != 4 or set(g10) != set(g100): bad.append(f"rx5full: small-signal gains at 10 and 100 kHz for {len(g10)} and {len(g100)} cases, 4 each expected")
    for k in sorted(set(g10) & set(g100)):
        fc, g = k
        for x10, x100 in zip(g10[k], g100[k]):
            if abs(x10 - {"high": 60, "low": 30}[g]) > 3: bad.append(f"rx5full: gain {x10} dB at 10 kHz, {fc} MHz {g}: not within 3 dB of {60 if g == 'high' else 30}")
            if abs(x100 - x10) > 3: bad.append(f"rx5full: gain {x100} dB at 100 kHz against {x10} at 10 kHz, {fc} MHz {g}: more than 3 dB (RX-10)")
    # the D2 level the Due delivers: judged at the guarantee (3.2 V) and 3.234 V, reported at 3.17 (the PW-6 floor behind 50 ohm) and 3.0 V, each with both small-signal gains
    d2 = read("rx5d2.out")
    for lvl, judged in D2_LEVELS:
        r_ = re.findall(r"d2=" + re.escape(lvl) + r" code \d+: gain re small \S+ dB, residue (-?[\d.]+) dBc", d2)
        x10, x100 = [[float(x) for m in re.findall(r"d2=" + re.escape(lvl) + r" code \d+: " + key + r" (\S+) dB", d2) for x in m.split("/")] for key in ("small-signal10", "small-signal")]
        if len(r_) != 1 or len(x10) != 2 or len(x100) != 2: bad.append(f"rx5d2: D2 {lvl} V: {len(r_)} residues and {len(x10)}+{len(x100)} gains, 1 and 2+2 expected"); continue
        if not all(math.isfinite(x) for x in x10 + x100): bad.append(f"rx5d2: D2 {lvl} V: a gain is not finite")
        if min(x10) < 57 or max(x10) > 63: bad.append(f"rx5d2: D2 {lvl} V: gain {x10} dB at 10 kHz outside 57..63 dB (RX-5, 60 dB +-3)")
        cm = re.findall(r"d2=" + re.escape(lvl) + r" code \d+: gain re small (\S+) dB", d2)
        cmv = [float(x) for m_ in cm for x in m_.split("/")]
        if len(cmv) != 2 or not all(math.isfinite(x) for x in cmv) or max(map(abs, cmv)) > 1: bad.append(f"rx5d2: D2 {lvl} V: gain change at +100 kHz {cm} is not two finite values within 1 dB (compression)")
        if max(abs(p - q) for p, q in zip(x10, x100)) > 3: bad.append(f"rx5d2: D2 {lvl} V: 100 kHz more than 3 dB from 10 kHz")
        print(f"rx5 at D2 {lvl} V: residue {r_[0]} dBc" + ("" if judged else " (reported; SD-39: measured on the first boards)"))
        if not math.isfinite(float(r_[0])): bad.append(f"rx5d2: D2 {lvl} V: residue {r_[0]} is not finite")
        elif not judged and float(r_[0]) > -30: flags.append(f"RX-5 residue {r_[0]} dBc at D2 {lvl} V is above -30 dBc (SD-39: not a failure, to be measured on the first boards)")
        if judged and float(r_[0]) > -30: bad.append(f"rx5d2: D2 {lvl} V: residue {r_[0]} dBc above -30")
    # ADC drive (step 26): source impedance at A1 over the swing, the gate network read out of circuit.cir; the control with the step-22 clamp must fail
    # every finite, exact, and the right size: the reviewer passed a NaN, a 980 kohm worst and a pass marker over zero points
    def adcz_check(fname, judged, reported, must_pass):
        t = read(fname)
        ms = re.findall(r"^adcz: (\d+) judged points, worst (\S+) ohm, (\d+) over 5 kohm; (\d+) reported points over \([^)]*\); worst at \(([^)]*)\)$", t, re.M)
        if len(ms) != 1: bad.append(f"{fname}: {len(ms)} result lines, one expected"); return
        n, w, over, rep, at = ms[0]
        try: wv = float(w)
        except ValueError: bad.append(f"{fname}: worst {w} is not a number"); return
        if not math.isfinite(wv): bad.append(f"{fname}: worst {w} is not finite"); return
        if int(n) != judged: bad.append(f"{fname}: {n} judged points, {judged} expected"); return
        hdr_ = re.search(r"^adcz .* (\d+) judged \+ (\d+) reported points", t, re.M)
        if not hdr_ or int(hdr_[1]) != judged or int(hdr_[2]) != reported: bad.append(f"{fname}: header counts {hdr_ and hdr_.groups()}, {judged} + {reported} expected"); return
        if wv < 1000: bad.append(f"{fname}: worst {w} ohm is below the 1 kohm Roi in series: not a real measurement")
        passed = bool(re.search(r"^adcz: pass$", t, re.M)); failed = bool(re.search(r"^adcz: FAIL$", t, re.M))
        if must_pass:
            if not passed or failed or over != "0" or wv > 5000: bad.append(f"{fname}: the ADC source impedance is NOT at most 5 kohm for every judged case: worst {w} ohm, {over} over")
            elif len(re.findall(r"OVER", t)): bad.append(f"{fname}: OVER lines in a passing run")
            else: print(f"{fname}: {n} judged points, worst {w} ohm at {at}; {rep} reported points over (above 2.75 V or at D2 3.0 V)")
        else:   # the mutant control: it must FAIL, with most points over
            if passed or not failed or int(over) < judged // 2: bad.append(f"{fname}: the control did not fail ({over} of {judged} over): the check cannot fail")
            else: print(f"{fname}: control fails as it must ({over} of {n} over, worst {w} ohm)")
    adcz_check("adcz.out", 5832, 192, True)
    adcz_check("adcz_replica.out", 90, 0, True)
    adcz_check("adcz_mutant.out", 5832, 192, False)
    ff = [f"r29f_{tg}_{T}_{qb}_{b}" for tg, qbs in (("i", ("ql", "qh", "qa", "qb")), ("v", ("ql", "qh"))) for T in ("50us", "1000us") for qb in qbs for b in ("".join(x) for x in itertools.product("01", repeat=5))]
    b, rows = judge("fullfact", read("fullfact.out"), ff, 384, False); bad += b
    if rows: print(f"fullfact: {len(rows)} runs (the five gate-network FETs each at its own end in all 32 combinations, the Q block as four group patterns; current and voltage cases); pins {min(min(float(v) for v in d['lo'].split('/')) for _, d in rows)}..{max(float(d['hi']) for _, d in rows)} V; current at most {max((float(d['cur']) for _, d in rows if d.get('cur')), default=0)} uA/100us")
    for f in ("tx8cal.out", "tx8startup.out"):          # the calibration tone (+10 kHz) and the start-up tone (+30 kHz)
        tx8 = [float(v) for v in re.findall(r"port power (-?[\d.]+) dBm", read(f))]
        if len(tx8) != 2 or max(tx8) > -40: bad.append(f"{f}: {tx8}")
    m = re.search(r"lo-asked\| ([\d.]+) Hz, max step ([\d.]+) Hz", read("rx9.out"))
    if not m or float(m[1]) > 500 or float(m[2]) > 1000: bad.append("rx9: synthesis outside 500 Hz / 1 kHz steps")
    for name, pat in [("calgain.out", r"write check failed 0 "), ("corners.out", r"shortest select state"),
                      ("interlock.out", r"interlock: pass"), ("i2c.out", r"i2c: pass"), ("test_calib.out", r"all pass"), ("test_summary.out", r"test_summary: pass")]:
        if not re.search(pat, read(name)): bad.append(f"{name}: no {pat!r}")
    for mode in ("reset", "idle", "rxlo", "rxhi", "tx", "cal"):
        t = read(f"sup_{mode}.out"); mm = re.findall(r"^" + mode + r": 5 V current of the model (\d+\.\d+) mA, amplifier outputs source (\d+\.\d+) mA(?: \[step \S+ s after a stop at the earlier size\])?$", t, re.M)
        if len(mm) != 1: bad.append(f"sup_{mode}: {len(mm)} figures, one expected")
        else:
            mv, av = float(mm[0][0]), float(mm[0][1])
            if not (math.isfinite(mv) and math.isfinite(av)) or mv < 0 or av < 0 or mv + av > 100: bad.append(f"sup_{mode}: model {mv} + amplifiers {av} mA is not finite, or negative, or over the 100 mA of PW-1's shield bound")
            print(f"sup_{mode}: model {mm[0][0]} mA at 5 V, amplifiers {mm[0][1]} mA")
    for f_ in flags: print("SD-39 FLAG", f_)
    for b in bad: print("FAIL", b)
    print("summary:", "FAIL" if bad else "all present and inside the judged limits" + (f"; {len(flags)} SD-39 flag(s)" if flags else ""))
    sys.exit(1 if bad else 0)
