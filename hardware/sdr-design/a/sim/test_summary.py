# summary.py's judge() against lines built to the format, then broken one way at a time: each break must be caught.
import re, summary
routine, prot = summary.expected_names()
def line(nm, lo="0.000/0.000/0.000/0.000", hi="2.189", a2="0.000..1.318", cmin="-0.020", cmax="3.300", cur="8.95", full=True):
    s = f"{nm}: min A0/A1/DAC0/DAC1 {lo}, max {hi} V, A2 {a2}, "
    if full: s += "FILT -0.823..2.678 V, FILT clamp 10.70 mA pk, gate node max 0.753 V, D2 max 0.15 V, "
    s += f"controls min {cmin} V (PWR_OFF), controls max {cmax} V (PWR_EN), rail max 0.75 V"
    if "_i_" in nm: s += f", worst sliding 100 us sum {cur} uA from 0.341 ms, peak 141 uA"
    return s
def good(names, **kw): return [line(n, **kw) for n in names]
def run(lines, names, full=True, count=None): return summary.judge("t", "\n".join(lines) + "\n", names, count or len(names), full)[0]
assert run(good(routine), routine) == [] and run(good(prot), prot) == []
ext = ["r14x_a_i_x", "r14x_b_v_y"]
assert run(good(ext, full=False), ext, False) == []
n = prot[0]; assert "_i_" in n
cases = {
 "missing current": lambda L: [re.sub(r", worst sliding.*", "", L[0])] + L[1:],
 "missing controls max": lambda L: [L[0].replace("controls max 3.300 V (PWR_EN), ", "")] + L[1:],
 "missing FILT": lambda L: [L[0].replace("FILT -0.823..2.678 V, FILT clamp 10.70 mA pk, ", "")] + L[1:],
 "duplicate": lambda L: L + [L[0]],
 "case dropped": lambda L: L[1:],
 "extra case": lambda L: L + [line("r15_i_Z_tx_v5first")],
 "pin low": lambda L: [line(n, lo="-0.250/0.000/0.000/0.000")] + L[1:],
 "pin high": lambda L: [line(n, hi="3.451")] + L[1:],
 "A2 high": lambda L: [line(n, a2="0.000..3.46")] + L[1:],
 "control low": lambda L: [line(n, cmin="-0.301")] + L[1:],
 "control high": lambda L: [line(n, cmax="4.001")] + L[1:],
 "current": lambda L: [line(n, cur="100.01")] + L[1:],
 "not run": lambda L: [n + ": NOT RUN (timeout)"] + L[1:],
}
for name, f in cases.items():
    assert run(f(good(prot)), prot), f"not caught: {name}"
# the step-size note of a rerun is accepted; any other trailing text is not
note = " [step 6e-09 s after a stop at the earlier size]"
assert run([line(n) + note] + good(prot)[1:], prot) == []
assert run([line(n) + " [anything else]"] + good(prot)[1:], prot), "not caught: trailing text"
assert run([line(n, cur="100.01") + note] + good(prot)[1:], prot), "not caught: current with a note"
# edge values are accepted
assert run(good(prot, lo="-0.200/0.000/0.000/0.000", hi="3.450", cmin="-0.300", cmax="4.000", cur="100.00"), prot) == []
# a current figure on a voltage case is not demanded, and one missing on a current case is
assert run([line(prot[0])] + [line(x) for x in prot[1:]], prot) == []
# the extremes cases are held to their exact names: one dropped, one renamed and one added are each caught
en = summary.extremes_names(); assert len(en) == 46 and len(set(en)) == 46
assert run(good(en, full=False), en, False) == []
for name, f in {"dropped": lambda L: L[1:], "renamed": lambda L: [L[0].replace("c0", "cX")] + L[1:], "added": lambda L: L + [line("r14x_extra", full=False)]}.items():
    assert run(f(good(en, full=False)), en, False, 46), f"extremes not caught: {name}"
# the whole summary on the step-20 outputs must FAIL: sup_tx and sup_cal aborted there and the start-up tone was never run
import os, subprocess, sys
if os.path.isdir("s20/out"):
    r = subprocess.run([sys.executable, "-B", "summary.py", "s20/out"], capture_output=True, text=True)
    assert r.returncode == 1 and "sup_tx" in r.stdout and "tx8startup.out missing" in r.stdout and "i2c.out missing" in r.stdout, r.stdout[-600:]
