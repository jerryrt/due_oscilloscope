"""Block 2a of the HF shield: the periodic solver against closed forms, and the
stored results against the code that made them."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware", "sdr-shield", "sim"))
import rx_switch as rx  # noqa: E402

IDEAL = rx.Switch(f_lo=10e6, ron=1.0, t_on=0.0, t_off=0.0, edge=1e-12, c_common=1e-18,
                  c_chan=1e-18, c_hold=1e-7, r_ser=0.0, r_load=1e9)


def results():
    with open(rx.RESULTS, encoding="utf-8") as f:
        return json.load(f)


def test_ideal_parts_give_the_closed_form():
    r = rx.figures(IDEAL, 100.0)
    assert r["loss_db"] == pytest.approx(0, abs=0.02)
    assert r["x3_db"] == pytest.approx(rx.db(rx.sinc(0.75) / rx.sinc(0.25)), abs=0.02)
    assert r["x5_db"] == pytest.approx(rx.db(rx.sinc(1.25) / rx.sinc(0.25)), abs=0.02)
    assert r["image_db"] > 60


def test_a_gap_costs_what_a_narrower_window_costs():
    """The window shrinks to 0.15 of a cycle, and narrower passes slightly more."""
    s = rx.replace(IDEAL, t_on=10e-9)
    assert rx.figures(s, 100.0)["loss_db"] == pytest.approx(
        -rx.db(rx.sinc(0.15) / rx.sinc(0.25)), abs=0.03)


def test_overlap_without_a_resistor_is_what_breaks_30_mhz():
    worst = dict(f_lo=30e6, ron=5.0, **rx.TIMING["overlap"])
    assert rx.figures(rx.Switch(r_ser=0.0, **worst))["loss_db"] > 12
    assert rx.figures(rx.Switch(**worst))["loss_db"] < rx.LIMIT["overlap"]


def test_the_stored_rows_are_what_the_code_gives():
    """Every seventh row, so that a changed default cannot leave old figures."""
    rows, got = results()["rows"], list(rx.cases())
    assert len(rows) == len(got) == 108
    for row, (name, s) in list(zip(rows, got))[::7]:
        r = rx.figures(s)
        assert row["timing"] == name and row["ron"] == s.ron and row["r_ser"] == s.r_ser
        assert all(row[k] == pytest.approx(v, abs=0.02) for k, v in r.items()), row


def test_the_chosen_circuit_meets_its_limits_and_the_bare_one_does_not():
    rows = results()["rows"]
    assert all(r["loss_db"] <= rx.LIMIT[r["timing"]] for r in rows if r["r_ser"])
    assert not all(r["loss_db"] <= rx.LIMIT[r["timing"]] for r in rows if not r["r_ser"])


def test_ngspice_and_the_periodic_solver_agreed():
    checks = results()["checks"]
    assert len(checks) >= 6
    for c in checks:
        if "injection" in c["case"]:
            continue                # the solver leaves charge injection out
        a, b = c["ngspice"], c["periodic"]
        assert a["loss_db"] == pytest.approx(b["loss_db"], abs=0.1), c
        if b["image_db"] < 60:
            assert a["image_db"] == pytest.approx(b["image_db"], abs=0.3), c
