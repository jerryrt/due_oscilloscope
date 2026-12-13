#!/usr/bin/env python3
"""Block 2b: the receive amplifiers and low-pass (docs/sdr-shield-plan.md).

One of two equal channels, from a pair of hold capacitors to the ADC pin:

  hold pair -> two followers with gain 10 -> difference stage with a two-pole
  low-pass, gain 1 -> 47 nF -> inverting stage, gain 31.6 or 1 -> 220 ohm ->
  ADC pin

The 47 nF keeps the offset of the first three op-amps out of the last stage; the
signal is 10 kHz or more from the LO, so nothing wanted is near DC.

Solved twice: nodal() in numpy with a one-pole op-amp, also used for part
tolerances, and ngspice with TI's TLV9062 macromodel for gain, noise, large
signals and overload.

    docker/pcb/run.sh -t 1500 python3 hardware/sdr-shield/sim/rx_amp.py --write
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent / "budget")]
import level_budget  # noqa: E402
import rx_switch  # noqa: E402

RESULTS = HERE.parent / "results" / "rx_amp.json"
MODEL = ROOT / "hardware" / "afe-proto" / "models" / "tlv9062" / "tlv9062.lib"
MODEL_SHA = "94f6ec5479e928f03403c107df2b67c46a780cc541a2eac5c5e5e923230e2b90"
GBW, A0 = 10e6, 1e6                     # TLV9062, typical
VOS = 2e-3                              # V, its largest offset over temperature
FS = level_budget.ADC_RATE
FOLD = FS - 100e3                       # the first frequency that folds to 100 kHz

# The source: one hold capacitor, seen at the IF, is four times the series path
# because its channel conducts a quarter of the time.
SW = rx_switch.Switch(f_lo=30e6)
PARTS = dict(rsrc=4 * (SW.rs + SW.ron + SW.r_ser), ch=SW.c_hold,
             rg=220.0, rf=1e3, cf=680e-12,
             r1=2e3, r2=2e3, r3=2e3, c1=1e-9, c2=220e-12,
             cc=47e-9, r4=1e3, r5=31.6e3, c5=15e-12, r6=1.02e3, c6=680e-12,
             ro=220.0, co=1e-9)
NODES = "p n xp xn op on m1 m2 i1 i2 o3 k j o4 adc".split()


def nodal(f, parts=None, high=True, gbw=GBW):
    """Volts at the ADC pin per volt between the two holds' open-circuit levels."""
    v = dict(PARTS, **(parts or {}))
    s = 2j * math.pi * f
    a = 1 / (1 / A0 + s / (2 * math.pi * gbw))
    ix = {k: i for i, k in enumerate(NODES)}
    Y, b = np.zeros((len(ix),) * 2, complex), np.zeros(len(ix), complex)

    def branch(m, n, y):
        for q, w in ((m, n), (n, m)):
            if q:
                Y[ix[q], ix[q]] += y
                if w:
                    Y[ix[q], ix[w]] -= y

    for hold, half in (("p", 0.5), ("n", -0.5)):
        branch(hold, None, 1 / v["rsrc"] + s * v["ch"])
        b[ix[hold]] = half / v["rsrc"]
    branch("xp", "xn", 1 / v["rg"])
    for m, n, y in [("op", "xp", 1 / v["rf"] + s * v["cf"]), ("on", "xn", 1 / v["rf"] + s * v["cf"]),
                    ("op", "m1", 1 / v["r1"]), ("on", "m2", 1 / v["r1"]), ("m1", "m2", s * v["c1"]),
                    ("m1", "i1", 1 / v["r3"]), ("m2", "i2", 1 / v["r3"]),
                    ("m1", "o3", 1 / v["r2"]), ("m2", None, 1 / v["r2"]),
                    ("i1", "o3", s * v["c2"]), ("i2", None, s * v["c2"]),
                    ("o3", "k", s * v["cc"]), ("k", "j", 1 / v["r4"]), ("j", "o4", 1 / v["r5"] + s * v["c5"]),
                    ("o4", "adc", 1 / v["ro"]), ("adc", None, s * v["co"])]:
        branch(m, n, y)
    if not high:
        branch("j", "o4", 1 / v["r6"] + s * v["c6"])
    for out, plus, minus in (("op", "p", "xp"), ("on", "n", "xn"), ("o3", "i2", "i1"), ("o4", None, "j")):
        Y[ix[out]] = 0
        Y[ix[out], ix[out]] = 1
        Y[ix[out], ix[minus]] += a
        if plus:
            Y[ix[out], ix[plus]] -= a
    return np.linalg.solve(Y, b)[ix["adc"]]


