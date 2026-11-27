"""tools/link_capacity.py against a channel the test builds: known
smearing, known noise, known bends. No board."""
import functools
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import etspattern                                              # noqa: E402
import link_capacity as lc                                     # noqa: E402


def _link(pam, sps=1, echo=0.0, noise=0.0, bend=0.0, cube=0.0, lag=777, periods=3,
          seed=5):
    seq = lc.sequence(pam)
    levels = etspattern.level_codes(pam, 1500)
    codes = np.array(levels, float)[seq]
    x = np.tile(np.repeat(codes, sps), periods)
    y = x + echo * (np.roll(x, sps) - x)
    y = y + bend * ((y - 2048) / 1000) ** 2
    y = y + cube * ((y - 2048) / 1000) ** 3
    y = y + np.random.default_rng(seed).normal(0, noise, len(y))
    return seq, levels, codes, np.roll(y, lag)


@pytest.mark.parametrize("sps", [1, 2])
def test_alignment_finds_the_delay(sps):
    _, _, codes, y = _link(4, sps=sps, noise=5, lag=1234)
    assert lc.align(y, codes, sps) == 1234


def test_a_pattern_that_is_not_there_is_refused():
    _, _, codes, _ = _link(4)
    with pytest.raises(ValueError, match="not found"):
        lc.align(np.random.default_rng(0).normal(2048, 100, 70000), codes, 1)


def test_training_and_scored_symbols_never_share_a_position():
    train, test = lc.split(3 * lc.PERIOD)
    assert len(train) and len(test)
    assert not set(train % lc.PERIOD) & set(test % lc.PERIOD)


def test_gray_levels_make_a_neighbour_one_bit_away():
    pc = lc.popcounts(16)
    assert all(pc[i, i + 1] == 1 for i in range(15))
    assert not pc.diagonal().any()


def _decode(pam, **kw):
    seq, levels, codes, y = _link(pam, **kw)
    return lc.decode([y[lc.align(y, codes, kw.get("sps", 1)):]], seq, levels,
                     kw.get("sps", 1))


def test_the_equalizer_removes_smearing_that_defeats_a_slicer():
    r = _decode(16, echo=0.2, noise=2)
    assert r["none"]["ber"] > 0.02
    assert r["linear"]["bit_errors"] == 0


def test_only_the_nonlinear_equalizer_removes_a_bend():
    r = _decode(32, bend=60, noise=1)
    assert r["linear"]["ber"] > 0.01
    assert r["nonlinear"]["bit_errors"] == 0


def test_a_cubic_bend_is_removed_too():
    r = _decode(32, cube=200, noise=1)
    assert r["linear"]["ber"] > 0.005
    assert r["nonlinear"]["bit_errors"] == 0


def test_the_error_rate_is_the_one_gaussian_noise_predicts():
    levels = etspattern.level_codes(2, 1500)
    half = (levels[1] - levels[0]) / 2
    r = _decode(2, noise=half / 2.33, periods=6)
    want = 0.5 * math.erfc(2.33 / math.sqrt(2))
    assert r["none"]["ber"] == pytest.approx(want, rel=0.1)


def test_an_ideal_code_costs_nothing_without_errors():
    assert lc.net_rate(1e6, 0) == 1e6
    assert lc.net_rate(1e6, 1e-3) == pytest.approx(988592, abs=5)
    assert lc.net_rate(1e6, 0.5) == 0


@pytest.mark.parametrize("start", [12345, 12346])
def test_the_eye_traces_rise_and_fall_where_the_edges_are(start):
    rc = 90
    codes = np.where(lc.sequence(2), 3000, 1000)
    wave = np.repeat(codes, rc).astype(float)
    ramp = np.linspace(0, 1, 12)
    for s in np.flatnonzero(np.diff(codes)) + 1:     # a 12-tick edge
        wave[s * rc:s * rc + 12] = codes[s - 1] + ramp * (codes[s] - codes[s - 1])
    # triggered every 47 ticks from either parity; a conversion starts on
    # an even tick, so an odd trigger is sampled one tick late
    t = np.arange(2_000_000) * lc.RC_EYE + start
    t = (t + (t & 1)) % len(wave)
    tick, code, trace = lc.eye(wave[t], codes, rc)
    ends = [(code[trace == k][0], code[trace == k][-1])
            for k in range(trace.max() + 1)]
    assert sorted(ends) == [(1000, 1000), (1000, 3000),
                            (3000, 1000), (3000, 3000)]
    for k in range(trace.max() + 1):
        tk, c = tick[trace == k], code[trace == k]
        assert np.all(np.diff(tk) > 0) and tk[0] >= -45 and tk[-1] < 45
        moving = tk[(c > 1000) & (c < 3000)]
        if len(moving):                              # the edge sits at zero
            assert moving.min() >= -8 and moving.max() <= 18
            # no instant is drawn twice as two ticks
            assert np.all(np.diff(c[(c > 1000) & (c < 3000)]) != 0)


