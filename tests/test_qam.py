"""The carrier modem (host/qam.py) against boards built here: a held, slewing
DAC, a receiver on its own clock, noise, and a known sequence."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "host"))
import qam  # noqa: E402

PPM = -3.1


def link(m, sps=4, cycles=0.625, signal_s=0.35, rc=(57, 44), sim=None, **kw):
    plan = qam.Plan(m, rc[0], sps=sps, cycles=cycles)
    y = qam.simulate(plan.wave(3600)[0], *rc, signal_s, **{"ppm": PPM, **(sim or {})})
    return qam.receive(y, rc[1], plan, **kw)


@pytest.mark.parametrize("m", qam.ORDERS)
def test_every_point_decides_as_itself_and_neighbours_differ_by_one_bit(m):
    p = qam.constellation(m)
    assert np.mean(np.abs(p) ** 2) == pytest.approx(1)
    assert np.array_equal(qam.decide(p, m), np.arange(m))
    d = np.abs(p[:, None] - p[None, :])
    near = np.isclose(d, d[d > 1e-9].min())
    a, b = np.nonzero(near)
    assert len(a) and np.all(np.bitwise_count((a ^ b).astype(np.uint64)) == 1)


@pytest.mark.parametrize("m,sps,cycles,rc", [
    (4, 4, 0.625, (57, 44)), (1024, 3, 0.75, (67, 44)), (64, 8, 1.0, (57, 44))])
def test_it_decodes_and_reads_the_clock(m, sps, cycles, rc):
    r = link(m, sps, cycles, rc=rc)
    assert r["bits"] > 50_000 and r["errors"] == 0
    assert r["evm_db"] < -45
    assert r["ppm_end"] == pytest.approx(PPM, abs=0.15)


def test_the_error_count_is_of_the_data_not_of_the_loop():
    """Noise that must break 1024 points, at a signal QPSK reads clean."""
    loud = {"noise": 40.0}
    assert link(4, sim=loud)["errors"] == 0
    assert link(1024, sim=loud)["ber"] > 0.01


def test_settled_samples_are_what_removes_the_images():
    assert link(16)["evm_db"] < link(16, steps=False)["evm_db"] - 20


def test_a_step_too_large_to_settle_is_what_breaks_dense_points():
    """At DAC RC 57 the picked sample can be 11 ticks after the edge, and a
    large step is still moving then."""
    assert link(1024)["errors"] > 0
    assert link(1024, sim={"slew": 1e9})["errors"] == 0


def test_a_clock_held_wrong_fails_and_held_right_does_not():
    assert link(4, hold_ppm=PPM)["errors"] == 0
    assert link(4, hold_ppm=0.0, signal_s=0.8)["ber"] > 0.05


def test_a_capture_with_no_signal_is_refused():
    plan = qam.Plan(16, 57, sps=4, cycles=0.625)
    y = np.random.default_rng(3).normal(2367, 1.6, 350_000)
    with pytest.raises(qam.LinkError, match="not found"):
        qam.receive(y, 44, plan)
