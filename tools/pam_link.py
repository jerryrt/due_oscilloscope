#!/usr/bin/env python3
"""A live PAM link between two Dues: PRBS out of one, decoded as it
arrives on the other.

    pam_link.py link --out DIR --pam 4 --rc-dac 57 --seconds 20 --tx-dut dut1 --rx-dut dut2
    pam_link.py sim  --pam 8 --rc-dac 57 --seconds 3       no boards

The transmitter plays PRBS-n as PAM levels (host/prbs.py) on DAC0,
looped from one period; the receiver streams A0 and hands each piece to
`host/pamlive.py`'s Receiver as it arrives, which recovers the clock,
trains on the PRBS once and from then on decides blind. The decided bits
go to a PRBS checker that synchronises itself, so the bit error rate is
the decoder's own, counted from symbols it was not told.

The capture is read on its own thread and only read there, as
measure.run_capture does: a reader that also decoded would stop draining
the port when the decoder ran long. The decoder runs on the main thread
behind a queue, and every status line says how far behind real time it
is; `Timing` says where a sample's delay went, from the receiving
board's frame stamp to its symbol's decision, and the transmitter's row
says how much its playback ring held. A frame sequence gap is counted and passed to the receiver as missing
samples, never closed up.

The link runs at 1.25 to 2 receiver samples a symbol (`pamlive.SPS_MIN`,
`SPS_MAX`), and a rate outside that is refused. The ADC RC is the even
one, 44 or 46, inside that range and sharing the smaller factor with the
DAC RC: the clock recovery reads where in the symbol each sample falls,
and with a large common factor the samples visit only a few places.
"""
import argparse
import json
import math
import os
import queue
import struct
import subprocess
import sys
import threading
import time
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("host", "tools"):
    sys.path.insert(0, os.path.join(ROOT, sub))
import etspattern  # noqa: E402
import measure  # noqa: E402
import pacing  # noqa: E402
import pamlive  # noqa: E402
import prbs  # noqa: E402
import provenance  # noqa: E402
import rt  # noqa: E402
import transport  # noqa: E402

#: Rows written before PAM8 carry "pam4-link/1"; the layout is the same.
SCHEMA = "pam-link/1"
TC_HZ = 45_000_000
#: Seconds the transmitter plays before the receiver starts.
LEAD_S = 6.0
#: Seconds it keeps playing after the receiver should be done.
TX_MARGIN_S = 10.0
HUNG_S = 120.0


def pick_rc_adc(rc_dac):
    """The even receiver RC, 44 preferred, sharing least with `rc_dac`,
    of those that keep the receiver's samples a symbol in range."""
    ok = [r for r in (44, 46) if pamlive.sps_ok(rc_dac, r)]
    if not ok:
        raise SystemExit(
            f"DAC RC {rc_dac}: no receiver RC gives {pamlive.SPS_MIN} to "
            f"{pamlive.SPS_MAX} samples a symbol; DAC RC "
            f"{math.ceil(44 * pamlive.SPS_MIN)} to {int(46 * pamlive.SPS_MAX)} does")
    return min(ok, key=lambda r: (math.gcd(r, rc_dac), r))


def wave(prbs_n, swing_mv, pam):
    """One period of PRBS-n as PAM levels, DAC0 playback bytes."""
    lv = np.array(etspattern.level_codes(pam, swing_mv), np.uint16)
    return (lv[prbs.symbols(prbs_n, pam)] & 0x0FFF).astype("<u2").tobytes()


