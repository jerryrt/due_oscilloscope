"""The HF shield's cost: the parts against the simulations, the total against a
second calculation, and the stored report against the code."""
import csv
import importlib.util
import json
import math
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "hardware", "sdr-shield", "bom")


@pytest.fixture(scope="module")
def cost():
    spec = importlib.util.spec_from_file_location("sdr_cost", os.path.join(HERE, "cost.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def stored():
    with open(os.path.join(HERE, "cost.json"), encoding="utf-8") as f:
        return json.load(f)


def number(part):
    v, unit = re.fullmatch(r"([\d.]+)(pF|nF|R|k)", part).groups()
    return float(v) * {"pF": 1e-12, "nF": 1e-9, "R": 1, "k": 1e3}[unit]


def test_a_value_built_from_basic_parts_is_close_to_the_simulated_one(cost):
    for v, pieces in cost.SUMS.items():
        assert sum(map(number, pieces)) == pytest.approx(v, rel=0.03)


def test_the_receive_amplifier_keeps_its_limits_with_those_values(cost, monkeypatch):
    amp = cost.rx_amp
    built = {k: sum(map(number, cost.SUMS[v])) if v in cost.SUMS else v for k, v in amp.PARTS.items()}
    assert built != amp.PARTS
    monkeypatch.setattr(amp, "PARTS", built)
    for high in (True, False):
        assert amp.spread(high)["fold_db"] <= -40


def test_the_filters_are_the_simulated_ones(cost):
    coils = [p for b, _, p, n, _ in cost.circuit() if b == "filters" and p.endswith("nH") for _ in range(n)]
    want = [f"{v}nH" for b in cost.rf_module.BUILD.values() for k, x in b.items() if k[0] == "l" for v in x]
    assert sorted(coils) == sorted(want) and len(coils) > 15


@pytest.mark.parametrize("boards", [5, 20, 100])
def test_the_total_is_the_sum_done_another_way(cost, stored, boards):
    """Straight from the price file and the fee rules, without the AFE's engine."""
    with open(os.path.join(HERE, "prices.csv"), encoding="utf-8", newline="") as f:
        book = {r["lcsc"]: r for r in csv.DictReader(f)}
    rows, cat = cost.rows_of("chosen")
    orders = math.ceil(boards / 50)
    per = boards // orders
    need, hand, total, ext = {}, set(), 0.0, set()
    for x in rows:
        if x["lcsc"]:
            need[x["lcsc"]] = need.get(x["lcsc"], 0) + x["qty"]
            if x["block"] == "owner":
                hand.add(x["lcsc"])
        else:
            total += x["fixed_usd"] * 6.6912 * x["qty"] * boards
    for c, n in need.items():
        pieces = n * (boards if c in hand else per)
        steps = [tuple(map(float, s.split(":"))) for s in book[c]["ladder_usd"].split(";")]
        each = [p for q, p in steps if q <= pieces][-1] if steps[0][0] <= pieces else steps[0][1]
        total += each * 6.118 * n * boards
        if c not in hand:
            total += 0.01 * int(cat[c]["joints"]) * n * boards
            if book[c]["library"] != "base":
                ext.add(c)
    total += orders * (50 + 20 * len(ext) + 20) + 410 * 0.1 * 0.06234 * boards
    got = stored["cases"]["chosen"][str(boards)]
    assert got["extended"] == len(ext) == 7
    assert got["per_board"] == pytest.approx(total / 6.6912 / boards, abs=0.01)


def test_the_stored_report_is_the_codes_and_prices_everything(cost, stored):
    now = json.loads(json.dumps(cost.run()))
    assert now == stored
    with open(os.path.join(HERE, "cost.md"), encoding="utf-8") as f:
        assert f.read() == cost.report(stored)
    assert all(not x["unpriced"] for c in stored["cases"].values() for x in c.values())
    assert all(p["boards_in_stock"] >= 100 for p in stored["parts"])
