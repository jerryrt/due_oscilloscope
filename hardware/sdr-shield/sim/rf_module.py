#!/usr/bin/env python3
"""Block 2d: the first board's two filters (docs/sdr-shield-plan.md).

LOW passes 6.765 to 14.35 MHz and HIGH 13.553 to 29.7 MHz, each for both
directions and each with the AM broadcast band kept out. Two jumpers, one at each
end, choose between them. From the switch to the connector a filter is a five-pole
low-pass whose two shunt arms are traps, then a three-part high-pass. The values
are searched for on 50 ohm loads, over sums of two coil types and
the assembler's Basic capacitors, with part tolerances, and then the whole board is
solved with the switching circuit, the filter that is not chosen included.

    .venv/bin/python hardware/sdr-shield/sim/rf_module.py --design HIGH
    .venv/bin/python hardware/sdr-shield/sim/rf_module.py --write
"""
import argparse
import itertools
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
EDGES = {"LOW": (6.765e6, 14.35e6), "HIGH": (13.553e6, 29.7e6)}
AM = (0.53e6, 1.705e6)
CARRIERS = {"LOW": (6.78e6, 7.15e6, 10.125e6, 13.56e6, 14.0e6, 14.35e6),
            "HIGH": (13.56e6, 14.2e6, 18.1e6, 21.2e6, 24.9e6, 28.5e6, 29.7e6)}
NAMES = ("l1", "l2", "l3", "lt1", "lt2", "ct1", "ct2", "c1", "lp", "c2")
TOL_L, TOL_C = 0.05, 0.05               # the coils' grade; Basic C0G capacitors
Q_25M = 20.0                            # the lowest Q a 5 % 0805 coil of 330 nH is sold with, at 25 MHz
C_EMPTY, L_FITTED = 2e-12, 10e-9        # a 2.54 mm pin pair, open and with its shunt: assumed
# What the search asks for on 50 ohm: the top of the passband, dB down from 3 x the
# bottom, dB down above 1.35 x that, and dB down in the AM band. They were chosen by
# the result with the switch; the limits that count are in verdicts().
GOALS = {"LOW": (14.35e6, 37.0, 36.0, 31.5), "HIGH": (30.5e6, 33.0, 38.0, 35.0)}
# From each filter's connector end to ground. Without it the filter that is not
# chosen carries harmonics past the chosen one, through its two empty pin pairs.
C_END = 22
# Two types of coil, nH, and capacitors from the assembler's Basic list, pF. A value
# is one or two coils in series, or up to three capacitors in parallel, because at
# the assembler a new Extended type costs more than the extra parts do.
COILS = (220, 560)
CAPS = (10, 12, 15, 18, 20, 22, 30, 33, 47, 100, 330)
BUILD = {"LOW": dict(l1=(220, 560), l2=(560, 560), l3=(560, 560), lt1=(220,), lt2=(560,), ct1=(22, 33, 100),
                     ct2=(12, 47, 47), c1=(100, 100), lp=(560, 560), c2=(100, 100, 330), ce=(C_END,)),
         "HIGH": dict(l1=(220, 220), l2=(220, 560), l3=(560, 560), lt1=(220, 220), lt2=(220,), ct1=(12, 22),
                      ct2=(12, 30), c1=(22, 22, 30), lp=(560, 560), c2=(12, 100), ce=(C_END,))}


def henry_or_farad(name, pieces):
    return sum(pieces) * (1e-9 if name[0] == "l" else 1e-12)


PARTS = {n: {k: henry_or_farad(k, v) for k, v in b.items()} for n, b in BUILD.items()}


def q_coil(f):
    """A coil's Q at f: its resistance grows as the square root of frequency."""
    return Q_25M * np.sqrt(f / 25e6)


def net(p, near="switch", far="far", tag=""):
    """One filter between two nodes."""
    a, b, m, h = (tag + x for x in "abmh")
    ta, tb = a + "t", b + "t"
    return [("L", near, a, p["l1"]), ("L", a, ta, p["lt1"]), ("C", ta, None, p["ct1"]),
            ("L", a, b, p["l2"]), ("L", b, tb, p["lt2"]), ("C", tb, None, p["ct2"]),
            ("L", b, m, p["l3"]), ("C", m, h, p["c1"]), ("L", h, None, p["lp"]), ("C", h, far, p["c2"]),
            ("C", far, None, p["ce"])]


def board(parts, chosen):
    """Both filters, with a jumper at each end: a fitted pin pair is a small
    inductor, an empty one a small capacitor."""
    out = []
    for name, p in parts.items():
        near, far = name + "near", name + "far"
        kind = ("L", L_FITTED) if name == chosen else ("C", C_EMPTY)
        out += [(kind[0], "switch", near, kind[1])] + net(p, near, far, name) + [(kind[0], far, "far", kind[1])]
    return out


