#!/usr/bin/env python3
"""Split a generated waveform's distortion into table, DAC and ADC parts.

    python3 tools/scope_distortion.py run sine --scope-channels 2 1
    python3 tools/scope_distortion.py run square --scope-channels 2 1
    python3 tools/scope_distortion.py report

The internal generator drives DAC0 (full amplitude, no USB in the path)
with its sync square on DAC1. Three descriptions of one period of DAC0
are compared, harmonic by harmonic as complex numbers relative to each
one's own fundamental:

    table   the held staircase of the codes in the device's table
    scope   the pin, triggered on the sync and averaged
    adc     the board's ADC on the same pin, folded to one period in
            equivalent time (ADC rate coprime with the period)

    DAC part = scope - table        ADC part = adc - scope

The scope is in both parts. It is read twice at different vertical
framings; what changes between them is the scope's, and is the least a
part can be trusted to. The ADC is also read with the sync off, which
shows how much the sync square on the other pin adds.
"""
import argparse
import json
import math
import os
import sys
import threading
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eqtime                                                 # noqa: E402
import measure                                                # noqa: E402
import provenance                                             # noqa: E402
import scope                                                  # noqa: E402
import settletime                                             # noqa: E402
import square_shape                                           # noqa: E402

SCHEMA = "scope-distortion/1"
OUT_DIR = os.path.join(ROOT, "records", "distortion")
TC_HZ = eqtime.TC_CLOCK_HZ
ORDERS = 10

#: (table points, DAC timer RC). RC 28 is the top of the ladder.
CONDITIONS = {
    "sine": ((256, 45), (64, 28), (32, 28), (16, 28), (8, 28), (4, 28)),
    "square": ((8, 56), (4, 56), (4, 28), (2, 28)),
}
FRAMINGS_V_PER_DIV = (0.3, 0.5)
OFFSET_V = -1.65
AVERAGES = 256
ADC_SECONDS = 10.0
ADC_NOSYNC_SECONDS = 2.5
#: Discarded from the start of each ADC capture.
ADC_SKIP_S = 0.2


def harmonics(t, v, f0, orders=ORDERS):
    """Complex amplitudes of harmonics 1..orders by least squares, so a
    record need not hold a whole number of periods."""
    t = np.asarray(t, float)
    w = 2 * np.pi * f0 * np.outer(t, np.arange(1, orders + 1))
    a = np.column_stack([np.ones_like(t), np.cos(w), np.sin(w)])
    c = np.linalg.lstsq(a, np.asarray(v, float), rcond=None)[0]
    return c[1:orders + 1] - 1j * c[orders + 1:]


def normalised(x):
    """Harmonics relative to the fundamental, with the time origin
    removed: h[0] is 1, whatever the trigger or fold phase was."""
    x = np.asarray(x, complex)
    k = np.arange(1, len(x) + 1)
    return x * np.exp(-1j * k * np.angle(x[0])) / abs(x[0])