class Frames:
    """Device frames out of a byte stream, as they complete.

    `feed(bytes)` returns (A0 codes, global sample number of each) for
    the frames it completed. The sample number comes from the frame's
    sequence number, so lost frames leave a hole. Only a one-channel A0
    stream is accepted.
    """

    def __init__(self):
        self.buf = bytearray()
        self.first_seq = None
        self.last_seq = None
        self.frames = self.crc_bad = self.gaps = self.lost = 0
        self.overrun_frames = 0
        self.rate_hz = None
        self.stamps = []                # (first sample, device us) per frame

    def feed(self, data):
        self.buf += data
        out_y, out_k = [], []
        pos = 0
        while True:
            i = self.buf.find(measure.MAGIC, pos)
            if i < 0 or len(self.buf) - i < measure.FRAME_BYTES:
                pos = i if i >= 0 else max(0, len(self.buf) - 3)
                break
            hdr = bytes(self.buf[i:i + measure.HDR_LEN])
            (_m, _ver, flags, chmask, seq, rate, ts, _ov, _c,
             crc) = struct.unpack(measure.HDR_FMT, hdr)
            if zlib.crc32(hdr[:-4]) & 0xFFFFFFFF != crc:
                self.crc_bad += 1
                pos = i + 4
                continue
            body = np.frombuffer(bytes(self.buf[i + measure.HDR_LEN:
                                                i + measure.FRAME_BYTES]), "<u2")
            pos = i + measure.FRAME_BYTES
            if bin(chmask).count("1") != 1 or not np.all(
                    (body >> 12) == measure.CH_A0):
                raise SystemExit("the receiver's stream is not A0 alone")
            if self.first_seq is None:
                self.first_seq = seq
                self.rate_hz = rate
            elif seq != self.last_seq + 1:
                self.gaps += 1
                self.lost += (seq - self.last_seq - 1) & 0xFFFFFFFF
            self.last_seq = seq
            self.frames += 1
            if flags & measure.FLAG_OVERRUN:
                self.overrun_frames += 1
            k0 = ((seq - self.first_seq) & 0xFFFFFFFF) * measure.FRAME_SAMPLES
            self.stamps.append((k0, ts))
            out_y.append(body & 0x0FFF)
            out_k.append(np.arange(k0, k0 + len(body), dtype=np.int64))
        del self.buf[:pos]
        if not out_y:
            return None
        return np.concatenate(out_y), np.concatenate(out_k)


class Session:
    """Receiver plus checker, with the bookkeeping of one live run."""

    def __init__(self, rc_dac, rc_adc, prbs_n, pam=4):
        self.pam = pam
        self.rx = pamlive.Receiver(rc_dac, rc_adc, prbs_n, pam)
        self.chk = prbs.Checker(prbs_n)
        self.symbols = 0
        self.busy_s = 0.0
        self.samples = 0
        self.live_s = 0.0
        self.live_samples = 0

    def feed(self, y, k):
        live = self.rx.stage == "run"
        t = time.perf_counter()
        r = self.rx.feed(y, k)
        self._take(r)
        dt = time.perf_counter() - t
        self.busy_s += dt
        self.samples += len(y)
        if live:                            # deciding, the bootstrap behind it
            self.live_s += dt
            self.live_samples += len(y)
        return r

    def finish(self):
        self._take(self.rx.finish())
        self.chk.flush()

    def _take(self, r):
        if r is None or self.rx.trained_from is None:
            return
        s0, lev = r
        keep = np.arange(s0, s0 + len(lev)) >= self.rx.trained_from
        self.symbols += int(keep.sum())
        self.chk.feed(prbs.to_bits(lev[keep], self.pam))

    def status(self):
        rx, c = self.rx, self.chk
        ppm = (rx.rate / rx.rc_adc - 1) * 1e6 if rx.stage != "acquire" else None
        err = rx.log[-1][1] if rx.log else None
        return {"stage": rx.stage, "symbols": self.symbols, "checked": c.checked,
                "errors": c.errors, "ber": c.ber, "losses": c.losses,
                "locked": c.locked, "clock_ppm": ppm, "loop_err_ticks": err,
                "us_per_sample": (self.busy_s / self.samples * 1e6
                                  if self.samples else None),
                "us_per_sample_live": (self.live_s / self.live_samples * 1e6
                                       if self.live_samples else None)}


