"""tools/cross_wiring_probe.py's verdict against rows the test builds from
a wiring it chooses. No board and no scope."""
import copy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "host"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cross_wiring_probe as cw                               # noqa: E402

#: The linux-x1 wiring of 2026-11-26, as a bench.json "links" map.
CROSSED = {"dut1.DAC0": ["dut2.A0", "scope.CH1"], "dut1.DAC1": ["dut1.A1"],
           "dut2.DAC0": ["dut1.A0", "scope.CH2"], "dut2.DAC1": ["dut2.A1"]}


def _rows(links, rounds=3):
    """Rows a board would give: a driven pin full scale, A2 following A0 at
    56% (the sample-and-hold), everything else at the DC floor."""
    rows = []
    for rnd in range(rounds):
        for src, dac in cw.ARMS:
            hit = set() if src == "none" else set(links.get(f"{src}.DAC{dac}", []))
            row = {"round": rnd, "src": src, "dac": dac, "scope": {}}
            for dut in cw.DUTS:
                r = {}
                for pin in cw.PINS:
                    r[pin] = {"ptp": 2800.0 if f"{dut}.{pin}" in hit else 45.0}
                if r["A0"]["ptp"] > 1000:
                    r["A2"]["ptp"] = 0.56 * r["A0"]["ptp"]
                row[dut] = r
            for ch in cw.SCOPE_CHANNELS:
                row["scope"][f"CH{ch}"] = {"ptp": 2.24 if f"scope.CH{ch}" in hit
                                           else 0.05, "mean": 1.6}
            rows.append(row)
    return rows


def test_the_declared_wiring_is_confirmed():
    code, lines, got = cw.verdict(_rows(CROSSED), CROSSED)
    assert code == 0, lines
    assert got == {k: sorted(v) for k, v in CROSSED.items()}


def test_a_bare_pin_following_its_neighbour_is_not_a_wire():
    _, _, got = cw.verdict(_rows(CROSSED), CROSSED)
    assert not any(s.endswith(".A2") for v in got.values() for s in v)


def test_a_loopback_declaration_fails_on_crossed_wires():
    loop = {"dut1.DAC0": ["dut1.A0"], "dut1.DAC1": ["dut1.A1"],
            "dut2.DAC0": ["dut2.A0"], "dut2.DAC1": ["dut2.A1"]}
    assert cw.verdict(_rows(CROSSED), loop)[0] == 2


def test_swapped_scope_channels_fail():
    swapped = copy.deepcopy(CROSSED)
    swapped["dut1.DAC0"] = ["dut2.A0", "scope.CH2"]
    swapped["dut2.DAC0"] = ["dut1.A0", "scope.CH1"]
    assert cw.verdict(_rows(CROSSED), swapped)[0] == 2


def test_an_undeclared_link_fails():
    short = copy.deepcopy(CROSSED)
    short["dut1.DAC0"] = ["dut2.A0"]
    assert cw.verdict(_rows(CROSSED), short)[0] == 2


def test_a_source_that_drove_nothing_is_not_answered():
    dead = copy.deepcopy(CROSSED)
    dead["dut2.DAC1"] = []
    code, lines, _ = cw.verdict(_rows(dead), CROSSED)
    assert code == 1
    assert any("positive control" in line for line in lines)


def test_a_floor_that_is_not_quiet_is_not_answered():
    rows = _rows(CROSSED)
    for r in rows:
        if r["src"] == "none":
            r["dut1"]["A1"]["ptp"] = 2800.0
    assert cw.verdict(rows, CROSSED)[0] == 1


def test_the_first_round_is_dropped_by_index():
    rows = _rows(CROSSED)
    for r in rows:
        if r["round"] == 0:
            for dut in cw.DUTS:
                for pin in cw.PINS:
                    r[dut][pin]["ptp"] = 45.0
    assert cw.verdict(rows, CROSSED)[0] == 0
