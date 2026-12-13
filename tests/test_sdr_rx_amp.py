"""Block 2b of the HF shield: the amplifier's numpy solution against hand
arithmetic, and the stored ngspice results against their limits."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware", "sdr-shield", "sim"))
import rx_amp as ra  # noqa: E402


def results():
    with open(ra.RESULTS, encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("high", [True, False])
def test_the_gain_near_dc_is_the_resistor_ratios(high):
    p = ra.PARTS
    last = p["r5"] if high else 1 / (1 / p["r5"] + 1 / p["r6"])
    want = (1 + 2 * p["rf"] / p["rg"]) * (p["r2"] / p["r1"]) * last / p["r4"]
    assert abs(ra.nodal(10.0, {"cc": 1.0}, high)) == pytest.approx(want, rel=2e-3)


def test_offset_does_not_reach_the_adc():
    assert abs(ra.nodal(0.1)) < 0.01
    assert ra.offset_v(True)["direct_mv"] > 1000 > 10 > ra.offset_v(True)["coupled_mv"]


def test_one_pole_alone_gives_the_textbook_corner():
    """Every other capacitor made negligible and the op-amp made fast."""
    tiny = {k: 1e-18 for k in ("ch", "c1", "c2", "c5", "c6", "co")} | {"cc": 1.0}
    f = 1 / (2 * ra.math.pi * ra.PARTS["rf"] * ra.PARTS["cf"])
    g = [abs(ra.nodal(x, tiny, gbw=1e13)) for x in (1.0, f)]
    k = 2 * ra.PARTS["rf"] / ra.PARTS["rg"]
    assert g[1] / g[0] == pytest.approx(abs(1 + k / (1 + 1j)) / (1 + k), rel=1e-3)


def test_the_stored_results_belong_to_these_parts_and_meet_the_limits():
    d = results()
    assert d["parts"] == ra.PARTS and d["model_sha256"] == ra.MODEL_SHA
    assert len(d["rows"]) == 6
    assert d["verdicts"] == ra.verdicts(d["rows"], d["spread"])
    assert set(d["verdicts"]) == {"RX-4", "RX-5", "RX-6", "RX-7"} and all(d["verdicts"].values())


def test_ngspice_and_the_numpy_solution_agree_on_the_passband():
    for r in results()["rows"]:
        assert r["amp_gain_db"] == pytest.approx(r["nodal_gain_db"], abs=0.2), r
        assert r["fold_db"] == pytest.approx(r["nodal_fold_db"], abs=2.0), r


def test_a_recovery_that_was_not_seen_to_end_is_not_a_pass():
    d = results()
    rows = [dict(r, overload_recovery_us=None) for r in d["rows"]]
    assert ra.verdicts(rows, d["spread"])["RX-7"] is False


def test_tolerances_are_reproduced():
    assert ra.spread(True) == results()["spread"]["high"]