# step 23: the RX-5 block. A directory is built from the step-22 outputs plus synthetic rx5 lines in the real format; removing the 3.2 V result, a 10 kHz gain under 57 dB
# or a residue above -30 dBc at a judged D2 level must each fail it, and the unbroken one must pass (so the failures are the breaks and not the directory)
import shutil, tempfile, itertools
def rx5_dir(d2_lines=None, g10=("58.80/58.82", "58.80/58.82", "58.80/58.82", "29.5/29.5"), res3_2="-31.4", g100_2="58.80/58.82", comp="-0.3/-0.3", d2g10="58.7/58.7", adcz_ok=True, ctl_fails=True, drop_case=None, ff_ok=True, adcz_txt=None, ff_lo="0.000/0.000/0.000/0.000", mutant_fails=True, sup_tx=None):
    d = tempfile.mkdtemp(); shutil.copytree("evidence", d + "/o")
    if sup_tx is not None: open(d + "/o/sup_tx.out", "w").write(sup_tx)
    for f in os.listdir(d + "/o"):
        if f.endswith(".log") or f.startswith("run_all"): os.remove(f"{d}/o/{f}")
    cases = ["13.56:high:nom:1.0:4.5", "6.765:high:hi:0.75:5.25", "29.7:high:hi:0.75:4.5", "29.7:low:lo:0.75:4.5"]
    full = ""
    for c, g in zip(cases, g10):
        if c == drop_case: continue
        gg = "30.1/30.0" if ":low:" in c else g100_2 if c.startswith("6.765") else "58.80/58.82"
        full += f"{c} code 64: small-signal {gg} dB\n{c} code 64: small-signal10 {g} dB\n{c} code 64: gain re small -0.2/-0.2 dB, residue -38.0 dBc, pins 0.09..3.20 V\n"
    open(d + "/o/rx5full.out", "w").write(full)
    lv = d2_lines if d2_lines is not None else {"3.234": "-33.3", "3.2": res3_2, "3.17": "-30.5", "3.0": "-24.0"}
    t = ""
    for k, v in lv.items():
        c = "13.56:high:nom:1.0:4.5"
        t += f"{c} d2={k} code 64: small-signal 58.80/58.82 dB\n{c} d2={k} code 64: small-signal10 {d2g10} dB\n{c} d2={k} code 64: gain re small {comp} dB, residue {v} dBc, pins 0.09..3.2 V\n"
    open(d + "/o/rx5d2.out", "w").write(t)
    open(d + "/o/force_all.out", "w").write("\n".join(good([f"rF_{t}_{k}_{m}_{o}" for t in "iv" for k in "AB" for m in ("tx", "rxhi") for o in ("v5first", "duefirst")])) + "\n")
    def az(j, rp, worst, over, ok, tag="circuit", mark=None):
        return "adcz %s %d judged + %d reported points; x\nadcz: %d judged points, worst %s ohm, %d over 5 kohm; %d reported points over (D2 3.0 V); worst at (3.1, 1.02)\nadcz: %s\n" % (tag, j, rp, j, worst, over, rp // 3, mark or ("pass" if ok else "FAIL"))
    open(d + "/o/adcz.out", "w").write(adcz_txt if adcz_txt is not None else az(5832, 192, "1013", 0 if adcz_ok else 12, adcz_ok))
    open(d + "/o/adcz_replica.out", "w").write(az(90, 0, "1003" if ctl_fails else "9.8e5", 0 if ctl_fails else 40, ctl_fails, "control"))
    open(d + "/o/adcz_mutant.out", "w").write(az(5832, 192, "9.9e5", 4368, False, "mutant") if mutant_fails else az(5832, 192, "1013", 0, True, "mutant"))
    ffn = [f"r29f_{tg}_{T}_{qb}_{b}" for tg, qbs in (("i", ("ql", "qh", "qa", "qb")), ("v", ("ql", "qh"))) for T in ("50us", "1000us") for qb in qbs for b in ("".join(x) for x in itertools.product("01", repeat=5))]
    open(d + "/o/fullfact.out", "w").write("\n".join(good(ffn, full=False, lo=ff_lo) if ff_ok else good(ffn, full=False)[1:]) + "\n")
    return d + "/o"
assert os.path.isdir("evidence"), "test_summary needs sim/evidence (the committed judged outputs): run it from sim/"
if True:
    def summ(d): return subprocess.run([sys.executable, "-B", "summary.py", d], capture_output=True, text=True)
    r = summ(rx5_dir()); assert r.returncode == 0, r.stdout[-500:]
    assert "rx5 at D2 3.0 V" in r.stdout and "reported" in r.stdout          # the 3.0 V figure is reported, not judged
    for what, d in {"3.2 V removed": rx5_dir({"3.234": "-33.3", "3.17": "-30.5", "3.0": "-24.0"}),
                    "3.2 V above the limit": rx5_dir(res3_2="-29.5"),
                    "10 kHz gain at 56.9 dB": rx5_dir(g10=("58.80/58.82", "56.9/56.9", "58.80/58.82", "29.5/29.5")),
                    "100 kHz 3.1 dB under 10 kHz": rx5_dir(g100_2="55.70/55.70"),
                    "10 kHz gain missing": rx5_dir().replace("o", "o")}.items():
        if what == "10 kHz gain missing":
            q = rx5_dir(); t = open(q + "/rx5full.out").read(); open(q + "/rx5full.out", "w").write("\n".join(l for l in t.splitlines() if "small-signal10" not in l) + "\n"); d = q
        r = summ(d); assert r.returncode == 1 and "FAIL" in r.stdout, ("not caught", what, r.stdout[-400:])
    # step 26: the breaks the reviewer made in a scratch copy, one at a time
    for what, d in {"one gain channel missing": rx5_dir(g10=("58.80", "58.80/58.82", "58.80/58.82", "29.5/29.5")),
                    "D2 compression -8 dB": rx5_dir(comp="-8.0/-8.0"),
                    "65.42 dB at 10 kHz with D2": rx5_dir(d2g10="65.42/65.42"),
                    "a carrier/gain case missing": rx5_dir(drop_case="29.7:low:lo:0.75:4.5"),
                    "ADC drive over 5 kohm": rx5_dir(adcz_ok=False),
                    "ADC control (a clamp that can pass) did not pass": rx5_dir(ctl_fails=False),
                    "a fullfact case missing": rx5_dir(ff_ok=False),
                    "NaN first pin minimum": rx5_dir(ff_lo="nan/0.000/0.000/0.000"),
                    "adcz worst 980298 ohm with a pass marker and zero count": rx5_dir(adcz_txt="adcz circuit 5832 judged + 192 reported points; x\nadcz: 5832 judged points, worst 980298 ohm, 0 over 5 kohm; 60 reported points over (D2 3.0 V); worst at (3.1)\nadcz: pass\n"),
                    "adcz worst NaN": rx5_dir(adcz_txt="adcz circuit 5832 judged + 192 reported points; x\nadcz: 5832 judged points, worst nan ohm, 0 over 5 kohm; 60 reported points over (D2 3.0 V); worst at (3.1)\nadcz: pass\n"),
                    "adcz with 200 judged points (the old set)": rx5_dir(adcz_txt="adcz circuit 200 judged + 0 reported points; x\nadcz: 200 judged points, worst 1013 ohm, 0 over 5 kohm; 0 reported points over (D2 3.0 V); worst at (3.1)\nadcz: pass\n"),
                    "adcz mutant control passes": rx5_dir(mutant_fails=False),
                    "supply 99 + 9 mA": rx5_dir(sup_tx="tx: 5 V current of the model 99.00 mA, amplifier outputs source 9.00 mA\n")}.items():
        r = summ(d); assert r.returncode == 1 and "FAIL" in r.stdout, ("not caught", what, r.stdout[-400:])
    r = summ(rx5_dir(g10=("58.80/58.82", "58.41/58.40", "58.80/58.82", "29.5/29.5"), g100_2="56.84/56.83")); assert r.returncode == 0, r.stdout[-500:]      # RX-5 judges 10 kHz, RX-10 the difference
# a residue above -30 dBc at the reported 3.17 V level is not a failure, but must be flagged
r = summ(rx5_dir({"3.234": "-33.3", "3.2": "-31.4", "3.17": "-5.0", "3.0": "-24.0"})); assert r.returncode == 0 and "SD-39 FLAG" in r.stdout and "-5.0 dBc at D2 3.17" in r.stdout, r.stdout[-600:]
print("test_summary: pass")
