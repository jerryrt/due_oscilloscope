"""tools/link_capacity.py against a channel the test builds: known
smearing, known noise, known bends. No board."""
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