class Timing:
    """Where a sample's delay goes, from the board to its decision.

    Per frame: the device's microsecond stamp, taken as the frame is
    queued for USB (its last sample is then one sample old), the host
    time its read arrived, and the time the decoder started on that read;
    per decoder call, when it returned and the first sample it still
    holds undecided. The host and device clocks are tied by the fastest
    frames: the lower envelope of arrival minus stamp, so `usb` is the
    delay beyond the fastest frame's, and the fastest frame's own - the
    transfer itself - is not in it.
    """

    def __init__(self, rate_hz):
        self.rate = float(rate_hz)
        self.frames = []                # (k0, stamp_s, t_in, t_start)
        self.feeds = []                 # (t_done, first undecided k)

    def summary(self):
        if len(self.frames) < 200 or not self.feeds:
            return None
        f = np.array(self.frames, float)
        k0, stamp, t_in, t_start = f.T
        d = t_in - stamp
        parts = np.array_split(np.arange(len(d)), 20)
        mid = np.array([stamp[p].mean() for p in parts])
        low = np.array([d[p].min() for p in parts])
        usb = d - np.polyval(np.polyfit(mid, low, 1), stamp)
        done, upto = np.array(self.feeds, float).T
        n = measure.FRAME_SAMPLES
        q = lambda x: {"p50": float(np.nanpercentile(x, 50) * 1e3),
                       "p99": float(np.nanpercentile(x, 99) * 1e3)}

        def decided(k):                     # when the call deciding k returned
            i = np.searchsorted(upto, k, side="right")
            return np.where(i < len(done), done[np.minimum(i, len(done) - 1)], np.nan)

        first = decided(k0) - t_start       # in the read that brought it
        last = decided(k0 + n - 1) - t_start
        fill = (n - 1) / self.rate
        wire = usb + (t_start - t_in)
        ok = np.isfinite(first) & np.isfinite(last)
        return {"frames": int(ok.sum()),
                "fill_ms": {"first_sample": fill * 1e3, "mean": fill / 2 * 1e3},
                "usb_beyond_fastest_ms": q(usb[ok]),
                "queue_ms": q((t_start - t_in)[ok]),
                "decode_ms": q(first[ok]),
                "straddle_wait_ms": q((last - first)[ok]),
                "first_sample_total_ms": q((fill + wire + first)[ok]),
                "mean_sample_total_ms": q((fill / 2 + wire + first)[ok])}


def _line(t, st, behind_s):
    ber = "-" if st["ber"] is None else f"{st['ber']:.2e}"
    ppm = "-" if st["clock_ppm"] is None else f"{st['clock_ppm']:+.3f}"
    err = "-" if st["loop_err_ticks"] is None else f"{st['loop_err_ticks']:+.2f}"
    us = "-" if st["us_per_sample"] is None else f"{st['us_per_sample']:.2f}"
    return (f"t={t:5.1f}s {st['stage']:7s} bits={st['checked']:>10d} "
            f"err={st['errors']:<7d} ber={ber:>8s} lost_lock={st['losses']} "
            f"clock={ppm}ppm loop={err}t {us}us/sa behind={behind_s:.2f}s")


