#!/usr/bin/env python3
"""Block 2a: the receive switch and its clocks (docs/sdr-shield-plan.md).

A 50 ohm source feeds the common pin of a 4:1 switch that joins it to one of
four hold capacitors for a quarter of the LO cycle each. Solved twice:

  periodic()  numpy. The circuit is linear and repeats every LO cycle, so for an
              input exp(jwt) the state after a cycle is the state before it times
              exp(jwT); one linear solve gives the steady state exactly.
  deck()      ngspice, as a transient, through the AFE's capped runner.

Neither knows the other's answer, and ideal parts have a third one in closed
form: a hold capacitor settles to sinc(n/4) of the source at n times the LO.

    docker/pcb/run.sh -t 1500 python3 hardware/sdr-shield/sim/rx_switch.py --write
"""
import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULTS = HERE.parent / "results" / "rx_switch.json"
NS, PF = 1e-9, 1e-12


@dataclass(frozen=True)
class Switch:
    """SN74CBTLV3253 figures and the choices around it."""
    f_lo: float = 13.56e6
    ron: float = 10.0           # typical at 1.65 V and 25 C, datasheet figure 5-2
    t_on: float = 2.0 * NS      # select to channel conducting
    t_off: float = 2.5 * NS     # select to channel open
    edge: float = 1.0 * NS      # conductance ramp, centred on the delays
    skew: float = 0.0           # the second flip-flop late on the first
    fall: float = 0.0           # falling select edges late on rising ones
    c_common: float = 20.5 * PF
    c_chan: float = 5.5 * PF
    c_inj: float = 0.0          # each gate to its channel's two ends
    c_hold: float = 1e-9
    r_ser: float = 100.0         # between each channel and its hold capacitor
    r_load: float = 10e3
    rs: float = 50.0


# Datasheet limits at 3.3 V, -40 to 85 C. The limits are across all parts and
# conditions, so the two ends are worse than one chip against itself.
TIMING = {"typical": dict(t_on=2.0 * NS, t_off=2.5 * NS),
          "overlap": dict(t_on=1.0 * NS, t_off=5.5 * NS),
          "gap": dict(t_on=4.0 * NS, t_off=1.0 * NS)}
CARRIERS = (1e6, 13.56e6, 30e6)


def edges(s):
    """(on, off) of each channel in seconds. The selects step 00 01 11 10, so the
    second flip-flop makes the edges at 0 and T/2 and takes the skew."""
    T = 1 / s.f_lo
    late = (s.skew + s.fall, 0.0, s.skew, s.fall, s.skew + s.fall)
    step = [n * T / 4 + late[n] for n in range(5)]
    return [(step[n] + s.t_on, step[n + 1] + s.t_off) for n in range(4)]


def drive(s, t):
    """Each channel's conductance, 0 to 1, at times t (any cycle)."""
    T, out = 1 / s.f_lo, []
    for on, off in edges(s):
        u = np.zeros_like(t)
        for k in (-2, -1, 0, 1):
            up = np.clip((t - on - k * T) / s.edge + 0.5, 0, 1)
            down = np.clip((t - off - k * T) / s.edge + 0.5, 0, 1)
            u += np.maximum(up - down, 0)
        out.append(np.minimum(u, 1))
    return np.array(out)


def grid(s, coarse=600, fine=40):
    """Time points over one LO cycle, dense where a channel is switching."""
    T = 1 / s.f_lo
    t = [np.linspace(0, T, coarse + 1)]
    for pair in edges(s):
        for e in pair:
            t.append((e + np.linspace(-1, 1, fine + 1) * s.edge) % T)
    t = np.unique(np.concatenate(t))
    return t[np.concatenate([[True], np.diff(t) > T * 1e-9])]


def periodic(s, f_rf):
    """The four hold voltages' component at f_rf - n f_lo, for a 1 V source
    exp(j 2 pi f_rf t), averaged over one LO cycle. Trapezoidal rule.

    Unknowns: the common pin, then the four holds, then, when there is a series
    resistor, the four pins between switch and resistor."""
    T, t = 1 / s.f_lo, grid(s)
    g = drive(s, t) / s.ron + 1e-9
    w = 2 * np.pi * f_rf
    w_if = w - 2 * np.pi * round(f_rf / s.f_lo) * s.f_lo
    split = s.r_ser > 0
    n = 9 if split else 5
    C = np.diag([s.c_common] + [s.c_hold + (0 if split else s.c_chan)] * 4
                + [s.c_chan] * (n - 5))
    A = np.zeros((len(t), n, n))
    A[:, 0, 0] = 1 / s.rs + g.sum(axis=0)
    for k in range(4):
        hold, pin = k + 1, k + (5 if split else 1)
        A[:, 0, pin] = A[:, pin, 0] = -g[k]
        A[:, pin, pin] += g[k]
        A[:, hold, hold] += 1 / s.r_load
        if split:
            y = 1 / s.r_ser
            A[:, pin, pin] += y
            A[:, hold, hold] += y
            A[:, pin, hold] = A[:, hold, pin] = -y
    b = np.zeros((len(t), n), complex)
    b[:, 0] = np.exp(1j * w * t) / s.rs
    h = np.diff(t)[:, None, None]
    left, right = C / h + A[1:] / 2, C / h - A[:-1] / 2
    M = np.linalg.solve(left, right)
    v = np.linalg.solve(left, ((b[1:] + b[:-1]) / 2)[..., None])[..., 0]
    P, q = np.eye(n, dtype=complex), np.zeros(n, complex)
    for k in range(len(h)):
        P, q = M[k] @ P, M[k] @ q + v[k]
    x = np.linalg.solve(np.exp(1j * w * T) * np.eye(n) - P, q)
    acc, turn = np.zeros(n, complex), np.exp(-1j * w_if * t)
    for k in range(len(h)):
        y = M[k] @ x + v[k]
        acc += (x * turn[k] + y * turn[k + 1]) / 2 * h[k, 0, 0]
        x = y
    return acc[1:5] / T


