#!/usr/bin/env python3
"""Two Dues' crystals: frequency error, and stability from 10 ms up.

    python3 tools/clock_stability.py run --seconds 300 --dir D --name r1
    python3 tools/clock_stability.py analyse D/r1.npz [D/r2.npz ...]
    python3 tools/clock_stability.py night --hours 14 --dir D --out R.jsonl

A clock is only measurable against another clock. Three are compared at
once here: dut1's crystal, dut2's, and the host's CLOCK_MONOTONIC_RAW, its
own free-running crystal. CLOCK_MONOTONIC is not used for a run's rate:
chrony steers it to UTC by slewing, by ppm for minutes, and both boards
then appear to move together. What carries a rate to UTC is chrony's
long-run estimate of the raw clock's error.

BOARD AGAINST BOARD. The source plays a sine from its DAC0 table (preset
M, no USB in the path) into the receiver's A0. The tone is RC_DAC * 2 *
POINTS timer ticks long on the source's crystal and is sampled every
RC_ADC ticks of the receiver's, so with equal crystals its phase against
that schedule is constant and any change is time error, x = phase / tone.

THE CONTROL is in the same capture. The receiver plays the same sine on
its own DAC1, jumpered to its own A1: one crystal at both ends, so the
true time error is zero and what is read is the floor of the method. The
source board records its own loop too, which covers its DAC and timer.

A NIGHT is `run` over and over with a short gap in which the chip
temperature can be read: the sensor is on the ADC the capture is using.
Each segment is analysed and appended to the record as it ends, with the
device's own microseconds against chrony's clock and the laptop's thermal
zones, so a run that dies keeps what it had.

The ADC rate is not a multiple of the tone: at equal rates the table's
staircase harmonics alias onto the tone itself and turn with the slip.

The control cannot show one artifact: with a slip, the staircase's edges
cross the receiver's 22 ns ticks one at a time and leave up to 6 ns rms of
pattern, averaged away by about 1 s. Below that the pair's figures are
upper limits on the clocks, not readings of them.

BOARD AGAINST HOST. Frame arrival times against the sample counter (the
TC, hardware), keeping the earliest arrival of each few seconds: USB only
ever delays a frame, so the lower envelope is the undelayed line.

Neither board is reset or flashed. Needs the source's DAC0 on the
receiver's A0 and the receiver's DAC1 on its A1
(tools/cross_wiring_probe.py); `--control` puts both boards on their own
loop and measures no pair.
"""
import argparse
import glob
import json
import os
import queue
import signal
import struct
import subprocess
import sys
import threading
import time
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))

DUTS = ("dut1", "dut2")
RC_DAC, RC_ADC, POINTS = 225, 223, 8
TICK_HZ = 45e6                          # MCK/2, nominal
TONE_TICKS = RC_DAC * 2 * POINTS        # DAC0 gets every other update
TONE_HZ = TICK_HZ / TONE_TICKS
NCH = 2
BLOCK = TONE_TICKS                     # samples a phasor, 17.8 ms
#: Codes: a wired tone is ~1330, a pin nothing drives ~4.
MIN_AMP = 200


# -- the capture, one process a board --------------------------------------

