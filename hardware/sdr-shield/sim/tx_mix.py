#!/usr/bin/env python3
"""Block 2c: the transmit mixer (docs/sdr-shield-plan.md).

Four baseband phases, I, Q, -I and -Q around mid-supply, each through a resistor
onto a reservoir capacitor, through a channel resistor and the switch, to a
common pin loaded by 50 ohm. The receive switch run backwards, with the same
timing limits.

The switch part is solved in numpy as rx_switch.py does, one cycle at a time,
and in ngspice for a check. The op-amp that drives a phase is tx_drive.py.

    docker/pcb/run.sh -t 1500 python3 hardware/sdr-shield/sim/tx_mix.py --write
"""
import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import rx_switch  # noqa: E402
from rx_switch import CARRIERS, NS, TIMING, db  # noqa: E402

RESULTS = HERE.parent / "results" / "tx_mix.json"
DBM0 = math.sqrt(2 * 50 * 1e-3)         # 0 dBm into 50 ohm, volts peak
SWING = 0.75                            # V peak on each phase: what the plan spends


@dataclass(frozen=True)
class Mixer(rx_switch.Switch):
    """`rs` is the load here and `c_hold` the reservoir."""
    r_iso: float = 22.0                 # op-amp to reservoir
    r_ser: float = 33.0                 # reservoir to switch
    c_hold: float = 10e-9


def spectrum(s, f_if, orders):
    """H[k, n]: the load's component at n f_lo + f_if for 1 V exp(j 2 pi f_if t) on phase k."""
    T, t = 1 / s.f_lo, rx_switch.grid(s)
    g = rx_switch.drive(s, t) / s.ron + 1e-9
    w = 2 * np.pi * f_if
    C = np.diag([s.c_common] + [s.c_hold] * 4 + [s.c_chan] * 4)
    A = np.zeros((len(t), 9, 9))
    A[:, 0, 0] = 1 / s.rs + g.sum(axis=0)
    y = 1 / s.r_ser
    for k in range(4):
        h, p = k + 1, k + 5
        A[:, 0, p] = A[:, p, 0] = -g[k]
        A[:, p, p] = g[k] + y
        A[:, h, h] = y + 1 / s.r_iso
        A[:, p, h] = A[:, h, p] = -y
    b = np.zeros((len(t), 9, 4), complex)
    for k in range(4):
        b[:, k + 1, k] = np.exp(1j * w * t) / s.r_iso
    dt = np.diff(t)[:, None, None]
    left, right = C / dt + A[1:] / 2, C / dt - A[:-1] / 2
    M, v = np.linalg.solve(left, right), np.linalg.solve(left, (b[1:] + b[:-1]) / 2)
    P, q = np.eye(9, dtype=complex), np.zeros((9, 4), complex)
    for k in range(len(dt)):
        P, q = M[k] @ P, M[k] @ q + v[k]
    x = np.linalg.solve(np.exp(1j * w * T) * np.eye(9) - P, q)
    out = [x[0]]
    for k in range(len(dt)):
        x = M[k] @ x + v[k]
        out.append(x[0])
    out, H = np.array(out), {}
    for n in orders:
        z = out * np.exp(-1j * (w + 2 * np.pi * n * s.f_lo) * t)[:, None]
        H[n] = ((z[1:] + z[:-1]) / 2 * np.diff(t)[:, None]).sum(axis=0) / T
    return H


def figures(s, f_if=15e3, swing=SWING, offset=1e-3):
    """One tone, I = cos and Q = sin, `swing` volts peak on each phase."""
    orders = (1, 2, 3, 4, 5)
    plus, minus, dc = (spectrum(s, f, orders) for f in (f_if, -f_if, 0.0))
    i_p, q_p = 0.5, -0.5j               # cos, sin as exp(+) parts; exp(-) parts are conjugates
    up = np.array([i_p, q_p, -i_p, -q_p]) * swing
    amp = {}
    for n in orders:
        amp[n] = sorted([2 * abs(plus[n] @ up), 2 * abs(minus[n] @ up.conj())], reverse=True)
    want, image = amp[1]
    r = dict(level_dbm=db(want / DBM0), image_db=min(db(want / max(image, 1e-12)), 99))
    for n in orders[1:]:
        r[f"x{n}_db"] = max(db(max(amp[n][0], 1e-12) / want), -99)
    # A fixed offset on one phase alone, which is what the host's null has to remove.
    r["leak_per_mv_db"] = db(2 * max(abs(dc[1])) * offset / want)
    return r


