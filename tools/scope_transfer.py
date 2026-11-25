#!/usr/bin/env python3
"""DAC code -> volts (scope) and volts -> ADC code, one record per board.

    .venv/bin/python tools/scope_transfer.py
    .venv/bin/python tools/scope_transfer.py --scope-channels 2 1

Wiring, on one board: DAC0 -> A0 and scope CH1, DAC1 -> A1 and scope CH2,
x1 probes. With the probes exchanged, say so with `--scope-channels 2 1`
(the scope channels on DAC0 and DAC1): a run each way separates what
belongs to a scope channel from what belongs to the board. The host holds both DACs at one code over USB while the board
captures A0/A1 and the scope reads both pins in the same run.

Before any point is taken the wiring is checked with the two DACs at
different codes and then swapped: each scope channel and ADC input must
follow its own DAC. Codes are then visited up and down, so drift shows as
a difference between the two visits instead of a slope.

THE FIGURES ARE "AS THIS SCOPE SEES IT". The datasheet bound on a single
level is stored in every row and is far larger than the repeatability;
absolute volts need a better reference than this instrument.

Appends one row to records/calibration/<board_uid>.jsonl, which
tools/board_profile.py reads.
"""
import argparse
import json
import os
import struct
import sys
import threading
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))
import measure                                                # noqa: E402
import provenance                                             # noqa: E402
import scope                                                  # noqa: E402

SCHEMA = "scope-transfer/1"
OUT_DIR = os.path.join(ROOT, "records", "calibration")
CODES = (0, 256, 512, 1024, 1536, 2048, 2560, 3072, 3583, 4095)
CHANNELS = ({"dac": 0, "scope": 1, "adc": "A0"},
            {"dac": 1, "scope": 2, "adc": "A1"})
VOLTS_PER_DIV = 0.5
OFFSET_V = -1.65
RATE = 200_000
HOLD_S = 11.0
#: Scope reads start this long after the run is launched, past its setup.
READ_AFTER_S = 2.5
READS = 3
#: A read further than this from the median of the reads is set aside. A
#: held DAC level is occasionally disturbed for part of a record - a dip of
#: ~60 mV was seen, moving that read's mean 6 mV. Every set-aside read is
#: counted and stored with the point; two that agree are the minimum.
AGREE_MV = 3.0
WIRING_CODES = (800, 3200)
ADC_FULL_SCALE = 4095


def set_scope_channels(dac0, dac1):
    """Which scope channel is on each DAC pin."""
    global CHANNELS
    CHANNELS = tuple(dict(c, scope=s) for c, s in zip(CHANNELS, (dac0, dac1)))


def hold_wave(code0, code1, pairs=2000):
    """TAG-interleaved samples holding DAC0 at code0 and DAC1 at code1."""
    return struct.pack("<HH", code0 & 0xFFF, 0x1000 | (code1 & 0xFFF)) * pairs


def datasheet_bound_mv(volts_per_div, offset_v):
    """Worst-case error of one level: DHO800 datasheet, >5 mV/div.

    Gain +-1% of full scale (8 divisions) plus offset +-(0.1 div + 2 mV +
    1.5% of offset, or 1.0% above 200 mV/div). The sum is this project's
    reading of two spec lines; the datasheet gives no combined formula.
    """
    gain = 0.01 * 8 * volts_per_div * 1000
    share = 0.015 if volts_per_div <= 0.2 else 0.010
    offset = 0.1 * volts_per_div * 1000 + 2 + share * abs(offset_v) * 1000
    return {"gain": round(gain, 2), "offset": round(offset, 2),
            "total": round(gain + offset, 2)}