class Blocks:
    """One channel's samples in, a phasor for every BLOCK of them out.

    RC_ADC and TONE_TICKS share no factor, so BLOCK = TONE_TICKS samples
    visit every timer tick of the tone once. Every harmonic of the DAC's
    staircase then sums to zero over a block, where over a frame they leave
    about 40 ns of pattern that is not either clock's.
    """

    def __init__(self):
        self.held = np.zeros(0)
        self.next = 0                   # sample number of held[0]
        ticks = np.arange(BLOCK) * RC_ADC % TONE_TICKS
        self.ref = np.exp(-2j * np.pi * ticks / TONE_TICKS) * 2 / BLOCK

    def feed(self, first, v):
        if first != self.next + len(self.held):     # a lost frame: realign
            self.held = np.zeros(0)
            self.next = -(-first // BLOCK) * BLOCK
            v = v[self.next - first:]
        self.held = np.concatenate([self.held, v])
        out = []
        while len(self.held) >= BLOCK:
            z = complex(np.dot(self.held[:BLOCK], self.ref))
            out.append((self.next // BLOCK, z.real, z.imag))
            self.held = self.held[BLOCK:]
            self.next += BLOCK
        return out


def worker(a):
    import measure
    import pacing
    import provenance
    import rt
    import transport
    mono = time.monotonic

    def raw():
        return time.clock_gettime(time.CLOCK_MONOTONIC_RAW)

    board = measure.Board()
    rows, pings, temps = [], [], []
    notes = {"crc_bad": 0, "lost": 0, "overrun_frames": 0}
    try:
        board.stop()
        board.drain_console(0.5)
        ident = measure.parse_identity(board.ask("v", secs=1.5))
        board.require_clock()
        link = board.ctl()
        measure.set_gen(board, "sine", POINTS, measure.GEN_AMP_FULL)
        measure.set_sync(board, "off")
        board.ask(f"={0 if a.plays_out else 1}N", secs=0.5)
        temps.append((mono(), link.temperature(samples=1024)["code"]))
        sof = [(mono(), link.heartbeat()["sof"], mono())]
        fd = board.open_native()
        try:
            fd.flush_input()
        except OSError:
            pass
        measure.drain_until_quiet(fd, quiet=pacing.SILENCE, cap=pacing.QUICK,
                                  name="clock_start")
        q, stop = queue.Queue(), threading.Event()

        def reader():
            notes["rt"] = str(rt.promote(period_ms=5.0, computation_ms=0.5,
                                         constraint_ms=2.5))
            while not stop.is_set():
                if fd in transport.wait_any([fd], pacing.POLL):
                    try:
                        chunk = fd.read(262144)
                    except OSError:
                        continue
                    if chunk:
                        q.put((mono(), raw(), chunk))

        th = threading.Thread(target=reader, daemon=True)
        th.start()
        print("READY", flush=True)
        sys.stdin.readline()
        board.cmd("=%d,%d,%dM" % (measure.hz_for(RC_DAC), measure.hz_for(RC_ADC), NCH))
        n = measure.FRAME_SAMPLES // NCH
        chans = {measure.CH_A0: Blocks(), measure.CH_A1: Blocks()}
        blocks = {measure.CH_A0: [], measure.CH_A1: []}
        buf, last, t0, next_ping = bytearray(), None, mono(), 0.0
        while True:
            if mono() - t0 >= a.seconds:
                break
            try:
                t_in, t_raw, chunk = q.get(timeout=0.2)
            except queue.Empty:
                continue
            buf += chunk
            pos = 0
            while True:
                i = buf.find(measure.MAGIC, pos)
                if i < 0 or len(buf) - i < measure.FRAME_BYTES:
                    pos = i if i >= 0 else max(0, len(buf) - 3)
                    break
                hdr = bytes(buf[i:i + measure.HDR_LEN])
                (_m, _v, flags, _mask, seq, rate, ts, _o, _c,
                 crc) = struct.unpack(measure.HDR_FMT, hdr)
                if zlib.crc32(hdr[:-4]) & 0xFFFFFFFF != crc:
                    notes["crc_bad"] += 1
                    pos = i + 4
                    continue
                body = np.frombuffer(bytes(buf[i + measure.HDR_LEN:
                                               i + measure.FRAME_BYTES]), "<u2")
                pos = i + measure.FRAME_BYTES
                if last is not None and seq != last + 1:
                    notes["lost"] += seq - last - 1
                last = seq
                notes["overrun_frames"] += bool(flags & measure.FLAG_OVERRUN)
                notes["rate_hz"] = rate
                tag, val = body >> 12, (body & 0xFFF).astype(float)
                for ch, b in chans.items():
                    v = val[tag == ch]
                    if len(v) != n:
                        raise SystemExit(f"frame {seq}: {len(v)} samples of channel {ch}")
                    blocks[ch] += b.feed(seq * n, v)
                rows.append((seq, t_in, ts, t_raw))
            del buf[:pos]
            if mono() >= next_ping:
                t1 = mono()
                dev = link.ping()[0]
                pings.append((t1, dev, mono()))
                next_ping = mono() + 0.1
        board.cmd("0")
        stop.set()
        th.join(2)
        measure.drain_until_quiet(fd, quiet=pacing.SILENCE, cap=pacing.LISTEN,
                                  name="clock_stop")
        board.close_native(fd)
        temps.append((mono(), link.temperature(samples=1024)["code"]))
        sof.append((mono(), link.heartbeat()["sof"], mono()))
        meta = {"fields": provenance.run_fields(ident=ident), "ident": ident,
                "notes": notes, "sof": sof}
        np.savez(a.out, rows=np.array(rows),
                 a0=np.array(blocks[measure.CH_A0]),
                 a1=np.array(blocks[measure.CH_A1]), pings=np.array(pings),
                 temps=np.array(temps), meta=json.dumps(meta, default=str))
    finally:
        try:
            board.stop()
            measure.set_gen(board, "sine", measure.GEN_TABLE_POINTS,
                            measure.GEN_AMP_FULL)
            measure.set_sync(board, "cycle")
            board.ask("=0N", secs=0.5)
        finally:
            board.close()


def thermal():
    """The laptop's thermal zones, C. The only room thermometer here, and
    a poor one: they follow its load first."""
    out = {}
    for z in glob.glob("/sys/class/thermal/thermal_zone*"):
        try:
            with open(os.path.join(z, "type"), encoding="utf-8") as fh:
                name = fh.read().strip()
            with open(os.path.join(z, "temp"), encoding="utf-8") as fh:
                out[name] = int(fh.read()) / 1000
        except OSError:
            continue
    return out


def night(a):
    end, fails, k = time.time() + a.hours * 3600, 0, 0
    while time.time() + a.seconds < end and fails < 3:
        name = f"{a.name}{k:03d}"
        k += 1
        before = thermal()
        # a child: a wedged port or a dead worker costs a segment, not the night
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "run",
                              "--seconds", str(a.seconds), "--dir", a.dir,
                              "--name", name, "--source", a.source], cwd=ROOT,
                             start_new_session=True)
        try:
            ok = p.wait(timeout=a.seconds + 180) == 0
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            ok = False
        row = {"name": name, "failed": True,
               "taken_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        if ok:
            try:
                row = analyse_one(os.path.join(a.dir, name + ".npz"))
            except (SystemExit, Exception) as e:    # noqa: BLE001
                row["error"], ok = repr(e), False
        fails = 0 if ok else fails + 1
        row["laptop_c"] = [before, thermal()]
        with open(a.out, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        if ok:
            p = row["source_minus_receiver"]
            print(name, row["taken_at"], f"pair {p['ppm']:+.5f}",
                  *(f"{d} utc {row[d]['ping_vs_utc_ppm']:+.3f} raw "
                    f"{row[d]['vs_host_ppm']:+.3f} t {row[d]['temp_codes']}"
                    for d in DUTS), flush=True)
        else:
            print(name, "FAILED", row.get("error", ""), flush=True)
    return 1 if fails else 0


def ping_rate(pings, bins):
    """Device microseconds against CLOCK_MONOTONIC, ppm, from the fastest
    exchange in each bin. chrony steers that clock, so this is against UTC
    as far as chrony held it over the run."""
    dev = np.unwrap(pings[:, 1], period=2 ** 32) * 1e-6
    rtt, mid = pings[:, 2] - pings[:, 0], (pings[:, 0] + pings[:, 2]) / 2
    at = np.array([i[np.argmin(rtt[i])]
                   for i in np.array_split(np.arange(len(rtt)), bins)])
    t = mid[at] - mid[0]
    return slope_ppm(t, dev[at] - dev[0] - t), [
        [float(mid[i]), int(pings[i, 1]), float(rtt[i])] for i in (at[0], at[-1])]


def chrony():
    try:
        return subprocess.run(["chronyc", "-c", "tracking"], capture_output=True,
                              text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None


def run(a):
    os.makedirs(a.dir, exist_ok=True)
    procs = {}
    before = chrony()
    for d in DUTS:
        out = os.path.join(a.dir, f"{a.name}.{d}.npz")
        cmd = [sys.executable, os.path.abspath(__file__), "worker",
               "--seconds", str(a.seconds), "--out", out]
        if d == a.source and not a.control:
            cmd.append("--plays-out")
        procs[d] = (subprocess.Popen(cmd,
                                     env=dict(os.environ, DUE_DUT=d), cwd=ROOT,
                                     stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True), out)
    for d, (p, _) in procs.items():
        for line in p.stdout:
            if "READY" in line:
                break
        else:
            raise SystemExit(f"{d} did not start")
    taken = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    for p, _ in procs.values():
        p.stdin.write("go\n")
        p.stdin.flush()
    both = {"chrony_before": before, "taken_at": taken, "seconds": a.seconds,
            "control": a.control, "name": a.name, "source": a.source}
    arrays = {}
    for d, (p, out) in procs.items():
        if p.wait(timeout=a.seconds + 60):
            raise SystemExit(f"{d} failed with {p.returncode}")
        with np.load(out) as f:
            for k in ("rows", "a0", "a1", "pings", "temps"):
                arrays[f"{d}_{k}"] = f[k]
            both[d] = json.loads(str(f["meta"]))
        os.remove(out)
    both["chrony_after"] = chrony()
    path = os.path.join(a.dir, a.name + ".npz")
    np.savez_compressed(path, meta=json.dumps(both), **arrays)
    print(path)


# -- the analysis ----------------------------------------------------------

def unwrap_x(seq, z):
    """(time s, time error s, largest step in cycles), from the phasors.

    The step between neighbours must stay well under half a cycle or the
    unwrap is a guess, so it is returned for the caller to judge.
    """
    ph = np.unwrap(np.angle(z)) / (2 * np.pi)
    t = (seq - seq[0]) * BLOCK * RC_ADC / TICK_HZ
    return t, (ph - ph[0]) / TONE_HZ, float(np.abs(np.diff(ph)).max())


def adev(x, tau0, ms):
    """Overlapping Allan deviation of evenly spaced time error `x`."""
    out = []
    for m in ms:
        if len(x) < 3 * m + 1:
            break
        d = x[2 * m:] - 2 * x[m:-m] + x[:-2 * m]
        out.append((m * tau0, float(np.sqrt(np.mean(d * d) / 2) / (m * tau0))))
    return out


def mdev(x, tau0, ms):
    """Modified Allan deviation: adev of phases averaged over tau first,
    which tells white phase noise from a clock's own wander."""
    out = []
    for m in ms:
        if len(x) < 4 * m:
            break
        c = np.concatenate([[0.0], np.cumsum(x - x.mean())])
        a = (c[m:] - c[:-m]) / m
        d = a[2 * m:] - 2 * a[m:-m] + a[:-2 * m]
        out.append((m * tau0, float(np.sqrt(np.mean(d * d) / 2) / (m * tau0))))
    return out


def slope_ppm(t, x):
    return float(np.polyfit(t - t.mean(), x, 1)[0] * 1e6)


def envelope(t_dev, t_host, bins):
    """Board against host, ppm, from the earliest arrival in each bin.

    Returns (ppm, rms residual s, half-to-half difference ppm).
    """
    late = t_host - t_dev
    late = late - np.polyval(np.polyfit(t_dev, late, 1), t_dev)
    edges = np.array_split(np.arange(len(t_dev)), bins)
    at = np.array([i[np.argmin(late[i])] for i in edges])
    x, y = t_dev[at], (t_dev - t_host)[at]
    p = np.polyfit(x - x.mean(), y, 1)
    res = y - np.polyval(p, x - x.mean())
    h = len(at) // 2
    return (float(p[0] * 1e6), float(res.std()),
            slope_ppm(x[h:], y[h:]) - slope_ppm(x[:h], y[:h]))


def octaves(n):
    return [1 << i for i in range(int(np.log2(max(n // 3, 1))) + 1)]


def analyse_one(path):
    with np.load(path) as f:
        meta = json.loads(str(f["meta"]))
        d = {k: f[k] for k in f.files if k != "meta"}
    res = {"name": meta["name"], "taken_at": meta["taken_at"],
           "seconds": meta["seconds"], "control": meta["control"],
           "rc_dac": RC_DAC, "rc_adc": RC_ADC, "tone_hz": TONE_HZ,
           "chrony": [meta["chrony_before"], meta["chrony_after"]]}
    # field 8 of `chronyc -c tracking`: ppm the uncorrected clock runs fast of UTC
    raw_ppm = float(np.mean([float(c.split(",")[7]) for c in res["chrony"]]))
    res["host_raw_vs_utc_ppm"] = raw_ppm
    win = max(1.0, meta["seconds"] / 180)        # a long run's row stays small
    src = meta["source"]
    rcv = next(u for u in DUTS if u != src)
    res["source"], res["receiver"] = src, rcv
    for dut in DUTS:
        r = d[f"{dut}_rows"]
        r = r[r[:, 0] >= 40]                     # 0.2 s for the DAC to start
        note = meta[dut]["notes"]
        bad = note["crc_bad"] or note["lost"] or note["overrun_frames"]
        even = bool(np.all(np.diff(r[:, 0]) == 1))
        t = (r[:, 0] - r[0, 0]) * (2032 // NCH) * RC_ADC / TICK_HZ
        tp = d[f"{dut}_temps"]
        ppm, rms, halves = envelope(t, r[:, 3] - r[0, 3], max(10, int(t[-1] / 5)))
        res[dut] = {"build": meta[dut]["fields"].get("fw_repo_rev"),
                    "board_uid": (meta[dut]["ident"] or {}).get("uid"),
                    "notes": note, "clean": not bad and even,
                    "vs_utc_ppm": ppm + raw_ppm, "vs_host_ppm": ppm, "vs_host_rms_us": rms * 1e6,
                    "vs_host_halves_ppm": halves,
                    "temp_codes": [float(v) for v in tp[:, 1]]}
        # the two ends as (host s, device us mod 2^32, round trip s), so
        # segments chain into one figure over the whole night
        res[dut]["ping_vs_utc_ppm"], res[dut]["ping_ends"] = ping_rate(
            d[f"{dut}_pings"], max(10, int(t[-1] / 15)))
        if not even:
            continue
        if meta["control"] or dut == rcv:
            res[dut]["own_loop"] = tone(d[f"{dut}_a1"], win)
        if not meta["control"] and dut == rcv:
            res["source_minus_receiver"] = tone(d[f"{dut}_a0"], win)
    if not meta["control"]:
        res["vs_host_difference_ppm"] = (res[src]["vs_host_ppm"] -
                                         res[rcv]["vs_host_ppm"])
    return res


def tone(r, window_s=1.0):
    """Everything read from one tone: the clock difference and its spread."""
    r = r[r[:, 0] >= 12]                         # 0.2 s for the DAC to start
    z = r[:, 1] + 1j * r[:, 2]
    t, x, step = unwrap_x(r[:, 0], z)
    if np.abs(z).mean() < MIN_AMP or step > 0.1:
        raise SystemExit(f"no tone: amplitude {np.abs(z).mean():.0f} codes, "
                         f"phase step {step:.2f} cycles - check the wiring")
    tau0 = t[1] - t[0]
    fit = np.polyval(np.polyfit(t, x, 1), t)
    n = int(round(window_s / tau0))
    y = [slope_ppm(t[i:i + n], x[i:i + n]) for i in range(0, len(t) - n + 1, n)]
    ms = octaves(len(x))
    return {"ppm": slope_ppm(t, x), "amp_codes": float(np.abs(z).mean()),
            "amp_rel_sd": float(np.abs(z).std() / np.abs(z).mean()),
            "largest_phase_step_cycles": step,
            "off_line_ptp_ns": float(np.ptp(x - fit) * 1e9),
            "block_noise_ns": float(np.diff(x, 2).std() / np.sqrt(6) * 1e9),
            "y_window_s": window_s, "y_ppm": [round(v, 6) for v in y],
            "adev": adev(x, tau0, ms), "mdev": mdev(x, tau0, ms)}


def show(r):
    print(f"== {r['name']} {r['taken_at']} {r['seconds']:.0f} s"
          f"{' CONTROL, both on their own loop' if r['control'] else ''}")
    cols = []
    for d in DUTS:
        v = r[d]
        print(f"  {d}: vs UTC {v['vs_utc_ppm']:+.3f}, vs host raw {v['vs_host_ppm']:+.3f} ppm (halves differ "
              f"{v['vs_host_halves_ppm']:+.3f}, envelope rms {v['vs_host_rms_us']:.0f} us)"
              f"  temp {v['temp_codes']}  clean {v['clean']}")
        if "own_loop" in v:
            cols.append((f"{d} own", v["own_loop"]))
    if "source_minus_receiver" in r:
        cols.insert(0, (f"{r['source']}-{r['receiver']}", r["source_minus_receiver"]))
        print(f"  by host: {r['vs_host_difference_ppm']:+.3f} ppm")
    for name, v in cols:
        print(f"  {name:10s} {v['ppm']:+.6f} ppm  amp {v['amp_codes']:.0f}  off a line "
              f"{v['off_line_ptp_ns']:.1f} ns ptp  block noise {v['block_noise_ns']:.3f} ns  "
              f"{v['y_window_s']:.0f} s windows {min(v['y_ppm']):+.5f}..{max(v['y_ppm']):+.5f}")
    print("  tau s " + "".join(f"{n + ' adev/mdev ppb':>30s}" for n, _ in cols))
    for k, (tau, _) in enumerate(cols[0][1]["adev"] if cols else []):
        line = f"  {tau:8.3f}"
        for _, v in cols:
            m = dict(map(tuple, v["mdev"])).get(tau, float("nan"))
            a = v["adev"][k][1] if k < len(v["adev"]) else float("nan")
            line += f"{a * 1e9:17.4f} {m * 1e9:11.4f}"
        print(line)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "worker"):
        s = sub.add_parser(name)
        s.add_argument("--seconds", type=float, default=300)
        if name == "run":
            s.add_argument("--control", action="store_true")
            s.add_argument("--source", choices=DUTS, default="dut2")
            s.add_argument("--dir", required=True)
            s.add_argument("--name", required=True)
        else:
            s.add_argument("--out", required=True)
            s.add_argument("--plays-out", action="store_true")
    s = sub.add_parser("night")
    s.add_argument("--hours", type=float, required=True)
    s.add_argument("--seconds", type=float, default=1800)
    s.add_argument("--dir", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--name", default="n")
    s.add_argument("--source", choices=DUTS, default="dut2")
    s = sub.add_parser("analyse")
    s.add_argument("paths", nargs="+")
    s.add_argument("--out", help="append one JSON row a run")
    a = ap.parse_args()
    if a.cmd == "worker":
        return worker(a)
    if a.cmd == "run":
        return run(a)
    if a.cmd == "night":
        return night(a)
    for p in a.paths:
        r = analyse_one(p)
        show(r)
        if a.out:
            with open(a.out, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