def run_rx(a, board):
    """Stream A0 for `a.seconds` and decode it as it arrives."""
    rc_adc = a.rc_adc or pick_rc_adc(a.rc_dac)
    board.require_clock()
    board.poll_console()
    fd = board.open_native()
    try:
        fd.flush_input()
    except OSError:
        pass
    measure.drain_until_quiet(fd, quiet=pacing.SILENCE, cap=pacing.QUICK,
                              name="pam_rx_start")
    q = queue.Queue()
    stop = threading.Event()
    notes = {}

    def reader():
        notes["rt"] = rt.promote(period_ms=5.0, computation_ms=0.5,
                                 constraint_ms=2.5)
        while not stop.is_set():
            r = transport.wait_any([fd], pacing.POLL)
            if fd in r:
                try:
                    chunk = fd.read(262144)
                except OSError:
                    continue
                if chunk:
                    q.put((time.perf_counter(), chunk))

    th = threading.Thread(target=reader, daemon=True)
    th.start()
    board.cmd("=%d,1a" % measure.hz_for(rc_adc))
    frames = Frames()
    sess = Session(a.rc_dac, rc_adc, a.prbs, a.pam)
    t0 = time.perf_counter()
    next_line = t0 + 1.0
    behind = behind_max = 0.0
    err = None
    run_t0 = caught = None
    timing = Timing(TC_HZ / rc_adc)
    try:
        while time.perf_counter() - t0 < a.seconds or not q.empty():
            if time.perf_counter() - t0 >= a.seconds and not stop.is_set():
                stop.set()
                board.cmd("0")
            try:
                t_in, chunk = q.get(timeout=0.2)
            except queue.Empty:
                if stop.is_set():
                    break
                continue
            t_start = time.perf_counter()
            got = frames.feed(chunk)
            live = caught is not None
            if live and timing is not None:
                for k0, ts in frames.stamps:
                    timing.frames.append((k0, ts * 1e-6, t_in, t_start))
            frames.stamps.clear()
            if got is not None and err is None:
                try:
                    sess.feed(*got)
                except pamlive.LinkError as e:
                    err = str(e)
                if live:
                    rx = sess.rx
                    held = rx.win if rx.win.n else rx.stage_buf
                    timing.feeds.append((time.perf_counter(), int(held.k[0])
                                         if held.n else int(got[1][-1]) + 1))
                if sess.rx.stage == "run":
                    now = time.perf_counter()
                    if run_t0 is None:
                        run_t0 = now
                    if caught is None and q.empty():
                        # training decided its whole window at once and
                        # the reads queued behind it; from here it is live
                        caught = now - run_t0
            behind = time.perf_counter() - t_in
            behind_max = max(behind_max, behind)
            if time.perf_counter() >= next_line:
                next_line += 1.0
                print(_line(time.perf_counter() - t0, sess.status(), behind),
                      file=sys.stderr, flush=True)
    finally:
        stop.set()
        th.join(timeout=2)
        board.cmd("0")
        measure.drain_until_quiet(fd, quiet=pacing.SILENCE, cap=pacing.LISTEN,
                                  name="pam_rx_stop")
        board.close_native(fd)
    if err is None:
        sess.finish()
    st = sess.status()
    print(_line(time.perf_counter() - t0, st, behind), file=sys.stderr, flush=True)
    ident = measure.parse_identity(board.ask("v", secs=1.5)) or {}
    if a.eye and len(sess.rx.eye_t):
        np.savez_compressed(a.eye, t=sess.rx.eye_t, y=sess.rx.eye_y,
                            levels=sess.rx.levels if sess.rx.levels is not None
                            else np.zeros(0))
    return {"role": "rx", "rc_adc": rc_adc, "error": err, "status": st,
            "block": pamlive.BLOCK, "caught_up_s": caught,
            "delay": timing.summary(),
            "receiver": sess.rx.report, "trained_from": sess.rx.trained_from,
            "frames": frames.frames, "seq_gaps": frames.gaps,
            "frames_lost": frames.lost, "crc_bad": frames.crc_bad,
            "overrun_frames": frames.overrun_frames,
            "declared_rate_hz": frames.rate_hz,
            "behind_max_s": behind_max, "rt": notes.get("rt"),
            "board_uid": ident.get("uid"), "build": ident.get("build"),
            "fields": provenance.run_fields(board=board)}


def run_tx(a, board):
    res = measure.run_loop(board, dac_sps=measure.hz_for(a.rc_dac),
                           adc_hz=measure.hz_for(45), channels=1,
                           seconds=a.seconds, wave=wave(a.prbs, a.swing_mv, a.pam))
    ident = measure.parse_identity(board.ask("v", secs=1.5)) or {}
    try:                                # the ring as the device saw it
        h = measure.occupancy(board)
        b = np.array(h.buckets or [0], float)
        occ = float((b * np.arange(len(b))).sum() / b.sum()) if b.sum() else None
    except Exception as e:              # a readout is not worth the row
        occ = f"unread: {e}"

    return {"role": "tx", "underruns": res.play.underruns,
            "occ_mean_bufs": occ, "occ_min_bufs": res.play.occ_min,
            "feed_lead_bytes": measure.Feeder.LEAD,
            "refused": bool(res.refused), "via": res.play.via,
            "host_tx_bytes": res.host_tx_bytes,
            "play_bytes_in": res.play.bytes_in,
            "board_uid": ident.get("uid"), "build": ident.get("build"),
            "fields": provenance.run_fields(board=board)}


def _last_row(text):
    rows = [json.loads(x) for x in text.splitlines() if x.startswith("{")]
    return rows[-1] if rows else None


