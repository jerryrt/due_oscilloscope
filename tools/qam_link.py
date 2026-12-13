#!/usr/bin/env python3
"""PSK and QAM on a carrier from one Due's DAC0 to another's A0.

    qam_link.py cross --out DIR --order 4 64 1024 --tx-dut dut2 --rx-dut dut1
    qam_link.py cross --out DIR --order 16 --hold-ppm 0 -3.13
    qam_link.py decode --out DIR --order 4 --raw X_rx1.npy X_rx2.npy --hold-ppm 0
    qam_link.py sim   --order 1024                           no boards

The host builds one period of a modulated carrier (`host/qam.py`), one
board loops it on DAC0, the other captures A0 and the capture is decoded
afterwards: this is not a live link. Each order is played once and
captured `--runs` times after a first capture that is dropped by index.

The receiver trains on 8192 known symbols and then runs on its own
decisions, so the error count is of symbols it was not told.
`--hold-ppm` decodes the same captures again with the tracking loop
stopped after training and the clock held at each figure given, which
shows what a stored correction is worth without tracking.

Rows go to DIR/rows.jsonl, the captures and constellations to DIR.
"""
import argparse
import json
import os
import subprocess
import sys
import time

# the decoder's solves are 21 by 21: threads cost more than they save
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("host", "tools"):
    sys.path.insert(0, os.path.join(ROOT, sub))
import eqtime  # noqa: E402
import measure  # noqa: E402
import provenance  # noqa: E402
import qam  # noqa: E402

SCHEMA = "qam-link/1"
TC_HZ = 45_000_000
#: Seconds the transmitter plays before the receiver starts.
LEAD_S = 6.0
#: Seconds each capture costs beyond its own length.
RX_OVERHEAD_S = 5.0
TX_MARGIN_S = 8.0
HUNG_S = 120.0
#: Head of a capture dropped, s, and its last samples.
HEAD_S, TAIL = 0.1, 4096
ARRAYS = ("block_errors", "block_evm", "phase", "ppm", "points")


def plan_of(a, m):
    return qam.Plan(m, a.rc_dac, sps=a.sps, cycles=a.cycles, alpha=a.alpha)


def cmd_tx(a, board):
    codes, _ = plan_of(a, a.order[0]).wave(a.swing)
    # DAC0's channel tag is 0, so a code is its own playback word
    res = measure.run_loop(board, dac_sps=measure.hz_for(a.rc_dac),
                           adc_hz=measure.hz_for(45), channels=1,
                           seconds=a.seconds,
                           wave=(codes & 0x0FFF).astype("<u2").tobytes())
    ident = measure.parse_identity(board.ask("v", secs=1.5)) or {}
    return {"role": "tx", "underruns": res.play.underruns,
            "refused": bool(res.refused), "via": res.play.via,
            "host_tx_bytes": res.host_tx_bytes, "play_bytes_in": res.play.bytes_in,
            "board_uid": ident.get("uid"), "build": ident.get("build"),
            "fields": provenance.run_fields(board=board)}


def cmd_rx(a, board):
    caps = []
    for i in range(a.runs + 1):
        st = measure.run_capture(board, preset="=%d,1a" % measure.hz_for(a.rc_adc),
                                 seconds=a.seconds).stream
        bad = eqtime.check_contiguous(st)
        got = eqtime.rc_from_hz(st.declared_rate_hz)
        if got != a.rc_adc:
            bad.append(f"ADC at RC {got}, asked {a.rc_adc}")
        v = np.array(st.series.get(measure.CH_A0) or [], np.uint16)
        path = f"{a.raw[0]}_rx{i}.npy"
        np.save(path, v[int(HEAD_S * st.declared_rate_hz):-TAIL])
        caps.append({"run": i, "raw": path, "bad": bad})
    ident = measure.parse_identity(board.ask("v", secs=1.5)) or {}
    return {"role": "rx", "captures": caps, "board_uid": ident.get("uid"),
            "build": ident.get("build"), "fields": provenance.run_fields(board=board)}


def _last_row(text):
    rows = [json.loads(x) for x in text.splitlines() if x.startswith("{")]
    return rows[-1] if rows else None