def test_channel_noise_and_capacity_are_recovered():
    levels = np.array(etspattern.level_codes(256, 1500), float)
    codes = levels[lc.sequence(256)]
    rng = np.random.default_rng(1)
    y = np.tile(codes, 20) + rng.normal(0, 8, 20 * lc.PERIOD)
    e = lc.channel_estimate([y], codes, 1e6)
    assert e["noise_rms_codes"] == pytest.approx(8, rel=0.02)
    want = 1e6 * 0.5 * np.log2(1 + codes.var() / 64)
    assert e["capacity_noise_bps"] == pytest.approx(want, rel=0.01)
    assert e["capacity_total_bps"] == pytest.approx(want, rel=0.01)


def test_distortion_is_told_apart_from_noise():
    levels = np.array(etspattern.level_codes(256, 1500), float)
    codes = levels[lc.sequence(256)]
    bent = codes + 30 * ((codes - 2048) / 1000) ** 2
    y = np.tile(bent, 8) + np.random.default_rng(2).normal(0, 1, 8 * lc.PERIOD)
    e = lc.channel_estimate([y], codes, 1e6)
    assert e["noise_rms_codes"] == pytest.approx(1, rel=0.1)
    assert e["dist_rms_codes"] > 5
    assert e["capacity_total_bps"] < 0.8 * e["capacity_noise_bps"]


# ---------------------------------------------------------------------
# two boards: a source with a clock of its own
# ---------------------------------------------------------------------

def _two_clocks(pam, rc_dac=90, rc_adc=lc.RC_RX, ppm=3.1, bow_ticks=40.0,
                tau=8.0, noise=1.5, n=1_200_000, start=1_234_567.0, seed=3):
    """A capture of a source whose clock runs `ppm` slow and wanders.

    The source's tick at receiver tick x is x / (1 + ppm 1e-6) plus a
    smooth bow of `bow_ticks` peak, the way two crystals drift apart over
    a capture. The DAC output settles exponentially with `tau` ticks.
    Returns (seq, levels, codes, y, true source tick of every sample).
    """
    seq = lc.sequence(pam)
    levels = etspattern.level_codes(pam, 1500)
    codes = np.array(levels, float)[seq]
    x = np.arange(n) * float(rc_adc)
    u = x / x[-1]
    t = x / (1 + ppm * 1e-6) + start + bow_ticks * 4 * u * (1 - u)
    s = np.floor(t / rc_dac).astype(np.int64)
    f = t - s * rc_dac
    cur, prev = codes[s % lc.PERIOD], codes[(s - 1) % lc.PERIOD]
    y = cur + (prev - cur) * np.exp(-f / tau)
    y = y + np.random.default_rng(seed).normal(0, noise, n)
    return seq, levels, codes, np.clip(np.rint(y), 0, 4095).astype(np.uint16), t


def test_the_tracker_reads_the_second_clock():
    seq, _, _, y, t = _two_clocks(8)
    tau, rep = lc.track(y, lc.RC_RX, seq, 90, 8)
    # source slow -> its period is longer in receiver ticks -> delta > 0
    assert rep["delta_ppm"] == pytest.approx(3.1, abs=0.3)
    err = (tau - t) - np.median(tau - t)
    assert np.abs(err).max() < 2.0          # ticks, over the whole capture


def test_a_second_clock_decodes_on_the_sources_grid():
    seq, levels, codes, y, _ = _two_clocks(8, rc_dac=180)
    tau, _ = lc.track(y, lc.RC_RX, seq, 180, 8)
    g = lc.on_source_grid(y, tau, 180, 4)
    r = lc.decode([g[lc.align(g, codes, 4):]], seq, levels, 4)
    assert r["linear"]["bit_errors"] == 0
    assert r["linear"]["symbols"] > 150_000