def deck(s, f_if, stop, swing, offset=(0, 0, 0, 0)):
    """The same circuit for ngspice, around 0 V."""
    T, L = 1 / s.f_lo, ["tx mixer", f"Rl a 0 {s.rs}", f"Cc a 0 {s.c_common}"]
    for k, (on, off) in enumerate(rx_switch.edges(s)):
        wave = "cos" if k % 2 == 0 else "sin"
        sign = "" if k < 2 else "-"
        L += [f"Vg{k} g{k} 0 PULSE(0 1 {on - s.edge / 2:.6g} {s.edge:.6g} {s.edge:.6g} "
              f"{off - on - s.edge:.6g} {T:.12g})",
              f"Bs{k} s{k} 0 V={sign}{swing}*{wave}(6.283185307179586*{f_if}*time)+{offset[k]}",
              f"Ri{k} s{k} h{k} {s.r_iso}", f"Ch{k} h{k} 0 {s.c_hold}",
              f"Rp{k} h{k} p{k} {s.r_ser}", f"Cp{k} p{k} 0 {s.c_chan}",
              f"B{k} a p{k} I=V(a,p{k})*(V(g{k})/{s.ron}+1e-9)"]
    L += [f".tran {T / 200:.6g} {stop:.9g} 0 {T / 200:.6g} uic", ".end"]
    return "\n".join(L) + "\n", ["v(a)"]


def spice(s, f_if, workdir, name, swing=SWING, rework=str):
    sys.path.insert(0, str(ROOT / "hardware" / "afe-proto"))
    from simtools import ngspice_run
    text, save = deck(s, f_if, 2 / f_if, swing)
    p = ngspice_run.run(rework(text), save=save, workdir=workdir, name=name, timeout=600).plots()["Transient Analysis"]
    n = int(round(s.f_lo / f_if)) * 200
    u = 1 / f_if + np.arange(n) / f_if / n
    v = np.interp(u, p["time"], p["v(a)"])
    part = lambda f: 2 * abs(np.mean(v * np.exp(-2j * np.pi * f * u)))      # noqa: E731
    pair = [part(s.f_lo + f_if), part(s.f_lo - f_if)]
    three = max(part(3 * s.f_lo + f_if), part(3 * s.f_lo - f_if))
    return dict(level_dbm=db(max(pair) / DBM0), image_db=db(max(pair) / min(pair)),
                x3_db=db(three / max(pair)))


def cases():
    for f in CARRIERS:
        for name, t in TIMING.items():
            for ron in (5.0, 10.0, 15.0):
                yield name, Mixer(f_lo=f, ron=ron, skew=1.0 * NS, **t)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="run ngspice too and write the results file")
    ap.add_argument("--work", default="/tmp/tx_mix")
    a = ap.parse_args()
    rows = []
    print(f"{SWING} V peak on each phase, flip-flop skew 1 ns\n"
          "carrier  timing   ron | level dBm  image   2x      3x      5x   carrier per mV")
    for name, s in cases():
        r = {k: round(v, 2) for k, v in figures(s).items()}
        rows.append(dict(timing=name, f_mhz=s.f_lo / 1e6, ron=s.ron, **r))
        print(f"{s.f_lo / 1e6:6.2f}   {name:8s} {s.ron:3.0f} | {r['level_dbm']:6.2f}    {r['image_db']:5.1f}  "
              f"{r['x2_db']:6.1f}  {r['x3_db']:6.1f}  {r['x5_db']:6.1f}   {r['leak_per_mv_db']:6.1f}")
    if not a.write:
        return
    checks = []
    for label, s in (("30 typical", Mixer(f_lo=30e6)),
                     ("30 overlap, 1 ns skew", Mixer(f_lo=30e6, skew=NS, **TIMING["overlap"])),
                     ("30 gap, 1 ns skew", Mixer(f_lo=30e6, skew=NS, **TIMING["gap"])),
                     ("13.5 typical, 1 ns skew", Mixer(f_lo=13.5e6, skew=NS))):
        sp, nu = spice(s, 100e3, a.work, label.replace(" ", "_").replace(",", "")), figures(s, 100e3)
        checks.append(dict(case=label, ngspice={k: round(v, 2) for k, v in sp.items()},
                           periodic={k: round(nu[k], 2) for k in sp}))
        print(checks[-1])
    RESULTS.write_text(json.dumps(dict(block="2c mixer", defaults=asdict(Mixer()), swing_v=SWING,
                                       f_if_hz=15e3, rows=rows, checks=checks), indent=1) + "\n")


if __name__ == "__main__":
    main()