def table_codes(shape, points):
    """One cycle of DAC0 codes as drivers/gen.c builds it, full amplitude."""
    if shape == "sine":
        return [measure.gen_sine_code(i, points) for i in range(points)]
    return [4095 if i < points // 2 else 0 for i in range(points)]


def table_harmonics(codes, orders=ORDERS):
    """The Fourier coefficients of those codes held one after another."""
    c = np.asarray(codes, float)
    n = len(c)
    k = np.arange(1, orders + 1)
    s = np.exp(-2j * np.pi * np.outer(k, np.arange(n)) / n) @ c / n
    return 2 * s * np.sinc(k / n) * np.exp(-1j * np.pi * k / n)


def distortion_orders(shape, points, orders=ORDERS):
    """Orders that are not the waveform's own. A held sine has images at
    m*points +-1; an ideal square owns every odd order."""
    if shape == "sine":
        return [k for k in range(2, orders + 1)
                if k % points not in (1, points - 1)]
    return list(range(2, orders + 1, 2))


def rss(h, picks):
    return float(np.sqrt(sum(abs(h[k - 1]) ** 2 for k in picks)))


def db(x):
    return 20 * math.log10(max(x, 1e-12))


def fold(vals, rc_adc, period):
    """Mean per phase tick of one period; every tick must be filled."""
    vals = np.asarray(vals, float)
    ph = (np.arange(len(vals), dtype=np.int64) * (rc_adc % period)) % period
    n = np.bincount(ph, minlength=period)
    if (n == 0).any():
        raise SystemExit(f"fold left {(n == 0).sum()} of {period} phases empty")
    return np.bincount(ph, weights=vals, minlength=period) / n


def fold_time(t, v, period):
    """The scope record on the same tick grid; None where it cannot fill it."""
    ph = np.floor(np.asarray(t) * TC_HZ).astype(np.int64) % period
    n = np.bincount(ph, minlength=period)
    if (n == 0).any():
        return None
    return np.bincount(ph, weights=v, minlength=period) / n


def adc_capture(board, shape, points, rc_dac, rc_adc, sync, seconds):
    """Folded A0 codes for one period."""
    period = eqtime.period_ticks(rc_dac, points)
    measure.set_sync(board, sync)
    measure.set_gen(board, shape, points, amp=256)
    res = measure.run_capture(
        board, preset=f"={measure.hz_for(rc_dac)},{measure.hz_for(rc_adc)},2M",
        seconds=seconds)
    st = res.stream
    bad = eqtime.check_contiguous(st)
    if bad:
        raise SystemExit("capture not contiguous: " + ", ".join(bad))
    got = eqtime.rc_from_hz(st.declared_rate_hz)
    if got != rc_adc:
        raise SystemExit(f"ADC landed on RC {got}, asked {rc_adc}")
    vals = st.series.get(measure.CH_A0)
    skip = int(ADC_SKIP_S * st.declared_rate_hz)
    if not vals or len(vals) < skip + period:
        raise SystemExit("too few A0 samples")
    return fold(np.asarray(vals, float)[skip:], rc_adc, period)


def timebase_for(period_s):
    """The 1-2-5 step whose ten divisions hold at least four periods."""
    want = 4 * period_s / 10
    for decade in range(-8, 0):
        for m in (1, 2, 5):
            if m * 10.0 ** decade >= want:
                return m * 10.0 ** decade
    raise ValueError(f"period {period_s} s is too long")


def scope_record(inst, ch, volts_per_div, period_s):
    """(t, volts) of the averaged trace, refusing a clipped one."""
    for key, want, held in (
            ("scale", volts_per_div, inst.channel_scale(ch, volts_per_div)),
            ("offset", OFFSET_V, inst.channel_offset(ch, OFFSET_V))):
        if abs(held - want) > 1e-3:
            raise SystemExit(f"CH{ch} {key}: asked {want}, held {held}")
    inst.run()
    time.sleep(1.5 + AVERAGES * 2 * period_s)
    if not inst.triggered():
        raise SystemExit("the scope is not triggering on the sync")
    inst.stop()
    v = np.array(inst.waveform(ch, points="RAW"))
    pre = inst.io.ask(":WAV:PRE?").split(",")
    dt, t0 = float(pre[4]), float(pre[5])
    edge = 4 * volts_per_div - 0.02
    if v.min() < -OFFSET_V - edge or v.max() > -OFFSET_V + edge:
        raise SystemExit(f"CH{ch} clips at {volts_per_div} V/div: "
                         f"{v.min():.3f}..{v.max():.3f} V")
    return t0 + dt * np.arange(len(v)), v


def pack(h):
    return [[round(float(z.real), 7), round(float(z.imag), 7)] for z in h]


def unpack(h):
    return np.array([complex(a, b) for a, b in h])


def one_condition(board, inst, shape, points, rc_dac, signal_ch, sync_ch):
    period = eqtime.period_ticks(rc_dac, points)
    f0 = TC_HZ / period
    rc_adc, _ = settletime.coprime_adc_rc(
        period, measure.rc_for(settletime.ADC_HZ))

    inst.channel_enable(sync_ch, True)
    inst.channel_scale(sync_ch, 0.5)
    inst.channel_offset(sync_ch, OFFSET_V)
    inst.timebase(timebase_for(1 / f0))
    inst.timebase_offset(0)
    inst.trigger_edge(source=f"CHAN{sync_ch}", level=-OFFSET_V, slope="POS",
                      sweep="NORM")

    result = {}

    def capture():
        try:
            result["curve"] = adc_capture(board, shape, points, rc_dac,
                                          rc_adc, "cycle", ADC_SECONDS)
        except BaseException as exc:                         # noqa: BLE001
            result["error"] = exc

    start = time.time()
    thread = threading.Thread(target=capture, daemon=True)
    thread.start()
    time.sleep(1.0)
    records = [scope_record(inst, signal_ch, v, 1 / f0)
               for v in FRAMINGS_V_PER_DIV]
    read_end = time.time() - start
    thread.join()
    if "curve" not in result:
        raise SystemExit(f"ADC capture failed: {result.get('error')}")
    if read_end >= ADC_SECONDS:
        raise SystemExit(f"scope reads ended {read_end:.1f} s in, past the "
                         f"{ADC_SECONDS} s capture")
    curve = result["curve"]
    quiet = adc_capture(board, shape, points, rc_dac, rc_adc, "off",
                        ADC_NOSYNC_SECONDS)

    ticks = np.arange(period) / TC_HZ
    x_adc = harmonics(ticks, curve, f0)
    x_scope = [harmonics(t, v, f0) for t, v in records]
    row = {"shape": shape, "points": points, "rc_dac": rc_dac,
           "rc_adc": rc_adc, "f_hz": f0,
           "adc_fund_codes": float(abs(x_adc[0])),
           "scope_fund_mv": [float(abs(x[0]) * 1000) for x in x_scope],
           "h_table": pack(normalised(table_harmonics(
               table_codes(shape, points)))),
           "h_scope": [pack(normalised(x)) for x in x_scope],
           "h_adc": pack(normalised(x_adc)),
           "h_adc_nosync": pack(normalised(harmonics(ticks, quiet, f0)))}
    if shape == "square":
        row["edges"] = {}
        folded = fold_time(*records[0], period)
        for name, c in (("adc", curve), ("scope", folded)):
            if c is None:
                row["edges"][name] = None
                continue
            r = square_shape.analyse_square(
                c, coverage=1.0, rc_adc=rc_adc, period=period, rc_dac=rc_dac)
            srt = np.sort(c)
            lo, hi = srt[int(0.1 * len(c))], srt[int(0.9 * len(c))]
            row["edges"][name] = {
                "rise_ns": r["rise_ns"], "fall_ns": r["fall_ns"],
                "overshoot": float((srt[-1] - hi) / (hi - lo)),
                "undershoot": float((lo - srt[0]) / (hi - lo))}
    return row


def parts(row):
    """The figures of one row, as ratios to the fundamental."""
    picks = distortion_orders(row["shape"], row["points"])
    table = unpack(row["h_table"])
    a, b = (unpack(h) for h in row["h_scope"])
    adc, quiet = unpack(row["h_adc"]), unpack(row["h_adc_nosync"])
    return {"table": table, "scope": a, "adc": adc,
            "dac_part": a - table, "adc_part": adc - a,
            "scope_framing": b - a, "sync_effect": adc - quiet,
            "picks": picks}


def summarise(rows):
    """Per condition: the mean of each vector over the runs after the
    first, which is dropped by index, and the scatter about that mean."""
    groups = {}
    for r in rows:
        groups.setdefault((r["shape"], r["points"], r["rc_dac"]), []).append(r)
    out = []
    for key, group in sorted(groups.items(),
                             key=lambda kv: (kv[0][0], kv[1][0]["f_hz"])):
        kept = [parts(r) for r in group if r["run"] > 0]
        if not kept:
            continue
        picks = kept[0]["picks"]
        names = ("table", "scope", "adc", "dac_part", "adc_part",
                 "scope_framing", "sync_effect")
        mean = {n: np.mean([p[n] for p in kept], axis=0) for n in names}
        s = {"shape": key[0], "f_hz": group[0]["f_hz"], "points": key[1],
             "n": len(kept), "picks": picks, "mean": mean}
        for n in names:
            s[n] = db(rss(mean[n], picks))
        for n in ("scope", "adc"):
            s[n + "_scatter"] = db(float(np.sqrt(np.mean(
                [rss(p[n] - mean[n], picks) ** 2 for p in kept]))))
        out.append(s)
    return out


def report(rows, out=print):
    out("dB relative to the fundamental, root-sum-square of the distortion "
        f"orders up to {ORDERS}; run 0 dropped")
    out(f"{'shape':6s} {'f_hz':>8s} {'n':>2s} {'table':>6s} {'scope':>6s} "
        f"{'adc':>6s} | {'DAC':>6s} {'ADC':>6s} | {'scopeV':>6s} "
        f"{'sync':>6s} {'rep_s':>6s} {'rep_a':>6s}")
    for s in summarise(rows):
        out(f"{s['shape']:6s} {s['f_hz']:8.0f} {s['n']:2d} {s['table']:6.1f} "
            f"{s['scope']:6.1f} {s['adc']:6.1f} | {s['dac_part']:6.1f} "
            f"{s['adc_part']:6.1f} | {s['scope_framing']:6.1f} "
            f"{s['sync_effect']:6.1f} {s['scope_scatter']:6.1f} "
            f"{s['adc_scatter']:6.1f}")


def load(directory):
    rows = []
    for name in sorted(os.listdir(directory)):
        if name.endswith(".jsonl"):
            with open(os.path.join(directory, name), encoding="utf-8") as fh:
                rows += [json.loads(x) for x in fh if x.strip()]
    return [r for r in rows if r.get("schema") == SCHEMA]


def run(args):
    signal_ch, sync_ch = args.scope_channels
    board = measure.Board()
    inst = scope.open_scope()
    session = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    try:
        for _ in range(3):
            cond = provenance.conditions(board=board, inst=inst)
            uid = cond.get("board_uid")
            if uid:
                break
        if not uid:
            raise SystemExit("no board_uid: this record could not be attributed")
        for ch in (signal_ch, sync_ch):
            inst.channel_enable(ch, True)
            inst.coupling(ch, "DC")
            if inst.probe(ch, 1) != 1:
                raise SystemExit(f"CH{ch} did not take a 1x probe ratio")
            inst.bandwidth_limit(ch, "20M")
        inst.run()
        inst.io.write(":ACQ:MDEP 10k", settle=0.3)
        inst.averaging(AVERAGES)
        os.makedirs(args.out_dir, exist_ok=True)
        path = os.path.join(args.out_dir, f"{uid}.jsonl")
        for n in range(args.runs):
            for points, rc_dac in CONDITIONS[args.shape]:
                row = one_condition(board, inst, args.shape, points, rc_dac,
                                    signal_ch, sync_ch)
                row.update(schema=SCHEMA, session=session, run=n,
                           board_uid=uid, signal_channel=signal_ch,
                           scope=list(inst.identify()),
                           framings_v_per_div=list(FRAMINGS_V_PER_DIV),
                           averages=AVERAGES, conditions=cond)
                with open(path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, sort_keys=True, default=str)
                             + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
                p = parts(row)
                print(f"run {n} {args.shape} {row['f_hz']:8.0f} Hz: " + " ".join(
                    f"{k}={db(rss(p[k], p['picks'])):.1f}" for k in
                    ("scope", "adc", "dac_part", "adc_part")), flush=True)
    finally:
        try:
            measure.set_sync(board, "cycle")
            measure.set_gen(board, "sine", 256, amp=256)
            board.stop()
        finally:
            board.close()
            inst.averaging(None)
            inst.trigger_edge(sweep="AUTO")
            inst.run()
            inst.close()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("shape", choices=sorted(CONDITIONS))
    r.add_argument("--runs", type=int, default=4)
    r.add_argument("--out-dir", default=OUT_DIR)
    r.add_argument("--scope-channels", type=int, nargs=2, default=[1, 2],
                   metavar=("DAC0", "DAC1"))
    p = sub.add_parser("report")
    p.add_argument("--out-dir", default=OUT_DIR)
    args = ap.parse_args(argv)
    if args.cmd == "run":
        run(args)
    else:
        report(load(args.out_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
