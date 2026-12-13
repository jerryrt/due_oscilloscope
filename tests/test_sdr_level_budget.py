"""The HF shield's level budget against a four-phase switch and noise built here."""
import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "hardware", "sdr-shield", "budget"))
import level_budget as lb  # noqa: E402


def four_phase(rf, per):
    """I and Q of a switch that holds each quarter of the LO cycle on its own
    capacitor: differential pairs, halved, so gain is per single output."""
    q = rf.reshape(-1, per).reshape(-1, 4, per // 4).mean(axis=2)
    return (q[:, 0] - q[:, 2]) / 2, (q[:, 1] - q[:, 3]) / 2


def test_the_switch_passes_what_the_budget_says():
    per, n = 400, 1000
    t = (np.arange(per * n) + 0.5) / per
    i, q = four_phase(np.cos(2 * np.pi * t * (1 + 1 / n)), per)
    assert np.abs(i + 1j * q).mean() == pytest.approx(lb.SWITCH, rel=2e-3)


@pytest.mark.parametrize("gain_db", [30, 60])
def test_full_scale_fills_the_converter_and_no_more(gain_db):
    v2 = 50e-3 * 10 ** (lb.full_scale_dbm(gain_db) / 10)
    out = math.sqrt(2 * v2) * lb.SWITCH * 10 ** (gain_db / 20)
    assert 2 * out == pytest.approx(lb.AREF)


@pytest.mark.parametrize("gain_db", [30, 60])
def test_a_carrier_at_the_floor_measures_0_db(gain_db):
    """Noise made as samples on I and Q, read in a band beside DC."""
    rng, fs, n, bw = np.random.default_rng(3), lb.ADC_RATE, 1 << 18, 25e3
    g = 10 ** (gain_db / 20)
    e = math.hypot(lb.AMP_NOISE * g * math.sqrt(fs / 2),
                   lb.ADC_NOISE_CODES * lb.AREF / 4096)
    z = rng.normal(0, e, n) + 1j * rng.normal(0, e, n)
    f = np.fft.fftfreq(n, 1 / fs)
    p = (np.abs(np.fft.fft(z) / n) ** 2)[(f > 5e3) & (f < 5e3 + bw)].sum()
    _, amp, adc = lb.floor_v2(gain_db, bw)
    carrier = 2 * (amp + adc) * (g * lb.SWITCH) ** 2
    assert 10 * math.log10(p / carrier) == pytest.approx(0, abs=0.15)


def test_the_loopback_attenuator_leaves_the_headroom_asked_for():
    att = lb.attenuation_needed(0, 60, 10)
    assert 0 - att + 10 == pytest.approx(lb.full_scale_dbm(60))
    assert att > 30, "20 to 30 dB would overload the high-gain setting"
