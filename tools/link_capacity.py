#!/usr/bin/env python3
"""How many bits per second cross the DAC0 -> A0 wire of one Due.

    link_capacity.py phase   --out DIR [--starts 10]
    link_capacity.py channel --out DIR
    link_capacity.py point   --out DIR --pam 4 8 --rc-dac 45 --swing-mv 1500
    link_capacity.py point   ... --seconds 60 --runs 2 --no-eye      the long run

The host plays a random symbol sequence on DAC0, captures A0 at one
channel and decodes afterwards: this is not a live link. Both converters
run from one clock, so with the ADC at RC 45 a DAC RC of 45, 90 or 180
gives 1, 2 or 4 real-time samples per symbol.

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
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("host", "tools"):
    sys.path.insert(0, os.path.join(ROOT, sub))
import eqtime  # noqa: E402
import etspattern  # noqa: E402
import measure  # noqa: E402
import provenance  # noqa: E402

SCHEMA = "link-capacity/1"
TC_HZ = 45_000_000
RC_ADC = 45                       # 1,000,000 samples a second, A0 alone
RC_EYE = 47                       # coprime with 65536 * 45, 90 and 180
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


def wave_of(codes):
    """The playback buffer: DAC0 tag, little endian."""
    return (np.asarray(codes, np.uint16) & 0x0FFF).astype("<u2").tobytes()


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


def net_rate(raw_bps, ber):
    """Raw rate less the overhead an ideal code needs at this error rate."""
    if ber <= 0:
        return raw_bps
    if ber >= 0.5:
        return 0.0
    h = -ber * np.log2(ber) - (1 - ber) * np.log2(1 - ber)
    return raw_bps * (1 - h)


def eye(vals, codes, rc_dac, rc_adc=RC_EYE, pairs=300, seed=0):
    """Edge traces from an equivalent-time capture, nothing averaged.

    The capture is placed on the sequence, so every sample has a symbol
    and a time from that symbol's start. Samples that share a (previous
    level, level) pair lie on one trajectory; each returned trace is all
    of one pair's samples in time order, over +-half a symbol around the
    change. Times are 22.2 ns ticks. At most `pairs` pairs, drawn at
    random.

    Returns (tick, code, trace number), flat arrays.
    """
    v = np.asarray(vals, float)
    codes = np.asarray(codes, float)
    total = PERIOD * rc_dac
    fold, t = None, None
    # A conversion starts on the ADC clock, every second timer tick, so a
    # trigger on an odd tick is sampled one tick late. Which samples those
    # are depends on the unknown starting parity: take the one under which
    # samples of one instant agree.
    for parity in (0, 1):
        when = np.arange(len(v), dtype=np.int64) * rc_adc
        when = (when + ((when + parity) & 1)) % total
        n = np.bincount(when, minlength=total)
        mean = np.bincount(when, weights=v - v.mean(), minlength=total)
        mean[n > 0] /= n[n > 0]
        spread = float(np.sum((v - v.mean() - mean[when]) ** 2))
        if fold is None or spread < best:
            best, fold, t = spread, mean, when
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
# the board
# ---------------------------------------------------------------------

def capture(board, codes, rc_dac, rc_adc, seconds):
    """A0 codes of one loop run; refuses one that is not contiguous."""
    res = measure.run_loop(board, dac_sps=measure.hz_for(rc_dac),
                           adc_hz=measure.hz_for(rc_adc), channels=1,
                           seconds=seconds, wave=wave_of(codes))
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
    vals = np.array(st.series[measure.CH_A0], np.uint16)
    return vals[skip:-TAIL]


def aligned(board, codes, rc_dac, seconds):
    sps = rc_dac // RC_ADC
    v = capture(board, codes, rc_dac, RC_ADC, seconds)
    return v[align(v, codes, sps):]


def save(args, board, name, row, arrays):
    os.makedirs(args.out, exist_ok=True)
    row = {"schema": SCHEMA, "name": name, "probe": args.probe, **row,
           "via": sorted(_VIA, key=str)}
    _VIA.clear()
    row.update(provenance.run_fields(board=board))
    with open(os.path.join(args.out, "rows.jsonl"), "a",
              encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    np.savez_compressed(os.path.join(args.out, name + ".npz"),
                        row=json.dumps(row), **arrays)
    print(json.dumps({k: row[k] for k in row if k in (
        "name", "results", "capacity_noise_bps", "capacity_total_bps",
        "noise_rms_codes", "dist_rms_codes", "main_tap_share")}), flush=True)


def cmd_point(a, board):
    if a.rc_dac % RC_ADC:
        raise SystemExit(f"DAC RC {a.rc_dac} is not a multiple of {RC_ADC}")
    sps = a.rc_dac // RC_ADC
    for pam in a.pam:
        seq = sequence(pam)
        levels = etspattern.level_codes(pam, a.swing_mv)
        codes = np.array(levels)[seq]
        caps = []
        for run in range(a.runs + 1):
            v = aligned(board, codes, a.rc_dac, a.seconds)
            if run:                       # run 0 is dropped by index
                caps.append(v)
        res = decode(caps, seq, levels, sps)
        baud = TC_HZ / a.rc_dac
        arrays, results = {"levels": np.array(levels)}, {}
        for m, r in res.items():
            arrays["hist_" + m] = r.pop("hist")
            arrays["edges"] = r.pop("edges_codes")
            raw = baud * np.log2(pam)
            r["raw_bps"] = float(raw)
            r["net_bps"] = float(net_rate(raw, r["ber"]))
            results[m] = r
        if not a.no_eye:
            got = eye(capture(board, codes, a.rc_dac, RC_EYE, a.seconds),
                      codes, a.rc_dac)
            for key, arr in zip(("eye_tick", "eye_code", "eye_trace"), got):
                arrays[key] = arr
        name = f"pam{pam}_{baud / 1e3:.0f}k_{a.swing_mv:.0f}mV"
        if a.tag:
            name += "_" + a.tag
        save(a, board, name, {
            "what": "point", "pam": pam, "rc_dac": a.rc_dac, "rc_adc": RC_ADC,
            "symbol_hz": baud, "sps": sps, "swing_mv": a.swing_mv,
            "runs": a.runs, "seconds": a.seconds, "results": results}, arrays)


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
    save(a, board, f"channel_{a.swing_mv:.0f}mV",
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
    save(a, board, "phase", {"what": "phase", "starts": a.starts,
                             "main_tap_share": [round(s, 4) for s in share[1:]]},
         {"taps": np.array(taps[1:])})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("phase", "channel", "point"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--pam", type=int, nargs="+", default=[2])
    ap.add_argument("--rc-dac", type=int, default=45)
    ap.add_argument("--swing-mv", type=float, default=1500.0)
    ap.add_argument("--runs", type=int, default=3, help="runs kept")
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--starts", type=int, default=10)
    ap.add_argument("--no-eye", action="store_true")
    ap.add_argument("--tag")
    ap.add_argument("--probe", required=True,
                    help="what is on the DAC0 pin besides the wire, e.g. none")
    a = ap.parse_args(argv)
    board = measure.Board()
    try:
        {"phase": cmd_phase, "channel": cmd_channel,
         "point": cmd_point}[a.what](a, board)
    finally:
        board.cmd("0")
        board.close()


if __name__ == "__main__":
    main()
