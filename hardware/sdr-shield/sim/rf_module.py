#!/usr/bin/env python3
"""Block 2d: the plug-in filter for the first board (docs/sdr-shield-plan.md).

One fixed filter for both directions, 6.765 to 14.35 MHz, with the AM broadcast
band kept out. From the switch to the connector: a five-pole low-pass whose two
shunt arms are traps, then a three-part high-pass. One jumper puts the high-pass
in (AM) or takes it out (ALL). The values are searched for on
50 ohm loads, over standard values and part tolerances together, and then solved
with the switching circuit, which is what decides.

    .venv/bin/python hardware/sdr-shield/sim/rf_module.py --design
    .venv/bin/python hardware/sdr-shield/sim/rf_module.py --write
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rf_filter as rf  # noqa: E402
import rx_switch  # noqa: E402
import tx_mix  # noqa: E402
from rx_switch import NS, TIMING  # noqa: E402

RESULTS = HERE.parent / "results" / "rf_module.json"
LO, HI = 6.765e6, 14.35e6
AM = (0.53e6, 1.705e6)
CARRIERS = (6.78e6, 7.15e6, 10.125e6, 13.56e6, 14.0e6, 14.35e6)
NAMES = ("l1", "l2", "l3", "lt1", "lt2", "ct1", "ct2", "c1", "lp", "c2")
TOL_L, TOL_C = 0.05, 0.02
C_EMPTY, L_FITTED = 2e-12, 10e-9        # a 2.54 mm pin pair, open and with its shunt: assumed
# limits for the search on 50 ohm; the limits that count are in verdicts()
STOP_DB, AM_DB = 35.0, 32.0
PARTS = dict(l1=560e-9, l2=820e-9, l3=560e-9, lt1=120e-9, lt2=330e-9, ct1=240e-12, ct2=180e-12,
             c1=330e-12, lp=1e-6, c2=510e-12)


def net(p, high_pass=True):
    """The ideal circuit, with the high-pass or with a wire in its place."""
    top = "m" if high_pass else "far"
    out = [("L", "switch", "a", p["l1"]), ("L", "a", "ta", p["lt1"]), ("C", "ta", None, p["ct1"]),
           ("L", "a", "b", p["l2"]), ("L", "b", "tb", p["lt2"]), ("C", "tb", None, p["ct2"]),
           ("L", "b", top, p["l3"])]
    if high_pass:
        out += [("C", "m", "h", p["c1"]), ("L", "h", None, p["lp"]), ("C", "h", "far", p["c2"])]
    return out


def jumpered(p, high_pass=True):
    """The board: one shunt, on one of two pin pairs, with what each pair strays.

    AM: it grounds the high-pass coil. ALL: it bridges the two series capacitors,
    and the coil, no longer grounded, hangs free. An empty pair is a small
    capacitor and a fitted one a small inductor."""
    pair = {True: lambda a, b: ("L", a, b, L_FITTED), False: lambda a, b: ("C", a, b, C_EMPTY)}
    return net(p)[:-2] + [("L", "h", "foot", p["lp"]), ("C", "h", "far", p["c2"]),
                           pair[high_pass]("foot", None), pair[not high_pass]("m", "far")]


def nodal(elements, f):
    """loss() for any netlist, one board and one frequency."""
    names = sorted({n for _, p, q, _ in elements for n in (p, q) if n})
    at, w = {n: i for i, n in enumerate(names)}, 2 * np.pi * f
    y = np.zeros((len(names),) * 2, complex)
    for n in ("switch", "far"):
        y[at[n], at[n]] += 1 / 50
    for kind, p, q, v in elements:
        g = 1j * w * v if kind == "C" else 1 / (w * v * (1j + 1 / rf.Q_L))
        for a, b in ((p, q), (q, p)):
            if a:
                y[at[a], at[a]] += g
                if b:
                    y[at[a], at[b]] -= g
    i = np.zeros(len(names))
    i[at["far"]] = 1 / 50
    return float(-20 * np.log10(2 * abs(np.linalg.solve(y, i)[at["switch"]])))


def loss(p, f, high_pass=True):
    """dB lost between 50 ohm and 50 ohm; parts may be arrays, one row a board."""
    jw = 2j * np.pi * np.asarray(f, float)
    v = {k: np.asarray(x, float)[..., None] for k, x in p.items()}

    def coil(x):
        return jw * x * (1 - 1j / rf.Q_L)

    a, b, c, d = 1, 0, 0, 1
    steps = [("z", coil(v["l1"])), ("y", 1 / (coil(v["lt1"]) + 1 / (jw * v["ct1"]))),
             ("z", coil(v["l2"])), ("y", 1 / (coil(v["lt2"]) + 1 / (jw * v["ct2"]))), ("z", coil(v["l3"]))]
    if high_pass:
        steps += [("z", 1 / (jw * v["c1"])), ("y", 1 / coil(v["lp"])), ("z", 1 / (jw * v["c2"]))]
    for kind, x in steps:
        if kind == "z":
            b, d = a * x + b, c * x + d
        else:
            a, c = a + b * x, c + d * x
    return -20 * np.log10(abs(2 / (a + b / 50 + c * 50 + d)))


def boards(p, n, seed=1):
    """The nominal board first, then n with every part anywhere in its tolerance."""
    rng = np.random.default_rng(seed)
    return {k: v * np.r_[1, 1 + rng.uniform(-1, 1, n) * (TOL_L if k[0] == "l" else TOL_C)] for k, v in p.items()}


def worst(p, n=60, seed=1):
    b = boards(p, n, seed)
    return dict(pass_db=float(loss(b, np.linspace(LO, HI, 40)).max()),
                stop_db=float(loss(b, np.geomspace(3 * LO, 120e6, 90)).min()),
                am_db=float(loss(b, np.linspace(*AM, 8)).min()))


def score(p):
    w = worst(p)
    return w["pass_db"] + 3 * max(0, STOP_DB - w["stop_db"]) + 3 * max(0, AM_DB - w["am_db"])


def design(starts=12, seed=4):
    """Step single values and pairs through the standard series until none helps."""
    rng, best = np.random.default_rng(seed), None
    series = {k: sorted(m * 10.0 ** e for m in (rf.E12 if k[0] == "l" else rf.E24)
                        for e in (range(-8, -5) if k[0] == "l" else range(-11, -8))) for k in NAMES}
    for s in range(starts):
        at = {k: int(np.argmin(np.abs(np.log(np.array(series[k]) / PARTS[k])))) for k in NAMES}
        if s:
            at = {k: i + int(rng.integers(-3, 4)) for k, i in at.items()}

        def val(a):
            return {k: series[k][min(max(i, 0), len(series[k]) - 1)] for k, i in a.items()}

        now, fails = score(val(at)), 0
        while fails < 900:
            new = dict(at)
            for k in rng.choice(NAMES, int(rng.integers(1, 4)), replace=False):
                new[k] += int(rng.choice((-2, -1, 1, 2)))
            sc = score(val(new))
            if sc < now:
                at, now, fails = new, sc, 0
            else:
                fails += 1
        if best is None or now < best[0]:
            best = now, val(at)
            print(f"start {s}: {now:.2f}", {k: float(f"{v:.3g}") for k, v in best[1].items()}, worst(best[1], 400, 9), flush=True)
    return best[1]


def with_switch(p, high_pass, n=6, seed=2):
    """Each carrier, every switch timing, the nominal board and n others."""
    b, rows = boards(p, n, seed), []
    for f in CARRIERS:
        rx, tx = [], []
        for tim in TIMING.values():
            for k in range(n + 1):
                e = jumpered({q: v[k] for q, v in b.items()}, high_pass)
                rx.append(rf.rx_figures(rx_switch.Switch(f_lo=f, skew=NS, **tim), e))
                tx.append(rf.tx_figures(tx_mix.Mixer(f_lo=f, skew=NS, **tim), e))
        rows.append(dict(f_mhz=f / 1e6,
                         rx_loss_db=[round(min(r["loss_db"] for r in rx), 1), round(max(r["loss_db"] for r in rx), 1)],
                         rx_x3_db=round(max(r["x3_db"] for r in rx), 1),
                         rx_image_db=round(min(r["image_db"] for r in rx), 1),
                         tx_dbm=[round(min(r["level_dbm"] for r in tx), 1), round(max(r["level_dbm"] for r in tx), 1)],
                         tx_harmonic_db=round(max(r["harmonic_db"] for r in tx), 1)))
    return rows


def on_50_ohm(p, high_pass, n=100, seed=9):
    """worst() for the board with its jumper in one position."""
    b, out = boards(p, n, seed), dict(pass_db=-99.0, stop_db=999.0, am_db=999.0)
    for k in range(n + 1):
        e = jumpered({q: v[k] for q, v in b.items()}, high_pass)
        out["pass_db"] = max(out["pass_db"], *(nodal(e, f) for f in np.linspace(LO, HI, 25)))
        out["stop_db"] = min(out["stop_db"], *(nodal(e, f) for f in np.geomspace(3 * LO, 120e6, 60)))
        out["am_db"] = min(out["am_db"], *(nodal(e, f) for f in np.linspace(*AM, 5)))
    return {k: round(float(v), 1) for k, v in out.items()}


def am_rejection(p):
    """An AM station on the hold capacitors, against a wanted signal as strong at the connector."""
    s, out = rx_switch.Switch(f_lo=LO, skew=NS), {}
    for f in (*AM, 1.0e6):
        n = jumpered(p)
        h = [np.sqrt(sum(abs(v).max() ** 2 for v in rf.solve(s, n, x, range(-3, 4), "rx").values())) for x in (f, LO + 15e3)]
        out[f"{f / 1e6:g}"] = round(float(20 * np.log10(h[1] / h[0])), 1)
    return out


def into_deck(f_lo, elements, ground="0"):
    """A rewrite of either block's ngspice deck with the filter in it."""
    def rework(text):
        out = [x if re.match(r"(Rs src|Rl) a ", x) else re.sub(r"\ba\b", "com", x)
               for x in text.splitlines()]
        new, name = [], {"switch": "com", "far": "a", None: ground}
        for k, (kind, p, q, v) in enumerate(elements):
            p, q = (name.get(n, f"f{n}") for n in (p, q))
            if kind == "C":
                new.append(f"Cf{k} {p} {q} {v:.6g}")
            else:
                new += [f"Lf{k} {p} r{k} {v:.6g}", f"Rf{k} r{k} {q} {2 * np.pi * f_lo * v / rf.Q_L:.6g}"]
        return "\n".join(out[:1] + new + out[1:]) + "\n"
    return rework


