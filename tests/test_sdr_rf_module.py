"""Block 2d of the HF shield, the plug-in filter: its formula against the general
solver, its stored results against the code, and its limits."""
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware", "sdr-shield", "sim"))
import rf_module as m  # noqa: E402


@pytest.fixture(scope="module")
def stored():
    with open(m.RESULTS, encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("high_pass", [True, False])
@pytest.mark.parametrize("f", [1e6, 6.78e6, 14.35e6, 20.34e6, 43e6])
def test_the_formula_and_the_netlist_are_one_filter(f, high_pass):
    assert float(m.loss(m.PARTS, [f], high_pass)[0]) == pytest.approx(m.nodal(m.net(m.PARTS, high_pass), f), abs=1e-6)


def test_the_parts_are_standard_values_and_an_inductor_faces_the_switch():
    for k, v in m.PARTS.items():
        assert v == pytest.approx(m.rf.nearest(v, m.rf.E12 if k[0] == "l" else m.rf.E24), rel=1e-9)
    assert [e[0] for e in m.net(m.PARTS) if "switch" in e[1:3]] == ["L"]


def test_the_high_pass_is_what_stops_the_am_band():
    f = np.linspace(*m.AM, 20)
    assert m.loss(m.PARTS, f).min() > 30 and m.loss(m.PARTS, f, False).max() < 1


def test_one_jumper_gives_either_filter_and_its_strays_stay_small():
    for hp in (True, False):
        for f in (6.78e6, 14.35e6):
            assert m.nodal(m.jumpered(m.PARTS, hp), f) == pytest.approx(m.nodal(m.net(m.PARTS, hp), f), abs=0.3)
    assert m.nodal(m.jumpered(m.PARTS, True), 1.705e6) > 30 > 1 > m.nodal(m.jumpered(m.PARTS, False), 1.705e6)


def test_the_stored_results_are_the_codes(stored):
    assert stored["parts"] == m.PARTS
    for name, hp in (("jumper_am", True), ("jumper_all", False)):
        assert stored["on_50_ohm"][name] == m.on_50_ohm(m.PARTS, hp)
    now = m.rf.tx_figures(m.tx_mix.Mixer(f_lo=6.78e6), m.jumpered(m.PARTS), 100e3)["level_dbm"]
    assert stored["checks_ngspice_then_solver"][0]["tx_dbm"][1] == round(now, 2)


def test_the_two_solvers_agree_and_every_limit_is_met(stored):
    assert len(stored["checks_ngspice_then_solver"]) == 3 and len(stored["jumper_am"]) == len(m.CARRIERS)
    for c in stored["checks_ngspice_then_solver"]:
        for k in ("rx_loss_db", "tx_dbm"):
            assert c[k][0] == pytest.approx(c[k][1], abs=0.05)
    assert stored["verdicts"] == m.verdicts(stored) and all(stored["verdicts"].values())