def db(x):
    return 20 * math.log10(abs(x))


def rf_gain_db(amp_gain_db, loss_db):
    """From the RF voltage across a matched 50 ohm to the ADC pin, per channel:
    the holds see twice that voltage, less the switch, and there are two."""
    return amp_gain_db + db(4 * level_budget.SWITCH) - loss_db


def spread(high, n=400, seed=1):
    """Worst of n boards: 5 % capacitors, 1 % resistors, the op-amp's bandwidth
    from 7 to 13 MHz (an assumed range; the datasheet gives a typical only)."""
    rng = np.random.default_rng(seed)
    droop, fold = [], []
    for _ in range(n):
        p = {k: v * (1 + rng.uniform(-1, 1) * (0.05 if k[0] == "c" else 0.01))
             for k, v in PARTS.items()}
        g = rng.uniform(7e6, 13e6)
        h = [db(nodal(f, p, high, g)) for f in (15e3, 100e3, FOLD)]
        droop.append(h[1] - h[0])
        fold.append(h[2] - h[0])
    return dict(droop_db=[round(min(droop), 2), round(max(droop), 2)], fold_db=round(max(fold), 1))


def netlist(high, vcc=3.3, drive="DC 0 AC 1"):
    v, mid = PARTS, vcc / 2
    L = [f".include {MODEL}", f"Vcc vcc 0 {vcc}", f"Vmid mid 0 {mid}", f"Vin d 0 {drive}",
         f"Ep sp mid d 0 0.5", f"En sn mid d 0 -0.5",
         f"Rsp sp p {v['rsrc']}", f"Rsn sn n {v['rsrc']}", f"Chp p 0 {v['ch']}", f"Chn n 0 {v['ch']}",
         f"Rg xp xn {v['rg']}", f"Rfp op xp {v['rf']}", f"Rfn on xn {v['rf']}",
         f"Cfp op xp {v['cf']}", f"Cfn on xn {v['cf']}",
         f"R1p op m1 {v['r1']}", f"R1n on m2 {v['r1']}", f"C1 m1 m2 {v['c1']}",
         f"R3p m1 i1 {v['r3']}", f"R3n m2 i2 {v['r3']}", f"R2p m1 o3 {v['r2']}", f"R2n m2 mid {v['r2']}",
         f"C2p i1 o3 {v['c2']}", f"C2n i2 mid {v['c2']}",
         f"Cc o3 k {v['cc']}", f"R4 k j {v['r4']}", f"R5 j o4 {v['r5']}", f"C5 j o4 {v['c5']}",
         f"Ro o4 adc {v['ro']}", f"Co adc 0 {v['co']}"]
    if not high:
        L += [f"R6 j o4 {v['r6']}", f"C6 j o4 {v['c6']}"]
    # TI's model does not find its operating point at the low gain without the shunt; at
    # the high gain the answer is the same with it and without it.
    L += [".options rshunt=1e12", ".nodeset " + " ".join(f"v({n})={mid}" for n in NODES)]
    L += [f"X{k} {p} {m} vcc 0 {o} TLV9062" for k, (p, m, o) in
          enumerate([("p", "xp", "op"), ("n", "xn", "on"), ("i2", "i1", "o3"), ("mid", "j", "o4")])]
    return L


