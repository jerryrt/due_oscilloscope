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


@pytest.mark.parametrize("name", list(m.PARTS))
@pytest.mark.parametrize("f", [1e6, 6.78e6, 14.35e6, 20.34e6, 43e6, 150e6])
def test_the_formula_and_the_netlist_are_one_filter(name, f):
    p = m.PARTS[name]
    assert float(m.loss(p, [f])[0]) == pytest.approx(m.nodal(m.net(p), f), abs=1e-6)


@pytest.mark.parametrize("name", list(m.PARTS))
def test_the_parts_are_standard_values_and_an_inductor_faces_the_switch(name):
    for k, v in m.PARTS[name].items():
        assert v == pytest.approx(m.rf.nearest(v, m.rf.E12 if k[0] == "l" else m.rf.E24), rel=1e-9)
    assert [e[0] for e in m.net(m.PARTS[name]) if "switch" in e[1:3]] == ["L"]


@pytest.mark.parametrize("name", list(m.PARTS))
def test_the_jumpers_choose_the_filter_and_the_other_one_does_not_show(name):
    e, (lo, hi) = m.board(m.PARTS, name), m.EDGES[name]
    for f in (lo, hi):
        assert m.nodal(e, f) == pytest.approx(m.nodal(m.net(m.PARTS[name]), f), abs=0.3)
    assert min(m.nodal(e, f) for f in np.geomspace(3 * lo, 300e6, 150)) > 34
    assert min(m.nodal(e, f) for f in np.linspace(*m.AM, 9)) > 30


def test_without_the_end_capacitors_the_unused_filter_leaks():
    bare = {k: {**p, "ce": 1e-18} for k, p in m.PARTS.items()}
    assert min(m.nodal(m.board(bare, "HIGH"), f) for f in np.geomspace(41e6, 300e6, 150)) < 25


@pytest.fixture(scope="module")
def stored():
    with open(m.RESULTS, encoding="utf-8") as f:
        return json.load(f)


def test_the_stored_results_are_the_codes(stored):
    assert stored["parts"] == m.PARTS
    for name in m.PARTS:
        assert stored["filters"][name]["on_50_ohm"] == m.on_50_ohm(name)
    now = m.rf.tx_figures(m.tx_mix.Mixer(f_lo=6.78e6), m.board(m.PARTS, "LOW"), 100e3)["level_dbm"]
    assert stored["checks_ngspice_then_solver"][0]["tx_dbm"][1] == round(now, 2)


def test_the_two_solvers_agree_and_every_limit_is_met(stored):
    assert len(stored["checks_ngspice_then_solver"]) == 5
    assert all(len(stored["filters"][c]["rows"]) == len(m.CARRIERS[c]) for c in m.PARTS)
    for c in stored["checks_ngspice_then_solver"]:
        for k in ("rx_loss_db", "tx_dbm"):
            assert c[k][0] == pytest.approx(c[k][1], abs=0.05)
    assert stored["verdicts"] == m.verdicts(stored) and all(stored["verdicts"].values())