def fit(points, channel):
    """Linear fits for one DAC/ADC pair from the held points."""
    code = np.array([p["code"] for p in points], float)
    mv = np.array([p["scope_mv"][channel] for p in points], float)
    adc = np.array([p["adc_code"][channel] for p in points], float)
    dac_g, dac_o = np.polyfit(code, mv, 1)
    adc_g, adc_o = np.polyfit(mv, adc, 1)
    loop_g, _ = np.polyfit(code, adc, 1)
    dac_res = (mv - (dac_g * code + dac_o)) / dac_g
    adc_res = adc - (adc_g * mv + adc_o)
    return {"dac_uv_per_code": dac_g * 1000, "dac_span_lo_mv": dac_o,
            "dac_span_hi_mv": dac_o + dac_g * 4095,
            "dac_worst_resid_codes": float(np.abs(dac_res).max()),
            "adc_codes_per_mv": adc_g, "adc_offset_codes": adc_o,
            "adc_worst_resid_codes": float(np.abs(adc_res).max()),
            "advref_implied_mv": ADC_FULL_SCALE / adc_g,
            "loop_adc_per_dac_code": loop_g}


def select_reads(reads, limit=AGREE_MV):
    """(mean of the agreeing reads, the ones set aside) for one channel.
    Raises ValueError when fewer than two reads agree."""
    reads = np.asarray(reads, float)
    keep = np.abs(reads - np.median(reads)) <= limit
    if keep.sum() < 2:
        raise ValueError(f"scope reads of a held level do not agree: "
                         f"{np.round(reads, 2).tolist()} mV")
    return float(reads[keep].mean()), [float(x) for x in reads[~keep]]


def wiring_faults(first, second):
    """Which inputs did not follow their own DAC. `first` was taken with
    DAC0 low and DAC1 high, `second` with the codes swapped."""
    faults = []
    for ch, rising in ((0, True), (1, False)):
        for key, floor in (("scope_mv", 800.0), ("adc_code", 1000.0)):
            step = second[key][ch] - first[key][ch]
            if (step if rising else -step) < floor:
                name = (f"scope CH{CHANNELS[ch]['scope']}" if key == "scope_mv"
                        else CHANNELS[ch]["adc"])
                faults.append(f"{name} did not follow DAC{ch} ({step:+.0f})")
    return faults


def read_scope(inst):
    inst.run()
    time.sleep(0.25)
    inst.stop()
    return [float(np.mean(inst.waveform(c["scope"], points="RAW"))) * 1000
            for c in CHANNELS]


def hold_point(board, inst, code0, code1):
    """Hold two codes; read both pins by scope and by ADC in the same run."""
    result = {}

    def run():
        try:
            result["r"] = measure.run_loop(
                board, dac_sps=RATE, adc_hz=RATE, channels=2,
                wave=hold_wave(code0, code1), seconds=HOLD_S)
        except Exception as exc:                             # noqa: BLE001
            result["error"] = exc

    t = threading.Thread(target=run, daemon=True)
    start = time.time()
    t.start()
    time.sleep(READ_AFTER_S)
    reads = [read_scope(inst) for _ in range(READS)]
    read_end = time.time() - start
    t.join(timeout=HOLD_S + 30)
    inst.run()
    if "r" not in result:
        raise SystemExit(f"loop run failed: {result.get('error', 'no result')}")
    if read_end >= HOLD_S:
        raise SystemExit(f"scope reads ended {read_end:.1f} s in, past the "
                         f"{HOLD_S} s hold; the level may not have been driven")
    r = result["r"]
    if r.refused:
        raise SystemExit("the board refused the loop rate")
    try:
        picked = [select_reads(column) for column in np.array(reads).T]
    except ValueError as exc:
        raise SystemExit(str(exc))
    adc = []
    for tag in (measure.CH_A0, measure.CH_A1):
        vals = r.stream.settled.get(tag) or []
        if len(vals) < 1000:
            raise SystemExit(f"too few settled ADC samples: {len(vals)}")
        adc.append(float(np.mean(vals)))
    return {"scope_mv": [mean for mean, _ in picked],
            "scope_reads_mv": np.array(reads).T.tolist(),
            "scope_set_aside_mv": [aside for _, aside in picked],
            "adc_code": adc,
            "underruns": getattr(r.play, "underruns", None)}


