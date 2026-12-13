"""Block 2d of the HF shield: the ladder against the Chebyshev formula, the joined
solver against the two blocks it joins, and the stored results against the code."""
import json
import math
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware", "sdr-shield", "sim"))
import rf_filter as rf  # noqa: E402


def results():
    with open(rf.RESULTS, encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("ratio", [0.4, 1.0, 1.5, 3.0])
def test_the_exact_ladder_is_chebyshev(ratio):
    parts = rf.ladder(30e6, rounded=False)
    t = math.cos(rf.ORDER * math.acos(ratio)) if ratio <= 1 else math.cosh(rf.ORDER * math.acosh(ratio))
    want = -10 * math.log10(1 + (10 ** (rf.RIPPLE_DB / 10) - 1) * t * t)
    assert rf.db(rf.transfer(parts, ratio * 30e6, q=None)) == pytest.approx(want, abs=0.02)


def test_without_a_ladder_the_joined_solver_is_the_two_it_joins():
    s = rf.rx_switch.Switch(f_lo=30e6, skew=1e-9)
    a, b = rf.rx_figures(s, []), rf.rx_switch.figures(s)
    assert all(a[k] == pytest.approx(b[k], abs=1e-6) for k in a)
    m = rf.tx_mix.Mixer(f_lo=30e6, skew=1e-9)
    a, b = rf.tx_figures(m, []), rf.tx_mix.figures(m)
    assert a["level_dbm"] == pytest.approx(b["level_dbm"], abs=1e-6)
    assert a["harmonic_db"] == pytest.approx(b["x3_db"], abs=1e-6)


def test_the_filter_stops_the_third_harmonic_by_about_its_own_attenuation():
    """The switch is not 50 ohm, so the two agree only roughly, and must do that."""
    top = 30e6 / rf.STEP
    parts, f = rf.ladder(top * rf.MARGIN), top / rf.STEP
    m = rf.tx_mix.Mixer(f_lo=f)
    gain = rf.tx_figures(m, parts)["harmonic_db"] - rf.tx_mix.figures(m)["x3_db"]
    assert gain == pytest.approx(rf.db(rf.transfer(parts, 3 * f)), abs=8)


def test_the_stored_results_are_the_codes_and_meet_the_limits():
    d = results()
    assert d["step"] == rf.STEP and [b["top_mhz"] for b in d["bands"]] == [b / 1e6 for b in rf.BANDS]
    assert rf.band_rows(rf.BANDS[1]) == d["bands"][1]
    assert d["verdicts"] == rf.verdicts(d["bands"]) and all(d["verdicts"].values())