def nodal(elements, f):
    """loss() for any netlist, one board and one frequency."""
    names = sorted({n for _, p, q, _ in elements for n in (p, q) if n})
    at, w = {n: i for i, n in enumerate(names)}, 2 * np.pi * f
    y = np.zeros((len(names),) * 2, complex)
    for n in ("switch", "far"):
        y[at[n], at[n]] += 1 / 50
    for kind, p, q, v in elements:
        g = 1j * w * v if kind == "C" else 1 / (w * v * (1j + 1 / q_coil(f)))
        for a, b in ((p, q), (q, p)):
            if a:
                y[at[a], at[a]] += g
                if b:
                    y[at[a], at[b]] -= g
    i = np.zeros(len(names))
    i[at["far"]] = 1 / 50
    return float(-20 * np.log10(2 * abs(np.linalg.solve(y, i)[at["switch"]])))


def loss(p, f):
    """dB lost between 50 ohm and 50 ohm; parts may be arrays, one row a board."""
    jw = 2j * np.pi * np.asarray(f, float)
    v = {k: np.asarray(x, float)[..., None] for k, x in p.items()}

    def coil(x):
        return jw * x * (1 - 1j / q_coil(np.asarray(f, float)))

    a, b, c, d = 1, 0, 0, 1
    steps = [("z", coil(v["l1"])), ("y", 1 / (coil(v["lt1"]) + 1 / (jw * v["ct1"]))),
             ("z", coil(v["l2"])), ("y", 1 / (coil(v["lt2"]) + 1 / (jw * v["ct2"]))), ("z", coil(v["l3"])),
             ("z", 1 / (jw * v["c1"])), ("y", 1 / coil(v["lp"])), ("z", 1 / (jw * v["c2"])), ("y", jw * v["ce"])]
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


def worst(p, name, n=60, seed=1):
    b, lo, hi = boards(p, n, seed), EDGES[name][0], GOALS[name][0]
    return dict(pass_db=float(loss(b, np.linspace(lo, hi, 40)).max()),
                near_db=float(loss(b, np.geomspace(3 * lo, 4.05 * lo, 30)).min()),
                far_db=float(loss(b, np.geomspace(4.05 * lo, 300e6, 70)).min()),
                am_db=float(loss(b, np.linspace(*AM, 8)).min()))


def score(p, name):
    w = worst(p, name)
    return w["pass_db"] + 3 * sum(max(0, goal - w[k]) for k, goal in zip(("near_db", "far_db", "am_db"), GOALS[name][1:]))


def design(name, starts=4, seed=3):
    """Step the values through every sum the coils and capacitors allow, until
    nothing helps."""
    def sums(stock, most):
        out = {}
        for n in range(1, most + 1):
            for c in itertools.combinations_with_replacement(stock, n):
                out.setdefault(sum(c), c)
        return [out[v] for v in sorted(out)]

    rng, best = np.random.default_rng(seed), None
    series = {k: sums(COILS, 2) if k[0] == "l" else sums(CAPS, 3) for k in NAMES}

    def val(at):
        return {**{k: henry_or_farad(k, series[k][i]) for k, i in at.items()}, "ce": C_END * 1e-12}

    for s in range(starts):
        at = {k: min(range(len(v)), key=lambda i, k=k, v=v: abs(sum(v[i]) - sum(BUILD[name][k]))) for k, v in series.items()}
        now, fails = score(val(at), name) if not s else 1e9, 0
        if s:
            at = {k: int(np.clip(i + rng.integers(-25, 26), 0, len(series[k]) - 1)) for k, i in at.items()}
        while fails < 600:
            new = dict(at)
            for k in rng.choice(NAMES, int(rng.integers(1, 4)), replace=False):
                step = rng.choice((-1, 1)) * (1 if k[0] == "l" else 2 ** rng.integers(0, 6))
                new[k] = int(np.clip(new[k] + step, 0, len(series[k]) - 1))
            sc = score(val(new), name)
            if sc < now:
                at, now, fails = new, sc, 0
            else:
                fails += 1
        if best is None or now < best[0]:
            best = now, {k: series[k][i] for k, i in at.items()}
            print(f"start {s}: {now:.2f}", best[1], worst(val(at), name, 400, 9), flush=True)
    return best[1]


def made(n, seed):
    """Boards with every part of both filters anywhere in its tolerance."""
    b = {name: boards(p, n, seed + i) for i, (name, p) in enumerate(PARTS.items())}
    return [{name: {q: v[k] for q, v in x.items()} for name, x in b.items()} for k in range(n + 1)]


