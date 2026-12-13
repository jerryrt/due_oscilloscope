#!/usr/bin/env python3
"""Block 2c: from the DAC pin to one pair of phases (docs/sdr-shield-plan.md).

  DAC pin -> 10 k, 10 k, two-pole Sallen-Key follower -> +phase
  +phase -> inverter around mid-supply -> -phase
  each phase -> 22 ohm -> 10 nF reservoir -> the mixer of tx_mix.py

The mixer is drawn as its average load: a phase feeds the 50 ohm a quarter of
the time, so it sees four times the series path.

    docker/pcb/run.sh -t 900 python3 hardware/sdr-shield/sim/tx_drive.py --write
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rx_amp  # noqa: E402
import tx_mix  # noqa: E402
from rx_amp import db  # noqa: E402

RESULTS = HERE.parent / "results" / "tx_drive.json"
MIX = tx_mix.Mixer()
PARTS = dict(ra=10e3, rb=10e3, ca=220e-12, cb=110e-12, ri=2e3,
             r_iso=MIX.r_iso, c_res=MIX.c_hold, r_mix=4 * (MIX.r_ser + MIX.ron + MIX.rs))
DAC_RATE = 45e6 / 57 / 2                # updates/s per output, both outputs in turn
DAC_STEP = 2 / 3 * 3.27 / 4096          # V per code
TONE = 15e3


def ideal(f):
    """DAC pin to +phase with ideal op-amps: the filter, then the reservoir."""
    p, s = PARTS, 2j * math.pi * f
    sk = 1 / (1 + s * p["cb"] * (p["ra"] + p["rb"]) + s * s * p["ra"] * p["rb"] * p["ca"] * p["cb"])
    z = 1 / (1 / p["r_mix"] + s * p["c_res"])
    return sk * z / (z + p["r_iso"])


def dac_image_db(gain):
    """The first image of a tone, against the tone: the DAC's hold times the filter."""
    f = DAC_RATE - TONE
    hold = lambda x: abs(math.sin(math.pi * x / DAC_RATE) / (math.pi * x / DAC_RATE))  # noqa: E731
    return db(hold(f) * gain(f)) - db(hold(TONE) * gain(TONE))


def pin_load(f):
    """Impedance the DAC pin sees, ohm: never less than ra, since ca is driven."""
    p, s = PARTS, 2j * math.pi * f
    out = ideal(f) / ((lambda z: z / (z + p["r_iso"]))(1 / (1 / p["r_mix"] + s * p["c_res"])))
    mid = out * (1 + s * p["cb"] * p["rb"])
    return abs(p["ra"] / (1 - mid))


def netlist(vcc, drive):
    p, mid = PARTS, vcc / 2
    L = [f".include {rx_amp.MODEL}", ".options rshunt=1e12", f"Vcc vcc 0 {vcc}", f"Vmid mid 0 {mid}",
         f"Vin dac mid {drive}", f"Ra dac x {p['ra']}", f"Rb x y {p['rb']}", f"Ca x op {p['ca']}", f"Cb y 0 {p['cb']}",
         "X0 y op vcc 0 op TLV9062", f"Ri op j {p['ri']}", f"Rf j on {p['ri']}", "X1 mid j vcc 0 on TLV9062"]
    for o, h in (("op", "hp"), ("on", "hn")):
        L += [f"Rs{h} {o} {h} {p['r_iso']}", f"Cs{h} {h} 0 {p['c_res']}", f"Rm{h} {h} mid {p['r_mix']}"]
    return L + [".nodeset " + " ".join(f"v({n})={mid}" for n in "dac x y op j on hp hn".split())]


