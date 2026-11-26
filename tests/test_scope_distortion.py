"""The arithmetic of tools/scope_distortion.py, against signals the test
builds with known harmonics in them. No board and no scope."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import scope_distortion as sd                                 # noqa: E402


def _wave(t, f0, parts):
    """parts: {order: (amplitude, phase of that order)}."""
    return 1.5 + sum(a * np.cos(2 * np.pi * k * f0 * t + p)
                     for k, (a, p) in parts.items())


def test_harmonics_are_recovered_from_a_record_of_broken_periods():
    t = np.arange(10000) * 3.2e-9
    v = _wave(t, 101e3, {1: (1.0, 0.4), 2: (0.01, -1.0), 5: (0.002, 2.0)})
    x = sd.harmonics(t, v, 101e3)
    assert abs(x[0]) == pytest.approx(1.0, abs=1e-9)
    assert abs(x[1]) == pytest.approx(0.01, abs=1e-9)
    assert abs(x[4]) == pytest.approx(0.002, abs=1e-9)
    assert abs(x[2]) < 1e-9


def test_normalised_harmonics_do_not_depend_on_where_time_starts():
    t = np.arange(4000) / 4000 * 3e-3
    parts = {1: (2.0, 0.3), 2: (0.02, 1.1), 3: (0.04, -0.7)}
    a = sd.normalised(sd.harmonics(t, _wave(t, 1e3, parts), 1e3))
    b = sd.normalised(sd.harmonics(t, _wave(t + 1.7e-4, 1e3, parts), 1e3))
    assert a[0] == pytest.approx(1)
    assert np.allclose(a, b, atol=1e-9)


@pytest.mark.parametrize("shape,points", [("sine", 8), ("sine", 64),
                                          ("square", 4)])
def test_the_table_harmonics_are_those_of_the_held_staircase(shape, points):
    codes = sd.table_codes(shape, points)
    held = np.repeat(codes, 20000 // points * 1)
    t = (np.arange(len(held)) + 0.5) / len(held)
    dense = sd.harmonics(t, held, 1.0)
    got = sd.table_harmonics(codes)
    assert np.allclose(got, dense, atol=0.05)


def test_images_of_a_held_sine_are_not_counted_as_distortion():
    assert sd.distortion_orders("sine", 8) == [2, 3, 4, 5, 6, 8, 10]
    assert sd.distortion_orders("sine", 4) == [2, 4, 6, 8, 10]
    assert sd.distortion_orders("square", 4) == [2, 4, 6, 8, 10]


def _row(run, dac=0.01, adc=0.001, points=64, f_hz=1000.0):
    table = np.zeros(sd.ORDERS, complex)
    table[0] = 1
    pin = table.copy()
    pin[2] = dac                    # the DAC puts in a third harmonic
    seen = pin.copy()
    seen[1] = adc                   # and the ADC a second
    return {"shape": "sine", "points": points, "rc_dac": 28, "f_hz": f_hz,
            "run": run, "h_table": sd.pack(table),
            "h_scope": [sd.pack(pin), sd.pack(pin)],
            "h_adc": sd.pack(seen), "h_adc_nosync": sd.pack(seen)}


def test_each_part_is_attributed_to_its_own_converter():
    p = sd.parts(_row(1))
    assert p["dac_part"][2] == pytest.approx(0.01)
    assert abs(p["dac_part"][1]) < 1e-9
    assert p["adc_part"][1] == pytest.approx(0.001)
    assert abs(p["adc_part"][2]) < 1e-9


def test_the_first_run_is_dropped_by_index():
    s = sd.summarise([_row(0, dac=0.5), _row(1), _row(2)])
    assert len(s) == 1 and s[0]["n"] == 2
    assert s[0]["dac_part"] == pytest.approx(-40, abs=0.01)
    assert s[0]["adc_part"] == pytest.approx(-60, abs=0.01)


def test_a_fold_with_an_empty_phase_is_refused():
    with pytest.raises(SystemExit, match="empty"):
        sd.fold(np.ones(1000), rc_adc=10, period=100)


def test_the_fold_puts_each_sample_on_its_phase():
    period, rc = 64, 7
    vals = (np.arange(6400) * rc) % period
    assert np.array_equal(sd.fold(vals, rc, period), np.arange(period))


@pytest.mark.parametrize("period_s,want", [(4.98e-6, 2e-6), (5.12e-4, 5e-4)])
def test_the_timebase_holds_at_least_four_periods(period_s, want):
    assert sd.timebase_for(period_s) == pytest.approx(want)
    assert 10 * sd.timebase_for(period_s) >= 4 * period_s