class Spice:
    def __init__(self, work):
        sys.path.insert(0, str(ROOT / "hardware" / "afe-proto"))
        from simtools import ngspice_run, vendor
        if vendor.sha256(MODEL) != MODEL_SHA:
            raise SystemExit(f"{MODEL} is not the pinned model")
        self.run, self.work = ngspice_run.run, Path(work)
        self.work.mkdir(parents=True, exist_ok=True)
        (self.work / ".spiceinit").write_text("set ngbehavior=ps\n")    # TI's file does not parse without it

    def __call__(self, name, lines, save, plot):
        text = "\n".join([name] + lines + [".end"]) + "\n"
        plots = self.run(text, save=save, workdir=self.work, name=name, timeout=600).plots()
        return next(p for k, p in plots.items() if k.startswith(plot))

    def ac(self, high, vcc):
        p = self(f"ac_{high}_{vcc}", netlist(high, vcc) + [".ac dec 100 1k 10meg"], ["v(adc)"], "AC")
        return p["frequency"].real, np.abs(p["v(adc)"])

    def noise(self, high, vcc):
        p = self(f"noise_{high}_{vcc}", netlist(high, vcc) + [".noise v(adc) Vin dec 100 1k 30meg"],
                 ["onoise_spectrum"], "Noise Spectral")
        return p["frequency"].real, p["onoise_spectrum"].real

    def tran(self, name, high, vcc, drive, stop, step=50e-9):
        p = self(name, netlist(high, vcc, drive) + [f".options method=gear", f".tran {step} {stop} 0 {step}"],
                 ["v(adc)", "v(d)"], "Transient")
        return p["time"], p["v(adc)"] - vcc / 2, p["v(d)"]


def harmonics(t, y, f):
    """Fundamental and the larger of the 2nd and 3rd harmonic over the last cycles."""
    u = np.linspace(t[-1] - 4 / f, t[-1], 1 << 15, endpoint=False)
    z = np.interp(u, t, y)
    a = [2 * abs(np.mean(z * np.exp(-2j * np.pi * n * f * (u - u[0])))) for n in (1, 2, 3)]
    return a[0], max(a[1:])


OVER_STOP = 2e-3


def offset_v(high):
    """Largest offset at the ADC pin, with and without the coupling capacitor."""
    p = PARTS
    last = p["r5"] if high else 1 / (1 / p["r5"] + 1 / p["r6"])
    before = 2 * VOS * (1 + 2 * p["rf"] / p["rg"]) + VOS * (1 + p["r2"] / p["r1"])
    return dict(coupled_mv=round(VOS * 1e3, 1),
                direct_mv=round((before * last / p["r4"] + VOS * (1 + last / p["r4"])) * 1e3))