def cmd_link(a):
    me = os.path.abspath(__file__)
    common = ["--rc-dac", str(a.rc_dac), "--prbs", str(a.prbs), "--pam", str(a.pam),
              "--swing-mv", str(a.swing_mv), "--block", str(a.block)]
    if a.rc_adc:
        common += ["--rc-adc", str(a.rc_adc)]
    tx_s = LEAD_S + a.seconds + 8 + TX_MARGIN_S
    tx = subprocess.Popen([sys.executable, me, "tx", *common, "--seconds",
                           str(tx_s)], env=dict(os.environ, DUE_DUT=a.tx_dut),
                          stdout=subprocess.PIPE, text=True)
    time.sleep(LEAD_S)
    baud = TC_HZ / a.rc_dac
    name = f"live_{a.tx_dut}-{a.rx_dut}_pam{a.pam}_{baud / 1e3:.0f}k_prbs{a.prbs}"
    os.makedirs(a.out, exist_ok=True)
    eye_path = os.path.join(a.out, name + "_eye.npz")
    rx = subprocess.run([sys.executable, me, "rx", *common, "--seconds",
                         str(a.seconds), "--eye", eye_path],
                        env=dict(os.environ, DUE_DUT=a.rx_dut),
                        stdout=subprocess.PIPE, text=True,
                        timeout=a.seconds + HUNG_S)
    tx_out, _ = tx.communicate(timeout=tx_s + HUNG_S)
    txr, rxr = _last_row(tx_out), _last_row(rx.stdout)
    if txr is None or rxr is None:
        raise SystemExit(f"no row from {'tx' if txr is None else 'rx'}")
    bad = []
    if txr["underruns"] or txr["refused"]:
        bad.append(f"tx underruns {txr['underruns']}, refused {txr['refused']}")
    if rxr["seq_gaps"] or rxr["crc_bad"] or rxr["overrun_frames"]:
        bad.append(f"rx gaps {rxr['seq_gaps']}, crc {rxr['crc_bad']}, "
                   f"overrun frames {rxr['overrun_frames']}")
    st = rxr["status"]
    row = {"schema": SCHEMA, "what": "live", "name": name,
           "eye": os.path.basename(eye_path) if os.path.exists(eye_path) else None, "link": f"{a.tx_dut} DAC0 -> {a.rx_dut} A0",
           "tx_dut": a.tx_dut, "rx_dut": a.rx_dut, "probe": a.probe,
           "pam": a.pam, "prbs": a.prbs, "rc_dac": a.rc_dac, "rc_adc": rxr["rc_adc"],
           "symbol_hz": baud, "raw_bps": prbs.bits_per_symbol(a.pam) * baud, "swing_mv": a.swing_mv,
           "seconds": a.seconds, "decoder": "host/pamlive.py",
           "sps": a.rc_dac / rxr["rc_adc"], "block": rxr.get("block"),
           "result": {k: st[k] for k in ("symbols", "checked", "errors", "ber",
                                         "losses", "locked")},
           "error": rxr["error"], "not_usable": bad,
           "realtime": {"us_per_sample": st["us_per_sample"],
                        "us_per_sample_live": st["us_per_sample_live"],
                        "caught_up_s": rxr.get("caught_up_s"),
                        "budget_us_per_sample": rxr["rc_adc"] / 45,
                        "behind_max_s": rxr["behind_max_s"], "rt": rxr["rt"]},
           "receiver": rxr["receiver"], "clock_ppm_end": st["clock_ppm"],
           "stream": {k: rxr[k] for k in ("frames", "seq_gaps", "frames_lost",
                                          "crc_bad", "overrun_frames",
                                          "declared_rate_hz")},
           "tx": {k: txr.get(k) for k in ("board_uid", "build", "underruns",
                                          "host_tx_bytes", "play_bytes_in",
                                          "occ_mean_bufs", "occ_min_bufs",
                                          "feed_lead_bytes")},
           "delay": rxr.get("delay"),
           "tx_fields": txr["fields"], "via": sorted({txr["via"], "control"} - {None}),
           **rxr["fields"]}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "rows.jsonl"), "a", encoding="utf-8",
              newline="\n") as f:
        f.write(json.dumps(row, default=str) + "\n")
    print(json.dumps({k: row[k] for k in ("link", "symbol_hz", "rc_adc", "result",
                                          "error", "not_usable", "realtime",
                                          "clock_ppm_end", "delay", "tx")},
                     default=str))


