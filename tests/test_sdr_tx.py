"""Block 2c of the HF shield: the transmit mixer against closed forms, its drive
against hand arithmetic, and the stored results against the code and the limits."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware", "sdr-shield", "sim"))
import tx_drive as td  # noqa: E402
import tx_mix as tm  # noqa: E402

# Stiff phases, no strays, no overlap: the output is a four-step staircase.
IDEAL = tm.Mixer(f_lo=10e6, ron=1.0, t_on=0.0, t_off=0.0, edge=1e-12, c_common=1e-18,
                 c_chan=1e-18, c_hold=1e-5, r_iso=1e-3, r_ser=1.0)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def test_an_ideal_mixer_is_a_staircase():
    r = tm.figures(IDEAL, f_if=100.0)
    want = tm.SWING * tm.rx_switch.sinc(0.25) * 50 / 52
    assert r["level_dbm"] == pytest.approx(tm.db(want / tm.DBM0), abs=0.05)
    assert r["x3_db"] == pytest.approx(-9.54, abs=0.05)
    assert r["x5_db"] == pytest.approx(-13.98, abs=0.05)
    assert r["image_db"] > 60 and r["x2_db"] < -60


def test_the_stored_mixer_rows_are_what_the_code_gives():
    rows, got = load(tm.RESULTS)["rows"], list(tm.cases())
    assert len(rows) == len(got) == 27
    for row, (name, s) in list(zip(rows, got))[::4]:
        r = tm.figures(s)
        assert row["timing"] == name
        assert all(row[k] == pytest.approx(v, abs=0.02) for k, v in r.items()), row


def test_ngspice_agrees_with_the_mixer_solver():
    checks = load(tm.RESULTS)["checks"]
    assert len(checks) == 4
    for c in checks:
        a, b = c["ngspice"], c["periodic"]
        assert a["level_dbm"] == pytest.approx(b["level_dbm"], abs=0.05), c
        assert a["x3_db"] == pytest.approx(b["x3_db"], abs=0.3), c
        if b["image_db"] < 60:
            assert a["image_db"] == pytest.approx(b["image_db"], abs=0.3), c


def test_the_drive_filter_is_a_butterworth_at_the_hand_value():
    """Equal resistors and ca = 2 cb give 3 dB at 1 / (2 pi R cb sqrt 2)."""
    f = 1 / (2 * td.math.pi * td.PARTS["ra"] * td.PARTS["cb"] * 2 ** 0.5)
    z = lambda x: 1 / (1 / td.PARTS["r_mix"] + 2j * td.math.pi * x * td.PARTS["c_res"])  # noqa: E731
    sk = td.ideal(f) * (z(f) + td.PARTS["r_iso"]) / z(f)
    assert td.db(sk) == pytest.approx(-3.01, abs=0.02)


def test_the_drive_meets_its_limits_and_belongs_to_these_parts():
    d = load(td.RESULTS)
    assert d["parts"] == td.PARTS and d["carrier"] == td.carrier_null()
    assert d["verdicts"] == td.verdicts(d["rows"], load(tm.RESULTS)["rows"], d["carrier"])
    assert len(d["rows"]) == 3 and all(d["verdicts"].values())
    for r in d["rows"]:
        assert r["gain_100k_db"] == pytest.approx(r["ideal_100k_db"], abs=0.4)