def iq(hold):
    """Wanted and image amplitude of I + jQ per single output, for an input above
    the LO. I is channels 0 - 2, Q is 1 - 3; the sampler turns Q by -90 degrees."""
    i, q = (hold[0] - hold[2]) / 2, (hold[1] - hold[3]) / 2
    a, b = (i + 1j * q) / 2, (i - 1j * q) / 2
    return max(abs(a), abs(b)), min(abs(a), abs(b))


def sinc(x):
    return math.sin(math.pi * x) / (math.pi * x)


def db(x):
    return 20 * math.log10(max(abs(x), 1e-12))


def figures(s, f_if=15e3):
    """Loss against an ideal switch, raw image rejection, 3 x and 5 x response."""
    want, image = iq(periodic(s, s.f_lo + f_if))
    r = dict(loss_db=-db(want / sinc(1 / 4)), image_db=min(db(want / image), 99))
    for n in (3, 5):
        w = max(iq(periodic(s, n * s.f_lo + f_if)))
        r[f"x{n}_db"] = db(w / want)
    return r


def image_ratio(s, f_if):
    """Image over wanted as a complex number: what the host has to cancel."""
    h = periodic(s, s.f_lo + f_if)
    i, q = (h[0] - h[2]) / 2, (h[1] - h[3]) / 2
    a, b = (i + 1j * q) / 2, (i - 1j * q) / 2
    return b / a if abs(a) > abs(b) else a / b


def left_after_drift(s, change, f_if=15e3):
    """Image in dB below the signal when the host's correction was measured at
    `s` and the circuit has since moved by `change`."""
    return -db(abs(image_ratio(replace(s, **change), f_if) - image_ratio(s, f_if)))


def deck(s, f_rf, t_stop, v_bias=1.65, emf=0.02):
    """The same circuit for ngspice. Returns (deck, save)."""
    T = 1 / s.f_lo
    L = ["rx switch", f"Vs src 0 SIN({v_bias} {emf} {f_rf:.9g})", f"Rs src a {s.rs}",
         f"Cc a 0 {s.c_common}"]
    for k, (on, off) in enumerate(edges(s)):
        L += [f"Vg{k} g{k} 0 PULSE(0 1 {on - s.edge / 2:.6g} {s.edge:.6g} {s.edge:.6g} "
              f"{off - on - s.edge:.6g} {T:.12g})",
              f"B{k} a p{k} I=V(a,p{k})*(V(g{k})/{s.ron}+1e-9)",
              f"Cp{k} p{k} 0 {s.c_chan} IC={v_bias}", f"Rp{k} p{k} h{k} {max(s.r_ser, 1e-3)}",
              f"Ch{k} h{k} 0 {s.c_hold} IC={v_bias}", f"Rl{k} h{k} bias {s.r_load}"]
        if s.c_inj:
            L += [f"Eg{k} gg{k} 0 g{k} 0 3.3", f"Ci{k} gg{k} a {s.c_inj}", f"Cj{k} gg{k} p{k} {s.c_inj}"]
    L += [f"Vb bias 0 {v_bias}", ".ic v(a)=%g" % v_bias,
          f".tran {T / 200:.6g} {t_stop:.9g} 0 {T / 200:.6g} uic", ".end"]
    return "\n".join(L) + "\n", [f"v(h{k})" for k in range(4)]