def spice_checks(work):
    """The whole circuit in ngspice, against the solver used for the table."""
    out = []
    for label, f, tim, skew in (("6.78 typical", 6.78e6, "typical", 0), ("14.35 overlap, 1 ns skew", 14.35e6, "overlap", NS),
                                ("14.35 gap, 1 ns skew", 14.35e6, "gap", NS)):
        tag = label.replace(" ", "_").replace(",", "")
        s, m = rx_switch.Switch(f_lo=f, skew=skew, **TIMING[tim]), tx_mix.Mixer(f_lo=f, skew=skew, **TIMING[tim])
        a = rx_switch.spice(s, 100e3, work, "rx_" + tag, rework=into_deck(f, jumpered(PARTS), "bias"))
        b = tx_mix.spice(m, 100e3, work, "tx_" + tag, rework=into_deck(f, jumpered(PARTS)))
        r, t = rf.rx_figures(s, jumpered(PARTS), 100e3), rf.tx_figures(m, jumpered(PARTS), 100e3)
        out.append(dict(case=label, rx_loss_db=[round(a["loss_db"], 2), round(r["loss_db"], 2)],
                        rx_image_db=[round(a["image_db"], 1), round(r["image_db"], 1)],
                        tx_dbm=[round(b["level_dbm"], 2), round(t["level_dbm"], 2)]))
    return out


