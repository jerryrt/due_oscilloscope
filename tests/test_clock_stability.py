"""tools/clock_stability.py against tones whose clock difference is known.

The synthetic source is the DAC's staircase, not a pure sine: its
harmonics are the likely wrong answer, because they alias near the tone
and turn with the slip.
"""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import clock_stability as cs  # noqa: E402

FRAME = 1016


def staircase(ppm, seconds):
    """A0 codes of a source running `ppm` fast of the receiver."""
    k = np.arange(int(seconds * cs.TICK_HZ / cs.RC_ADC))
    ticks = k * cs.RC_ADC * (1 + ppm * 1e-6) + 100.5
    point = np.floor(ticks / (2 * cs.RC_DAC)) % cs.POINTS
    return 2048 + 1300 * np.sin(2 * np.pi * point / cs.POINTS)


def phasors(codes, drop=()):
    b, out = cs.Blocks(), []
    for f in range(len(codes) // FRAME):
        if f not in drop:
            out += b.feed(f * FRAME, codes[f * FRAME:(f + 1) * FRAME])
    return np.array(out)


@pytest.mark.parametrize("ppm", [-3.13, 0.0, 10.0])
def test_a_known_clock_difference_is_recovered_with_its_sign(ppm):
    got = cs.tone(phasors(staircase(ppm, 12)))
    assert got["ppm"] == pytest.approx(ppm, abs=0.002)


def test_the_staircase_leaves_no_pattern_in_the_phase():
    """Beyond one that cannot be removed: the edges are met on whole ticks,
    so the slip reads in steps of a tick, whose rms is tick / sqrt(12)."""
    tick_ns = 1e9 / cs.TICK_HZ
    noise = cs.tone(phasors(staircase(-3.13, 12)))["block_noise_ns"]
    assert noise < tick_ns / np.sqrt(12)


def test_a_lost_frame_leaves_a_hole_and_not_a_phase_step():
    r = phasors(staircase(5.0, 12), drop={1500})
    assert np.diff(r[:, 0]).max() > 1
    t, x, _ = cs.unwrap_x(r[12:, 0], r[12:, 1] + 1j * r[12:, 2])
    assert cs.slope_ppm(t, x) == pytest.approx(5.0, abs=0.002)


def test_a_pin_nothing_drives_is_refused():
    noise = 1760 + np.random.default_rng(1).normal(0, 5, 2_000_000)
    with pytest.raises(SystemExit, match="no tone"):
        cs.tone(phasors(noise))


def test_the_host_rate_comes_from_the_earliest_arrivals():
    rng = np.random.default_rng(2)
    t = np.arange(0, 480, 0.005)
    late = rng.exponential(300e-6, len(t)) + 1e-3 * (t > 240)   # load sets in
    host = t / (1 - 7e-6) + np.where(rng.random(len(t)) < 0.05, 0, late)
    assert cs.envelope(t, host, 96)[0] == pytest.approx(-7.0, abs=0.05)


def test_allan_deviation_of_white_phase_noise():
    x = np.random.default_rng(3).normal(0, 1e-9, 200_000)
    for tau, s in cs.adev(x, 0.5, [1, 4, 16]):
        assert s == pytest.approx(np.sqrt(3) * 1e-9 / tau, rel=0.03)


def test_the_ping_rate_survives_jitter_and_the_microsecond_wrap():
    rng = np.random.default_rng(4)
    t = np.arange(0, 1800, 0.1)
    rtt = 450e-6 + rng.exponential(300e-6, len(t))
    dev = ((t + rtt / 2) * (1 - 9e-6) * 1e6 + 2 ** 32 - 5e8) % 2 ** 32
    got, ends = cs.ping_rate(np.stack([t, dev, t + rtt], 1), 120)
    assert got == pytest.approx(-9.0, abs=0.05)
    assert ends[1][1] < ends[0][1]                  # it did wrap
