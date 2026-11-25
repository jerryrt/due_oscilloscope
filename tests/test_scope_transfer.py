"""The board-free half of tools/scope_transfer.py: the wave it sends, the
fits it records and the wiring check that has to be able to fail."""

import os
import struct
import sys

import pytest

pytestmark = pytest.mark.smoke

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import scope_transfer as st                                   # noqa: E402


def test_the_hold_wave_tags_each_dac_with_its_own_code():
    words = struct.unpack("<4H", st.hold_wave(0x123, 0xABC, pairs=2))
    assert words == (0x0123, 0x1ABC, 0x0123, 0x1ABC)


def test_the_fit_recovers_the_transfer_it_was_built_from():
    # DAC: 550 mV + 0.54 mV/code. ADC: ADVREF 3270 mV, offset 7 codes.
    points = []
    for code in (0, 1024, 2048, 3072, 4095):
        mv = 550 + 0.54 * code
        adc = 4095 / 3270 * mv + 7
        points.append({"code": code, "scope_mv": [mv, 0.0],
                       "adc_code": [adc, 0.0]})
    f = st.fit(points, 0)
    assert f["dac_uv_per_code"] == pytest.approx(540)
    assert f["dac_span_lo_mv"] == pytest.approx(550)
    assert f["advref_implied_mv"] == pytest.approx(3270)
    assert f["adc_offset_codes"] == pytest.approx(7)
    assert f["loop_adc_per_dac_code"] == pytest.approx(0.54 * 4095 / 3270)
    assert f["dac_worst_resid_codes"] < 1e-6


def _point(s1, s2, a0, a1):
    return {"scope_mv": [s1, s2], "adc_code": [a0, a1]}


def test_correct_wiring_passes():
    assert st.wiring_faults(_point(980, 2280, 1230, 2830),
                            _point(2280, 980, 2830, 1230)) == []


def test_swapped_scope_probes_are_named():
    faults = st.wiring_faults(_point(2280, 980, 1230, 2830),
                              _point(980, 2280, 2830, 1230))
    assert len(faults) == 2 and all("scope" in f for f in faults)


def test_an_input_that_does_not_move_is_named():
    faults = st.wiring_faults(_point(980, 2280, 2000, 2830),
                              _point(2280, 980, 2010, 1230))
    assert faults == ["A0 did not follow DAC0 (+10)"]


def test_the_datasheet_bound_adds_gain_and_offset_terms():
    assert st.datasheet_bound_mv(0.5, -1.65) == {
        "gain": 40.0, "offset": 68.5, "total": 108.5}
    assert st.datasheet_bound_mv(0.1, -1.65)["total"] == pytest.approx(44.75)


def test_one_disturbed_read_is_set_aside_and_reported():
    mean, aside = st.select_reads([2276.6, 2270.5, 2276.4])
    assert mean == pytest.approx(2276.5) and aside == [2270.5]


def test_reads_that_do_not_agree_are_refused():
    with pytest.raises(ValueError):
        st.select_reads([2276.0, 2266.0, 2286.0])


def test_exchanged_probes_move_the_names_in_the_wiring_check(monkeypatch):
    monkeypatch.setattr(st, "CHANNELS", st.CHANNELS)
    st.set_scope_channels(2, 1)
    faults = st.wiring_faults(_point(2280, 980, 1230, 2830),
                              _point(980, 2280, 2830, 1230))
    assert faults[0].startswith("scope CH2 did not follow DAC0")