def spice(s, f_if, workdir, name, emf=0.02, rework=str):
    """Loss and image from ngspice, over a whole number of IF cycles."""
    sys.path.insert(0, str(ROOT / "hardware" / "afe-proto"))
    from simtools import ngspice_run
    cyc = 1 / f_if
    text, save = deck(s, s.f_lo + f_if, 3 * cyc, emf=emf)
    run = ngspice_run.run(rework(text), save=save, workdir=workdir, name=name, timeout=600)
    p = run.plots()["Transient Analysis"]
    t = p["time"]
    u = np.linspace(2 * cyc, 3 * cyc, 1 << 17, endpoint=False)
    e = np.exp(-2j * np.pi * f_if * u)
    v = np.array([np.interp(u, t, p[n]) for n in save])
    hold = 2 * (v * e).mean(axis=1) / emf
    want, image = iq(hold)
    return dict(loss_db=-db(want / sinc(1 / 4)), image_db=db(want / image),
                dc_mv=[round(float(x) * 1e3, 3) for x in v.mean(axis=1) - 1.65])


LIMIT = {"typical": 2.0, "overlap": 6.0, "gap": 6.0}     # RX-2, dB
RAW = 100e3                                              # the far end of RX-3


def cases():
    for f in CARRIERS:
        for name, t in TIMING.items():
            for r_ser in (0.0, 100.0):
                for ron in (5.0, 10.0, 15.0):
                    for skew in (0.0, 1.0 * NS):
                        yield name, Switch(f_lo=f, ron=ron, skew=skew, r_ser=r_ser, **t)


DRIFTS = (("skew 0.5 ns", dict(skew=1.5 * NS)), ("on delay 0.3 ns", dict(t_on=2.3 * NS)),
          ("off delay 0.3 ns", dict(t_off=2.8 * NS)), ("on-resistance 2 ohm", dict(ron=12.0)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="run ngspice too and write the results file")
    ap.add_argument("--work", default="/tmp/rx_switch")
    a = ap.parse_args()
    rows = []
    print("carrier  timing   r_ser  ron  skew |  loss  image   3x LO   5x LO")
    for name, s in cases():
        r = figures(s)
        ok = r["loss_db"] <= LIMIT[name]
        rows.append(dict(timing=name, ok=ok, f_mhz=s.f_lo / 1e6, r_ser=s.r_ser, ron=s.ron, skew_ns=s.skew / NS,
                         **{k: round(v, 2) for k, v in r.items()}))
        print(f"{s.f_lo / 1e6:6.2f}   {name:8s}  {s.r_ser:4.0f}  {s.ron:3.0f}  {s.skew / NS:3.0f}  | {r['loss_db']:5.2f}"
              f"  {min(r['image_db'], 99):5.1f}  {r['x3_db']:6.1f}  {r['x5_db']:6.1f}  {'ok' if ok else 'OVER'}")
    print("\nimage left after the circuit moves, carrier 30 MHz, 1 ns skew, at 15 and 100 kHz")
    moved = []
    for label, change in DRIFTS:
        v = [left_after_drift(Switch(f_lo=30e6, skew=1 * NS), change, f) for f in (15e3, RAW)]
        moved.append(dict(change=label, image_db=[round(x, 1) for x in v]))
        print(f"  {label:22s} {v[0]:5.1f} {v[1]:5.1f} dB")
    if not a.write:
        return
    checks = []
    print("\nngspice against the periodic solver, 100 kHz from the LO")
    for label, s in [("30 typical", Switch(f_lo=30e6)),
                     ("30 overlap, 1 ns skew", Switch(f_lo=30e6, skew=1 * NS, **TIMING["overlap"])),
                     ("30 gap, 1 ns skew", Switch(f_lo=30e6, skew=1 * NS, **TIMING["gap"])),
                     ("13.56 typical, 1 ns skew", Switch(skew=1 * NS)),
                     ("1 typical", Switch(f_lo=1e6)),
                     ("30 overlap, no resistor", Switch(f_lo=30e6, r_ser=0., **TIMING["overlap"])),
                     ("30 typical, 2 pF injection", Switch(f_lo=30e6, c_inj=2 * PF)),
                     ("30 typical, falling edges 0.5 ns late", Switch(f_lo=30e6, fall=0.5 * NS))]:
        sp = spice(s, 100e3, a.work, label.replace(" ", "_").replace(",", ""))
        want, image = iq(periodic(replace(s), s.f_lo + 100e3))
        nu = dict(loss_db=-db(want / sinc(1 / 4)), image_db=db(want / image))
        checks.append(dict(case=label, ngspice={k: (round(v, 3) if not isinstance(v, list) else v) for k, v in sp.items()},
                           periodic={k: round(v, 3) for k, v in nu.items()}))
        print(f"  {label:36s} loss {sp['loss_db']:6.3f} / {nu['loss_db']:6.3f}   "
              f"image {sp['image_db']:6.2f} / {nu['image_db']:6.2f}   dc {sp['dc_mv']} mV")
    import subprocess
    ver = subprocess.run(["ngspice", "--version"], capture_output=True, text=True).stdout.split("\n")[1].strip("* ")
    RESULTS.write_text(json.dumps(dict(block="2a", ngspice=ver, defaults=asdict(Switch()),
                                       f_if_hz=15e3, rows=rows, drift=moved, checks=checks), indent=1) + "\n")
    print("wrote", RESULTS)


if __name__ == "__main__":
    main()
