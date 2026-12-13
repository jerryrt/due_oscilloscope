#!/usr/bin/env python3
"""Block 2d: the RF low-pass between the connector and the switch
(docs/sdr-shield-plan.md).

A seven-pole Chebyshev ladder that starts and ends with an inductor, so that the
switch never works into a capacitor. One filter serves carriers over a ratio of 1.6:
above that it stops them, below that it lets 3 x the carrier through.

The ladder is solved together with the switching circuit, receive and transmit,
one LO cycle at a time, because a switch does not load a filter as a resistor
does. With the ladder removed the answers must be those of rx_switch and tx_mix.

    .venv/bin/python hardware/sdr-shield/sim/rf_filter.py --write
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rx_switch  # noqa: E402
import tx_mix  # noqa: E402
from rx_switch import NS, TIMING, db  # noqa: E402

RESULTS = HERE.parent / "results" / "rf_filter.json"
RIPPLE_DB, ORDER = 0.1, 7
TOP = 30e6
STEP = 1.6                      # each filter's top carrier over the next one's
MARGIN = 1.22                   # ripple corner over the top carrier, for tolerance
BANDS = [TOP / STEP ** k for k in range(8)]
Q_L = 40.0                      # small wire-wound inductors, assumed
E24 = (1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7,
       5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1)
E12 = E24[::2]


def prototype(n=ORDER, ripple=RIPPLE_DB):
    """Element values for 1 ohm and 1 rad/s; odd n ends in 1 ohm."""
    beta = math.log(1 / math.tanh(ripple / 17.37))
    gamma = math.sinh(beta / (2 * n))
    a = [math.sin((2 * k - 1) * math.pi / (2 * n)) for k in range(1, n + 1)]
    b = [gamma ** 2 + math.sin(k * math.pi / n) ** 2 for k in range(1, n + 1)]
    g = [2 * a[0] / gamma]
    for k in range(1, n):
        g.append(4 * a[k - 1] * a[k] / (b[k - 1] * g[-1]))
    return g


def nearest(x, series):
    d = 10 ** math.floor(math.log10(x))
    return min((m * d * s for m in series for s in (0.1, 1, 10)), key=lambda v: abs(math.log(v / x)))


def ladder(corner, rounded=True):
    """[L, C, L, ...] for 50 ohm, inductors to E12 and capacitors to E24."""
    w, out = 2 * math.pi * corner, []
    for k, g in enumerate(prototype()):
        v = g * 50 / w if k % 2 == 0 else g / (50 * w)
        out.append(nearest(v, E12 if k % 2 == 0 else E24) if rounded else v)
    return out


def transfer(parts, f, q=Q_L):
    """Power into 50 ohm from 50 ohm, against a straight wire."""
    w = 2 * np.pi * f
    m = np.eye(2, dtype=complex)
    for k, v in enumerate(parts):
        if k % 2 == 0:
            m = m @ np.array([[1, 1j * w * v + w * v / q if q else 1j * w * v], [0, 1]])
        else:
            m = m @ np.array([[1, 0], [1j * w * v, 1]])
    return abs(2 / (m[0, 0] + m[0, 1] / 50 + m[1, 0] * 50 + m[1, 1]))


def netlist(parts):
    """A ladder's elements, (kind, node, node or None for ground, value)."""
    out, at, n = [], "switch", len(parts)
    for k, v in enumerate(parts):
        if k % 2:
            out.append(("C", at, None, v))
        else:
            to = "far" if k == n - 1 else f"n{k}"
            out.append(("L", at, to, v))
            at = to
    return out


def solve(s, parts, f_in, orders, mode, term=None, q_l=Q_L):
    """`parts` is a ladder, or any netlist between "switch" and "far".

    One LO cycle's steady state with the ladder in place.

    mode "rx": 1 V exp(j 2 pi f_in t) behind 50 ohm at the connector; returns
    {n: the four holds' component at f_in - n f_lo}. mode "tx": the same source
    on each phase in turn; returns {n: the connector's component at
    f_in + n f_lo, per phase}. `term` is a resistor across the switch side and `q_l`
    the coils' Q at the LO."""
    T, t = 1 / s.f_lo, rx_switch.grid(s)
    g = rx_switch.drive(s, t) / s.ron + 1e-9
    w, w0 = 2 * np.pi * f_in, 2 * np.pi * s.f_lo
    net = parts if parts and isinstance(parts[0], tuple) else netlist(parts)
    # common, 4 holds, 4 pins; then the filter's nodes; then its coils' currents
    at = {"switch": 0}
    if not net:
        at["far"] = 0
    for _, p, q, _ in net:
        for node in (p, q):
            if node is not None and node not in at:
                at[node] = 8 + len(at)
    coils = [e for e in net if e[0] == "L"]
    nodes = 9 + sum(1 for i in at.values() if i)
    far, N = at["far"], nodes + len(coils)
    C, A = np.zeros((N, N)), np.zeros((len(t), N, N))
    C[0, 0] = s.c_common
    A[:, 0, 0] = g.sum(axis=0) + (1 / term if term else 0)
    y = 1 / s.r_ser
    for k in range(4):
        h, p = k + 1, k + 5
        C[h, h], C[p, p] = s.c_hold, s.c_chan
        A[:, 0, p] = A[:, p, 0] = -g[k]
        A[:, p, p] = g[k] + y
        A[:, h, h] = y + (1 / s.r_iso if mode == "tx" else 1 / s.r_load)
        A[:, p, h] = A[:, h, p] = -y
    for _, p, q, v in (e for e in net if e[0] == "C"):
        i, j = at[p], at.get(q)
        C[i, i] += v
        if j is not None:
            C[j, j] += v
            C[i, j] -= v
            C[j, i] -= v
    for i in range(9, nodes):
        C[i, i] += 1e-15
    for k, (_, p, q, v) in enumerate(coils):
        i, a, b = nodes + k, at[p], at.get(q)
        C[i, i] = v
        A[:, i, i] = w0 * v / q_l
        A[:, i, a], A[:, a, i] = -1, 1
        if b is not None:
            A[:, i, b], A[:, b, i] = 1, -1
    A[:, far, far] += 1 / 50
    nin = 1 if mode == "rx" else 4
    b = np.zeros((len(t), N, nin), complex)
    e = np.exp(1j * w * t)
    if mode == "rx":
        b[:, far, 0] = e / 50
    else:
        for k in range(4):
            b[:, k + 1, k] = e / s.r_iso
    dt = np.diff(t)[:, None, None]
    left, right = C / dt + A[1:] / 2, C / dt - A[:-1] / 2
    M, v = np.linalg.solve(left, right), np.linalg.solve(left, (b[1:] + b[:-1]) / 2)
    P, q = np.eye(N, dtype=complex), np.zeros((N, nin), complex)
    for k in range(len(dt)):
        P, q = M[k] @ P, M[k] @ q + v[k]
    x = np.linalg.solve(np.exp(1j * w * T) * np.eye(N) - P, q)
    seen = slice(1, 5) if mode == "rx" else slice(far, far + 1)
    out = [x[seen]]
    for k in range(len(dt)):
        x = M[k] @ x + v[k]
        out.append(x[seen])
    out, H = np.array(out), {}
    for n in orders:
        wn = w - n * w0 if mode == "rx" else w + n * w0
        z = out * np.exp(-1j * wn * t)[:, None, None]
        r = ((z[1:] + z[:-1]) / 2 * dt).sum(axis=0) / T
        H[n] = r[:, 0] if mode == "rx" else r[0]
    return H