def verdicts(d):
    both = d["jumper_am"] + d["jumper_all"]
    return {"RX-2": all(r["rx_loss_db"][1] <= 6 for r in both),
            "RX-8": min(d["am_at_holds_db"].values()) >= 30 and d["on_50_ohm"]["jumper_am"]["am_db"] >= 30,
            "TX-1": d["swing_needed_v"] <= 0.9,
            "TX-3": all(r["tx_harmonic_db"] <= -40 for r in both)}


def run():
    d = dict(block="2d module", parts=PARTS, empty_pair_f=C_EMPTY, fitted_pair_h=L_FITTED,
             on_50_ohm=dict(jumper_am=on_50_ohm(PARTS, True), jumper_all=on_50_ohm(PARTS, False)),
             jumper_am=with_switch(PARTS, True), jumper_all=with_switch(PARTS, False),
             am_at_holds_db=am_rejection(PARTS))
    d["swing_needed_v"] = rf.swing_needed([dict(rows=d["jumper_am"] + d["jumper_all"])])
    d["verdicts"] = verdicts(d)
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--design", action="store_true", help="search for the part values")
    ap.add_argument("--write", action="store_true", help="run ngspice too and write the results file")
    ap.add_argument("--work", default="/tmp/rf_module")
    a = ap.parse_args()
    if a.design:
        design()
        return
    d = run()
    if a.write:
        d["checks_ngspice_then_solver"] = spice_checks(a.work)
    for k, v in d.items():
        print(k, *(v if isinstance(v, list) else [v]), sep="\n   ")
    if a.write:
        RESULTS.write_text(json.dumps(d, indent=1) + "\n")


if __name__ == "__main__":
    main()