def _common(a, m):
    return ["--order", str(m), "--rc-dac", str(a.rc_dac), "--rc-adc", str(a.rc_adc),
            "--sps", str(a.sps), "--cycles", str(a.cycles), "--alpha", str(a.alpha),
            "--swing", str(a.swing)]


def play_and_capture(a, m, raw):
    me = [sys.executable, os.path.abspath(__file__)]
    rx_s = (a.runs + 1) * (a.seconds + RX_OVERHEAD_S) + RX_OVERHEAD_S
    tx_s = LEAD_S + rx_s + TX_MARGIN_S
    tx = subprocess.Popen(me + ["tx", *_common(a, m), "--seconds", str(tx_s)],
                          env=dict(os.environ, DUE_DUT=a.tx_dut),
                          stdout=subprocess.PIPE, text=True)
    try:
        time.sleep(LEAD_S)
        rx = subprocess.run(me + ["rx", *_common(a, m), "--seconds", str(a.seconds),
                                  "--runs", str(a.runs), "--raw", raw],
                            env=dict(os.environ, DUE_DUT=a.rx_dut),
                            stdout=subprocess.PIPE, text=True, timeout=rx_s + HUNG_S)
        out, _ = tx.communicate(timeout=tx_s + HUNG_S)
    finally:
        if tx.poll() is None:
            tx.kill()
    t, r = _last_row(out), _last_row(rx.stdout)
    if t is None or r is None:
        raise SystemExit(f"no row from {'tx' if t is None else 'rx'}")
    bad = [f"rx run {c['run']}: {', '.join(c['bad'])}" for c in r["captures"] if c["bad"]]
    if t["underruns"] or t["refused"]:
        bad.append(f"tx underruns {t['underruns']}, refused {t['refused']}")
    if bad:
        raise SystemExit("run not usable: " + "; ".join(bad))
    return t, r


def decode(y, a, plan, **kw):
    """(summary, arrays) of one capture."""
    try:
        r = qam.receive(y, a.rc_adc, plan, **kw)
    except qam.LinkError as e:
        return {"error": str(e)}, {}
    return ({k: v for k, v in r.items() if k not in ARRAYS},
            {k: r[k] for k in ARRAYS})


def held(y, a, plan, ppm):
    """What the stored figure `ppm` does with no tracking after training."""
    s, arr = decode(y, a, plan, hold_ppm=ppm)
    if arr:
        wrong = np.flatnonzero(arr["block_errors"])
        s["first_error_s"] = (float((wrong[0] + 0.5) * qam.BLOCK * plan.sps
                                    * plan.rc_dac / TC_HZ) if len(wrong) else None)
        s["decoded_s"] = len(arr["block_errors"]) * qam.BLOCK * plan.sps * plan.rc_dac / TC_HZ
    return {"hold_ppm": ppm, **s}


