#!/usr/bin/env python3
"""Map a two-DUT bench's wiring electrically: which DAC reaches which pin.

    python3 tools/cross_wiring_probe.py
    python3 tools/cross_wiring_probe.py --rounds 3 --out records/x.jsonl

`tools/wiring_probe.py` checks one board's own loopback. With two boards
on a bench a DAC can land on the *other* board's ADC, and a board's own
loopback check then reads its pin as unwired. This drives one DAC at a
time and reads every pin there is - A0, A1 and A2 on both boards and the
four scope channels - so the result is the whole map rather than a yes
or no for one layout.

THE ARMS, interleaved per round, the first round dropped by index:

  none          both boards hold every DAC at DC (`=3N`): the floor
  dutN DACk     dutN plays preset M with sync off (`=0J`) and layout k,
                so DACk carries the sine and the other DAC holds DC;
                the other board holds `=3N`

Both boards capture at once, one subprocess each pinned by DUE_DUT, and
the scope is read while both streams are past their settle.

A pin is DRIVEN by a source when its median ptp reaches BIG in that arm
and stays under SMALL in the floor arm. The S/H on a bare pin follows
the previous channel at ~56% of its amplitude (A2 behind A0), so BIG sits
above that and "never full scale" is the test, as in wiring_probe.py.
The positive control is that every source drives *something*: a source
reaching no pin means the arm did not run, not that the DAC is unwired.

The declaration is bench.json's top-level "links":
    {"dut1.DAC0": ["dut2.A0", "scope.CH2"], "dut1.DAC1": ["dut1.A1"], ...}
The verdict is the measured map against it, both ways: a declared link
that does not drive, and a pin driven that nothing declared.

Track B only (`=<n>N`). Restores `=1J` and `=0N` on both boards on exit.
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))

DUTS = ("dut1", "dut2")
PINS = ("A0", "A1", "A2")
PRESET = "=200000,200000,3M"
#: Codes, as tools/wiring_probe.py: a driven sine spans ~2750, a DC pin ~25.
BIG, SMALL = 2000, 400
#: Volts peak-to-peak on the scope at 1 V/div: a sine ~2.2, an open input ~0.06.
SCOPE_BIG, SCOPE_SMALL = 1.5, 0.3
SCOPE_CHANNELS = (1, 2, 3, 4)
#: Seconds each board streams; the scope is read SCOPE_AT after both are ready.
CAPTURE_S, SCOPE_AT = 7.0, 4.0
ARMS = (("none", None),) + tuple((d, k) for d in DUTS for k in (0, 1))


def worker(layout, seconds, out):
    import measure
    import provenance
    chan = {"A0": measure.CH_A0, "A1": measure.CH_A1, "A2": measure.CH_A2}
    b = measure.Board(settle=3.0)
    try:
        b.stop()
        b.drain_console(0.5)
        ident = measure.parse_identity(b.ask("v", secs=1.5))
        if not ident or ident.get("track") != "b":
            json.dump({"error": f"Track B only; the board says {ident}"},
                      open(out, "w", encoding="utf-8"))
            print("READY", flush=True)
            return
        measure.set_sync(b, "off")
        b.ask(f"={layout}N", secs=0.5)
        print("READY", flush=True)
        res = measure.run_capture(b, preset=PRESET, seconds=seconds)
        row = {"board_uid": ident.get("uid"), "build": ident.get("build"),
               "layout": layout, "frames": res.frames,
               "seq_gaps": res.seq_gaps, "crc_bad": res.crc_bad,
               "fields": provenance.run_fields(ident=ident)}
        ps = res.stream
        for pin, tag in chan.items():
            v = ps.series.get(tag) or []
            v = np.asarray(v[ps._index_at(tag, measure.SETTLE_US):] if v else [],
                           float)
            row[pin] = ({"ptp": float(np.ptp(v)), "mean": round(float(v.mean()), 1),
                         "n": int(v.size)} if v.size >= 1000 else None)
        json.dump(row, open(out, "w", encoding="utf-8"))
    finally:
        try:
            b.stop()
            b.ask("=1J", secs=0.5)
            b.ask("=0N", secs=0.5)
        finally:
            b.close()


def scope_setup(inst):
    for ch in SCOPE_CHANNELS:
        inst.channel_enable(ch, True)
        inst.channel_scale(ch, 1.0)
        inst.channel_offset(ch, -1.65)
    inst.averaging(None)
    inst.timebase(1e-3)
    inst.trigger_edge(source="CHAN1", level=1.65, sweep="AUTO")
    inst.run()


def scope_read(inst):
    out = {}
    for ch in SCOPE_CHANNELS:
        v = np.asarray(inst.waveform(ch), float)
        out[f"CH{ch}"] = ({"ptp": float(np.ptp(v)), "mean": float(v.mean())}
                          if v.size else None)
    return out


def run_arm(rnd, src, dac, tmp):
    procs = {}
    for dut in DUTS:
        layout = dac if dut == src else 3
        out = os.path.join(tmp, f"{rnd}_{src}{dac}_{dut}.json")
        if os.path.exists(out):
            os.remove(out)
        env = dict(os.environ, DUE_DUT=dut)
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__),
                              "--worker", str(layout), out],
                             env=env, stdout=subprocess.PIPE, text=True, cwd=ROOT)
        procs[dut] = (p, out)
    for p, _ in procs.values():
        for line in p.stdout:
            if "READY" in line:
                break
    return procs


def readings(row):
    """{sink: ptp} for one row, sinks as 'dutN.Ak' and 'scope.CHn'."""
    out = {}
    for dut in DUTS:
        r = row.get(dut) or {}
        for pin in PINS:
            out[f"{dut}.{pin}"] = (r.get(pin) or {}).get("ptp")
    for ch, v in (row.get("scope") or {}).items():
        out[f"scope.{ch}"] = v["ptp"] if v else None
    return out


def measured_map(rows):
    """(map, medians, problems). map is {source: sorted sinks}."""
    kept = [r for r in rows if r["round"] > 0]
    problems = []
    med = {}
    for src, dac in ARMS:
        name = "none" if src == "none" else f"{src}.DAC{dac}"
        sel = [readings(r) for r in kept if r["src"] == src and r["dac"] == dac]
        if not sel:
            problems.append(f"arm {name} has no kept rows")
            continue
        for sink in sel[0]:
            vals = [s[sink] for s in sel if s.get(sink) is not None]
            if len(vals) < len(sel):
                problems.append(f"arm {name}: {sink} short or missing")
            med[(name, sink)] = statistics.median(vals) if vals else None
    got = {}
    sinks = sorted({k[1] for k in med})
    for src, dac in ARMS[1:]:
        name = f"{src}.DAC{dac}"
        hits = []
        for sink in sinks:
            big, small = ((SCOPE_BIG, SCOPE_SMALL) if sink.startswith("scope.")
                          else (BIG, SMALL))
            v, floor = med.get((name, sink)), med.get(("none", sink))
            if v is None or floor is None:
                continue
            if floor >= small:
                problems.append(f"{sink} is not quiet in the floor arm ({floor})")
            elif v >= big:
                hits.append(sink)
        got[name] = hits
        if not hits:
            problems.append(f"positive control: {name} drove nothing - "
                            "the arm did not run, which says nothing of the wire")
    return got, med, problems


def verdict(rows, declared):
    got, med, problems = measured_map(rows)
    lines = []
    for src in sorted(got):
        lines.append(f"measured {src:10s} -> {', '.join(got[src]) or '(nothing)'}")
    if problems:
        lines += [f"PROBLEM: {p}" for p in problems]
        lines.append("VERDICT: NOT ANSWERED")
        return 1, lines, got
    if not declared:
        lines.append("VERDICT: no \"links\" in bench.json to compare against")
        return 2, lines, got
    diffs = []
    for src in sorted(set(got) | set(declared)):
        want, have = set(declared.get(src, [])), set(got.get(src, []))
        for s in sorted(want - have):
            diffs.append(f"declared {src} -> {s}, not driven")
        for s in sorted(have - want):
            diffs.append(f"{src} drives {s}, not declared")
    lines += diffs
    lines.append("VERDICT: declared links " +
                 ("CONFIRMED electrically" if not diffs else "NOT confirmed"))
    return (0 if not diffs else 2), lines, got


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        return worker(int(sys.argv[2]), CAPTURE_S, sys.argv[3])
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rounds", type=int, default=3,
                    help="rounds of the five arms; the first is dropped")
    ap.add_argument("--out", default=None, help="append rows to this JSONL")
    ap.add_argument("--no-scope", action="store_true")
    ap.add_argument("--tmp", default=os.environ.get("TMPDIR", "/tmp"))
    args = ap.parse_args()
    if args.rounds < 2:
        ap.error("--rounds must be at least 2: the first is dropped by index")
    import provenance
    decl = provenance.bench()
    declared = decl.get("links") or {}

    inst = None
    if not args.no_scope:
        import scope
        inst = scope.open_scope()
        print("scope:", inst.identify())
        scope_setup(inst)
    tmp = os.path.join(args.tmp, f"cross_wiring_{os.getpid()}")
    os.makedirs(tmp, exist_ok=True)
    rows = []
    try:
        for rnd in range(args.rounds):
            for src, dac in (ARMS if rnd % 2 == 0 else ARMS[::-1]):
                procs = run_arm(rnd, src, dac, tmp)
                time.sleep(SCOPE_AT)
                sc = scope_read(inst) if inst else {}
                for p, _ in procs.values():
                    p.wait(timeout=60)
                row = {"round": rnd, "src": src, "dac": dac, "scope": sc,
                       "taken_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                       "bench": decl.get("bench"),
                       "tool": "tools/cross_wiring_probe.py"}
                for dut, (_, out) in procs.items():
                    row[dut] = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else None
                rows.append(row)
                rd = readings(row)
                print(f"r{rnd} {src:4s} DAC{'-' if dac is None else dac}: " +
                      "  ".join(f"{k}={'?' if v is None else (f'{v:.2f}' if k.startswith('scope') else f'{v:.0f}')}"
                                for k, v in rd.items()), flush=True)
    finally:
        if inst:
            inst.close()
    code, lines, got = verdict(rows, declared)
    for line in lines:
        print(line)
    if args.out:
        with open(args.out, "a", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                r["verdict_exit"] = code
                r["links_declared"] = declared
                r["links_measured"] = got
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        print(f"wrote {len(rows)} rows to {args.out}")
    return code


if __name__ == "__main__":
    sys.exit(main())