def with_switch(chosen, n=6, seed=2):
    """Each carrier, every switch timing, the nominal board and n others."""
    nets, rows = [board(x, chosen) for x in made(n, seed)], []
    for f in CARRIERS[chosen]:
        rx, tx = [], []
        for tim in TIMING.values():
            for e in nets:
                rx.append(rf.rx_figures(rx_switch.Switch(f_lo=f, skew=NS, **tim), e, q_l=q_coil(f)))
                tx.append(rf.tx_figures(tx_mix.Mixer(f_lo=f, skew=NS, **tim), e, q_l=q_coil(f)))
        rows.append(dict(f_mhz=f / 1e6,
                         rx_loss_db=[round(min(r["loss_db"] for r in rx), 1), round(max(r["loss_db"] for r in rx), 1)],
                         rx_x3_db=round(max(r["x3_db"] for r in rx), 1),
                         rx_image_db=round(min(r["image_db"] for r in rx), 1),
                         tx_dbm=[round(min(r["level_dbm"] for r in tx), 1), round(max(r["level_dbm"] for r in tx), 1)],
                         tx_harmonic_db=round(max(r["harmonic_db"] for r in tx), 1)))
    return rows


def on_50_ohm(chosen, n=100, seed=9):
    """worst() for the whole board."""
    lo, hi = EDGES[chosen]
    out = dict(pass_db=-99.0, stop_db=999.0, am_db=999.0)
    for x in made(n, seed):
        e = board(x, chosen)
        out["pass_db"] = max(out["pass_db"], *(nodal(e, f) for f in np.linspace(lo, hi, 25)))
        out["stop_db"] = min(out["stop_db"], *(nodal(e, f) for f in np.geomspace(3 * lo, 300e6, 90)))
        out["am_db"] = min(out["am_db"], *(nodal(e, f) for f in np.linspace(*AM, 5)))
    return {k: round(float(v), 1) for k, v in out.items()}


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
                new += [f"Lf{k} {p} r{k} {v:.6g}", f"Rf{k} r{k} {q} {2 * np.pi * f_lo * v / q_coil(f_lo):.6g}"]
        return "\n".join(out[:1] + new + out[1:]) + "\n"
    return rework


def spice_checks(work):
    """The whole circuit in ngspice, against the solver used for the table."""
    out = []
    for chosen, f, tim, skew in (("LOW", 6.78e6, "typical", 0), ("LOW", 14.35e6, "overlap", NS),
                                 ("HIGH", 13.56e6, "typical", 0), ("HIGH", 29.7e6, "overlap", NS),
                                 ("HIGH", 29.7e6, "gap", NS)):
        tag, e = f"{chosen}_{f / 1e6:g}_{tim}", board(PARTS, chosen)
        s, m = rx_switch.Switch(f_lo=f, skew=skew, **TIMING[tim]), tx_mix.Mixer(f_lo=f, skew=skew, **TIMING[tim])
        a = rx_switch.spice(s, 100e3, work, "rx_" + tag, rework=into_deck(f, e, "bias"))
        b = tx_mix.spice(m, 100e3, work, "tx_" + tag, rework=into_deck(f, e))
        r, t = (g(x, e, 100e3, q_l=q_coil(f)) for g, x in ((rf.rx_figures, s), (rf.tx_figures, m)))
        out.append(dict(case=tag, rx_loss_db=[round(a["loss_db"], 2), round(r["loss_db"], 2)],
                        rx_image_db=[round(a["image_db"], 1), round(r["image_db"], 1)],
                        tx_dbm=[round(b["level_dbm"], 2), round(t["level_dbm"], 2)]))
    return out


def verdicts(d):
    rows = [r for x in d["filters"].values() for r in x["rows"]]
    return {"RX-2": all(r["rx_loss_db"][1] <= 6 for r in rows),
            "RX-8": all(x["on_50_ohm"]["am_db"] >= 30 for x in d["filters"].values()),
            "TX-1": d["swing_needed_v"] <= 0.9,
            "TX-3": all(r["tx_harmonic_db"] <= -40 for r in rows)}


def run():
    d = dict(block="2d module", build=BUILD, parts=PARTS, q_coil_25m=Q_25M, tol=[TOL_L, TOL_C], empty_pair_f=C_EMPTY, fitted_pair_h=L_FITTED,
             filters={c: dict(on_50_ohm=on_50_ohm(c), rows=with_switch(c)) for c in PARTS})
    d["swing_needed_v"] = rf.swing_needed(list(d["filters"].values()))
    d["verdicts"] = verdicts(d)
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--design", choices=list(PARTS), help="search for one filter's part values")
    ap.add_argument("--write", action="store_true", help="run ngspice too and write the results file")
    ap.add_argument("--work", default="/tmp/rf_module")
    a = ap.parse_args()
    if a.design:
        design(a.design)
        return
    d = run()
    if a.write:
        d["checks_ngspice_then_solver"] = spice_checks(a.work)
    for c, x in d.pop("filters").items() if not a.write else d["filters"].items():
        print(c, x["on_50_ohm"], *x["rows"], sep="\n   ")
    print(d["swing_needed_v"], d["verdicts"], *d.get("checks_ngspice_then_solver", ()), sep="\n")
    if a.write:
        RESULTS.write_text(json.dumps(d, indent=1) + "\n")


if __name__ == "__main__":
    main()