def test_at_500k_two_points_a_symbol_leave_a_floor_and_four_do_not():
    """At 500 ksym/s a 1.02 Msps receiver has about two samples a symbol at
    a drifting phase. On a grid of two points a symbol there is an error
    floor even on the TRUE time base; on four points, each the nearest
    real sample, there is none: the floor is the grid's, not the
    receiver's, and the tracked clock does as well as the true one."""
    seq, levels, codes, y, t = _two_clocks(8, rc_dac=90, n=600_000)
    tau, _ = lc.track(y, lc.RC_RX, seq, 90, 8)

    def run(tb, sps, nearest):
        g = lc.on_source_grid(y, tb, 90, sps, nearest=nearest)
        return lc.decode([g[lc.align(g, codes, sps):]], seq, levels, sps)["linear"]
    assert run(t, 2, False)["ber"] > 1e-4
    assert run(t, lc.GRID_SPS, True)["bit_errors"] == 0
    assert run(tau, lc.GRID_SPS, True)["bit_errors"] == 0


def test_the_nominal_clock_does_not_decode():
    """The nuisance the tracker exists for, shown to be large enough here:
    the same capture on the receiver's own ticks, offset but not tracked."""
    seq, levels, codes, y, _ = _two_clocks(8, rc_dac=180)
    x = np.arange(len(y)) * float(lc.RC_RX)
    g = lc.on_source_grid(y, x, 180, 4)
    try:
        r = lc.decode([g[lc.align(g, codes, 4):]], seq, levels, 4)
    except ValueError:                       # pattern not found at all
        return
    assert r["linear"]["ber"] > 0.01          # tracked: exactly 0


def test_the_interpolator_reproduces_a_band_limited_signal():
    k = np.arange(4000)
    y = 2048 + 900 * np.sin(2 * np.pi * 0.0123 * k) + 300 * np.cos(2 * np.pi * 0.21 * k)
    u = np.linspace(20, 3970, 5000)
    want = 2048 + 900 * np.sin(2 * np.pi * 0.0123 * u) + 300 * np.cos(2 * np.pi * 0.21 * u)
    assert np.abs(lc.interpolate(y, u) - want).max() < 3.0


def test_dac1_samples_carry_the_dac1_tag():
    b = np.frombuffer(lc.wave_of([0, 4095, 2048], dac=1), "<u2")
    assert list(b >> 12) == [1, 1, 1] and list(b & 0xFFF) == [0, 4095, 2048]
    assert list(np.frombuffer(lc.wave_of([5]), "<u2")) == [5]


def test_the_eye_on_a_measured_time_base_puts_the_edge_at_zero():
    """A source on its own clock: the period in receiver ticks is not an
    integer, every tick of the pattern fills, and the eye takes the
    measured tick of each sample instead of the one-clock time base."""
    rc = 90
    codes = np.where(lc.sequence(2), 3000, 1000)
    wave = np.repeat(codes, rc).astype(float)
    ramp = np.linspace(0, 1, 12)
    for s in np.flatnonzero(np.diff(codes)) + 1:     # a 12-tick edge
        wave[s * rc:s * rc + 12] = codes[s - 1] + ramp * (codes[s] - codes[s - 1])
    t = np.floor(np.arange(2_000_000) * 46 * (1 + 3e-6) + 4321).astype(np.int64)
    t %= len(wave)
    tick, code, trace = lc.eye(wave[t], codes, rc, rc_adc=46, when=t)
    assert trace.max() + 1 == 4
    for k in range(4):
        tk, c = tick[trace == k], code[trace == k]
        assert np.all(np.diff(tk) > 0) and tk[0] >= -45 and tk[-1] < 45
        moving = tk[(c > 1000) & (c < 3000)]
        if len(moving):
            assert moving.min() >= -8 and moving.max() <= 18


def test_the_nearest_grid_is_real_samples():
    y = np.arange(1000, dtype=float) * 3
    tau = np.arange(1000) * 44.0
    g = lc.on_source_grid(y, tau, 180, 4, nearest=True)
    assert np.all(np.isin(g, y))             # every point is a sample
    assert len(g) == len(lc.on_source_grid(y, tau, 180, 4))


def test_on_a_staircase_only_the_nearest_grid_keeps_the_slicer_honest():
    """The sinc rings on a staircase; a slicer reading it pays for that,
    an equalizer does not. Real samples do not ring."""
    seq, levels, codes, y, t = _two_clocks(4, rc_dac=180, tau=8.0, noise=0.5)
    out = {}
    for nearest in (False, True):
        g = lc.on_source_grid(y, t, 180, 4, nearest=nearest)
        out[nearest] = lc.decode([g[lc.align(g, codes, 4):]], seq, levels, 4)
    assert out[False]["none"]["error_rms_steps"] > 5 * out[True]["none"]["error_rms_steps"]
    assert out[False]["linear"]["error_rms_steps"] < 0.01