def study(sp, vcc):
    p = sp(f"txac_{vcc}", netlist(vcc, "DC 0 AC 1") + [".ac dec 100 1k 20meg"], ["v(hp)", "v(hn)"], "AC")
    f, plus, minus = p["frequency"].real, p["v(hp)"], p["v(hn)"]
    at = lambda v, x: np.interp(x, f, v.real) + 1j * np.interp(x, f, v.imag)        # noqa: E731
    r = dict(vcc=vcc, gain_db=round(db(at(plus, TONE)), 2), gain_100k_db=round(db(at(plus, 100e3)), 2),
             ideal_100k_db=round(db(ideal(100e3)), 2),
             pair_gain_error_pct=round(100 * abs(abs(at(minus, TONE) / at(plus, TONE)) - 1), 2),
             dac_image_db=round(max(dac_image_db(lambda x, v=v: abs(at(v, x))) for v in (plus, minus)), 1),
             peaking_db=round(max(db(np.abs(v).max() / abs(at(v, 1.5e3))) for v in (plus, minus)), 2))
    save = ["v(hp)", "v(hn)", "v(op)", "v(on)"]
    s = sp(f"txbig_{vcc}", netlist(vcc, f"SIN(0 {tx_mix.SWING} 15k)")
           + [".options method=gear", ".tran 100n 400u 0 100n"], save, "Transient")
    for n, key in (("v(hp)", "plus"), ("v(hn)", "minus")):
        a1, a2 = rx_amp.harmonics(s["time"], s[n] - vcc / 2, TONE)
        r[f"{key}_v"], r[f"{key}_distortion_db"] = round(float(a1), 3), round(db(a2 / a1), 1)
    s = sp(f"txstep_{vcc}", netlist(vcc, "PULSE(-0.05 0.05 20u 1u 1u 100u 1m)")
           + [".options method=gear", ".tran 20n 60u 0 20n"], save, "Transient")
    y = s["v(on)"] - vcc / 2
    r["step_overshoot_pct"] = round(100 * float(-y.min() - 0.05 * 1.0) / 0.1, 1)
    return r


def carrier_null():
    """Leakage after the host has chosen the nearest DAC code, worst carrier."""
    worst = max(tx_mix.figures(s)["leak_per_mv_db"] for _, s in tx_mix.cases())
    per_phase_mv = DAC_STEP / 2 * 1e3
    return dict(per_mv_db=round(worst, 1), after_null_db=round(worst + db(2 * math.sqrt(2) * per_phase_mv), 1))


def verdicts(rows, mix_rows, null):
    return {
        "TX-1": all(abs(r["level_dbm"]) <= 2 for r in mix_rows),
        "TX-2": null["after_null_db"] <= -40,
        "TX-4": min(pin_load(f) for f in np.geomspace(100, 1e6, 60)) >= 5e3,
        "TX-5": all(r["dac_image_db"] <= -40 for r in rows),
        "drive": all(max(r["plus_distortion_db"], r["minus_distortion_db"]) <= -50
                     and r["peaking_db"] <= 3 for r in rows),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="run ngspice and write the results file")
    ap.add_argument("--work", default="/tmp/tx_drive")
    a = ap.parse_args()
    null = carrier_null()
    print(f"ideal: 100 kHz {db(ideal(100e3)):.2f} dB, first DAC image {dac_image_db(lambda x: abs(ideal(x))):.1f} dB, "
          f"pin load at least {min(pin_load(f) for f in np.geomspace(100, 1e6, 60)):.0f} ohm; carrier {null}")
    if not a.write:
        return
    sp = rx_amp.Spice(a.work)
    rows = [study(sp, v) for v in (3.2, 3.3, 3.4)]
    for r in rows:
        print(r)
    mix = json.loads(tx_mix.RESULTS.read_text())["rows"]
    ok = verdicts(rows, mix, null)
    print(ok)
    RESULTS.write_text(json.dumps(dict(block="2c drive", model_sha256=rx_amp.MODEL_SHA, parts=PARTS,
                                       rows=rows, carrier=null, verdicts=ok), indent=1) + "\n")


if __name__ == "__main__":
    main()