def setup_scope(inst):
    """Frame both channels and refuse any setting the scope did not hold."""
    settings = {}
    for c in CHANNELS:
        ch = c["scope"]
        inst.channel_enable(ch, True)
        inst.coupling(ch, "DC")
        held = {"probe": inst.probe(ch, 1),
                "volts_per_div": inst.channel_scale(ch, VOLTS_PER_DIV),
                "offset_v": inst.channel_offset(ch, OFFSET_V),
                "bandwidth_limit": inst.bandwidth_limit(ch, "20M")}
        want = {"probe": 1, "volts_per_div": VOLTS_PER_DIV,
                "offset_v": OFFSET_V}
        for key, value in want.items():
            if abs(held[key] - value) > 1e-3:
                raise SystemExit(f"CH{ch} {key}: asked {value}, held {held[key]}")
        settings[f"CH{ch}"] = held
    inst.averaging(None)
    settings["timebase_s_per_div"] = inst.timebase(1e-3)
    inst.trigger_edge(source="CHAN1", level=-OFFSET_V, sweep="AUTO")
    inst.run()
    return settings


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--codes", type=int, nargs="+", default=list(CODES))
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--note", default="")
    ap.add_argument("--scope-channels", type=int, nargs=2, default=[1, 2],
                    metavar=("DAC0", "DAC1"))
    args = ap.parse_args(argv)
    set_scope_channels(*args.scope_channels)

    board = measure.Board()
    inst = scope.open_scope()
    try:
        # The first console exchange after an open has been seen to come
        # back empty, so ask more than once before refusing.
        for _ in range(3):
            cond = provenance.conditions(board=board, inst=inst)
            uid = cond.get("board_uid")
            if uid:
                break
        if not uid:
            raise SystemExit("no board_uid: this record could not be attributed")
        settings = setup_scope(inst)
        started = time.strftime("%Y-%m-%dT%H:%M:%S%z")

        low, high = WIRING_CODES
        first = hold_point(board, inst, low, high)
        second = hold_point(board, inst, high, low)
        faults = wiring_faults(first, second)
        if faults:
            raise SystemExit("wiring check failed: " + "; ".join(faults))
        print("wiring check passed")

        points = []
        order = [(c, "up") for c in args.codes]
        order += [(c, "down") for c in reversed(args.codes)]
        for code, direction in order:
            p = hold_point(board, inst, code, code)
            points.append({"code": code, "direction": direction, **p})
            print(f"{direction:4s} {code:4d}  " + "   ".join(
                f"DAC{c['dac']} CH{c['scope']} {p['scope_mv'][i]:8.2f} mV "
                f"{c['adc']} {p['adc_code'][i]:7.1f}"
                for i, c in enumerate(CHANNELS)), flush=True)

        aside = sum(len(a) for p in points for a in p["scope_set_aside_mv"])
        print(f"scope reads set aside: {aside} of {len(points) * 2 * READS}")
        fits = {f"DAC{c['dac']}_{c['adc']}": fit(points, i)
                for i, c in enumerate(CHANNELS)}
        row = {"schema": SCHEMA, "taken_at": started, "board_uid": uid,
               "channels": list(CHANNELS), "scope": list(inst.identify()),
               "scope_settings": settings,
               "scope_bound_mv": datasheet_bound_mv(VOLTS_PER_DIV, OFFSET_V),
               "points": points, "fit": fits, "note": args.note,
               "conditions": cond}
        os.makedirs(args.out_dir, exist_ok=True)
        path = os.path.join(args.out_dir, f"{uid}.jsonl")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        for name, f in fits.items():
            print(f"{name}: " + " ".join(f"{k}={v:.4f}" for k, v in f.items()))
        print(f"appended to {os.path.relpath(path, ROOT)}")
    finally:
        try:
            board.stop()
        finally:
            board.close()
            inst.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