def synthetic(rc_dac, rc_adc, seconds, prbs_n, ppm=-3.6, bow=40.0, tau=12.0,
              noise=1.9, seed=1, pam=4, slew=None):
    """A second board's PRBS-n as PAM levels, as A0 would read it: its clock `ppm` off
    and bowing by `bow` ticks over the run, an edge settling with `tau`
    ticks, Gaussian noise in codes. With `slew` (codes a tick) the edge
    is instead a ramp at that rate, the board's shape: about 160 codes a
    tick on a full-scale rise, settled in under ten ticks."""
    n = int(seconds * TC_HZ / rc_adc)
    sym = prbs.symbols(prbs_n, pam)
    lv = np.array(etspattern.level_codes(pam, 1500), float)[sym]
    x = np.arange(n) * float(rc_adc)
    u = x / x[-1]
    t = x / (1 + ppm * 1e-6) + 777_777.3 + bow * 4 * u * (1 - u)
    s = np.floor(t / rc_dac).astype(np.int64)
    f = t - s * rc_dac
    cur, prev = lv[s % len(sym)], lv[(s - 1) % len(sym)]
    if slew:
        y = prev + (cur - prev) * np.clip(f * slew / np.maximum(np.abs(cur - prev), 1), 0, 1)
    else:
        y = cur + (prev - cur) * np.exp(-f / tau)
    y = y + np.random.default_rng(seed).normal(0, noise, n)
    return np.clip(np.rint(y), 0, 4095).astype(np.uint16)


def cmd_sim(a):
    rc_adc = a.rc_adc or pick_rc_adc(a.rc_dac)
    y = synthetic(a.rc_dac, rc_adc, a.seconds, a.prbs, ppm=a.ppm, pam=a.pam,
                  slew=a.slew)
    sess = Session(a.rc_dac, rc_adc, a.prbs, a.pam)
    step = measure.FRAME_SAMPLES * 32
    for i in range(0, len(y), step):
        sess.feed(y[i:i + step], np.arange(i, min(i + step, len(y))))
    sess.finish()
    st = sess.status()
    print(_line(a.seconds, st, 0.0), file=sys.stderr)
    print(json.dumps({"rc_dac": a.rc_dac, "rc_adc": rc_adc, **st,
                      "receiver": sess.rx.report}, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("link", "tx", "rx", "sim"))
    ap.add_argument("--out")
    ap.add_argument("--pam", type=int, default=4, choices=(2, 4, 8, 16, 32, 64))
    ap.add_argument("--rc-dac", type=int, default=57)
    ap.add_argument("--rc-adc", type=int, default=None,
                    help="receiver RC; default the even one sharing least")
    ap.add_argument("--prbs", type=int, default=15, choices=sorted(prbs.TAPS))
    ap.add_argument("--swing-mv", type=float, default=1500.0)
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--tx-dut", default="dut1")
    ap.add_argument("--rx-dut", default="dut2")
    ap.add_argument("--probe", default="unstated")
    ap.add_argument("--ppm", type=float, default=-3.6, help="`sim`: clock offset")
    ap.add_argument("--eye", help="`rx`: where to save the receiver's eye (.npz)")
    ap.add_argument("--block", type=int, default=pamlive.BLOCK,
                    help="receiver samples a decision waits for (pamlive.BLOCK)")
    ap.add_argument("--slew", type=float, default=None,
                    help="`sim`: a ramp edge at this many codes a tick")
    a = ap.parse_args(argv)
    pamlive.BLOCK = a.block
    if a.prbs > 23:
        ap.error("PRBS-31 is too long to loop from one period")
    if a.what == "link":
        if not a.out:
            ap.error("--out is required")
        if a.tx_dut == a.rx_dut:
            ap.error("--tx-dut and --rx-dut name one board")
        return cmd_link(a)
    if a.what == "sim":
        return cmd_sim(a)
    board = measure.Board()
    try:
        row = (run_tx if a.what == "tx" else run_rx)(a, board)
    finally:
        board.cmd("0")
        board.close()
    print(json.dumps(row, default=str), flush=True)


if __name__ == "__main__":
    main()
