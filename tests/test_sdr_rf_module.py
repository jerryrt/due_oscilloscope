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


def nodal(elements, f):
    """Loss between 50 ohm ends, from the netlist the switch is solved with."""
    names = sorted({n for _, p, q, _ in elements for n in (p, q) if n})
    y = np.zeros((len(names),) * 2, complex)
    for n in ("switch", "far"):
        y[names.index(n), names.index(n)] += 1 / 50
    w = 2 * np.pi * f
    for kind, p, q, v in elements:
        g = 1j * w * v if kind == "C" else 1 / (w * v * (1j + 1 / m.rf.Q_L))
        for a, b in ((p, q), (q, p)):
            if a:
                y[names.index(a), names.index(a)] += g
                if b:
                    y[names.index(a), names.index(b)] -= g
    i = np.zeros(len(names))
    i[names.index("far")] = 1 / 50
    return -20 * np.log10(2 * abs(np.linalg.solve(y, i)[names.index("switch")]))


@pytest.mark.parametrize("high_pass", [True, False])
@pytest.mark.parametrize("f", [1e6, 6.78e6, 14.35e6, 20.34e6, 43e6])
def test_the_formula_and_the_netlist_are_one_filter(f, high_pass):
    assert float(m.loss(m.PARTS, [f], high_pass)[0]) == pytest.approx(nodal(m.net(m.PARTS, high_pass), f), abs=1e-6)


def test_the_parts_are_standard_values_and_an_inductor_faces_the_switch():
    for k, v in m.PARTS.items():
        assert v == pytest.approx(m.rf.nearest(v, m.rf.E12 if k[0] == "l" else m.rf.E24), rel=1e-9)
    assert [e[0] for e in m.net(m.PARTS) if "switch" in e[1:3]] == ["L"]


def test_the_high_pass_is_what_stops_the_am_band():
    f = np.linspace(*m.AM, 20)
    assert m.loss(m.PARTS, f).min() > 30 and m.loss(m.PARTS, f, False).max() < 1


def test_the_stored_results_are_the_codes(stored):
    assert stored["parts"] == m.PARTS
    assert stored["on_50_ohm"] == {k: round(v, 1) for k, v in m.worst(m.PARTS, 400, 9).items()}
    now = m.rf.tx_figures(m.tx_mix.Mixer(f_lo=6.78e6), m.net(m.PARTS), 100e3)["level_dbm"]
    assert stored["checks_ngspice_then_solver"][0]["tx_dbm"][1] == round(now, 2)


def test_the_two_solvers_agree_and_every_limit_is_met(stored):
    assert len(stored["checks_ngspice_then_solver"]) == 3 and len(stored["with_high_pass"]) == len(m.CARRIERS)
    for c in stored["checks_ngspice_then_solver"]:
        for k in ("rx_loss_db", "tx_dbm"):
            assert c[k][0] == pytest.approx(c[k][1], abs=0.05)
    assert stored["verdicts"] == m.verdicts(stored) and all(stored["verdicts"].values())