def _half_run(seed, shift):
    """One board, one clock, two samples a symbol, one of them on the edge,
    aligned with `shift` extra samples: the half-symbol align() resolves
    either way when a run's phase leaves both halves about as good."""
    seq, levels, codes, y, _ = _two_clocks(64, rc_dac=180, rc_adc=90, ppm=0.0,
                                           bow_ticks=0.0, tau=8.0, noise=1.0,
                                           n=600_000, start=5.0, seed=seed)
    return seq, levels, y[lc.align(y, codes, 2) + shift:]


def test_runs_aligned_on_different_halves_are_decoded_each_by_itself():
    """Measured on linux-x1, DAC1 -> A1 with two channels: one run of five
    sat a half symbol from the others, and one slicer offset fitted to the
    five read BER 0.09 where every run alone read 0."""
    seq, levels, a = _half_run(5, 0)
    _, _, b = _half_run(9, 1)
    pooled = lc.decode([a, b], seq, levels, 2)
    each = lc.decode_runs([a, b], seq, levels, 2)
    assert pooled["none"]["ber"] > 0.05
    for m in lc.METHODS:
        assert each[m]["bit_errors"] == 0
        assert len(each[m]["runs"]) == 2
    bits = sum(lc.decode([c], seq, levels, 2)["none"]["bits"] for c in (a, b))
    assert each["none"]["bits"] == bits


def test_the_viterbi_returns_the_symbols_its_costs_point_at():
    pam, n = 4, 5000
    x = np.random.default_rng(5).integers(0, pam, n + 3)
    comb = ((x[:-3] * pam + x[1:-2]) * pam + x[2:-1]) * pam + x[3:]
    cost = np.ones((n, pam ** 4), np.float32)
    cost[np.arange(n), comb] = 0.0
    # cost row k is symbol k + 2's; decisions are x[k + 3]
    assert np.array_equal(lc.viterbi(cost, pam)[:-1], x[3:][:n - 1])


def test_the_channel_table_never_sees_a_scored_symbol():
    seq, levels, codes, y, t = _two_clocks(4, rc_dac=60, n=200_000)
    s, ph = lc.where_in_symbol(t, 0.0, 60)
    keep = (s % lc.PERIOD) < lc.TRAIN
    a = lc.fit_channel(y, s, ph, seq, 4, keep=keep)
    junk = np.where(keep, y, 4095 - y.astype(int))
    b = lc.fit_channel(junk, s, ph, seq, 4, keep=keep)
    assert np.array_equal(a["mean"], b["mean"])
    assert np.array_equal(a["var"], b["var"])


MLSE_N = 400_000


@functools.lru_cache(maxsize=None)
def _mlse_clean(rc):
    """The undisturbed decode, shared by the tests that need it."""
    return _mlse_at(rc)


def _mlse_at(rc, t_extra=None):
    seq, levels, codes, y, t = _two_clocks(4, rc_dac=rc, tau=12.0, n=MLSE_N)
    tau, _ = lc.track(y, lc.RC_RX, seq, rc, 4)
    g = lc.on_source_grid(y, tau, rc, 4, nearest=True)
    off = lc.align(g, codes, 4)
    grid = lc.decode([g[off:]], seq, levels, 4)["linear"]
    t0 = lc.grid_origin(tau, rc) + off * rc / 4
    if t_extra is not None:
        tau = tau - t_extra
    return grid, lc.decode_mlse(y, tau, t0, seq, levels, rc)


def test_sequence_detection_reads_a_rate_the_grid_cannot():
    """At 1 Msym/s a 1.02 Msps receiver has about one sample a symbol,
    and where it lands in an edge no single grid point is clean; the
    detector reads that sample by its place in the edge and the symbols
    around it."""
    grid, m = _mlse_clean(45)
    assert grid["ber"] > 1e-2
    assert m["ber"] < 1e-3
    assert m["symbols"] > 250_000


def test_the_timing_refinement_finds_a_jump_the_tracker_missed():
    """A two-tick jump in the middle of the time base: without the
    refinement the table is fitted to half the capture two ticks off and
    smears every edge sample; with it the table fits within a quarter of
    an undisturbed capture's, the rest being the one block that straddles
    the jump."""
    jump = np.where(np.arange(MLSE_N) > MLSE_N // 2, 2.0, 0.0)
    _, m = _mlse_at(45, t_extra=jump)
    _, clean = _mlse_clean(45)
    assert 1.5 <= m["cdr"]["shift_ptp_ticks"] <= 2.5
    assert m["fit_rms_codes"] < 0.8 * m["first_pass"]["fit_rms_codes"]
    assert m["fit_rms_codes"] < 1.25 * clean["fit_rms_codes"]
    assert m["ber"] <= m["first_pass"]["ber"]