def cmd_cross(a):
    os.makedirs(a.out, exist_ok=True)
    for m in a.order:
        plan = plan_of(a, m)
        baud = TC_HZ / a.rc_dac / a.sps
        name = f"{a.tx_dut}-{a.rx_dut}_qam{m}_{baud / 1e3:.0f}k" + (f"_{a.tag}" if a.tag else "")
        raw = os.path.join(a.out, name)
        t, r = play_and_capture(a, m, raw)
        runs, holds, arrays = [], [], {}
        for c in r["captures"][1:]:                     # run 0 dropped by index
            y = np.load(c["raw"])
            s, arr = decode(y, a, plan)
            runs.append(s)
            arrays.update({f"{k}{c['run']}": v for k, v in arr.items()})
            holds += [{"run": c["run"], **held(y, a, plan, h)} for h in a.hold_ppm]
        good = [s for s in runs if "ber" in s]
        bits = sum(s["bits"] for s in good)
        errors = sum(s["errors"] for s in good)
        row = {"schema": SCHEMA, "what": "cross", "name": name,
               "link": f"{a.tx_dut} DAC0 -> {a.rx_dut} A0", "order": m,
               "rc_dac": a.rc_dac, "rc_adc": a.rc_adc, "samples_a_symbol": a.sps,
               "symbol_hz": baud, "carrier_hz": baud * a.cycles,
               "occupied_hz": baud * (1 + a.alpha), "raw_bps": baud * plan.bits,
               "swing_codes": a.swing, "papr_db": plan.wave(a.swing)[1],
               "seconds": a.seconds, "bits": bits, "errors": errors,
               "ber": errors / bits if bits else None, "runs": runs, "held": holds,
               "taken_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "probe": a.probe,
               "tx": {k: t[k] for k in ("board_uid", "build", "underruns",
                                        "host_tx_bytes", "play_bytes_in")},
               "tx_fields": t["fields"], "via": t["via"], **r["fields"]}
        with open(os.path.join(a.out, "rows.jsonl"), "a", encoding="utf-8",
                  newline="\n") as f:
            f.write(json.dumps(row, default=str) + "\n")
        np.savez_compressed(raw + ".npz", **arrays)
        print(f"{m:5d}  {row['raw_bps'] / 1e6:.2f} Mb/s  errors {errors} of {bits}  "
              f"ber {row['ber']}  evm {[round(s.get('evm_db', 0), 1) for s in runs]}  "
              f"ppm {[round(s.get('ppm_end', 0), 3) for s in runs]} "
              f"{[s['error'] for s in runs if 'error' in s]}", flush=True)
        for h in holds:
            print("       held at", h["hold_ppm"], "ppm: ber", h.get("ber"),
                  "first error at", h.get("first_error_s"), "s of", h.get("decoded_s"),
                  h.get("error", ""), flush=True)


def cmd_decode(a):
    """Saved captures of one order again, tracked and held."""
    plan = plan_of(a, a.order[0])
    for path in a.raw:
        y = np.load(path)
        row = {"schema": SCHEMA, "what": "decode", "raw": os.path.basename(path),
               "order": plan.m, "rc_dac": a.rc_dac, "rc_adc": a.rc_adc,
               "samples_a_symbol": a.sps, "carrier_hz": TC_HZ / a.rc_dac / a.sps * a.cycles,
               "tracked": decode(y, a, plan)[0],
               "held": [held(y, a, plan, h) for h in a.hold_ppm]}
        with open(os.path.join(a.out, "rows.jsonl"), "a", encoding="utf-8",
                  newline="\n") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def cmd_sim(a):
    for m in a.order:
        plan = plan_of(a, m)
        y = qam.simulate(plan.wave(a.swing)[0], a.rc_dac, a.rc_adc, a.seconds)
        print(m, json.dumps(decode(y, a, plan)[0]), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("cross", "decode", "tx", "rx", "sim"))
    ap.add_argument("--out")
    ap.add_argument("--order", type=int, nargs="+", default=[4], choices=qam.ORDERS)
    ap.add_argument("--rc-dac", type=int, default=57)
    ap.add_argument("--rc-adc", type=int, default=44)
    ap.add_argument("--sps", type=int, default=4, help="DAC samples a symbol")
    ap.add_argument("--cycles", type=float, default=0.625, help="carrier cycles a symbol")
    ap.add_argument("--alpha", type=float, default=0.15, help="excess bandwidth")
    ap.add_argument("--swing", type=float, default=3600, help="DAC codes, peak to peak")
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--hold-ppm", type=float, nargs="*", default=[])
    ap.add_argument("--tx-dut", default="dut2")
    ap.add_argument("--rx-dut", default="dut1")
    ap.add_argument("--probe", default="unstated")
    ap.add_argument("--tag")
    ap.add_argument("--raw", nargs="+", help="`decode`: saved captures")
    a = ap.parse_args(argv)
    if a.what == "cross":
        if not a.out:
            ap.error("--out is required")
        if a.tx_dut == a.rx_dut:
            ap.error("--tx-dut and --rx-dut name one board")
        return cmd_cross(a)
    if a.what == "decode":
        if not (a.out and a.raw):
            ap.error("--out and --raw are required")
        return cmd_decode(a)
    if a.what == "sim":
        return cmd_sim(a)
    board = measure.Board()
    try:
        row = (cmd_tx if a.what == "tx" else cmd_rx)(a, board)
    finally:
        board.cmd("0")
        board.close()
    print(json.dumps(row, default=str), flush=True)


if __name__ == "__main__":
    main()
