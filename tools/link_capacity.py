#!/usr/bin/env python3
"""How many bits per second cross a DAC -> ADC wire, on one Due or two.

    link_capacity.py phase   --out DIR [--starts 10]
    link_capacity.py channel --out DIR
    link_capacity.py point   --out DIR --pam 4 8 --rc-dac 45 --swing-mv 1500
    link_capacity.py point   ... --seconds 60 --runs 2 --no-eye      the long run
    link_capacity.py point   ... --dac 1 --rc-adc 90 --rc-dac 180   DAC1 -> A1
    link_capacity.py cross   --out DIR --pam 4 8 --rc-dac 90 --tx-dut dut1 --rx-dut dut2

The host plays a random symbol sequence on a DAC, captures an ADC pin and
decodes afterwards: this is not a live link.

ONE BOARD (`point`, `channel`, `phase`). Both converters run from one
clock, so with the ADC at RC 45 a DAC RC of 45, 90 or 180 gives 1, 2 or 4
real-time samples per symbol, each at a fixed place in its symbol. DAC1
-> A1 needs two channels converted per trigger (A1 is not selectable
alone), so its ADC RC is at least 86: `--dac 1 --rc-adc 90`.

TWO BOARDS (`cross`). One board plays DAC0 and the other captures the A0
it is wired to, one process each, pinned by DUE_DUT. The two timers have
separate crystals, a few ppm apart and wandering, so a symbol does not sit
at a fixed sample index: at 1 Msym/s 3 ppm slips a whole symbol every
0.3 s. `host/etsperiod.py` fits the pattern time of every sample from the
samples themselves, the capture is interpolated (windowed sinc) onto the
source's own symbol grid at four points per symbol, each point the real
sample nearest it, and from there the decode is the one-board decode. The receiver's
ADC RC is even (44 by default) so no conversion is snapped a tick late,
and it need not divide the DAC RC because the grid is the source's.

The equalizer trains on the first quarter of the sequence and is scored
on the other three quarters, so a test symbol is never a training symbol.

The eye is a second capture of the same sequence in equivalent time (ADC
RC 47, coprime with the period): real samples joined per level change,
nothing averaged. The decode uses only the real-time captures.

Rows go to DIR/rows.jsonl and the arrays behind each diagram to
DIR/<name>.npz, which tools/link_capacity_plot.py draws.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("host", "tools"):
    sys.path.insert(0, os.path.join(ROOT, sub))
import eqtime  # noqa: E402
import etsperiod  # noqa: E402
import etspattern  # noqa: E402
import measure  # noqa: E402
import provenance  # noqa: E402

SCHEMA = "link-capacity/1"
TC_HZ = 45_000_000
RC_ADC = 45                       # 1,000,000 samples a second, A0 alone
RC_EYE = 47                       # coprime with 65536 * 45, 90 and 180
RC_RX = 44                        # a second board's capture: even, 1.02 Msps
RC_RX_EYE = 46                    # its eye: even, so no conversion is snapped
PERIOD = 65536                    # symbols in the repeating sequence
TRAIN = PERIOD // 4               # symbols of each period the fit may see
SPAN = 8                          # equalizer reach, symbols either side
HEAD_S = 0.08                     # start-up left out of every capture
TAIL = 2000
METHODS = ("none", "linear", "nonlinear")
#: The instrument that read the playback counters of every capture since
#: the last saved row: a row of counters without it is unattributable.
_VIA = set()


def sequence(pam, seed=1):
    """Level index of every symbol in one period."""
    return np.random.default_rng(seed + pam).integers(0, pam, PERIOD)


def wave_of(codes, dac=0):
    """The playback buffer, every sample tagged for `dac`, little endian."""
    return ((np.asarray(codes, np.uint16) & 0x0FFF) | (dac << 12)
            ).astype("<u2").tobytes()


def align(y, codes, sps):
    """The offset k with y[k + s*sps] belonging to symbol s mod PERIOD."""
    n = PERIOD * sps
    if len(y) < n:
        raise ValueError("capture shorter than one period")
    t = np.repeat(np.asarray(codes, float), sps)
    seg = np.asarray(y[:n], float)
    c = np.fft.irfft(np.fft.rfft(seg - seg.mean())
                     * np.conj(np.fft.rfft(t - t.mean())), n)
    k = int(np.argmax(c))
    score = c[k] / (n * seg.std() * t.std())
    if score < 0.5:
        raise ValueError(f"pattern not found (correlation {score:.2f})")
    return k


def features(y, base, sps, method):
    """Rows of equalizer inputs for the symbols starting at `base`."""
    offs = np.arange(-SPAN * sps, (SPAN + 1) * sps)
    lin = y[base[:, None] + offs]
    cols = [np.ones((len(base), 1)), lin]
    if method == "nonlinear":
        near = y[base[:, None] + np.arange(-2, 3) * sps + sps // 2]
        i, j = np.triu_indices(near.shape[1])
        cols.append(near[:, i] * near[:, j])
        cols.append(near ** 3)
    return np.hstack(cols)


def split(nsym):
    """(training symbol numbers, scored symbol numbers) of a capture."""
    s = np.arange(SPAN, nsym - SPAN - 1)
    train = (s % PERIOD) < TRAIN
    return s[train], s[~train]


def popcounts(pam):
    """bit errors[sent, decided] with Gray-coded levels."""
    g = np.arange(pam) ^ (np.arange(pam) >> 1)
    x = g[:, None] ^ g[None, :]
    return sum((x >> b) & 1 for b in range(12))


def decode(captures, seq, levels, sps, rows=120_000):
    """Fit on training symbols of all captures, score on the rest.

    `captures` are aligned arrays: element s*sps starts symbol s. Returns
    per method the error counts and the histogram of the slicer input.
    """
    pam = len(levels)
    x = (np.asarray(levels, float) - 2048) / 2048
    step = (x[-1] - x[0]) / (pam - 1)
    pc = popcounts(pam)
    ys = [(np.asarray(c, float) - 2048) / 2048 for c in captures]
    parts = [split(len(y) // sps) for y in ys]
    out = {}
    edges = np.linspace(x[0] - step, x[-1] + step, 1201)
    per = rows // len(ys)
    for method in METHODS:
        if method == "none":
            best = None
            for d in range(-sps, 2 * sps):
                a = np.concatenate([y[tr[:per] * sps + d]
                                    for y, (tr, _) in zip(ys, parts)])
                t = np.concatenate([x[seq[tr[:per] % PERIOD]]
                                    for tr, _ in parts])
                m = np.vstack([np.ones_like(a), a]).T
                w = np.linalg.lstsq(m, t, rcond=None)[0]
                e = np.mean((m @ w - t) ** 2)
                if best is None or e < best[0]:
                    best = (e, d, w)
            _, d, w = best

            def estimate(y, s):
                return w[0] + w[1] * y[s * sps + d]
        else:
            a = np.vstack([features(y, tr[:per] * sps, sps, method)
                           for y, (tr, _) in zip(ys, parts)])
            t = np.concatenate([x[seq[tr[:per] % PERIOD]] for tr, _ in parts])
            w = np.linalg.lstsq(a, t, rcond=None)[0]

            def estimate(y, s, w=w, method=method):
                return features(y, s * sps, sps, method) @ w
        n = sym_err = bit_err = 0
        hist = np.zeros(len(edges) - 1, np.int64)
        sq = 0.0
        for y, (_, test) in zip(ys, parts):
            for at in range(0, len(test), 100_000):
                s = test[at:at + 100_000]
                est = estimate(y, s)
                sent = seq[s % PERIOD]
                got = np.clip(np.rint((est - x[0]) / step), 0,
                              pam - 1).astype(int)
                n += len(s)
                sym_err += int((got != sent).sum())
                bit_err += int(pc[sent, got].sum())
                sq += float(((est - x[sent]) ** 2).sum())
                hist += np.histogram(est, edges)[0]
        bits = n * int(np.log2(pam))
        out[method] = {
            "symbols": n, "symbol_errors": sym_err, "bits": bits,
            "bit_errors": bit_err, "ber": bit_err / bits,
            "error_rms_steps": float(np.sqrt(sq / n) / step),
            "hist": hist,
            "edges_codes": edges * 2048 + 2048,
        }
    return out


def decode_runs(captures, seq, levels, sps):
    """decode() on each run alone, the counts summed over runs.

    A run's sampling phase within the symbol is its own unless something
    holds it: on one board with A0 alone it repeats run to run (`phase`
    reads the main tap at 0.986 every start), but with two channels it
    moves at every start, and across two boards nothing holds it at all.
    One slicer offset and one equalizer fitted to runs at different
    phases fit none of them, so each run is fitted and scored by itself.
    `runs` in each method lists every run's own error rate.
    """
    out = {}
    for c in captures:
        for m, r in decode([c], seq, levels, sps).items():
            o = out.setdefault(m, {"symbols": 0, "symbol_errors": 0, "bits": 0,
                                   "bit_errors": 0, "sq": 0.0, "runs": [],
                                   "hist": 0, "edges_codes": r["edges_codes"]})
            for k in ("symbols", "symbol_errors", "bits", "bit_errors"):
                o[k] += r[k]
            o["sq"] += r["error_rms_steps"] ** 2 * r["symbols"]
            o["hist"] = o["hist"] + r["hist"]
            o["runs"].append({"ber": r["ber"],
                              "error_rms_steps": r["error_rms_steps"]})
    for o in out.values():
        o["ber"] = o["bit_errors"] / o["bits"]
        o["error_rms_steps"] = float(np.sqrt(o.pop("sq") / o["symbols"]))
    return out


def net_rate(raw_bps, ber):
    """Raw rate less the overhead an ideal code needs at this error rate."""
    if ber <= 0:
        return raw_bps
    if ber >= 0.5:
        return 0.0
    h = -ber * np.log2(ber) - (1 - ber) * np.log2(1 - ber)
    return raw_bps * (1 - h)


def _fold(v, when, total):
    """(mean about the overall mean per tick, spread of the samples about it)."""
    n = np.bincount(when, minlength=total)
    mean = np.bincount(when, weights=v - v.mean(), minlength=total)
    mean[n > 0] /= n[n > 0]
    return mean, float(np.sum((v - v.mean() - mean[when]) ** 2))


def eye(vals, codes, rc_dac, rc_adc=RC_EYE, pairs=300, seed=0, when=None):
    """Edge traces from an equivalent-time capture, nothing averaged.

    The capture is placed on the sequence, so every sample has a symbol
    and a time from that symbol's start. Samples that share a (previous
    level, level) pair lie on one trajectory; each returned trace is all
    of one pair's samples in time order, over +-half a symbol around the
    change. Times are 22.2 ns ticks. At most `pairs` pairs, drawn at
    random.

    `when`, if given, is each sample's tick in the pattern as measured (a
    second board's clock, from `track`), and replaces the one-clock time
    base and its parity search.

    Returns (tick, code, trace number), flat arrays.
    """
    v = np.asarray(vals, float)
    codes = np.asarray(codes, float)
    total = PERIOD * rc_dac
    if when is not None:
        t = np.asarray(when, np.int64) % total
        fold = _fold(v, t, total)[0]
    else:
        # A conversion starts on the ADC clock, every second timer tick, so
        # a trigger on an odd tick is sampled one tick late. Which samples
        # those are depends on the unknown starting parity: take the one
        # under which samples of one instant agree.
        best = None
        for parity in (0, 1):
            w = np.arange(len(v), dtype=np.int64) * rc_adc
            w = (w + ((w + parity) & 1)) % total
            mean, spread = _fold(v, w, total)
            if best is None or spread < best[0]:
                best = (spread, mean, w)
        _, fold, t = best
    tmpl = np.repeat(codes - codes.mean(), rc_dac)
    c = np.fft.irfft(np.fft.rfft(fold) * np.conj(np.fft.rfft(tmpl)), total)
    pos = (t - int(np.argmax(c)) + rc_dac // 2) % total
    sym, tick = pos // rc_dac, pos % rc_dac - rc_dac // 2
    level = np.unique(codes, return_inverse=True)[1]
    pair = level[(sym - 1) % PERIOD] * (level.max() + 1) + level[sym]
    have = np.unique(pair)
    if len(have) > pairs:
        have = np.random.default_rng(seed).choice(have, pairs, replace=False)
    keep = np.isin(pair, have)
    pair, tick, v = pair[keep], tick[keep], v[keep]
    # one sample per (pair, tick): a real one, the first captured
    _, first = np.unique(pair * rc_dac + tick + rc_dac // 2,
                         return_index=True)
    return (tick[first].astype(np.int16), v[first].astype(np.uint16),
            np.unique(pair[first], return_inverse=True)[1].astype(np.int32))


# ---------------------------------------------------------------------
# the channel itself
# ---------------------------------------------------------------------

def channel_estimate(captures, codes, fs, pre=32, post=96):
    """Linear response, noise and distortion from one repeated sequence.

    `captures` are aligned at one sample per symbol. Noise is what
    differs between repeats; distortion is what the repeats agree on and
    a (pre + post)-tap linear filter cannot produce.
    """
    reps = []
    for c in captures:
        m = len(c) // PERIOD
        reps.append(np.asarray(c[:m * PERIOD], float).reshape(m, PERIOD))
    y = np.vstack(reps)
    if len(y) < 4:
        raise ValueError("need at least four repeats")
    mean = y.mean(axis=0)
    x = np.asarray(codes, float) - np.mean(codes)
    a = np.vstack([np.roll(x, k) for k in range(-pre, post)]
                  + [np.ones(PERIOD)]).T
    w = np.linalg.lstsq(a, mean, rcond=None)[0]
    resid = mean - a @ w
    h = np.zeros(PERIOD)
    h[np.arange(-pre, post)] = w[:-1]
    H = np.fft.rfft(h)

    def psd(z):
        return np.abs(np.fft.rfft(z, axis=-1)) ** 2 / PERIOD

    nrep = len(y)
    noise = psd(y - mean).mean(axis=0) * nrep / (nrep - 1)
    dist = psd(resid)
    box = np.ones(129) / 129

    def smooth(p):
        return np.convolve(np.pad(p, 64, mode="reflect"), box, mode="valid")

    noise, dist = smooth(noise), smooth(dist)
    sig = np.abs(H) ** 2 * x.var()
    f = np.fft.rfftfreq(PERIOD, 1 / fs)

    def capacity(floor):
        # bits per second of a real Gaussian channel over 0..fs/2
        return float(fs * np.mean(0.5 * np.log2(1 + sig[1:] / floor[1:])))

    return {"f_hz": f, "gain_db": 20 * np.log10(np.abs(H) / abs(H[1]) + 1e-12),
            "snr_noise_db": 10 * np.log10(sig / noise),
            "snr_total_db": 10 * np.log10(sig / (noise + dist)),
            "taps": w[:-1], "tap0": pre,
            "noise_rms_codes": float((y - mean).std() * np.sqrt(nrep / (nrep - 1))),
            "dist_rms_codes": float(resid.std()),
            "capacity_noise_bps": capacity(noise),
            "capacity_total_bps": capacity(noise + dist),
            "repeats": int(nrep)}


# ---------------------------------------------------------------------
# two boards, two clocks
# ---------------------------------------------------------------------

#: Half the taps of the interpolator that puts a capture on the source's
#: clock; a Hann-windowed sinc of 16 taps.
HALF_TAPS = 8
#: Points per source symbol of a cross decode, whatever the symbol rate.
#: With two, a point sits a quarter symbol from the edge and the nearest
#: real sample up to half a sample further: into the edge at 500 ksym/s.
#: With four, one point is near the centre of every symbol.
GRID_SPS = 4
#: Seconds the transmitter plays before the receiver opens its board: the
#: transmitter's own open and stream start, as tools/ets_cross.py.
LEAD_S = 6.0
#: Seconds a capture costs the receiver beyond its own length: the open,
#: the native port's drain and the stream's start.
RX_OVERHEAD_S = 4.0
#: Seconds the transmitter keeps playing after the receiver should be done.
TX_MARGIN_S = 10.0
#: Seconds either process may overrun its plan before it is called hung.
HUNG_S = 120.0


def track(y, rc_adc, seq, rc_dac, pam):
    """(pattern tick of every sample, the tracker's report).

    Sample k is at tick k * rc_adc of the receiver's clock; its tick in
    the source's pattern is that plus the phase etsperiod fits, so the
    symbol it falls in is floor(tick / rc_dac) mod PERIOD.
    """
    trk = etsperiod.track_clock_ratio(np.asarray(y), rc_adc, seq, rc_dac,
                                      levels=pam)
    x = np.arange(len(y)) * float(rc_adc)
    tau = x + etsperiod.phase_at(trk["model"], x)
    m = trk["model"]
    return tau, {"delta_ppm": trk["delta"] * 1e6, "blocks": trk["blocks"],
                 "edge_hits": trk["edge_hits"], "skipped": trk["skipped"],
                 "line_rms_ticks": trk["rms"], "degree": m["degree"],
                 "fit_rms_ticks": m["rms"], "wander_ptp_ticks": m["wander_ptp"],
                 "outliers": m["outliers"]}


def interpolate(y, u, half=HALF_TAPS):
    """`y` at fractional sample numbers `u`, by a windowed sinc.

    Every `u` must leave `half` samples either side inside `y`.
    """
    y = np.asarray(y, float)
    k = np.arange(1 - half, half + 1)
    out = np.empty(len(u))
    for a in range(0, len(u), 1 << 17):
        uu = np.asarray(u[a:a + (1 << 17)], float)
        i0 = np.floor(uu).astype(np.int64)
        d = (uu - i0)[:, None] - k
        w = np.sinc(d) * (0.5 + 0.5 * np.cos(np.pi * d / half))
        w /= w.sum(axis=1, keepdims=True)
        out[a:a + len(uu)] = (y[i0[:, None] + k] * w).sum(axis=1)
    return out


def on_source_grid(y, tau, rc_dac, sps, nearest=False):
    """The capture at `sps` points per symbol of the source's clock.

    Point m is at pattern tick (k + (m + 1/2) / sps) * rc_dac, k the first
    whole symbol inside the capture, so element 0 starts a symbol; which
    symbol, and any fixed delay of the wire, align() decides as it does
    on one board.

    The windowed sinc puts a value at a fixed place in every symbol, but
    it is not a sample: on a staircase it rings, and each point carries a
    fixed share of the neighbouring symbols that only a filter takes out
    again. `nearest` gives the real sample closest to each point instead,
    up to half a sample off: no ringing, and the decode's choice of point
    then picks a real sample near the centre of the symbol. Measured on
    linux-x1 at 250 ksym/s, PAM4, the single-sample error was 0.111 of a
    level step on the sinc grid and 0.0034 on the nearest one, against
    0.0025 equalized on either; at 500 ksym/s and four points a symbol the
    nearest grid decodes a synthetic PAM8 exactly where the sinc grid
    leaves 0.044 rms equalized.
    """
    step = rc_dac / sps
    lo, hi = tau[HALF_TAPS], tau[len(tau) - HALF_TAPS - 2]
    k0 = np.ceil(lo / rc_dac) * rc_dac
    m = np.arange(int((hi - k0) / step) - 1)
    u = np.interp(k0 + (m + 0.5) * step, tau, np.arange(len(tau), dtype=float))
    if nearest:
        return np.asarray(y, float)[np.rint(u).astype(np.int64)]
    return interpolate(y, u)


def results_of(res, pam, rc_dac):
    """(results for the row, arrays for the npz) from a decode."""
    baud = TC_HZ / rc_dac
    arrays, results = {}, {}
    for m, r in res.items():
        arrays["hist_" + m] = r.pop("hist")
        arrays["edges"] = r.pop("edges_codes")
        raw = baud * np.log2(pam)
        r["raw_bps"] = float(raw)
        r["net_bps"] = float(net_rate(raw, r["ber"]))
        results[m] = r
    return results, arrays


# ---------------------------------------------------------------------
# the board
# ---------------------------------------------------------------------

def capture(board, codes, rc_dac, rc_adc, seconds, dac=0):
    """The ADC codes of one loop run; refuses one that is not contiguous.

    DAC0 is read on A0 alone; DAC1 on A1, which converts only alongside
    A0, so that run takes two channels.
    """
    res = measure.run_loop(board, dac_sps=measure.hz_for(rc_dac),
                           adc_hz=measure.hz_for(rc_adc),
                           channels=1 if dac == 0 else 2,
                           seconds=seconds, wave=wave_of(codes, dac))
    st = res.stream
    bad = eqtime.check_contiguous(st)
    if res.refused:
        bad.append("rates refused")
    _VIA.add(res.play.via)
    if res.play.underruns != 0:
        bad.append(f"{res.play.underruns} underruns")
    got = eqtime.rc_from_hz(st.declared_rate_hz)
    if got != rc_adc:
        bad.append(f"ADC at RC {got}, asked {rc_adc}")
    if bad:
        raise SystemExit("capture not usable: " + ", ".join(bad))
    skip = int(HEAD_S * st.declared_rate_hz)
    vals = np.array(st.series[measure.CH_A0 if dac == 0 else measure.CH_A1],
                    np.uint16)
    return vals[skip:-TAIL]


def aligned(board, codes, rc_dac, seconds, rc_adc=RC_ADC, dac=0):
    sps = rc_dac // rc_adc
    v = capture(board, codes, rc_dac, rc_adc, seconds, dac)
    return v[align(v, codes, sps):]


def save(args, fields, name, row, arrays):
    os.makedirs(args.out, exist_ok=True)
    row = {"schema": SCHEMA, "name": name, "probe": args.probe, **row,
           "via": sorted(_VIA, key=str)}
    _VIA.clear()
    row.update(fields)
    with open(os.path.join(args.out, "rows.jsonl"), "a",
              encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, default=str) + "\n")
    np.savez_compressed(os.path.join(args.out, name + ".npz"),
                        row=json.dumps(row, default=str), **arrays)
    print(json.dumps({k: row[k] for k in row if k in (
        "name", "results", "capacity_noise_bps", "capacity_total_bps",
        "noise_rms_codes", "dist_rms_codes", "main_tap_share", "clock")},
        default=str), flush=True)


def _pattern(pam, swing_mv):
    seq = sequence(pam)
    levels = etspattern.level_codes(pam, swing_mv)
    return seq, levels, np.array(levels)[seq]


def cmd_point(a, board):
    if a.rc_dac % a.rc_adc:
        raise SystemExit(f"DAC RC {a.rc_dac} is not a multiple of ADC RC {a.rc_adc}")
    if a.dac == 1 and a.rc_adc < 86:
        raise SystemExit("DAC1 -> A1 converts two channels: --rc-adc 86 or more")
    sps = a.rc_dac // a.rc_adc
    for pam in a.pam:
        seq, levels, codes = _pattern(pam, a.swing_mv)
        caps = []
        for run in range(a.runs + 1):
            v = aligned(board, codes, a.rc_dac, a.seconds, a.rc_adc, a.dac)
            if run:                       # run 0 is dropped by index
                caps.append(v)
        results, arrays = results_of(decode_runs(caps, seq, levels, sps), pam,
                                     a.rc_dac)
        arrays["levels"] = np.array(levels)
        if not a.no_eye and a.dac == 0:
            got = eye(capture(board, codes, a.rc_dac, RC_EYE, a.seconds),
                      codes, a.rc_dac)
            for key, arr in zip(("eye_tick", "eye_code", "eye_trace"), got):
                arrays[key] = arr
        baud = TC_HZ / a.rc_dac
        name = f"pam{pam}_{baud / 1e3:.0f}k_{a.swing_mv:.0f}mV"
        if a.dac:
            name = f"dac{a.dac}_" + name
        if a.tag:
            name += "_" + a.tag
        save(a, provenance.run_fields(board=board), name, {
            "what": "point", "link": f"DAC{a.dac}->A{a.dac}", "dac": a.dac,
            "pam": pam, "rc_dac": a.rc_dac, "rc_adc": a.rc_adc,
            "symbol_hz": baud, "sps": sps, "swing_mv": a.swing_mv,
            "runs": a.runs, "seconds": a.seconds, "decode": "per run",
            "results": results}, arrays)


def cmd_channel(a, board):
    levels = np.array(etspattern.level_codes(256, a.swing_mv))
    codes = levels[sequence(256)]
    caps = []
    for run in range(a.runs + 1):
        v = aligned(board, codes, RC_ADC, a.seconds)
        if run:
            caps.append(v)
    est = channel_estimate(caps, codes, TC_HZ / RC_ADC)
    keys = ("f_hz", "gain_db", "snr_noise_db", "snr_total_db", "taps")
    row = {k: v for k, v in est.items() if k not in keys}
    save(a, provenance.run_fields(board=board), f"channel_{a.swing_mv:.0f}mV",
         {"what": "channel", "swing_mv": a.swing_mv, "seconds": a.seconds,
          **row}, {k: est[k] for k in keys})


def cmd_phase(a, board):
    levels = np.array(etspattern.level_codes(2, a.swing_mv))
    codes = levels[sequence(2)]
    taps, share = [], []
    for _ in range(a.starts + 1):
        v = aligned(board, codes, RC_ADC, 1.0)
        x = codes - codes.mean()
        base = np.arange(8, PERIOD - 8)
        m = np.vstack([v[base + d] for d in range(-3, 5)]).T.astype(float)
        # the response to one symbol, at the samples around it
        h = (m - m.mean(axis=0)).T @ x[base] / (x[base] @ x[base])
        taps.append(h)
        share.append(float(h.max() / np.abs(h).sum()))
    save(a, provenance.run_fields(board=board), "phase",
         {"what": "phase", "starts": a.starts,
          "main_tap_share": [round(s, 4) for s in share[1:]]},
         {"taps": np.array(taps[1:])})


def cmd_tx(a, board):
    """The transmitting half of `cross`: play one sequence, print a row.

    Played through the loop, which also reads this board's own A0; that
    capture is discarded. What matters is that every byte was played.
    """
    _, _, codes = _pattern(a.pam[0], a.swing_mv)
    res = measure.run_loop(board, dac_sps=measure.hz_for(a.rc_dac),
                           adc_hz=measure.hz_for(RC_ADC), channels=1,
                           seconds=a.seconds, wave=wave_of(codes))
    ident = measure.parse_identity(board.ask("v", secs=1.5)) or {}
    print(json.dumps({"role": "tx", "underruns": res.play.underruns,
                      "refused": bool(res.refused), "via": res.play.via,
                      "host_tx_bytes": res.host_tx_bytes,
                      "play_bytes_in": res.play.bytes_in,
                      "board_uid": ident.get("uid"), "build": ident.get("build"),
                      "fields": provenance.run_fields(board=board)},
                     default=str), flush=True)


def cmd_rx(a, board):
    """The receiving half of `cross`: A0 captures, saved raw, and a row."""
    plan = [a.rc_adc] * (a.runs + 1) + ([] if a.no_eye else [RC_RX_EYE])
    caps = []
    for i, rc in enumerate(plan):
        res = measure.run_capture(board, preset="=%d,1a" % measure.hz_for(rc),
                                  seconds=a.seconds)
        st = res.stream
        bad = eqtime.check_contiguous(st)
        got = eqtime.rc_from_hz(st.declared_rate_hz)
        if got != rc:
            bad.append(f"ADC at RC {got}, asked {rc}")
        vals = np.array(st.series.get(measure.CH_A0) or [], np.uint16)
        vals = vals[int(HEAD_S * st.declared_rate_hz):-TAIL]
        path = os.path.join(a.raw_dir, f"rx{i}.npy")
        np.save(path, vals)
        caps.append({"run": i, "rc_adc": rc, "raw": path, "bad": bad,
                     "samples": int(len(vals)),
                     "role": "eye" if i > a.runs else "decode"})
    ident = measure.parse_identity(board.ask("v", secs=1.5)) or {}
    print(json.dumps({"role": "rx", "captures": caps,
                      "board_uid": ident.get("uid"), "build": ident.get("build"),
                      "fields": provenance.run_fields(board=board)},
                     default=str), flush=True)


def _last_row(text):
    rows = [json.loads(x) for x in text.splitlines() if x.startswith("{")]
    return rows[-1] if rows else None


def cmd_cross(a):
    """One board plays, the other captures; decode on the source's clock."""
    sps = GRID_SPS
    me = os.path.abspath(__file__)
    for pam in a.pam:
        seq, levels, codes = _pattern(pam, a.swing_mv)
        raw_dir = tempfile.mkdtemp(prefix="link-cross-", dir=a.raw_root)
        n_caps = a.runs + 1 + (0 if a.no_eye else 1)
        rx_s = n_caps * (a.seconds + RX_OVERHEAD_S) + RX_OVERHEAD_S
        tx_s = LEAD_S + rx_s + TX_MARGIN_S
        common = ["--out", a.out, "--probe", a.probe, "--pam", str(pam),
                  "--rc-dac", str(a.rc_dac), "--swing-mv", str(a.swing_mv)]
        tx = subprocess.Popen(
            [sys.executable, me, "tx", *common, "--seconds", str(tx_s)],
            env=dict(os.environ, DUE_DUT=a.tx_dut), stdout=subprocess.PIPE,
            text=True)
        time.sleep(LEAD_S)
        rx = subprocess.run(
            [sys.executable, me, "rx", *common, "--seconds", str(a.seconds),
             "--runs", str(a.runs), "--rc-adc", str(a.rc_adc),
             "--raw-dir", raw_dir] + (["--no-eye"] if a.no_eye else []),
            env=dict(os.environ, DUE_DUT=a.rx_dut), stdout=subprocess.PIPE,
            text=True, timeout=rx_s + HUNG_S)
        tx_out, _ = tx.communicate(timeout=tx_s + HUNG_S)
        txr, rxr = _last_row(tx_out), _last_row(rx.stdout)
        bad = []
        if txr is None or rxr is None:
            bad.append(f"no row from {'tx' if txr is None else 'rx'}")
        else:
            if txr["underruns"] or txr["refused"]:
                bad.append(f"tx underruns {txr['underruns']}, refused {txr['refused']}")
            bad += [f"rx run {c['run']}: {', '.join(c['bad'])}"
                    for c in rxr["captures"] if c["bad"]]
        if bad:
            raise SystemExit(f"cross run not usable ({raw_dir} kept): " + "; ".join(bad))
        _VIA.add(txr["via"])
        grids, clock = {"sinc": [], "nearest": []}, []
        for c in rxr["captures"]:
            if c["role"] != "decode" or c["run"] == 0:     # run 0 dropped by index
                continue
            y = np.load(c["raw"])
            tau, rep = track(y, a.rc_adc, seq, a.rc_dac, pam)
            for kind in grids:
                g = on_source_grid(y, tau, a.rc_dac, sps, nearest=kind == "nearest")
                grids[kind].append(g[align(g, codes, sps):])
            clock.append(rep)
        by_grid = {k: decode_runs(v, seq, levels, sps) for k, v in grids.items()}
        # Every headline figure is from real samples; the sinc decode is
        # kept beside it.
        res = by_grid["nearest"]
        grid_summary = {k: {m: {f: r[f] for f in ("ber", "bit_errors", "bits",
                                                  "error_rms_steps")}
                            for m, r in d.items()} for k, d in by_grid.items()}
        results, arrays = results_of(res, pam, a.rc_dac)
        arrays["levels"] = np.array(levels)
        for c in rxr["captures"]:
            if c["role"] == "eye":
                y = np.load(c["raw"])
                tau, rep = track(y, c["rc_adc"], seq, a.rc_dac, pam)
                got = eye(y, codes, a.rc_dac, when=np.rint(tau).astype(np.int64))
                for key, arr in zip(("eye_tick", "eye_code", "eye_trace"), got):
                    arrays[key] = arr
                clock.append({**rep, "role": "eye"})
        baud = TC_HZ / a.rc_dac
        name = (f"cross_{a.tx_dut}-{a.rx_dut}_pam{pam}_{baud / 1e3:.0f}k_"
                f"{a.swing_mv:.0f}mV")
        if a.tag:
            name += "_" + a.tag
        save(a, rxr["fields"], name, {
            "what": "cross", "link": f"{a.tx_dut} DAC0 -> {a.rx_dut} A0",
            "tx_dut": a.tx_dut, "rx_dut": a.rx_dut,
            "tx": {k: txr[k] for k in ("board_uid", "build", "underruns",
                                       "host_tx_bytes", "play_bytes_in")},
            "tx_fields": txr["fields"], "pam": pam, "rc_dac": a.rc_dac,
            "rc_adc": a.rc_adc, "symbol_hz": baud, "sps": sps,
            "swing_mv": a.swing_mv, "runs": a.runs, "seconds": a.seconds,
            "clock": clock, "decode": "per run", "results": results,
            "grids": {"none": "nearest real sample",
                      "linear": "nearest real sample",
                      "nonlinear": "nearest real sample"},
            "results_by_grid": grid_summary}, arrays)
        if not a.keep_raw:
            shutil.rmtree(raw_dir)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("phase", "channel", "point", "cross",
                                     "tx", "rx"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--pam", type=int, nargs="+", default=[2])
    ap.add_argument("--rc-dac", type=int, default=45)
    ap.add_argument("--rc-adc", type=int, default=None,
                    help=f"ADC RC: {RC_ADC} on one board, {RC_RX} across two")
    ap.add_argument("--dac", type=int, choices=(0, 1), default=0,
                    help="`point`: the DAC played; DAC1 is read on A1")
    ap.add_argument("--swing-mv", type=float, default=1500.0)
    ap.add_argument("--runs", type=int, default=3, help="runs kept")
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--starts", type=int, default=10)
    ap.add_argument("--no-eye", action="store_true")
    ap.add_argument("--tag")
    ap.add_argument("--probe", required=True,
                    help="what is on the DAC pin besides the wire, e.g. none")
    ap.add_argument("--tx-dut", default="dut1")
    ap.add_argument("--rx-dut", default="dut2")
    ap.add_argument("--raw-dir", help="`rx`: where the captures go")
    ap.add_argument("--raw-root", default=None,
                    help="`cross`: parent of the raw capture directory")
    ap.add_argument("--keep-raw", action="store_true")
    a = ap.parse_args(argv)
    if a.rc_adc is None:
        a.rc_adc = RC_RX if a.what in ("cross", "rx") else RC_ADC
    if a.what == "cross":
        if a.tx_dut == a.rx_dut:
            ap.error("--tx-dut and --rx-dut name one board")
        return cmd_cross(a)
    board = measure.Board()
    try:
        {"phase": cmd_phase, "channel": cmd_channel, "point": cmd_point,
         "tx": cmd_tx, "rx": cmd_rx}[a.what](a, board)
    finally:
        board.cmd("0")
        board.close()


if __name__ == "__main__":
    main()