def study(sp, high, vcc):
    f, h = sp.ac(high, vcc)
    at = lambda x: float(np.interp(math.log10(x), np.log10(f), h))      # noqa: E731
    ga = db(at(15e3))
    fn, e = sp.noise(high, vcc)
    band = (fn >= 5e3) & (fn <= 30e3)
    amp2 = float(np.mean(np.interp(np.linspace(5e3, 30e3, 500), fn, e) ** 2))
    total = math.sqrt(float(np.sum((e[1:] ** 2 + e[:-1] ** 2) / 2 * np.diff(fn))))
    adc2 = (level_budget.ADC_NOISE_CODES * level_budget.AREF / 4096) ** 2 / (FS / 2)
    r = dict(gain="high" if high else "low", vcc=vcc, amp_gain_db=round(ga, 2),
             nodal_gain_db=round(db(nodal(15e3, high=high)), 2),
             droop_100k_db=round(db(at(100e3)) - ga, 2), fold_db=round(db(at(FOLD)) - ga, 1),
             nodal_fold_db=round(db(nodal(FOLD, high=high)) - db(nodal(15e3, high=high)), 1),
             at_1mhz_db=round(db(at(1e6)) - ga, 1),
             out_noise_nv=round(math.sqrt(amp2) * 1e9, 1), out_noise_total_mv=round(total * 1e3, 3))
    assert band.sum() > 10
    for c, loss in (("1", 0.6), ("30", 1.8), ("30_worst", 4.5)):        # rx_switch results
        g = 10 ** (rf_gain_db(ga, loss) / 20)
        r[f"rf_gain_db_{c}"] = round(rf_gain_db(ga, loss), 1)
        r[f"floor_dbm_{c}"] = round(level_budget.dbm((amp2 + adc2) * 25e3 / (2 * g * g)), 1)
        r[f"full_scale_dbm_{c}"] = round(level_budget.dbm((1.5 / g) ** 2 / 2), 1)
    amp = 1.5 / at(50e3)                # 1.5 V peak at the ADC, at 50 kHz
    t, y, _ = sp.tran(f"big_{high}_{vcc}", high, vcc, f"SIN(0 {amp:.6g} 50k)", 200e-6)
    a1, a2 = harmonics(t, y, 50e3)
    r["full_scale_v"], r["distortion_db"] = round(a1, 3), round(db(a2 / a1), 1)
    # 0 dBm straight into the input: 0.632 V peak of source, on each of two holds.
    burst = 2 * 0.632 * level_budget.SWITCH
    t, y, d = sp.tran(f"over_{high}_{vcc}", high, vcc,
                      f"PULSE(0 {burst:.4g} 20u 50n 50n 200u 10m)", OVER_STOP, 200e-9)
    rest = float(np.mean(y[t < 15e-6]))
    late = np.nonzero(np.abs(y - rest) > 5e-3)[0][-1]
    # None when it had not settled by the end: that is no measurement, not a long one.
    r["overload_recovery_us"] = None if t[late] > OVER_STOP - 50e-6 else round(float(t[late] - 220e-6) * 1e6, 1)
    r["rest_offset_mv"] = round(rest * 1e3, 2)
    r["overload_out_v"] = [round(float(y.min()), 3), round(float(y.max()), 3)]
    return r


def verdicts(rows, spreads):
    hi = [r for r in rows if r["gain"] == "high"]
    return {
        "RX-4": all(r["floor_dbm_30_worst"] <= -100 for r in hi),
        "RX-5": all(abs(r["rf_gain_db_30"] - g) <= 3 and r["distortion_db"] <= -40
                    for r in rows for g in [60 if r["gain"] == "high" else 30]),
        "RX-6": all(r["fold_db"] <= -40 for r in rows) and all(s["fold_db"] <= -40 for s in spreads.values()),
        "RX-7": all(r["overload_recovery_us"] is not None and r["overload_recovery_us"] < 1000 for r in rows),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="run ngspice and write the results file")
    ap.add_argument("--work", default="/tmp/rx_amp")
    a = ap.parse_args()
    spreads = {g: spread(g == "high") for g in ("high", "low")}
    for g in ("high", "low"):
        h = [db(nodal(f, high=g == "high")) for f in (15e3, 100e3, FOLD, 1e6)]
        print(f"{g:5s} nodal: gain {h[0]:.1f} dB, 100 kHz {h[1] - h[0]:+.1f}, "
              f"{FOLD / 1e3:.0f} kHz {h[2] - h[0]:+.1f}, 1 MHz {h[3] - h[0]:+.1f}; 400 boards {spreads[g]}")
    if not a.write:
        return
    sp = Spice(a.work)
    rows = [study(sp, high, vcc) for high in (True, False) for vcc in (3.2, 3.3, 3.4)]
    for r in rows:
        print(r)
    ok = verdicts(rows, spreads)
    print(ok)
    RESULTS.write_text(json.dumps(dict(block="2b", model="tlv9062.lib", model_sha256=MODEL_SHA, parts=PARTS,
                                       rows=rows, spread=spreads,
                                       offset={g: offset_v(g == "high") for g in ("high", "low")}, verdicts=ok), indent=1) + "\n")


if __name__ == "__main__":
    main()