def rx_figures(s, parts, f_if=15e3, term=None, q_l=Q_L):
    want, image = rx_switch.iq(solve(s, parts, s.f_lo + f_if, [1], "rx", term, q_l)[1])
    three = rx_switch.iq(solve(s, parts, 3 * s.f_lo + f_if, [3], "rx", term, q_l)[3])[0]
    return dict(loss_db=-db(want / rx_switch.sinc(0.25)), image_db=min(db(want / image), 99),
                x3_db=db(three / want))


def tx_figures(s, parts, f_if=15e3, q_l=Q_L):
    orders = (1, 2, 3, 5)
    plus, minus = (solve(s, parts, f, orders, "tx", q_l=q_l) for f in (f_if, -f_if))
    up = np.array([0.5, -0.5j, -0.5, 0.5j]) * tx_mix.SWING
    amp = {n: max(2 * abs(plus[n] @ up), 2 * abs(minus[n] @ up.conj())) for n in orders}
    return dict(level_dbm=db(amp[1] / tx_mix.DBM0), harmonic_db=max(db(amp[n] / amp[1]) for n in orders[1:]))


def vary(parts, rng):
    return [v * (1 + rng.uniform(-0.05, 0.05)) for v in parts]


def band_rows(top, boards=6, seed=2):
    """One filter over its band: nominal and a few 5 % boards, all switch timings."""
    parts, rng = ladder(top * MARGIN), np.random.default_rng(seed)
    sets = [parts] + [vary(parts, rng) for _ in range(boards)]
    rows = []
    for f in (top / STEP * 1.0001, top / math.sqrt(STEP), top):
        rx, tx = [], []
        for name, tim in TIMING.items():
            for p in sets:
                rx.append(rx_figures(rx_switch.Switch(f_lo=f, skew=NS, **tim), p))
                tx.append(tx_figures(tx_mix.Mixer(f_lo=f, skew=NS, **tim), p))
        rows.append(dict(f_mhz=round(f / 1e6, 3),
                         rx_loss_db=[round(min(r["loss_db"] for r in rx), 1), round(max(r["loss_db"] for r in rx), 1)],
                         rx_x3_db=round(max(r["x3_db"] for r in rx), 1),
                         tx_dbm=[round(min(r["level_dbm"] for r in tx), 1), round(max(r["level_dbm"] for r in tx), 1)],
                         tx_harmonic_db=round(max(r["harmonic_db"] for r in tx), 1)))
    return dict(top_mhz=top / 1e6, parts=parts, rows=rows)


def swing_needed(bands, dbm=-2.0):
    """V peak on each phase that brings the weakest case to the bottom of TX-1."""
    return round(tx_mix.SWING * 10 ** ((dbm - min(r["tx_dbm"][0] for b in bands for r in b["rows"])) / 20), 2)


def verdicts(bands):
    rows = [r for b in bands for r in b["rows"]]
    return {"RX-1": min(b["top_mhz"] for b in bands) / STEP <= 1.0,
            "RX-2": all(r["rx_loss_db"][1] <= 6 for r in rows),
            "TX-1": swing_needed(bands) <= 0.9,    # of the DAC's 1.09, the rest for null and balance
            "TX-3": all(r["tx_harmonic_db"] <= -40 for r in rows)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    bands = [band_rows(b) for b in BANDS]
    for b in bands:
        print(f"filter to {b['top_mhz']:.3f} MHz: " + " ".join(
            f"{v * 1e9:.0f}nH" if k % 2 == 0 else f"{v * 1e12:.0f}pF" for k, v in enumerate(b["parts"])))
        for r in b["rows"]:
            print("   ", r)
    ok = verdicts(bands)
    print(ok)
    if a.write:
        RESULTS.write_text(json.dumps(dict(block="2d filter", step=STEP, bands=bands, swing_needed_v=swing_needed(bands), verdicts=ok), indent=1) + "\n")


if __name__ == "__main__":
    main()
